# 爬虫性能测试指南

## 概述

本目录包含两个性能测试文件，用于验证爬虫系统是否满足 Requirements 12.5 中定义的性能指标。

## 测试文件

### 1. test_crawler_performance.py

**真实环境测试**

使用真实的爬虫适配器进行性能测试，测试结果反映实际生产环境的性能。

**优点**:
- 测试真实的网络请求和数据解析
- 发现实际环境中的问题
- 验证反爬虫策略的有效性

**缺点**:
- 依赖网络环境
- 可能受到反爬虫限制
- 测试结果不稳定

**使用场景**:
- 生产环境部署前的验证
- 性能基准测试
- 问题诊断和调试

**运行命令**:
```bash
python backend/test_crawler_performance.py
```

### 2. test_crawler_performance_mock.py

**模拟数据测试**

使用模拟数据进行性能测试，确保测试的稳定性和可重复性。

**优点**:
- 测试结果稳定可重复
- 不依赖网络环境
- 快速验证性能指标
- 适合CI/CD集成

**缺点**:
- 不能反映真实环境问题
- 无法测试网络相关性能

**使用场景**:
- 持续集成测试
- 快速性能验证
- 开发过程中的性能检查
- 性能回归测试

**运行命令**:
```bash
python backend/test_crawler_performance_mock.py
```

## 性能指标

根据 Requirements 12.5，系统需要满足以下性能指标：

| 指标 | 要求 | 说明 |
|------|------|------|
| 单平台响应时间 | < 5秒 | 单个平台完成数据采集的时间 |
| 并发10平台 | < 30秒 | 并发采集10个平台的总时间 |
| 缓存命中率 | > 80% | 缓存机制的命中率 |
| 内存占用 | < 100MB | 爬虫进程的物理内存占用 |

## 测试结果示例

### 成功的测试结果

```
============================================================
性能测试结果摘要
============================================================

1. 单平台响应时间:
   weibo: 0.81秒 ✓ 通过 (要求 < 5秒)
   zhihu: 1.21秒 ✓ 通过 (要求 < 5秒)
   douyin: 0.51秒 ✓ 通过 (要求 < 5秒)

2. 并发10平台总时间:
   1.21秒 ✓ 通过 (要求 < 30秒)

3. 缓存命中率:
   90.0% ✓ 通过 (要求 > 80%)
   命中: 9, 未命中: 1

4. 内存占用:
   38.48 MB ✓ 通过 (要求 < 100MB)

============================================================

✓ 所有性能测试通过！
```

## 测试流程

### 1. 单平台响应时间测试

测试每个平台单独采集的响应时间：

```python
# 测试微博、知乎、抖音三个平台
for platform in ['weibo', 'zhihu', 'douyin']:
    start_time = time.time()
    data = await adapter.fetch_trending(count=20)
    duration = time.time() - start_time
    # 验证 duration < 5.0
```

### 2. 并发10平台测试

测试并发采集10个平台的总时间：

```python
# 创建10个并发任务
tasks = [collect_platform(p) for p in platforms]
start_time = time.time()
results = await asyncio.gather(*tasks)
duration = time.time() - start_time
# 验证 duration < 30.0
```

### 3. 缓存命中率测试

测试缓存机制的有效性：

```python
# 第一次请求（缓存未命中）
data1 = await adapter.fetch_trending(count=20)

# 后续9次请求（应该缓存命中）
for i in range(9):
    data = await adapter.fetch_trending(count=20)
    # 响应时间 < 0.1秒视为缓存命中

# 计算命中率 = 命中次数 / 总次数
# 验证 hit_rate >= 80%
```

### 4. 内存占用测试

测试爬虫进程的内存占用：

```python
import psutil
process = psutil.Process(os.getpid())
memory_info = process.memory_info()
rss_mb = memory_info.rss / 1024 / 1024
# 验证 rss_mb < 100.0
```

## 依赖安装

### 必需依赖

```bash
pip install aiohttp beautifulsoup4 lxml
```

### 可选依赖（用于内存测试）

```bash
pip install psutil
```

如果未安装 psutil，内存测试将使用估算值。

## 故障排除

### 问题1: 网络请求失败

**症状**: 真实环境测试中出现网络错误或403错误

**原因**: 
- 网络连接问题
- 目标网站反爬虫限制
- 请求频率过高

**解决方案**:
1. 检查网络连接
2. 使用模拟数据测试验证代码逻辑
3. 调整频率限制参数
4. 使用代理或更换User-Agent

### 问题2: 编码错误

**症状**: UnicodeDecodeError

**原因**: 
- 目标网站使用非UTF-8编码
- 响应内容包含特殊字符

**解决方案**:
1. 在 base_crawler_adapter.py 中添加编码检测
2. 使用 chardet 库自动检测编码
3. 指定正确的编码格式

### 问题3: 缓存命中率低

**症状**: 缓存命中率 < 80%

**原因**:
- 缓存TTL设置过短
- 缓存键不一致
- 缓存管理器配置错误

**解决方案**:
1. 增加缓存TTL（建议300秒）
2. 检查缓存键的生成逻辑
3. 验证缓存管理器的实现

### 问题4: 内存占用过高

**症状**: 内存占用 >= 100MB

**原因**:
- 数据量过大
- 内存泄漏
- 缓存占用过多

**解决方案**:
1. 使用生成器和迭代器
2. 及时清理大对象
3. 限制缓存大小
4. 使用内存分析工具定位问题

## 性能优化建议

### 1. 异步并发

使用 asyncio 实现异步并发采集：

```python
# 并发执行多个任务
results = await asyncio.gather(*tasks)
```

### 2. 智能缓存

实现基于时间的缓存机制：

```python
cache = CacheManager(ttl=300)  # 5分钟缓存
```

### 3. 频率控制

使用频率限制器避免过度请求：

```python
rate_limiter = RateLimiter(max_requests_per_minute=60)
await rate_limiter.acquire()
```

### 4. 批量处理

批量处理数据以提高效率：

```python
batch_processor = BatchProcessor(batch_size=20)
results = await batch_processor.process_batch(items, process_func)
```

## 持续集成

### 在CI/CD中运行测试

推荐在CI/CD流程中使用模拟数据测试：

```yaml
# .github/workflows/performance-test.yml
name: Performance Test

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install psutil
      - name: Run performance tests
        run: python backend/test_crawler_performance_mock.py
```

## 相关文档

- [性能测试报告](backend/services/crawlers/PERFORMANCE_TEST_REPORT.md)
- [性能优化文档](backend/services/crawlers/PERFORMANCE_OPTIMIZATION.md)
- [爬虫实现文档](backend/services/crawlers/README.md)
- [监控实现文档](backend/services/crawlers/MONITORING_IMPLEMENTATION.md)

## 总结

- 使用 **test_crawler_performance_mock.py** 进行日常开发和CI/CD测试
- 使用 **test_crawler_performance.py** 进行生产环境验证和问题诊断
- 定期运行性能测试以确保系统性能符合要求
- 根据测试结果持续优化系统性能
