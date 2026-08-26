"""
MinIO 文件存储客户端
提供文件上传、下载、删除等功能
"""

import os
from dotenv import load_dotenv
import io
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from minio import Minio
from minio.error import S3Error
import logging

logger = logging.getLogger(__name__)

class MinIOClient:
    """MinIO 客户端管理类"""
    
    def __init__(self):
        """初始化MinIO客户端"""
        # 加载环境变量
        load_dotenv()
        # 敏感配置必须由部署环境注入；未配置时默认禁用对象存储，避免连接未知远端。
        self.endpoint = os.getenv("MINIO_ENDPOINT", "")
        self.access_key = os.getenv("MINIO_ACCESS_KEY", "")
        self.secret_key = os.getenv("MINIO_SECRET_KEY", "")
        self.bucket_name = os.getenv("MINIO_BUCKET", "")
        self.secure = os.getenv("MINIO_SECURE", "false").lower() == "true"
        self.enabled = os.getenv("MINIO_ENABLED", "false").lower() == "true"
        if self.enabled and not all((self.endpoint, self.access_key, self.secret_key, self.bucket_name)):
            raise RuntimeError("MINIO_ENABLED=true requires MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY and MINIO_BUCKET")
        # 可选的公开访问域名（用于生成文件URL）
        self.public_endpoint = os.getenv("MINIO_PUBLIC_ENDPOINT", self.endpoint)
        
        # 客户端可用性标记
        self.client = None
        self.available = False

        # 如果未启用，则跳过初始化
        if not self.enabled:
            logger.warning("MinIO 未启用，跳过客户端初始化。设置 MINIO_ENABLED=true 以启用。")
            return

        # 创建 MinIO 客户端并尝试确保桶存在；失败时不抛出，避免阻塞后端启动
        try:
            self.client = Minio(
                endpoint=self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.secure
            )
            # 标记可用；若后续 ensure 失败会重新标记不可用
            self.available = True
            self._ensure_bucket_exists()
        except Exception as e:
            # 标记不可用并记录错误，但不抛出异常
            self.client = None
            self.available = False
            logger.error(f"MinIO 初始化失败或无法连接: {e}. endpoint={self.endpoint}. 请检查 MinIO 服务是否启动、地址是否正确。")
    
    def _ensure_bucket_exists(self):
        """确保桶存在，如果不存在则创建。连接失败时标记不可用但不抛出。"""
        try:
            if not self.client:
                self.available = False
                return
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"创建桶: {self.bucket_name}")
            else:
                logger.info(f"桶已存在: {self.bucket_name}")
        except Exception as e:
            self.available = False
            logger.error(f"检查或创建桶失败，MinIO 不可用: {e}")
    
    def upload_file(self, file_data: bytes, object_name: str, content_type: str = "application/octet-stream") -> Dict[str, Any]:
        """
        上传文件到MinIO
        
        Args:
            file_data: 文件数据
            object_name: 对象名称（文件路径）
            content_type: 文件类型
            
        Returns:
            上传结果信息
        """
        # MinIO 未启用或不可用时直接返回错误
        if not self.enabled:
            return {"success": False, "error": "MinIO 未启用 (MINIO_ENABLED=false)", "object_name": object_name}
        if not self.available or not self.client:
            return {"success": False, "error": f"MinIO 不可用或无法连接: {self.endpoint}", "object_name": object_name}

        try:
            # 创建文件流
            file_stream = io.BytesIO(file_data)
            file_size = len(file_data)
            
            # 上传文件
            result = self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=file_stream,
                length=file_size,
                content_type=content_type
            )
            
            # 生成文件URL
            scheme = "https" if self.secure else "http"
            file_url = f"{scheme}://{self.public_endpoint}/{self.bucket_name}/{object_name}"
            
            upload_info = {
                "success": True,
                "object_name": object_name,
                "file_url": file_url,
                "file_size": file_size,
                "content_type": content_type,
                "etag": result.etag,
                "upload_time": datetime.now().isoformat()
            }
            
            logger.info(f"文件上传成功: {object_name}")
            return upload_info
            
        except S3Error as e:
            logger.error(f"文件上传失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "object_name": object_name
            }
        except Exception as e:
            logger.error(f"文件上传失败（连接或未知错误）: {e}")
            return {"success": False, "error": str(e), "object_name": object_name}
    
    def download_file(self, object_name: str) -> Dict[str, Any]:
        """
        从MinIO下载文件
        
        Args:
            object_name: 对象名称（文件路径）
            
        Returns:
            下载结果和文件数据
        """
        # MinIO 未启用或不可用时直接返回错误
        if not self.enabled:
            return {"success": False, "error": "MinIO 未启用 (MINIO_ENABLED=false)", "object_name": object_name}
        if not self.available or not self.client:
            return {"success": False, "error": f"MinIO 不可用或无法连接: {self.endpoint}", "object_name": object_name}

        response = None
        try:
            # 获取文件对象
            response = self.client.get_object(self.bucket_name, object_name)
            file_data = response.read()
            
            # 获取文件信息
            stat = self.client.stat_object(self.bucket_name, object_name)
            
            download_info = {
                "success": True,
                "object_name": object_name,
                "file_data": file_data,
                "file_size": stat.size,
                "content_type": stat.content_type,
                "last_modified": stat.last_modified.isoformat() if stat.last_modified else None,
                "etag": stat.etag
            }
            
            logger.info(f"文件下载成功: {object_name}")
            return download_info
            
        except S3Error as e:
            logger.error(f"文件下载失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "object_name": object_name
            }
        except Exception as e:
            logger.error(f"文件下载失败（连接或未知错误）: {e}")
            return {"success": False, "error": str(e), "object_name": object_name}
        finally:
            if response:
                try:
                    response.close()
                    response.release_conn()
                except Exception:
                    pass
    
    def delete_file(self, object_name: str) -> Dict[str, Any]:
        """
        删除MinIO中的文件
        
        Args:
            object_name: 对象名称（文件路径）
            
        Returns:
            删除结果
        """
        # MinIO 未启用或不可用时直接返回错误
        if not self.enabled:
            return {"success": False, "error": "MinIO 未启用 (MINIO_ENABLED=false)", "object_name": object_name}
        if not self.available or not self.client:
            return {"success": False, "error": f"MinIO 不可用或无法连接: {self.endpoint}", "object_name": object_name}

        try:
            self.client.remove_object(self.bucket_name, object_name)
            
            delete_info = {
                "success": True,
                "object_name": object_name,
                "message": f"文件删除成功: {object_name}",
                "delete_time": datetime.now().isoformat()
            }
            
            logger.info(f"文件删除成功: {object_name}")
            return delete_info
            
        except S3Error as e:
            logger.error(f"文件删除失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "object_name": object_name
            }
        except Exception as e:
            logger.error(f"文件删除失败（连接或未知错误）: {e}")
            return {"success": False, "error": str(e), "object_name": object_name}
    
    def list_files(self, prefix: str = "", max_keys: int = 1000) -> Dict[str, Any]:
        """
        列出MinIO中的文件
        
        Args:
            prefix: 文件前缀过滤
            max_keys: 最大返回数量
            
        Returns:
            文件列表
        """
        # MinIO 未启用或不可用时直接返回错误
        if not self.enabled:
            return {"success": False, "error": "MinIO 未启用 (MINIO_ENABLED=false)", "prefix": prefix}
        if not self.available or not self.client:
            return {"success": False, "error": f"MinIO 不可用或无法连接: {self.endpoint}", "prefix": prefix}

        try:
            objects = self.client.list_objects(
                bucket_name=self.bucket_name,
                prefix=prefix,
                recursive=True
            )
            
            file_list = []
            count = 0
            
            for obj in objects:
                if count >= max_keys:
                    break
                    
                file_info = {
                    "object_name": obj.object_name,
                    "file_size": obj.size,
                    "last_modified": obj.last_modified.isoformat() if obj.last_modified else None,
                    "etag": obj.etag,
                    "file_url": f"{'https' if self.secure else 'http'}://{self.public_endpoint}/{self.bucket_name}/{obj.object_name}"
                }
                file_list.append(file_info)
                count += 1
            
            list_info = {
                "success": True,
                "files": file_list,
                "total_count": len(file_list),
                "prefix": prefix,
                "bucket_name": self.bucket_name
            }
            
            logger.info(f"文件列表获取成功，共 {len(file_list)} 个文件")
            return list_info
            
        except S3Error as e:
            logger.error(f"获取文件列表失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "prefix": prefix
            }
        except Exception as e:
            logger.error(f"获取文件列表失败（连接或未知错误）: {e}")
            return {"success": False, "error": str(e), "prefix": prefix}
    
    def get_file_info(self, object_name: str) -> Dict[str, Any]:
        """
        获取文件信息
        
        Args:
            object_name: 对象名称（文件路径）
            
        Returns:
            文件信息
        """
        # MinIO 未启用或不可用时直接返回错误
        if not self.enabled:
            return {"success": False, "error": "MinIO 未启用 (MINIO_ENABLED=false)", "object_name": object_name}
        if not self.available or not self.client:
            return {"success": False, "error": f"MinIO 不可用或无法连接: {self.endpoint}", "object_name": object_name}

        try:
            stat = self.client.stat_object(self.bucket_name, object_name)
            
            file_info = {
                "success": True,
                "object_name": object_name,
                "file_size": stat.size,
                "content_type": stat.content_type,
                "last_modified": stat.last_modified.isoformat() if stat.last_modified else None,
                "etag": stat.etag,
                "file_url": f"http://{self.endpoint}/{self.bucket_name}/{object_name}",
                "metadata": stat.metadata
            }
            
            logger.info(f"获取文件信息成功: {object_name}")
            return file_info
            
        except S3Error as e:
            logger.error(f"获取文件信息失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "object_name": object_name
            }
        except Exception as e:
            logger.error(f"获取文件信息失败（连接或未知错误）: {e}")
            return {"success": False, "error": str(e), "object_name": object_name}
    
    def generate_presigned_url(self, object_name: str, expires: timedelta = timedelta(hours=1)) -> Dict[str, Any]:
        """
        生成预签名URL
        
        Args:
            object_name: 对象名称（文件路径）
            expires: 过期时间
            
        Returns:
            预签名URL信息
        """
        # MinIO 未启用或不可用时直接返回错误
        if not self.enabled:
            return {"success": False, "error": "MinIO 未启用 (MINIO_ENABLED=false)", "object_name": object_name}
        if not self.available or not self.client:
            return {"success": False, "error": f"MinIO 不可用或无法连接: {self.endpoint}", "object_name": object_name}

        try:
            url = self.client.presigned_get_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                expires=expires
            )
            
            url_info = {
                "success": True,
                "object_name": object_name,
                "presigned_url": url,
                "expires_in": expires.total_seconds(),
                "generated_time": datetime.now().isoformat()
            }
            
            logger.info(f"生成预签名URL成功: {object_name}")
            return url_info
            
        except S3Error as e:
            logger.error(f"生成预签名URL失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "object_name": object_name
            }
        except Exception as e:
            logger.error(f"生成预签名URL失败（连接或未知错误）: {e}")
            return {"success": False, "error": str(e), "object_name": object_name}

    def is_available(self) -> bool:
        """返回 MinIO 是否可用"""
        return self.enabled and self.available and self.client is not None

# 全局MinIO客户端实例（初始化失败不会阻塞服务启动）
minio_client = MinIOClient()