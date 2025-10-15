#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库操作工具模块

提供PostgreSQL数据库的基础操作功能，包括:
- 数据库初始化
- 采集数据管理
- 生成内容管理
- 发布记录管理
- 用户配置管理
"""

import json
import os
import random
import string
from datetime import datetime
from typing import List, Dict, Optional, Any
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.sql import func
import redis

# 数据库配置 - 使用SQLite作为默认数据库
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./autograph.db')

# SQLAlchemy配置
Base = declarative_base()
engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Redis配置（支持启用开关与统一参数命名）
# 启用开关：优先 REDIS_ENABLE，其次 REDIS_ENABLED，默认启用
REDIS_ENABLED = os.getenv('REDIS_ENABLE', os.getenv('REDIS_ENABLED', 'true')).lower() == 'true'
# 主机与端口
REDIS_HOST = os.getenv('REDIS_HOST', '101.43.140.188')
REDIS_PORT = int(os.getenv('REDIS_PORT', '6379'))
# 数据库编号：优先 REDIS_DB_NAME，其次 REDIS_DB，默认 12
REDIS_DB = int(os.getenv('REDIS_DB_NAME', os.getenv('REDIS_DB', '12')))
# 用户与密码
REDIS_USERNAME = os.getenv('REDIS_USER', os.getenv('REDIS_USERNAME', ''))
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', 'QingYuan2025.')

# Redis连接（根据开关启用，连接失败不阻塞服务）
if REDIS_ENABLED:
    try:
        # username 为空字符串时改为 None，避免 Redis ACL 误用
        username_arg = REDIS_USERNAME if REDIS_USERNAME else None
        redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            username=username_arg,
            password=REDIS_PASSWORD if REDIS_PASSWORD else None,
            decode_responses=True,
            socket_timeout=5,
            socket_connect_timeout=5
        )
        # 测试连接
        redis_client.ping()
        REDIS_AVAILABLE = True
    except (redis.ConnectionError, redis.TimeoutError, Exception):
        redis_client = None
        REDIS_AVAILABLE = False
else:
    redis_client = None
    REDIS_AVAILABLE = False

# SQLAlchemy模型定义
class CollectedData(Base):
    """采集数据模型"""
    __tablename__ = 'collected_data'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String, unique=True, nullable=False)  # 生成的唯一编码
    title = Column(String, nullable=False)
    content = Column(Text)
    platform = Column(String)
    url = Column(String)
    engagement = Column(Integer, default=0)
    keywords = Column(String)
    collected_at = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())

class GeneratedContent(Base):
    """生成内容模型"""
    __tablename__ = 'generated_content'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    summary = Column(Text)
    tags = Column(String)
    platform = Column(String)
    content_type = Column(String)
    style = Column(String)
    status = Column(String, default='draft')
    source_data_ids = Column(String)
    word_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # 关系
    publish_records = relationship("PublishRecord", back_populates="content")

class PublishRecord(Base):
    """发布记录模型"""
    __tablename__ = 'publish_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    content_id = Column(Integer, ForeignKey('generated_content.id'))
    platform = Column(String)
    platform_post_id = Column(String)
    status = Column(String, default='pending')
    publish_time = Column(DateTime)
    response_data = Column(Text)
    error_message = Column(Text)
    created_at = Column(DateTime, default=func.now())
    
    # 关系
    content = relationship("GeneratedContent", back_populates="publish_records")

class UserConfig(Base):
    """用户配置模型"""
    __tablename__ = 'user_config'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    config_key = Column(String, unique=True, nullable=False)
    config_value = Column(Text)
    description = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

def get_db_session():
    """获取数据库会话"""
    return SessionLocal()

def init_database():
    """初始化数据库表结构"""
    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        
        # 创建索引（SQLAlchemy会自动处理大部分索引）
        from sqlalchemy import text
        with engine.connect() as conn:
            # 为性能优化添加额外索引
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_collected_platform ON collected_data(platform)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_collected_date ON collected_data(collected_at)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_generated_status ON generated_content(status)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_generated_date ON generated_content(created_at)"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_publish_platform ON publish_records(platform)"))
            conn.commit()
        
        print("✅ 数据库初始化完成")
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
        raise

# ==================== 工具函数 ====================

def generate_unique_code(prefix: str = 'DC', length: int = 8) -> str:
    """生成唯一编码
    
    Args:
        prefix: 编码前缀，默认为'DC'（Data Collection）
        length: 随机部分长度，默认为8
        
    Returns:
        格式为 {prefix}{YYYYMMDD}{随机字符串} 的唯一编码
    """
    # 获取当前日期
    date_str = datetime.now().strftime('%Y%m%d')
    
    # 生成随机字符串（数字和大写字母）
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))
    
    # 组合编码
    code = f"{prefix}{date_str}{random_str}"
    
    return code

# ==================== 采集数据管理 ====================

def save_collected_data(data_list: List[Dict]) -> bool:
    """保存采集的数据"""
    if not data_list:
        return False
    
    session = get_db_session()
    
    try:
        for data in data_list:
            # 生成唯一编码
            code = generate_unique_code('DC')  # DC = Data Collection
            
            collected_data = CollectedData(
                code=code,
                title=data.get('title', ''),
                content=data.get('content', ''),
                platform=data.get('platform', ''),
                url=data.get('url', ''),
                engagement=data.get('engagement', 0),
                keywords=json.dumps(data.get('keywords', []), ensure_ascii=False),
                collected_at=datetime.fromisoformat(data.get('collected_at', datetime.now().isoformat())) if isinstance(data.get('collected_at'), str) else data.get('collected_at', datetime.now())
            )
            session.add(collected_data)
        
        session.commit()
        print(f"✅ 已保存 {len(data_list)} 条采集数据")
        return True
        
    except Exception as e:
        print(f"❌ 保存采集数据失败: {e}")
        session.rollback()
        return False
    finally:
        session.close()

def get_collected_data(platform: Optional[str] = None, 
                      limit: int = 50, 
                      offset: int = 0) -> List[Dict]:
    """获取采集的数据"""
    session = get_db_session()
    
    try:
        query = session.query(CollectedData)
        
        if platform:
            query = query.filter(CollectedData.platform == platform)
        
        query = query.order_by(CollectedData.collected_at.desc())
        query = query.offset(offset).limit(limit)
        
        rows = query.all()
        
        # 转换为字典列表
        result = []
        for row in rows:
            data = {
                'id': row.id,
                'code': getattr(row, 'code', f'DC{datetime.now().strftime("%Y%m%d")}{str(row.id).zfill(6)}'),  # 兼容旧数据
                'title': row.title,
                'content': row.content,
                'platform': row.platform,
                'url': row.url,
                'engagement': row.engagement,
                'collected_at': row.collected_at.isoformat() if row.collected_at else None,
                'created_at': row.created_at.isoformat() if row.created_at else None
            }
            # 解析keywords JSON
            try:
                data['keywords'] = json.loads(row.keywords) if row.keywords else []
            except:
                data['keywords'] = []
            result.append(data)
        
        return result
        
    except Exception as e:
        print(f"❌ 获取采集数据失败: {e}")
        return []
    finally:
        session.close()

def delete_collected_data(data_id: int) -> bool:
    """删除采集数据"""
    session = get_db_session()
    
    try:
        data = session.query(CollectedData).filter(CollectedData.id == data_id).first()
        
        if data:
            session.delete(data)
            session.commit()
            print(f"✅ 已删除采集数据 ID: {data_id}")
            return True
        else:
            print(f"⚠️ 未找到采集数据 ID: {data_id}")
            return False
            
    except Exception as e:
        print(f"❌ 删除采集数据失败: {e}")
        session.rollback()
        return False
    finally:
        session.close()

# ==================== 生成内容管理 ====================

def save_generated_content(content_data: Dict, status: str = 'draft') -> Optional[int]:
    """保存生成的内容"""
    session = get_db_session()
    
    try:
        # 计算字数
        word_count = len(content_data.get('content', ''))
        
        generated_content = GeneratedContent(
            title=content_data.get('title', ''),
            content=content_data.get('content', ''),
            summary=content_data.get('summary', ''),
            tags=json.dumps(content_data.get('tags', []), ensure_ascii=False),
            platform=content_data.get('platform', ''),
            content_type=content_data.get('content_type', ''),
            style=content_data.get('style', ''),
            status=status,
            source_data_ids=json.dumps(content_data.get('source_data_ids', []), ensure_ascii=False),
            word_count=word_count
        )
        
        session.add(generated_content)
        session.commit()
        
        content_id = generated_content.id
        print(f"✅ 已保存生成内容 ID: {content_id}")
        return content_id
        
    except Exception as e:
        print(f"❌ 保存生成内容失败: {e}")
        session.rollback()
        return None
    finally:
        session.close()

def get_generated_content(status: Optional[str] = None, 
                         limit: int = 50, 
                         offset: int = 0) -> List[Dict]:
    """获取生成的内容"""
    session = get_db_session()
    
    try:
        query = session.query(GeneratedContent)
        
        if status:
            query = query.filter(GeneratedContent.status == status)
        
        query = query.order_by(GeneratedContent.created_at.desc())
        query = query.offset(offset).limit(limit)
        
        rows = query.all()
        
        # 转换为字典列表
        result = []
        for row in rows:
            data = {
                'id': row.id,
                'title': row.title,
                'content': row.content,
                'summary': row.summary,
                'platform': row.platform,
                'content_type': row.content_type,
                'style': row.style,
                'status': row.status,
                'word_count': row.word_count,
                'created_at': row.created_at.isoformat() if row.created_at else None,
                'updated_at': row.updated_at.isoformat() if row.updated_at else None
            }
            # 解析JSON字段
            try:
                data['tags'] = json.loads(row.tags) if row.tags else []
                data['source_data_ids'] = json.loads(row.source_data_ids) if row.source_data_ids else []
            except:
                data['tags'] = []
                data['source_data_ids'] = []
            result.append(data)
        
        return result
        
    except Exception as e:
        print(f"❌ 获取生成内容失败: {e}")
        return []
    finally:
        session.close()

def update_content_status(content_id: int, status: str) -> bool:
    """更新内容状态"""
    session = get_db_session()
    
    try:
        content = session.query(GeneratedContent).filter(GeneratedContent.id == content_id).first()
        
        if content:
            content.status = status
            content.updated_at = datetime.now()
            session.commit()
            print(f"✅ 已更新内容状态 ID: {content_id} -> {status}")
            return True
        else:
            print(f"⚠️ 未找到内容 ID: {content_id}")
            return False
            
    except Exception as e:
        print(f"❌ 更新内容状态失败: {e}")
        session.rollback()
        return False
    finally:
        session.close()

def delete_generated_content(content_id: int) -> bool:
    """删除生成的内容"""
    session = get_db_session()
    
    try:
        content = session.query(GeneratedContent).filter(GeneratedContent.id == content_id).first()
        
        if content:
            # SQLAlchemy会自动处理级联删除（如果配置了的话）
            # 或者手动删除相关的发布记录
            session.query(PublishRecord).filter(PublishRecord.content_id == content_id).delete()
            
            # 删除内容
            session.delete(content)
            session.commit()
            
            print(f"✅ 已删除生成内容 ID: {content_id}")
            return True
        else:
            print(f"⚠️ 未找到生成内容 ID: {content_id}")
            return False
            
    except Exception as e:
        print(f"❌ 删除生成内容失败: {e}")
        session.rollback()
        return False
    finally:
        session.close()

# ==================== 发布记录管理 ====================

def save_publish_record(content_id: int, platform: str, 
                       platform_post_id: str = None, 
                       status: str = 'pending',
                       response_data: Dict = None,
                       error_message: str = None) -> Optional[int]:
    """保存发布记录"""
    session = get_db_session()
    
    try:
        publish_record = PublishRecord(
            content_id=content_id,
            platform=platform,
            platform_post_id=platform_post_id,
            status=status,
            publish_time=datetime.now() if status == 'success' else None,
            response_data=json.dumps(response_data, ensure_ascii=False) if response_data else None,
            error_message=error_message
        )
        
        session.add(publish_record)
        session.commit()
        
        record_id = publish_record.id
        print(f"✅ 已保存发布记录 ID: {record_id}")
        return record_id
        
    except Exception as e:
        print(f"❌ 保存发布记录失败: {e}")
        session.rollback()
        return None
    finally:
        session.close()

def get_publish_records(content_id: Optional[int] = None,
                       platform: Optional[str] = None,
                       limit: int = 50) -> List[Dict]:
    """获取发布记录"""
    session = get_db_session()
    
    try:
        query = session.query(PublishRecord, GeneratedContent.title.label('content_title')).join(
            GeneratedContent, PublishRecord.content_id == GeneratedContent.id, isouter=True
        )
        
        if content_id:
            query = query.filter(PublishRecord.content_id == content_id)
        
        if platform:
            query = query.filter(PublishRecord.platform == platform)
        
        query = query.order_by(PublishRecord.created_at.desc()).limit(limit)
        
        rows = query.all()
        
        # 转换为字典列表
        result = []
        for row in rows:
            record, content_title = row
            data = {
                'id': record.id,
                'content_id': record.content_id,
                'platform': record.platform,
                'platform_post_id': record.platform_post_id,
                'status': record.status,
                'publish_time': record.publish_time.isoformat() if record.publish_time else None,
                'error_message': record.error_message,
                'created_at': record.created_at.isoformat() if record.created_at else None,
                'content_title': content_title
            }
            # 解析response_data JSON
            try:
                data['response_data'] = json.loads(record.response_data) if record.response_data else {}
            except:
                data['response_data'] = {}
            result.append(data)
        
        return result
        
    except Exception as e:
        print(f"❌ 获取发布记录失败: {e}")
        return []
    finally:
        session.close()

# ==================== 用户配置管理 ====================

def get_config(key: str, default_value: Any = None) -> Any:
    """获取配置值"""
    session = get_db_session()
    
    try:
        config = session.query(UserConfig).filter(UserConfig.config_key == key).first()
        
        if config:
            value = config.config_value
            # 尝试解析JSON
            try:
                return json.loads(value)
            except:
                return value
        else:
            return default_value
            
    except Exception as e:
        print(f"❌ 获取配置失败: {e}")
        return default_value
    finally:
        session.close()

def set_config(key: str, value: Any, description: str = None) -> bool:
    """设置配置值"""
    session = get_db_session()
    
    try:
        # 将值转换为JSON字符串
        if isinstance(value, (dict, list)):
            value_str = json.dumps(value, ensure_ascii=False)
        else:
            value_str = str(value)
        
        # 查找现有配置
        config = session.query(UserConfig).filter(UserConfig.config_key == key).first()
        
        if config:
            # 更新现有配置
            config.config_value = value_str
            config.description = description
            config.updated_at = datetime.now()
        else:
            # 创建新配置
            config = UserConfig(
                config_key=key,
                config_value=value_str,
                description=description
            )
            session.add(config)
        
        session.commit()
        print(f"✅ 已设置配置 {key} = {value}")
        return True
        
    except Exception as e:
        print(f"❌ 设置配置失败: {e}")
        session.rollback()
        return False
    finally:
        session.close()

def get_all_configs() -> Dict[str, Any]:
    """获取所有配置"""
    session = get_db_session()
    
    try:
        configs_query = session.query(UserConfig).all()
        
        configs = {}
        for config in configs_query:
            key = config.config_key
            value = config.config_value
            
            # 尝试解析JSON
            try:
                configs[key] = json.loads(value)
            except:
                configs[key] = value
        
        return configs
        
    except Exception as e:
        print(f"❌ 获取所有配置失败: {e}")
        return {}
    finally:
        session.close()

# ==================== 统计功能 ====================

def get_statistics() -> Dict[str, Any]:
    """获取统计数据"""
    session = get_db_session()
    
    try:
        stats = {}
        
        # 采集数据统计
        stats['total_collected'] = session.query(CollectedData).count()
        
        # 今日采集数据统计
        today = datetime.now().date()
        stats['today_collected'] = session.query(CollectedData).filter(
            func.date(CollectedData.collected_at) == today
        ).count()
        
        # 生成内容统计
        stats['total_generated'] = session.query(GeneratedContent).count()
        
        # 今日生成内容统计
        stats['today_generated'] = session.query(GeneratedContent).filter(
            func.date(GeneratedContent.created_at) == today
        ).count()
        
        # 发布统计
        stats['total_published'] = session.query(PublishRecord).filter(
            PublishRecord.status == 'success'
        ).count()
        
        # 今日发布统计
        stats['today_published'] = session.query(PublishRecord).filter(
            PublishRecord.status == 'success',
            func.date(PublishRecord.created_at) == today
        ).count()
        
        # 平台分布
        platform_stats = session.query(
            CollectedData.platform,
            func.count(CollectedData.id).label('count')
        ).group_by(CollectedData.platform).all()
        
        stats['platform_distribution'] = {platform: count for platform, count in platform_stats}
        
        return stats
        
    except Exception as e:
        print(f"❌ 获取统计数据失败: {e}")
        return {}
    finally:
        session.close()

# ==================== Redis缓存功能 ====================

def get_system_stats():
    """获取系统统计信息"""
    # 尝试从Redis缓存获取
    cache_key = "system_stats"
    if REDIS_AVAILABLE:
        try:
            cached_stats = redis_client.get(cache_key)
            if cached_stats:
                return json.loads(cached_stats)
        except Exception:
            pass
    
    session = get_db_session()
    
    try:
        # 获取各表的记录数
        collected_count = session.query(CollectedData).count()
        generated_count = session.query(GeneratedContent).count()
        published_count = session.query(PublishRecord).count()
        
        # 获取最近活动
        recent_collected = session.query(CollectedData).order_by(
            CollectedData.created_at.desc()
        ).limit(5).all()
        
        recent_generated = session.query(GeneratedContent).order_by(
            GeneratedContent.created_at.desc()
        ).limit(5).all()
        
        recent_published = session.query(PublishRecord).join(
            GeneratedContent, PublishRecord.content_id == GeneratedContent.id
        ).order_by(PublishRecord.created_at.desc()).limit(5).all()
        
        # 构建最近活动列表
        all_recent = []
        
        for item in recent_collected:
            all_recent.append(('collected', item.created_at, item.title))
        
        for item in recent_generated:
            all_recent.append(('generated', item.created_at, item.title))
        
        for record in recent_published:
            content_title = session.query(GeneratedContent.title).filter(
                GeneratedContent.id == record.content_id
            ).scalar() or 'Unknown'
            all_recent.append(('published', record.created_at, content_title))
        
        # 按时间排序并取前10个
        all_recent.sort(key=lambda x: x[1], reverse=True)
        recent_activities = all_recent[:10]
        
        stats = {
            'collected_count': collected_count,
            'generated_count': generated_count,
            'published_count': published_count,
            'recent_activities': recent_activities
        }
        
        # 缓存到Redis（5分钟过期）
        if REDIS_AVAILABLE:
            try:
                redis_client.setex(cache_key, 300, json.dumps(stats, default=str))
            except Exception:
                pass
        
        return stats
        
    except Exception as e:
        print(f"获取系统统计信息失败: {e}")
        return {
            'collected_count': 0,
            'generated_count': 0,
            'published_count': 0,
            'recent_activities': []
        }
    finally:
        session.close()

def cache_content(key: str, content: Any, expire_seconds: int = 3600) -> bool:
    """缓存内容到Redis"""
    if not REDIS_AVAILABLE:
        return False
    
    try:
        content_str = json.dumps(content, ensure_ascii=False) if isinstance(content, (dict, list)) else str(content)
        redis_client.setex(key, expire_seconds, content_str)
        return True
    except Exception as e:
        print(f"缓存内容失败: {e}")
        return False

def get_cached_content(key: str) -> Any:
    """从Redis获取缓存内容"""
    if not REDIS_AVAILABLE:
        return None
    
    try:
        content = redis_client.get(key)
        if content:
            try:
                return json.loads(content)
            except:
                return content
        return None
    except Exception as e:
        print(f"获取缓存内容失败: {e}")
        return None

def delete_cache(key: str) -> bool:
    """删除Redis缓存"""
    if not REDIS_AVAILABLE:
        return False
    
    try:
        redis_client.delete(key)
        return True
    except Exception as e:
        print(f"删除缓存失败: {e}")
        return False

def clear_all_cache() -> bool:
    """清空所有Redis缓存"""
    if not REDIS_AVAILABLE:
        return False
    
    try:
        redis_client.flushdb()
        return True
    except Exception as e:
        print(f"清空缓存失败: {e}")
        return False

# ==================== 数据库维护 ====================

def backup_database(backup_path: str = None) -> bool:
    """备份PostgreSQL数据库"""
    if not backup_path:
        backup_path = f"data/backup_autograph_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
    
    try:
        import subprocess
        import os
        
        # 确保备份目录存在
        os.makedirs(os.path.dirname(backup_path), exist_ok=True)
        
        # 使用pg_dump备份数据库
        cmd = [
            'pg_dump',
            f'--host={PG_HOST}',
            f'--port={PG_PORT}',
            f'--username={PG_USER}',
            f'--dbname={PG_DATABASE}',
            f'--file={backup_path}',
            '--verbose'
        ]
        
        env = os.environ.copy()
        if PG_PASSWORD:
            env['PGPASSWORD'] = PG_PASSWORD
        
        result = subprocess.run(cmd, env=env, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ 数据库已备份到: {backup_path}")
            return True
        else:
            print(f"❌ 数据库备份失败: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 数据库备份失败: {e}")
        return False

def cleanup_old_data(days: int = 30) -> bool:
    """清理旧数据"""
    session = get_db_session()
    
    try:
        from datetime import timedelta
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # 清理旧的采集数据
        deleted_collected = session.query(CollectedData).filter(
            CollectedData.collected_at < cutoff_date
        ).delete()
        
        # 清理旧的发布记录
        deleted_published = session.query(PublishRecord).filter(
            PublishRecord.created_at < cutoff_date
        ).delete()
        
        session.commit()
        
        print(f"✅ 已清理 {deleted_collected} 条采集数据和 {deleted_published} 条发布记录")
        return True
        
    except Exception as e:
        print(f"❌ 清理旧数据失败: {e}")
        session.rollback()
        return False
    finally:
        session.close()

if __name__ == "__main__":
    # 测试数据库功能
    print("🧪 测试数据库功能...")
    init_database()
    
    # 测试统计功能
    stats = get_statistics()
    print(f"📊 统计数据: {stats}")
    
    print("✅ 数据库测试完成")