"""Offline release manifest and opt-in, backup-first PostgreSQL installer.

Run on a staged copy. This never switches a live symlink, restarts services, drops a
database, downgrades a schema or prints a database URL. The default action is plan.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from backend.scripts.geo_backup import backup, checksum, restore_new, validate
from backend.scripts.geo_preflight import EXPECTED_REVISION, check_portal

ROOT = Path(__file__).resolve().parents[2]
SUPPORTED = {"empty", "geo_handoff_h_v1", "geo_studio_i_v1", "geo_production_k_v1", "geo_editor_n_v1", EXPECTED_REVISION}
CORE = (
    "pricing.json",
    "Procfile",
    "backend/requirements.txt",
    "backend/alembic.ini",
    "deploy/geo-studio.env.example",
    "deploy/geo-studio.cron.example",
)
CODE = (
    "alembic",
    "core",
    "models",
    "repositories",
    "routers",
    "schemas",
    "scripts",
    "services",
    "workers",
    "middleware",
)


def manifest(dist):
    check_portal(dist)
    files = {}
    markers = {b"/portfolio", b"/client-space", b"/brief", b"/editor", b"/library", b"/annotations", b"/hub/", b"/review-board", b"/presets", b"/bulk", b"/hub/batches/", b"/blend", b"/reuse/", b"/hub/candidates", b"/hub/performance", b"/hub/coverage", b"/hub/conflicts", b"/hub/conflicts/correction", b"delivery-report.pdf", b"/hub/compose", b"/hub/inspection", b"/hub/categories", b"/blind", b"/hub/assets", b"/hub/package", b"/dispatch", b"expected_at", b"paragraph", b"calibration"}
    for path in sorted(dist.rglob("*")):
        if path.is_symlink() or path.name.startswith("."):
            raise ValueError("构建目录不得包含隐藏项或软链接")
        if not path.is_file():
            continue
        if path.suffix == ".js":
            body = path.read_bytes()
            markers -= {m for m in markers if m in body}
        files["web/" + path.relative_to(dist).as_posix()] = checksum(path)
    if markers:
        raise ValueError("构建缺少项目总览、客户简报、文章编辑工具、客户批注、批次控制、组合风格、批准稿转换、资产交付包或多品牌排产，请使用当前前端版本")
    for name in CORE:
        files[name] = checksum(ROOT / name)
    for folder in CODE:
        for path in sorted((ROOT / "backend" / folder).rglob("*.py")):
            files[path.relative_to(ROOT).as_posix()] = checksum(path)
    files["backend/main.py"] = checksum(ROOT / "backend/main.py")
    return {"release": 29, "schema": EXPECTED_REVISION, "files": files}


def publish(path, data):
    """Do not replace an existing manifest or recovery record."""
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        output = Path(tmp) / "data"
        output.write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        output.chmod(0o600)
        os.link(output, path)


def database_env(env):
    url = urlsplit(env.get("DATABASE_URL", ""))
    if (
        url.scheme != "postgresql"
        or not url.hostname
        or not url.port
        or not url.username
        or url.password
        or url.query
        or url.fragment
        or env.get("DATABASE_TYPE") != "postgresql"
    ):
        raise ValueError(
            "请显式配置无密码、无附加参数的 PostgreSQL URL、端口与数据库类型"
        )
    if env.get("PGHOSTADDR") or env.get("PGSERVICE") or env.get("PGOPTIONS"):
        raise ValueError("请移除可能覆盖连接目标或搜索路径的 PG 设置")
    bound = {
        "PGHOST": url.hostname,
        "PGPORT": str(url.port),
        "PGUSER": url.username,
        "PGDATABASE": url.path.lstrip("/"),
    }
    if any(env.get(k) and env[k] != value for k, value in bound.items()):
        raise ValueError("数据库与备份目标不一致")
    result = dict(env, **bound, PYTHON_DOTENV_DISABLED="1")
    validate(result)
    return result


def sql(env, statement):
    return subprocess.check_output(
        ["psql", "-XAt", "--no-password", "-v", "ON_ERROR_STOP=1", "-c", statement],
        env=env,
        stderr=subprocess.PIPE,
        text=True,
    ).strip()


def revision(env):
    if sql(env, "SELECT to_regclass('public.alembic_version') IS NULL") == "t":
        if sql(env, "SELECT count(*) FROM pg_tables WHERE schemaname='public'") != "0":
            raise ValueError("非空数据库没有版本记录，禁止直接迁移")
        return "empty"
    current = sql(env, "SELECT version_num FROM public.alembic_version")
    if current not in SUPPORTED or current == "empty":
        raise ValueError("版本或分支不在允许的升级路径内")
    return current


def deploy(args):
    data = manifest(args.dist)
    if args.action == "manifest":
        publish(args.manifest, data)
        return {"files": len(data["files"]), "sha256": checksum(args.manifest)}
    if (
        not args.sha256
        or checksum(args.manifest) != args.sha256
        or data != json.loads(args.manifest.read_bytes())
    ):
        raise ValueError("请核对独立保存的清单摘要及构建文件")
    if args.action == "verify":
        return {"verified": True, "files": len(data["files"])}
    for command in ("psql", "pg_dump", "pg_restore", "createdb"):
        if not shutil.which(command):
            raise RuntimeError("缺少 PostgreSQL 工具：" + command)
    env = database_env(os.environ)
    env["GEO_WEB_DIST"] = str(args.dist.resolve())
    before = revision(env)
    plan = {
        "current": before,
        "target": EXPECTED_REVISION,
        "needs_migration": before != EXPECTED_REVISION,
    }
    if args.action == "plan":
        return plan
    if not args.writers_stopped or args.confirm_db != env["PGDATABASE"]:
        raise ValueError("必须停写并确认目标库名")
    if args.action in ("rollback","inspect-backup"):
        if not (args.backup and args.backup_sha256 and args.restore_db):
            raise ValueError("须指定备份、独立保存的备份摘要及新库名")
        archive=args.backup.resolve()
        record=json.loads(archive.with_name(archive.name+".json").read_bytes())
        if (not isinstance(record,dict) or record.get("target")!=EXPECTED_REVISION
            or record.get("database")!=env["PGDATABASE"]
            or record.get("current") not in SUPPORTED or record["current"]=="empty"
            or record.get("sha256")!=args.backup_sha256):
            raise ValueError("备份来源、版本或摘要不符；空库安装请重新初始化独立库")
        if args.action=="inspect-backup":
            from backend.scripts.geo_backup import check_target, verify_archive
            check_target(args.restore_db,env)
            verify_archive(archive,args.backup_sha256,env)
            return {"schema":record["current"],"bytes":archive.stat().st_size,"verified":True,"switched":False}
        restore_new(archive,args.restore_db,args.backup_sha256,env)
        restored=revision(dict(env,PGDATABASE=args.restore_db))
        if restored!=record["current"] or revision(env)!=before:
            raise RuntimeError("恢复后版本与记录不符，保持停写，禁止切换")
        return {"restored":args.restore_db,"schema":restored,"source":before,"switched":False}
    if args.restore_db or args.backup_sha256:
        raise ValueError("恢复参数仅用于 rollback")
    python = [sys.executable, "-m"]
    if args.action=="backup" and before=="empty":
        raise ValueError("空库无法建立恢复点")
    if before != EXPECTED_REVISION or args.action=="backup":
        if not args.backup:
            raise ValueError("请指定独立的新备份路径")
        archive = args.backup.resolve()
        record = archive.with_name(archive.name + ".json")
        if (
            record.exists()
            or archive.exists()
            or archive.is_relative_to(args.dist.resolve())
        ):
            raise ValueError("备份不可覆盖或存入前端目录")
        digest = backup(archive, env)
        publish(record, dict(plan, sha256=digest,database=env["PGDATABASE"]))
        if revision(env) != before or checksum(archive) != digest:
            raise RuntimeError("备份期间版本发生变化或备份校验失败")
        if args.action=="backup":
            return {**plan,"backup_sha256":digest,"bytes":archive.stat().st_size,"changed":False}
        subprocess.run(
            [
                *python,
                "alembic",
                "-c",
                ROOT / "backend/alembic.ini",
                "upgrade",
                EXPECTED_REVISION,
            ],
            env=env,
            check=True,
        )
    subprocess.run([*python, "backend.scripts.geo_preflight"], env=env, check=True)
    if revision(env) != EXPECTED_REVISION:
        raise RuntimeError("迁移版本不符合预期，保持停写")
    reply=dict(plan, verified=True, changed=before != EXPECTED_REVISION)
    if before!=EXPECTED_REVISION:
        reply["backup_sha256"]=digest
    return reply


def wizard(args):
    """No writes unless the operator independently confirms digest, downtime and DB."""
    if not args.sha256:
        args.sha256=input("请输入独立渠道提供的清单摘要：").strip()
    args.action="plan"
    plan=deploy(args)
    print("安装预检通过。版本：",plan["current"],"→",plan["target"])
    if input("已停止写入并准备升级？输入 STOPPED 继续，其他输入只看计划：").strip()!="STOPPED":
        return {**plan,"applied":False}
    args.writers_stopped=True
    args.confirm_db=input("请输入目标数据库名称：").strip()
    if plan["needs_migration"] and not args.backup:
        backup_path=input("填写新的独立备份文件绝对路径：").strip()
        if not Path(backup_path).is_absolute():
            raise ValueError("备份路径必须是绝对路径")
        args.backup=Path(backup_path)
    if input("输入 APPLY 确认执行，其他输入退出：").strip()!="APPLY":
        return {**plan,"applied":False}
    args.action="apply"
    return deploy(args)


def diagnose(args):
    """Read-only checks in dependency order; do not expose subprocess output."""
    from copy import copy

    probe = copy(args)
    checks = []
    stage = "bundle"
    actions = {
        "bundle": "从可信介质重新暂存构建，核对独立清单摘要",
        "tools": "安装并核对 PostgreSQL 客户端、备份和恢复工具",
        "database": "检查数据库配置、连接与版本记录，不要覆盖现有库",
        "migration": "确认停写与独立备份后执行升级计划",
        "preflight": "检查交付表、索引与本机模型配置，在独立恢复库重新预检",
    }
    def result():
        return {"ready": stage is None, "passed": checks, "blocked": stage,
                "next": actions.get(stage, "检查运行环境并人工确认切换"), "changed": False}

    try:
        probe.action = "verify"
        deploy(probe)
        checks.append(stage)
        stage = "tools"
        if not all(shutil.which(cmd) for cmd in ("psql", "pg_dump", "pg_restore", "createdb")):
            return result()
        checks.append(stage)
        stage = "database"
        env = database_env(os.environ)
        env.update(GEO_WEB_DIST=str(args.dist.resolve()), PGCONNECT_TIMEOUT="5")
        current = revision(env)
        checks.append(stage)
        stage = "migration"
        if current != EXPECTED_REVISION:
            return result()
        checks.append(stage)
        stage = "preflight"
        subprocess.run([sys.executable, "-m", "backend.scripts.geo_preflight"], env=env,
                       capture_output=True, timeout=60, check=True)
        checks.append(stage)
        stage = None
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        pass
    return result()


def console(args):
    """Interactive, local-only management. Never accept a database URL in the UI."""
    from copy import copy

    if not args.sha256:
        args.sha256 = input("请输入独立渠道提供的清单摘要：").strip()
    labels = {"bundle":"发布包", "tools":"数据库工具", "database":"数据库连接",
              "migration":"版本一致", "preflight":"环境预检"}
    while True:
        state = diagnose(args)
        print("私有化部署管理 · 第 26 版")
        for key, name in labels.items():
            status = "通过" if key in state["passed"] else "阻塞" if key == state["blocked"] else "未执行"
            print(name, "·", status)
        print("下一步：", state["next"])
        choice = input("1 重新自检 / 2 查看升级计划 / 3 安装或升级 / 4 恢复到新库 / 0 退出：").strip()
        if choice == "0":
            return 0 if state["ready"] else 1
        if choice not in ("2","3","4"):
            continue
        if "database" not in state["passed"]:
            print("未通过基础检查，不能执行。")
            continue
        op = copy(args)
        op.action = "plan"
        if choice == "2":
            plan = deploy(op)
            print("当前版本：",plan["current"],"目标：",plan["target"],"需要迁移：",plan["needs_migration"])
        elif choice == "3":
            result = wizard(op)
            print("已完成升级" if result.get("changed") else "未更改数据库")
        else:
            print("仅恢复到独立新库，不切换现网。")
            if input("已停止写入？输入 STOPPED 继续：").strip() != "STOPPED":
                continue
            op.confirm_db = input("源数据库名称：").strip()
            op.writers_stopped = True
            op.backup = Path(input("备份文件绝对路径：").strip())
            if not op.backup.is_absolute():
                raise ValueError("备份路径必须是绝对路径")
            op.backup_sha256 = input("备份摘要：").strip()
            op.restore_db = input("独立新库名称：").strip()
            if input("输入 RESTORE 确认恢复：").strip() != "RESTORE":
                continue
            op.action = "rollback"
            restored = deploy(op)
            print("恢复库：",restored["restored"],"；未切换服务，请独立预检。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=["manifest", "verify", "plan", "apply","wizard","diagnose","rollback","console","gui","backup","inspect-backup"],
        nargs="?",
        default="plan",
    )
    parser.add_argument("--chromium", type=Path, help="本地管理界面使用的 Chromium 可执行文件")
    parser.add_argument("--dist", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--sha256")
    parser.add_argument("--backup", type=Path)
    parser.add_argument("--backup-sha256")
    parser.add_argument("--restore-db")
    parser.add_argument("--writers-stopped", action="store_true")
    parser.add_argument("--confirm-db")
    args = parser.parse_args()
    try:
        if args.action == "gui":
            from backend.scripts.geo_release_window import window
            return window(args)
        if args.action == "console":
            return console(args)
        if args.action == "diagnose":
            report = diagnose(args)
            print(json.dumps(report, ensure_ascii=False))
            return 0 if report["ready"] else 1
        print(json.dumps(wizard(args) if args.action=="wizard" else deploy(args)))
    except (EOFError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(
            "发布检查失败，请勿切换服务：",
            str(exc)
            if isinstance(exc, (RuntimeError, ValueError))
            else type(exc).__name__,
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
