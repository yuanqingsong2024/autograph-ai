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
