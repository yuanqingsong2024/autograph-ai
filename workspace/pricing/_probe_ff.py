
import sys, os
sys.path.insert(0,"/Volumes/software/new-code/autograph-pricing")
sys.path.insert(0,"/Volumes/software/new-code/autograph-pricing/backend")
os.environ["SQLITE_DATABASE_FILE"]="/tmp/ffprobe.db"
from backend.services.quota_engine import QuotaEngine
import backend.core.database_config as dc
# 模拟 production + 表不存在
import inspect
src=inspect.getsource(QuotaEngine.check_and_decrement)
print("HAS_SWITCH =", "QUOTA_FAIL_FAST_ON_MISSING_TABLE" in src)
print("HAS_FAILOPEN =", "memory_fallback" in src or "FAIL-OPEN" in src)
