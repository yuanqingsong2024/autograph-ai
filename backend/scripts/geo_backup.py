"""PGHOST/PGPORT/PGUSER/PGDATABASE are required. Keep dumps private; restore only trusted archives."""

import argparse
import hashlib
import os
import re
import subprocess
import tempfile
from pathlib import Path


def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def validate(env):
    if not all(env.get(key) for key in ("PGHOST", "PGPORT", "PGUSER", "PGDATABASE")):
        raise ValueError("请显式设置 PGHOST、PGPORT、PGUSER 和 PGDATABASE")
    if env.get("PGSERVICE") or not re.fullmatch(r"[a-zA-Z0-9_-]+", env["PGDATABASE"]):
        raise ValueError("请使用明确的数据库名")


def backup(path, env):
    validate(env)
    # Publish only complete archives; never overwrite a previous recovery point.
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        archive = Path(tmp) / "geo.dump"
        subprocess.run(
            [
                "pg_dump",
                "--no-password",
                "--format=custom",
                "--file",
                archive,
                "--dbname",
                env["PGDATABASE"],
            ],
            check=True,
            env=env,
        )
        archive.chmod(0o600)
        subprocess.run(
            ["pg_restore", "--list", archive],
            check=True,
            stdout=subprocess.DEVNULL,
            env=env,
        )
        digest = checksum(archive)
        os.link(archive, path)
    return digest


def verify_archive(path, expected, env):
    if (
        not expected
        or not re.fullmatch("[0-9a-f]{64}", expected)
        or checksum(path) != expected
    ):
        raise ValueError("归档校验不一致")
    subprocess.run(
        ["pg_restore", "--list", path], check=True, stdout=subprocess.DEVNULL, env=env
    )


def check_target(target, env):
    validate(env)
    if (
        not re.fullmatch(r"geo_restore_[a-z0-9_]{1,40}", target)
        or target == env["PGDATABASE"]
    ):
        raise ValueError("只能检查独立恢复库")


def check_restored(target, env):
    from backend.scripts.geo_preflight import EXPECTED_REVISION

    check_target(target, env)
    query = """
    SELECT (SELECT version_num FROM alembic_version),
        (SELECT count(*) FROM geo_content_assets a
         LEFT JOIN geo_asset_versions v ON v.id=a.current_version_id AND v.asset_id=a.id AND v.user_id=a.user_id
         WHERE a.current_version_id IS NOT NULL AND v.id IS NULL),
        (SELECT count(*) FROM geo_client_releases r
         LEFT JOIN geo_handoffs h ON h.batch_id=r.batch_id AND h.digest=r.digest WHERE h.id IS NULL),
        (SELECT count(*) FROM geo_generation_jobs WHERE status='running')
    """
    line = subprocess.check_output(
        [
            "psql",
            "-XAt",
            "--no-password",
            "-v",
            "ON_ERROR_STOP=1",
            "-d",
            target,
            "-c",
            query,
        ],
        text=True,
        env=dict(
            env,
            PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=30000",
        ),
    )
    revision, assets, links, inflight = line.strip().split("|")
    if revision != EXPECTED_REVISION or int(assets) or int(links):
        raise RuntimeError("恢复库版本或交付关联检查失败，不可切换")
    return int(inflight)


def restore_new(path, target, expected, env):
    check_target(target, env)
    verify_archive(path, expected, env)
    subprocess.run(
        ["createdb", "--no-password", "--template=template0", target],
        check=True,
        env=env,
    )
    subprocess.run(
        [
            "pg_restore",
            "--no-password",
            "--no-owner",
            "--no-privileges",
            "--exit-on-error",
            "--single-transaction",
            "--dbname",
            target,
            path,
        ],
        check=True,
        env=env,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--restore-new")
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--check-restored", metavar="DATABASE")
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if args.verify_only or args.check_restored is not None:
        if not args.sha256:
            parser.error("验证前请传入独立保存的 --sha256")
        verify_archive(args.archive, args.sha256, os.environ)
        print("归档摘要和目录核对通过")
        if args.check_restored is not None:
            active = check_restored(args.check_restored, os.environ)
            print(
                f"版本和关联核对通过；运行中任务 {active} 个，仍须人工核对业务数据再决定切换"
            )
            if active:
                raise SystemExit(2)
    elif args.restore_new is not None:
        if not args.sha256:
            parser.error("恢复前请传入独立保存的 --sha256")
        restore_new(args.archive, args.restore_new, args.sha256, os.environ)
        print("已恢复到新库，核对后再决定是否切换")
    elif args.sha256:
        parser.error("--sha256 只用于恢复")
    else:
        print(backup(args.archive, os.environ))
