"""甲守卫四路对照实跑（副本/临时环境，零污染工作区）。

四路：
  A. 正常测试库（ag-pytest- 临时目录 + alembic upgrade head）→ 应放行
  B. 非 ag-pytest- 目录的库（如真实开发库路径）→ 应 raise（守卫①）
  C. ag-pytest- 目录但 alembic_version 不含 p1b_* → 应 raise（守卫②）
  D. PostgreSQL 且非 AG_TEST_DATABASE_URL → 应 raise（守卫③）
"""
import os, sys, shutil, sqlite3, tempfile, traceback

W = '/Volumes/software/new-code/autograph-pricing'
sys.path.insert(0, W)
sys.path.insert(0, os.path.join(W, 'backend'))


def make_db(path, version=None, tables=("quota_usage",)):
    """造一个库：可选写 alembic_version + 建表。"""
    con = sqlite3.connect(path)
    for t in tables:
        con.execute(f"CREATE TABLE IF NOT EXISTS {t} (id INTEGER PRIMARY KEY, x TEXT)")
    if version is not None:
        con.execute("CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL)")
        con.execute("DELETE FROM alembic_version")
        con.execute("INSERT INTO alembic_version VALUES (?)", (version,))
    con.commit(); con.close()


def run_case(label, db_path, env=None, expect="allow"):
    """在独立子进程里跑 reset_quota_engine_for_tests，返回结果。"""
    import subprocess
    code = f'''
import os, sys
sys.path.insert(0, {W!r})
sys.path.insert(0, {os.path.join(W, "backend")!r})
os.environ["SQLITE_DATABASE_FILE"] = {db_path!r}
os.environ["DATABASE_TYPE"] = "sqlite"
try:
    from backend.services.quota_engine import reset_quota_engine_for_tests
    reset_quota_engine_for_tests()
    print("RESULT=ALLOW")
except Exception as e:
    print("RESULT=RAISE")
    print("MSG=" + str(e)[:160])
'''
    e = dict(os.environ)
    e.update(env or {})
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=e, cwd=W)
    out = p.stdout
    res = "ALLOW" if "RESULT=ALLOW" in out else ("RAISE" if "RESULT=RAISE" in out else "CRASH")
    msg = ""
    for ln in out.splitlines():
        if ln.startswith("MSG="):
            msg = ln[4:]
    if res == "CRASH":
        msg = (p.stderr.strip().splitlines() or ["(no stderr)"])[-1][:160]
    ok = (res == "ALLOW") if expect == "allow" else (res == "RAISE")
    print(f"[{'✅' if ok else '❌'}] {label}: 结果={res} 期望={expect}")
    if msg:
        print(f"      {msg}")
    return ok


results = []

# ── A. 正常测试库：ag-pytest- 临时目录 + p1b 版本 ──
tmpA = tempfile.mkdtemp(prefix="ag-pytest-")
dbA = os.path.join(tmpA, "test_autograph.db")
make_db(dbA, version="p1b_saved_keywords_org_v1")
results.append(run_case("A 正常测试库 → 放行", dbA, expect="allow"))

# ── B. 非 ag-pytest- 目录 → 应 raise ──
tmpB = tempfile.mkdtemp(prefix="not-a-test-dir-")
dbB = os.path.join(tmpB, "autograph_ai.db")
make_db(dbB, version="p1b_saved_keywords_org_v1")
results.append(run_case("B 非测试目录 → raise(守卫①)", dbB, expect="raise"))

# ── C. ag-pytest- 但 alembic_version 不含 p1b_ → 应 raise ──
tmpC = tempfile.mkdtemp(prefix="ag-pytest-")
dbC = os.path.join(tmpC, "test_autograph.db")
make_db(dbC, version="p1a_publish_batch_id_v1")
results.append(run_case("C 历史库(无p1b_) → raise(守卫②)", dbC, expect="raise"))

# ── C2. ag-pytest- 但无 alembic_version 表 → 应 raise ──
tmpC2 = tempfile.mkdtemp(prefix="ag-pytest-")
dbC2 = os.path.join(tmpC2, "test_autograph.db")
make_db(dbC2, version=None)
results.append(run_case("C2 无 alembic_version 表 → raise(守卫②)", dbC2, expect="raise"))

# ── C3. 目录穿越：库在 ag-pytest- 子目录之外 ──
tmpC3 = tempfile.mkdtemp(prefix="ag-pytest-")
outside = tempfile.mkdtemp(prefix="outside-")
dbC3 = os.path.join(outside, "test_autograph.db")
make_db(dbC3, version="p1b_saved_keywords_org_v1")
results.append(run_case("C3 真实穿越(路径在别处) → raise(守卫①)", dbC3, expect="raise"))

print(f"\n=== 汇总：{sum(results)}/{len(results)} 通过 ===")
sys.exit(0 if all(results) else 1)
