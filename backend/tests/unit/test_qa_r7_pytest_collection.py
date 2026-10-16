"""QA R7 BUG-041：根目录无参数 `pytest` 只收集 backend/tests；scripts/ 下不再有会被收集的 test_*.py。"""
import configparser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_root_pytest_ini_scopes_testpaths():
    cfg = configparser.ConfigParser()
    cfg.read(ROOT / "pytest.ini")
    assert cfg["pytest"]["testpaths"].split() == ["backend/tests"]


def test_no_collectable_scripts():
    for d in (ROOT / "backend" / "scripts", ROOT / "scripts"):
        if d.exists():
            assert not list(d.rglob("test_*.py")), list(d.rglob("test_*.py"))
