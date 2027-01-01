"""Exercise private deployment entirely on an empty, local PostgreSQL cluster."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from backend.scripts.geo_release import (
    EXPECTED_REVISION,
    ROOT,
    database_env,
    revision,
    sql,
)
from backend.scripts.rehearse_geo_delivery import postgres


def graphical(dist,manifest,digest,env,chromium):
    from types import SimpleNamespace
    from unittest.mock import patch

    from playwright.sync_api import expect, sync_playwright

    from backend.scripts.geo_release_window import HTML, command, diagnose, render

    args=SimpleNamespace(dist=dist,manifest=manifest,sha256=digest)
    with sync_playwright() as browser_api:
        browser=browser_api.chromium.launch(headless=True,executable_path=chromium)
        try:
            page=browser.new_page(offline=True)
            page.set_content(HTML)
            with patch.dict(os.environ,env,clear=True):
                state=diagnose(args)
                assert state["ready"]
                render(page,state)
                expect(page.locator("li.pass")).to_have_count(5)
                expect(page.get_by_text("安装或升级",exact=True)).to_be_disabled()
                page.locator("[data-op=plan]").click()
                form=page.evaluate("window.pending")
                plan,note=command(args,form,None)
                render(page,state,plan,note)
                page.locator("[data-open=rollback]").click()
                expect(page.locator("#restore")).to_be_visible()
                page.locator("#cancel").click()
                expect(page.locator("aside")).not_to_be_visible()
                page.locator("[data-open=apply]").click()
                page.locator("#commit").click()
                try:
                    command(args,page.evaluate("window.pending"),plan)
                except ValueError:
                    pass
                else:
                    raise RuntimeError("未确认不应执行")
                render(page,state,plan)
                page.locator("[data-open=apply]").click()
                page.locator("#stopped").check()
                page.locator("#database").fill("postgres")
                page.locator("#confirm").fill("APPLY")
                page.locator("#commit").click()
                _,message=command(args,page.evaluate("window.pending"),plan)
                assert "安装检查完成" in message and diagnose(args)["ready"]
                assert env["DATABASE_URL"] not in page.content()
                archive=manifest.parent/"gui-independent.dump"
                def operate(action,word,digest=""):
                    render(page,state,plan)
                    page.locator(f"[data-open={action}]").click()
                    page.locator("#stopped").check()
                    page.locator("#database").fill("postgres")
                    page.locator("#archive").fill(str(archive))
                    if digest:
                        page.locator("#digest").fill(digest)
                        page.locator("#target").fill("geo_restore_gui28")
                    page.locator("#confirm").fill(word)
                    page.locator("#commit").click()
                    return command(args,page.evaluate("window.pending"),plan)[1]
                note=operate("backup","BACKUP")
                trusted=note.rsplit("：",1)[-1]
                assert len(trusted)==64 and archive.exists()
                for action,word,invalid in [("backup","BACKUP",""),("inspect-backup","CHECK","0"*64)]:
                    try:
                        operate(action,word,invalid)
                    except ValueError:
                        pass
                    else:
                        raise AssertionError("不能覆盖已有备份或接受错误摘要")
                assert "归档校验通过" in operate("inspect-backup","CHECK",trusted)
                assert "已恢复到独立新库" in operate("rollback","RESTORE",trusted)
                assert diagnose(args)["ready"]
                print("PASS: offline GUI independent backup, refuse overwrite, verify digest and restore separate DB without switching")
                print("PASS: offline release GUI, plan, cancel restore, reject missing confirmation and confirmed no-op")
        finally:
            browser.close()


def drill(dist,chromium=None):
    with tempfile.TemporaryDirectory(prefix="geo-release-") as tmp:
        work = Path(tmp)
        env = {k: os.environ[k] for k in ("PATH", "LANG", "TMPDIR") if k in os.environ}
        env.update(
            PYTHON_DOTENV_DISABLED="1",
            SKIP_SCHEDULER="1",
            SAMPLING_WORKER_ENABLED="0",
            HOME=tmp,
            BILLING_PILOT_MODE="off",
            PYTHONPATH=os.pathsep.join(
                str(p) for p in (ROOT, ROOT / "backend", ROOT / "autograph-content-sdk")
            ),
        )
        with postgres(work, env):
            if (
                not env["DATABASE_URL"].startswith("postgresql://rehearse@127.0.0.1:")
                or not (work / "pg/PG_VERSION").is_file()
            ):
                raise RuntimeError("必须使用临时演练库")
            python = [sys.executable, "-m"]
            archive = work / "before.dump"
            common = ["--dist", dist, "--manifest", work / "release.json"]

            def run(action, *args, reject=False, instance=None):
                cmd = [*python, "backend.scripts.geo_release", action, *common, *args]
                result = subprocess.run(
                    cmd, cwd=tmp, env=instance or env, capture_output=True, text=True, check=False
                )
                if reject and result.returncode == 1:
                    return
                if reject or result.returncode:
                    raise RuntimeError(
                        f"{action} 非预期退出 {result.returncode}: {result.stderr[-500:]}"
                    )
                return json.loads(result.stdout.strip().splitlines()[-1])

            def diagnose(expected, instance=None):
                result = subprocess.run(
                    [*python, "backend.scripts.geo_release", "diagnose", *common],
                    cwd=tmp, env=instance or env, capture_output=True, text=True, timeout=90, check=False
                )
                report = json.loads(result.stdout)
                if (result.returncode != int(expected is not None) or report["changed"]
                        or report["blocked"] != expected or report["ready"] != (expected is None)
                        or "postgresql://" in result.stdout + result.stderr):
                    raise RuntimeError("私有化只读诊断不符合预期")

            info = run("manifest")
            diagnose("bundle")
            run("verify", "--sha256", "invalid", reject=True)
            common.extend(["--sha256", info["sha256"]])
            run("verify")
            diagnose("migration")
            if run("plan")["current"] != "empty":
                raise RuntimeError("初始版本不为空")
            run("apply", "--confirm-db", "postgres", "--backup", archive, reject=True)
            run(
                "apply",
                "--writers-stopped",
                "--confirm-db",
                "different",
                "--backup",
                archive,
                reject=True,
            )
            if archive.exists() or revision(database_env(env)) != "empty":
                raise RuntimeError("拒绝操作后不应有变更")
            print(
                "PASS: manifest files",
                info["files"],
                "digest mismatch rejected, plan and confirmation read-only",
            )
            pins = ["--writers-stopped", "--confirm-db", "postgres"]
            def wizard(answers):
                result = subprocess.run([*python,"backend.scripts.geo_release","wizard",*common],
                    cwd=tmp,env=env,capture_output=True,input=answers,text=True,check=True)
                return json.loads(result.stdout[result.stdout.rfind("{"):])
            if wizard("cancel\n")["applied"]:
                raise RuntimeError("取消向导后不应执行")
            fresh = wizard(f"STOPPED\npostgres\n{work / 'empty.dump'}\nAPPLY\n")
            print("PASS: private install wizard cancel, confirmation, backup and install")
            if not fresh["changed"] or run("apply", *pins)["changed"]:
                raise RuntimeError("新装或重复执行不符合预期")
            print(
                "PASS: fresh installation, verified preflight, repeated apply made no changes"
            )
            diagnose(None)
            console = subprocess.run([*python,"backend.scripts.geo_release","console",*common],
                    cwd=tmp,env=env,capture_output=True,input="2\n3\ncancel\n4\ncancel\n0\n",text=True,check=True)
            if "需要迁移" not in console.stdout or "未更改数据库" not in console.stdout:
                raise RuntimeError("管理界面计划或取消路径不符合预期")
            print("PASS: local console, plan, cancel upgrade and restore")
            if chromium:
                graphical(dist,work / "release.json",info["sha256"],env,chromium)
            diagnose("database", dict(env, DATABASE_TYPE="sqlite"))
            # A temporary misconfiguration must not trigger migration or modify data.
            diagnose("preflight", dict(env, GEO_GENERATION_MODE="invalid"))
            diagnose(None)
            print("PASS: read-only diagnostics bundle, database, migration, preflight, configuration recovery")
            for prior, name in (
                ("geo_editor_n_v1", "editor"),
                ("geo_production_k_v1", "production"),
                ("geo_studio_i_v1", "studio"),
            ):
                subprocess.run(
                    [*python, "alembic", "-c", ROOT / "backend/alembic.ini", "downgrade", prior],
                    cwd=tmp, env=env, check=True,
                )
                if prior == "geo_editor_n_v1":
                    sql(database_env(env), "INSERT INTO geo_shared_items (org_id,user_id,kind,label,body) VALUES (1,1,'topic','legacy','synthetic')")
                if run("plan")["current"] != prior or not run(
                    "apply", *pins, "--backup", work / f"{name}.dump"
                )["changed"]:
                    raise RuntimeError(f"{prior} 升级失败")
                if prior == "geo_editor_n_v1":
                    if sql(database_env(env), "SELECT project_id FROM geo_shared_items WHERE label='legacy' AND body='synthetic'") != "0":
                        raise RuntimeError("旧版组织共享范围未保留")
                    print("PASS: legacy organization-wide item preserved after migration")
                print(f"PASS: {prior} migration to {EXPECTED_REVISION}, checked backup and preflight")
            subprocess.run(
                [
                    *python,
                    "alembic",
                    "-c",
                    ROOT / "backend/alembic.ini",
                    "downgrade",
                    "geo_handoff_h_v1",
                ],
                cwd=tmp,
                env=env,
                check=True,
            )
            pg = database_env(env)
            sql(
                pg,
                "CREATE TABLE rehearsal_marker (id integer PRIMARY KEY); INSERT INTO rehearsal_marker VALUES(10)",
            )
            if run("plan")["current"] != "geo_handoff_h_v1":
                raise RuntimeError("升级计划版本不符")
            run("apply", *pins, "--backup", work / "empty.dump", reject=True)
            result = run("apply", *pins, "--backup", archive)
            record = json.loads((work / "before.dump.json").read_text())
            if (
                not result["changed"]
                or revision(pg) != EXPECTED_REVISION
                or sql(pg, "SELECT id FROM rehearsal_marker") != "10"
            ):
                raise RuntimeError("升级或记录校验失败")
            # Prove that the rollback point excludes post-upgrade writes.
            sql(pg,"INSERT INTO rehearsal_marker VALUES(11)")
            target = "geo_restore_previous"
            rollback_args=[*pins,"--backup",archive,"--restore-db",target,"--backup-sha256"]
            run("rollback",*rollback_args,"0"*64,reject=True)
            result=run("rollback",*rollback_args,record["sha256"])
            if result["switched"] or result["schema"]!="geo_handoff_h_v1":
                raise RuntimeError("回滚结果异常")
            run("rollback",*rollback_args,record["sha256"],reject=True)
            print("PASS: rollback refused wrong digest and occupied target; no automatic cutover")
            copy = dict(pg, PGDATABASE=target)
            if (
                revision(copy) != "geo_handoff_h_v1"
                or sql(copy, "SELECT id FROM rehearsal_marker") != "10"
            ):
                raise RuntimeError("备份恢复不一致")
            print(
                "PASS: existing backup preserved, previous schema upgraded, restored marker and previous version in fresh DB"
            )
            # Route the rehearsal client, not the source server, to the restored
            # copy. Verify both lineages before and after a second upgrade.
            isolated = dict(env, DATABASE_URL=env["DATABASE_URL"].rsplit("/",1)[0]+"/"+target,PGDATABASE=target)
            rollback=database_env(isolated)
            diagnose("migration", isolated)
            if run("plan",instance=isolated)["current"]!="geo_handoff_h_v1":
                raise RuntimeError("回退库版本不符")
            sql(rollback,"INSERT INTO rehearsal_marker VALUES(12)")
            again=run("apply","--writers-stopped","--confirm-db",target,"--backup",work/"recovery.dump",instance=isolated)
            diagnose(None, isolated)
            query="SELECT string_agg(id::text, ',' ORDER BY id) FROM rehearsal_marker"
            if not (again["changed"] and revision(rollback)==revision(pg)==EXPECTED_REVISION
                    and sql(rollback,query)=="10,12" and sql(pg,query)=="10,11"):
                raise RuntimeError("回退后重升或数据分支核验失败")
            print("PASS: rollback client switched to independent restore, isolated writes and re-upgrade, both lineages verified")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, required=True)
    parser.add_argument("--chromium",type=Path)
    args=parser.parse_args()
    drill(args.dist.resolve(),args.chromium)
