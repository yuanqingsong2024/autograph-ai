#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
检查数据库中的用户数据
"""

from core.database import SessionLocal, User
from sqlalchemy import text

def check_users():
    db = SessionLocal()
    try:
        # 查询用户表数据
        users = db.query(User).order_by(User.created_at.desc()).limit(10).all()
        print('用户表中共有 {} 条记录:'.format(len(users)))
        for user in users:
            print('ID: {}, 用户名: {}, 邮箱: {}, 创建时间: {}'.format(user.id, user.username, user.email, user.created_at))
        
        # 查询总用户数
        total_count = db.query(User).count()
        print('\n用户表总记录数: {}'.format(total_count))
        
        # 检查数据库连接
        result = db.execute(text('SELECT 1')).fetchone()
        print('\n数据库连接测试: {}'.format("成功" if result else "失败"))
        
    except Exception as e:
        print('查询失败: {}'.format(e))
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    check_users()