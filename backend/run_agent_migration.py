#!/usr/bin/env python
"""运行数据库迁移"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alembic.config import Config
from alembic import command

cfg = Config('alembic.ini')
# 升级到指定版本
command.upgrade(cfg, '2026_10_14_add_agent_chat_tables')
print("迁移完成!")
