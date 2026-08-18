我将把新 GEO 增强分析器接入 `GEOOptimizer`，并补齐专门的测试覆盖，保持当前 SDK 的“纯标准库、低耦合、可组合”风格。

### 实施范围
1. **增强 `GEOOptimizer.optimize()` 的分析编排**
   - 在保留现有 `GEOAnalyzer` 作为基础评分核心的前提下，新增一个可选的“增强分析汇总”层。
   - 统一收集以下模块的输出：
     - `EEATAnalyzer`
     - `SchemaGenerator`
     - `TopicClusterAnalyzer`
     - `AuthorityScorer`
     - `TimelinessChecker`
     - `SemanticKeywordAnalyzer`
     - `MultimediaAdapter`
     - `CompetitorGEOAnalyzer`
   - 输出中保留现有字段（`analysis`、`suggestions`、`before_after`、`platform_specific` 等），并额外加入增强分析结果，避免破坏现有调用方。

2. **扩展优化建议生成逻辑**
   - 在 `_generate_optimization_suggestions()` 基础上，增加来自增强分析器的建议来源。
   - 让建议更明确地覆盖：E-E-A-T、结构化数据、主题覆盖、权威来源、时效性、语义扩展、多媒体适配、竞品差距。
   - 保持优先级排序规则不变，继续按 high / medium / low 统一排序。

3. **补齐 `GEOOptimizer` 测试**
   - 新增专门测试文件，覆盖：
     - 空输入失败
     - `optimize()` 返回结构完整
     - 原始分数、优化分数、提升值逻辑正确
     - `platform_specific` 结果存在
     - history callback 被触发
     - `optimize_with_ai()` 的无 adapter / mock adapter 场景
   - 如果增强分析器编排接入，则补充集成测试，验证增强结果确实进入返回结构和建议列表。

4. **保持导出层一致性**
   - 检查 `autograph_content_sdk/__init__.py` 与 `autograph_content_sdk/analyzers/__init__.py` 的导出是否仍与处理器层一致。
   - 如需要，仅做最小补充，避免引入新的兼容性变化。

### 设计原则
- **不破坏现有 API**：`GEOOptimizer.optimize()` 现有返回字段保持不变。
- **分层清晰**：`GEOAnalyzer` 负责基础评分，`GEOOptimizer` 负责策略编排与建议聚合。
- **低依赖**：继续使用标准库实现，不新增外部依赖。
- **测试先行**：先把优化器的基础回归补齐，再扩展增强分析器集成断言。

### 预期改动点
- `autograph_content_sdk/processors/geo_optimizer.py`
- `autograph_content_sdk/tests/test_geo_optimizer.py`（新建）
- 如需导出调整，再最小修改：
  - `autograph_content_sdk/processors/__init__.py`
  - `autograph_content_sdk/__init__.py`

### 验收标准
- 现有 GEO 增强测试不回退
- 新增 `GEOOptimizer` 测试通过
- `optimize()` 和 `optimize_with_ai()` 在典型内容上返回稳定、可解释的结果
- 新增强分析器结果能被聚合进优化建议或扩展分析中

如果你要，我下一步就按这个方案开始落地实现。