#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Repository 层模块

提供数据访问层的统一抽象，基于 SQLAlchemy ORM。
"""
from typing import Generic, TypeVar, Type, List, Optional, Any, Dict

from sqlalchemy.orm import Session
from sqlalchemy import desc, asc

try:
    from backend.models.db_models import Base
except ImportError:
    from models.db_models import Base

# 类型变量，用于泛型约束
ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    基础 Repository 类
    
    提供通用的 CRUD 操作，各业务 Repository 应继承此类。
    
    Usage:
        class UserRepository(BaseRepository[User]):
            def __init__(self, db: Session):
                super().__init__(User, db)
    
    Attributes:
        model: ORM 模型类
        db: SQLAlchemy 会话
    """
    
    def __init__(self, model: Type[ModelType], db: Session):
        """
        初始化 Repository
        
        Args:
            model: ORM 模型类
            db: SQLAlchemy 会话
        """
        self.model = model
        self.db = db
    
    def get(self, id: int) -> Optional[ModelType]:
        """
        根据 ID 获取单条记录
        
        Args:
            id: 记录 ID
            
        Returns:
            模型实例或 None
        """
        return self.db.query(self.model).filter(self.model.id == id).first()
    
    def get_by_ids(self, ids: List[int]) -> List[ModelType]:
        """
        根据 ID 列表获取多条记录
        
        Args:
            ids: ID 列表
            
        Returns:
            模型实例列表
        """
        return self.db.query(self.model).filter(self.model.id.in_(ids)).all()
    
    def get_all(
        self, 
        skip: int = 0, 
        limit: int = 100,
        order_by: str = "id",
        order_dir: str = "desc"
    ) -> List[ModelType]:
        """
        获取所有记录
        
        Args:
            skip: 跳过记录数
            limit: 返回记录数限制
            order_by: 排序字段
            order_dir: 排序方向 (asc/desc)
            
        Returns:
            模型实例列表
        """
        query = self.db.query(self.model)
        
        # 动态排序
        if hasattr(self.model, order_by):
            order_column = getattr(self.model, order_by)
            if order_dir == "desc":
                query = query.order_by(desc(order_column))
            else:
                query = query.order_by(asc(order_column))
        
        return query.offset(skip).limit(limit).all()
    
    def filter(
        self,
        skip: int = 0,
        limit: int = 100,
        order_by: str = "id",
        order_dir: str = "desc",
        **filters
    ) -> List[ModelType]:
        """
        条件过滤查询
        
        Args:
            skip: 跳过记录数
            limit: 返回记录数限制
            order_by: 排序字段
            order_dir: 排序方向
            **filters: 过滤条件，如 user_id=1, is_active=True
            
        Returns:
            模型实例列表
        """
        query = self.db.query(self.model)
        
        # 应用过滤条件
        for key, value in filters.items():
            if hasattr(self.model, key):
                if isinstance(value, (list, tuple)):
                    query = query.filter(getattr(self.model, key).in_(value))
                else:
                    query = query.filter(getattr(self.model, key) == value)
        
        # 排序
        if hasattr(self.model, order_by):
            order_column = getattr(self.model, order_by)
            if order_dir == "desc":
                query = query.order_by(desc(order_column))
            else:
                query = query.order_by(asc(order_column))
        
        return query.offset(skip).limit(limit).all()
    
    def count(self, **filters) -> int:
        """
        统计记录数
        
        Args:
            **filters: 过滤条件
            
        Returns:
            记录数
        """
        query = self.db.query(self.model)
        
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.filter(getattr(self.model, key) == value)
        
        return query.count()
    
    def create(self, **kwargs) -> ModelType:
        """
        创建新记录
        
        Args:
            **kwargs: 模型字段值
            
        Returns:
            创建的模型实例
        """
        instance = self.model(**kwargs)
        self.db.add(instance)
        self.db.commit()
        self.db.refresh(instance)
        return instance
    
    def create_batch(self, items: List[Dict[str, Any]]) -> List[ModelType]:
        """
        批量创建记录
        
        Args:
            items: 字典列表，每个字典包含模型字段值
            
        Returns:
            创建的模型实例列表
        """
        instances = [self.model(**item) for item in items]
        self.db.bulk_save_objects(instances)
        self.db.commit()
        return instances
    
    def update(self, id: int, **kwargs) -> Optional[ModelType]:
        """
        更新记录
        
        Args:
            id: 记录 ID
            **kwargs: 要更新的字段
            
        Returns:
            更新后的模型实例或 None
        """
        instance = self.get(id)
        if instance:
            for key, value in kwargs.items():
                if hasattr(instance, key):
                    setattr(instance, key, value)
            self.db.commit()
            self.db.refresh(instance)
        return instance
    
    def update_batch(self, ids: List[int], **kwargs) -> int:
        """
        批量更新记录
        
        Args:
            ids: 记录 ID 列表
            **kwargs: 要更新的字段
            
        Returns:
            更新的记录数
        """
        count = self.db.query(self.model).filter(
            self.model.id.in_(ids)
        ).update(kwargs, synchronize_session=False)
        self.db.commit()
        return count
    
    def delete(self, id: int) -> bool:
        """
        删除记录
        
        Args:
            id: 记录 ID
            
        Returns:
            是否删除成功
        """
        instance = self.get(id)
        if instance:
            self.db.delete(instance)
            self.db.commit()
            return True
        return False
    
    def delete_batch(self, ids: List[int]) -> int:
        """
        批量删除记录
        
        Args:
            ids: 记录 ID 列表
            
        Returns:
            删除的记录数
        """
        count = self.db.query(self.model).filter(
            self.model.id.in_(ids)
        ).delete(synchronize_session=False)
        self.db.commit()
        return count
    
    def exists(self, **filters) -> bool:
        """
        检查记录是否存在
        
        Args:
            **filters: 过滤条件
            
        Returns:
            是否存在
        """
        return self.count(**filters) > 0
    
    def first(self, **filters) -> Optional[ModelType]:
        """
        获取满足条件的第一条记录
        
        Args:
            **filters: 过滤条件
            
        Returns:
            模型实例或 None
        """
        query = self.db.query(self.model)
        
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.filter(getattr(self.model, key) == value)
        
        return query.first()
