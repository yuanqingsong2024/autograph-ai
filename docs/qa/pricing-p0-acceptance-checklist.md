# P0 定价统一 - 产品验收清单

- 仓库：`/Volumes/software/new-code/autograph-pricing`（feat/saas-pricing-p0）
- 验收基准：Daniel 定稿唯一口径（pricing.json 1.0.0）
- 适用范围：@qa 回归 + 产品最终验收

---

## 一、后端 API 口径（核心）

- [ ] **PL-01** `GET /api/v1/billing/plans` 返回四档套餐（free/pro/agency/enterprise），不再硬编码
- [ ] **PL-02** free：name=免费版、price=0、price_display=免费、period=免费永久
- [ ] **PL-03** pro：name=专业版、price=99、price_display=¥99、period=月
- [ ] **PL-04** agency：name=**代理版**（非团队版）、price=299、price_display=¥299、period=月
- [ ] **PL-05** enterprise：name=企业版、price=null、price_display=定制、contact_sales=true
- [ ] **PL-06** 响应包含 feature_items（结构化权益+included）与 limits（5+1 资源维度）
- [ ] **PL-07** 响应包含 capabilities 功能开关（api_access 等 16 项）

## 二、权益与限制对齐（与 pricing.json limits/capabilities 逐项）

- [ ] **PL-08** free：1 网站 / 30 次 AI / 5 关键词 / 1 席位 / 发布 0 / 审计 1 次/月；不含 Answer Block、批量生成、多平台发布、API
- [ ] **PL-09** pro：5 网站 / 1000 次 AI / 50 关键词 / 1 席位 / 发布 100 篇/月；含高级 SEO、GEO 优化、Answer Block、趋势追踪、流量预警
- [ ] **PL-10** agency：20 网站 / 5000 次 AI / 200 关键词 / 10 席位 / 发布不限；含完整 API、白标、批量生成、优先支持
- [ ] **PL-11** enterprise：全部不限；含私有部署、SSO、SLA、7×24 专属支持；**不含 API 访问**
- [ ] **PL-12** 无"个人版""团队版"命名泄漏（全库），agency 一律"代理版"

## 三、支付口径

- [ ] **PL-13** 支付方式仅信用卡（前端 paymentMethods 仅 card；FAQ/文档无微信/支付宝/银行转账）
- [ ] **PL-14** 前端"无 client_secret 不得提示成功"逻辑生效（返回错误提示，非假装开通）
- [ ] **PL-15** 免费版切换不走 checkpoint（直接切换）；企业版引导 contact-sales
- [ ] **PL-16** Stripe price_ids 四键语义与档位一致（STRIPE_PRICE_PRO/AGENCY/ENTERPRISE 对应 ¥99/¥299/定制）

## 四、文档一致性

- [ ] **PL-17** `PRICING.md` 与 `pricing.json` 完全一致（自动派生或人工核对）
- [ ] **PL-18** `docs/使用说明.md:220-229` 定价表对齐定稿（free 1 网站 30 次、pro 5 网站 1000 次、agency 20 网站 5000 次 200 关键词 10 席）；无"3 人协作"表述
- [ ] **PL-19** `DEVELOPMENT_PLAN.md:116-122` 定价模型对齐（免费版/专业版/代理版/企业版，无个人版/团队版/¥999）
- [ ] **PL-20** `frontend/src/locales/zh-CN.json:54` agency=代理版
- [ ] **PL-21** `frontend/src/views/SEO/Optimize.vue` planLabel 用 free/pro/agency/enterprise（无 personal/team）
- [ ] **PL-22** `frontend/src/views/Settings/components/SEOQuotaAdmin.vue` 套餐枚举用新四档（无 personal/team）

## 五、系统限额（quota_engine 对齐，P1 前置）

- [ ] **PL-23** `quota_engine` free.ai_generation=30、pro=1000、agency=5000、enterprise=-1（不再 1/100 占位）
- [ ] **PL-24** 其余 QuotaFeature 键（keyword_expand/website_audit 等）对齐 pricing.json quota_features.by_plan
- [ ] **PL-25** `seo_quota` PLAN_LIMITS 无 personal/team 键（或已迁移）

## 六、前端渲染（联调验收）

- [ ] **PL-26** 定价页四卡正确渲染（featured=pro 高亮、enterprise 联系销售、price_display 正确）
- [ ] **PL-27** 免费版 excluded_features 展示"不含"提示（Answer Block/批量/多平台/API）
- [ ] **PL-28** 骨架/错误态正确（加载失败显示提示，无假数据）
- [ ] **PL-29** 升级/降级 FAQ 文案与支付方式 FAQ 与现行口径一致

## 七、回归（不破坏现有功能）

- [ ] **PL-30** billing checkout/cancel/portal 端点正常（无 500）
- [ ] **PL-31** 创建组织 OrganizationSwitcher 四档选择正常
- [ ] **PL-32** 后端既有测试（test_pricing_*、billing 相关）通过

---

### 验收结论
- 全部勾选 = P0 验收通过，进入 P1（额度拦截）
- 阻塞项：PL-01（后端接入 pricing_service）未完成前不得宣布 P0 完成
- 遗留确认项：agency.api_access 交付状态（PL-10/PL-16 相关，见待改清单第 2 节）