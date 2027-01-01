# Railway 启动命令：在仓库根运行 uvicorn（backend.main:app）
#
# 【为什么不能 cd backend && uvicorn main:app】—— BUG-PROCFILE-01
#   backend/main.py:13 使用包绝对导入 `from backend.middleware.auth_middleware import ...`，
#   且该 import 发生在 main.py 内 sys.path 注入（第 33-39 行）之前。
#   backend/ 没有 __init__.py，依赖 Python 3 隐式命名空间包 ⇒ 必须让【仓库根】位于
#   sys.path（uvicorn 会把 cwd 加入搜索路径）。cd backend 后 cwd=backend/，
#   backend 顶层包不可见 ⇒ ModuleNotFoundError，后端永远起不来。
#
# 【正确姿势】与本机开发方式、与 deploy/docker/Dockerfile.backend 的 CMD 保持一致：
#   在仓库根执行 `uvicorn backend.main:app`。
web: uvicorn backend.main:app --host 0.0.0.0 --port $PORT
# 独立进程，必须与 web 共用同一数据库；迁移后各启用一个实例。
geo-monitoring: python -m backend.workers.geo_monitoring_worker
geo-sampling: python -m backend.workers.geo_sampling_worker
geo-report: python -m backend.workers.geo_report_worker
geo-generation: python -m backend.workers.geo_generation_worker
# 每分钟单独调度 python -m backend.workers.delivery_health，非零退出时通知值班人。
# 每小时单独调度 python -m backend.workers.geo_handoff，过期标记与站内跟进提醒，不向客户发送消息。
# 每 5 分钟调度 python -m backend.workers.geo_plans，单次到期扫描，不自动发布。
# 每分钟执行 python -m backend.workers.geo_studio_health，仅输出本机资源和计划告警。
