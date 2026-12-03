# R1 报告 · 免费爬虫真实热搜/文案与实测不符

任务：t_36d253ad　分支：`fix/ag-r1-crawler-truth`　执行：backend

---

## 一、可行性判定（第一步，基于容器内真实请求）

### 实测方法
所有请求在**本地测试栈容器 `autograph-test-backend` 内**发起（`docker exec autograph-test-backend ...`），
用真实请求头，记录 HTTP 状态与响应特征。禁用臆测。两轮脚本：`r1_probe.py` / `r1_probe2.py`（含适配器确切端点）。

### 微博候选数据源实测

| 候选源 | URL | 实测结果 | 结论 |
|--------|-----|---------|------|
| 移动端 API（**原主路径**） | `m.weibo.cn/api/container/getIndex?...realtimehot` | **HTTP 432**，len=0，微博风控码 | ❌ 不可用 |
| PC 端页面（**原次路径**） | `s.weibo.com/top/summary` | HTTP **200** 但 body 是 `Sina Visitor System` 访客墙，`td-02` 出现 **0** 次 | ❌ 不可用 |
| **备用 hot_band 接口** | `weibo.com/ajax/statuses/hot_band` | **HTTP 200，`ok:1`，`band_list` 51 条真实热搜，无需登录 Cookie** | ✅ **可用** |

> `hot_band` 在代码里早已声明为 `self.backup_api_url`，但 `fetch_trending` 的降级链**从未调用它**——这是 SYS1 残留的根因。

### 知乎候选数据源实测

| 候选源 | URL | 实测结果 | 结论 |
|--------|-----|---------|------|
| v3 feed（**原主路径**） | `www.zhihu.com/api/v3/feed/topstory/hot-lists/total` | **HTTP 401** | ❌ 不可用 |
| 网页版（**原次路径**） | `www.zhihu.com/hot` | **HTTP 403**，返回 `zse-ck` 反爬墙 | ❌ 不可用 |
| **api.zhihu.com 热榜** | `api.zhihu.com/topstory/hot-list?limit=N&desktop=true` | **HTTP 200，`data` 30 条真实热榜** | ✅ **可用** |

### 判定结论：**选 A（修通反爬）**

两个平台**各存在一条当前可用的真实数据源**，满足选 A 的充要条件（存在可用真实源、实测能拿到真热搜条目、非占位）。
因此改采集策略让可用源成为主路径，`_get_fallback_data` 降为最后兜底。

**为何此前不可用、现在为何可用**：
- 适配器原主/次路径**恰好全部指向失效端点**（微博 432 + 访客墙；知乎 401 + 403），于是每次都落进 `_get_fallback_data`。
- 可用的 `hot_band` / `api.zhihu.com` 都是**免登录的 PC 端 JSON 接口**，只要用对端点 + 桌面 UA + `Referer` + `X-Requested-With` 即返回真实数据，无需破解签名/验证码。
- 知乎主路径切换后还需一处修正：原请求头声明 `Accept-Encoding: ... br`，但 `_make_request` 走 aiohttp 且运行环境无 Brotli 解码库 → 服务端返回 br 编码 → `400 Can not decode content-encoding: brotli`。改为只声明 `gzip, deflate` 后即正常解码。

---

## 二、执行改动（第二步，只做选 A 这一条路）

### 后端
1. **`backend/services/crawlers/weibo_adapter.py`**
   - `fetch_trending` 策略重排：`hot_band`（实测可用）提为**主路径**，移动端 API(432)、PC 页(访客墙) 降为备选，`_get_fallback_data` 为**最后兜底**。
   - 新增 `_fetch_from_hot_band()`：解析 `band_list` 的 `word`（标题）/`category`/`rank`/`num`，`metadata.source='hot_band'`。
2. **`backend/services/crawlers/zhihu_adapter.py`**
   - `api_url` 改为 `api.zhihu.com/topstory/hot-list`（实测可用）；旧 v3 feed 存为 `backup_api_url`。
   - `_fetch_from_api`（现指向可用源）提为**主路径**；新增 `_fetch_from_v3_feed()`（旧 401 源，备选）；网页版(403) 降为备选；`_get_fallback_data` 为**最后兜底**。
   - `_fetch_from_api` / `_fetch_from_web` 的 `Accept-Encoding` 去掉 `br`，修 Brotli 400。
   - 复用现有 `_parse_api_item`（已兼容 `target.title/url/excerpt` 与 `detail_text`「N万热度」）。
3. **`backend/routers/crawler_management.py`** —— `POST /crawler/test/{platform}`：
   - 响应 `data` **顶层**新增 `is_fallback` / `fallback_reason`（依据 `items[].metadata.is_fallback` 聚合），前端可直接消费。
   - `message` 在降级时明确「返回的是占位数据，不是真实热搜内容」。
   - **R1/R2 冲突说明**：我只改了 `test_crawler`（519 行起）**成功分支的响应体组装**这一段，新增顶层 `is_fallback`/`fallback_reason` 透出；**未触碰**任何统计计数规则（`/statistics`、enabled 计数等归 R2）。

### 前端
4. **`useCrawlerConfig.js`**：降级判定**优先消费后端顶层 `is_fallback`**，保留 `items_preview` 推断作旧后端兜底；新增 `fallbackReason` 状态并在重置时清空。
5. **`index.vue`**：向弹窗传 `:fallback-reason`。
6. **`TestResultDialog.vue`**：新增 `fallbackReason` prop；降级时标题改「接口连通，但返回的是占位数据」，告警正文显著说明占位性质 + **展示降级原因**。

### 文案一致性（选 A ⇒ 承诺与实测一致，无需删承诺）
选 A 修通后，`GuidePanel.vue` / `CrawlerSection.vue` 的「可直接采集热搜数据」「实时数据」「无需配置」等承诺**与实测一致**（两平台确实返回真实热搜），故**保留**，未删任何承诺词。占位数据已降为兜底，弹窗在真触发占位时仍会显著说明。

---

## 三、测试输出

### 后端 pytest（主仓 venv，env -u PYTHONPATH -u VIRTUAL_ENV）
```
backend/tests/integration/test_r1_crawler_fallback_top_level.py ...  [ 37%]  (新增)
backend/tests/integration/test_crawler_test_endpoint_sys1.py .....    [100%]  (回归)
8 passed
```
新增 `test_r1_crawler_fallback_top_level.py` 锁 3 件事：全占位⇒顶层 `is_fallback=True`+reason；真实⇒`False`；顶层字段始终存在供前端消费。

### 前端 vitest
```
useCrawlerConfig.spec.ts + TestResultDialog.sys1.spec.ts
Test Files  2 passed (2)　Tests  22 passed (22)
```
新增「R1：后端顶层 is_fallback=true 时前端直接消费，不再依赖 items_preview 推断」用例；更新降级文案断言。

### 前端 typecheck
```
npm run typecheck (vue-tsc --noEmit)  → 通过，无输出
```

### 端点级真实采集（容器内，走真实 HTTP）
```
[weibo] HTTP 200  is_fallback=False  测试成功，采集到 5 条
    #1 父亲贷款凑15万彩礼儿子订婚14天分手 / 中千万大奖瞒妻子12年男子称消耗完了 / ...
[zhihu] HTTP 200  is_fallback=False  测试成功，采集到 5 条
    #1 颜宁团队《Nature》论文遭 PubPeer 质疑，380 个数值完全一致…
    #2 如何看待两支华人社区队伍…证明哥德巴赫猜想…
```

---

## 四、验收对照
- [x] 报告写明实测判定结论（选 A）+ 每源 HTTP 状态与响应特征，全部基于容器内真实请求
- [x] 选 A ⇒ 微博、知乎各点「测试」均返回**真实热搜内容**（上方端点级输出即实际条目），`is_fallback=False`
- [x] 「已启用」统计口径未改（归 R2）；本次仅透出降级标记，未动统计规则
- [x] 未改密码存储/登录/支付逻辑；未改其他页面功能
- [x] 新增自动化测试覆盖选 A 结论（后端断言顶层透出、前端断言直接消费顶层标记），对目标缺陷有鉴别力
- [x] `npm run typecheck` + vitest(22) 通过；后端 pytest(8) 通过

## 五、风险 / 未做项
- 热搜源可用性依赖平台风控：`hot_band` / `api.zhihu.com` 当前免登录可用，但若日后收紧（加签名/验证码），会回落到备选并最终落到占位兜底——届时弹窗会显著提示占位。已用 `_get_fallback_data` 作最后兜底，不抛异常。
- 前端 `npm install` 曾改动 `package-lock.json`，已 `git checkout` 回退，未纳入本次改动。
- 抖音热点仍为未接入（前端已如实标注），不在 R1 范围。
