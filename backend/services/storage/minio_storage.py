"""
MinIO storage implementation.

This module provides MinIO object storage implementation of the BaseStorage interface.
It handles file uploads, downloads, deletions, and URL generation for MinIO.
"""

import os
import io
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

from minio import Minio
from minio.error import S3Error
from urllib3.exceptions import MaxRetryError

from .base_storage import BaseStorage
from .exceptions import (
    StorageException,
    StorageConnectionError,
    StorageUploadError,
    StorageDeleteError,
    StorageFileNotFoundError
)

logger = logging.getLogger(__name__)


class MinIOStorage(BaseStorage):
    """
    MinIO object storage implementation.
    
    This class provides file storage operations using MinIO object storage service.
    It supports file upload, deletion, URL generation, and health checks.
    """
    
    def __init__(self):
        """
        Initialize MinIO storage client.
        
        Configuration is read from environment variables:
        - MINIO_ENDPOINT: MinIO server endpoint (default: localhost:9000)
        - MINIO_ACCESS_KEY: Access key for authentication (default: minioadmin)
        - MINIO_SECRET_KEY: Secret key for authentication (default: minioadmin123)
        - MINIO_SECURE: Use HTTPS (default: false)
        - MINIO_BUCKET: Bucket name (default: autograph-ai)
        """
        self.endpoint = os.getenv('MINIO_ENDPOINT', '')
        self.access_key = os.getenv('MINIO_ACCESS_KEY', '')
        self.secret_key = os.getenv('MINIO_SECRET_KEY', '')
        self.secure = os.getenv('MINIO_SECURE', 'false').lower() == 'true'
        self.bucket_name = os.getenv('MINIO_BUCKET', '')
        if not all((self.endpoint, self.access_key, self.secret_key, self.bucket_name)):
            raise StorageConnectionError(
                message="MinIO configuration is incomplete",
                operation="init",
            )
        self._bucket_checked = False
        
        try:
            self.client = Minio(
                endpoint=self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.secure
            )
            logger.info(f"MinIO client initialized: {self.endpoint}, bucket: {self.bucket_name}")
        except Exception as e:
            logger.error(f"Failed to initialize MinIO client: {e}")
            raise StorageConnectionError(
                message="Failed to initialize MinIO client",
                operation="init",
                original_error=e
            )
    
    def _ensure_bucket_exists(self):
        """
        Ensure the configured bucket exists, create it if it doesn't.
        
        This is called lazily on first use to avoid connection errors during initialization.
        
        Raises:
            StorageException: If unable to create or verify bucket
        """
        if self._bucket_checked:
            return
            
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created MinIO bucket: {self.bucket_name}")
            else:
                logger.debug(f"MinIO bucket already exists: {self.bucket_name}")
            self._bucket_checked = True
        except S3Error as e:
            logger.error(f"Failed to ensure bucket exists: {e}")
            raise StorageException(
                message="Failed to ensure bucket exists",
                operation="ensure_bucket",
                original_error=e
            )
    
    def upload_file(self, file_data: bytes, file_path: str, metadata: Dict[str, Any] = None) -> str:
        """
        Upload a file to MinIO storage.
        
        Files are stored with a 'public/' prefix to support public access policies.
        
        Args:
            file_data: The binary content of the file to upload
            file_path: The path where the file should be stored
            metadata: Optional metadata to store with the file
        
        Returns:
            The URL where the file can be accessed
        
        Raises:
            StorageUploadError: If the upload fails
        """
        # Ensure bucket exists before upload
        self._ensure_bucket_exists()
        
        normalized_path = self.normalize_path(file_path)
        # Add public/ prefix for public access
        object_name = f"public/{normalized_path}"
        
        try:
            # Convert metadata to string format required by MinIO
            minio_metadata = {}
            if metadata:
                for key, value in metadata.items():
                    minio_metadata[key] = str(value)
            
            # Upload file
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=io.BytesIO(file_data),
                length=len(file_data),
                metadata=minio_metadata
            )
            
            logger.info(f"Successfully uploaded file to MinIO: {object_name}")
            return self.get_file_url(file_path)
            
        except S3Error as e:
            logger.error(f"Failed to upload file to MinIO: {e}")
            raise StorageUploadError(
                message="Failed to upload file to MinIO",
                operation="upload",
                file_path=file_path,
                original_error=e
            )
        except Exception as e:
            logger.error(f"Unexpected error during MinIO upload: {e}")
            raise StorageUploadError(
                message="Unexpected error during upload",
                operation="upload",
                file_path=file_path,
                original_error=e
            )
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from MinIO storage.
        
        Args:
            file_path: The path of the file to delete
        
        Returns:
            True if the file was deleted successfully
        
        Raises:
            StorageDeleteError: If the deletion fails
        """
        normalized_path = self.normalize_path(file_path)
        object_name = f"public/{normalized_path}"
        
        try:
            self.client.remove_object(
                bucket_name=self.bucket_name,
                object_name=object_name
            )
            logger.info(f"Successfully deleted file from MinIO: {object_name}")
            return True
            
        except S3Error as e:
            logger.error(f"Failed to delete file from MinIO: {e}")
            raise StorageDeleteError(
                message="Failed to delete file from MinIO",
                operation="delete",
                file_path=file_path,
                original_error=e
            )
        except Exception as e:
            logger.error(f"Unexpected error during MinIO deletion: {e}")
            raise StorageDeleteError(
                message="Unexpected error during deletion",
                operation="delete",
                file_path=file_path,
                original_error=e
            )
    
    def get_file_url(self, file_path: str) -> str:
        """
        Get the URL to access a file in MinIO.
        
        Generates a public URL for files stored with the 'public/' prefix.
        
        Args:
            file_path: The path of the file
        
        Returns:
            The URL where the file can be accessed
        """
        normalized_path = self.normalize_path(file_path)
        object_name = f"public/{normalized_path}"
        
        # Generate public URL
        protocol = 'https' if self.secure else 'http'
        url = f"{protocol}://{self.endpoint}/{self.bucket_name}/{object_name}"
        
        return url
    
    def file_exists(self, file_path: str) -> bool:
        """
        Check if a file exists in MinIO storage.
        
        Args:
            file_path: The path of the file to check
        
        Returns:
            True if the file exists, False otherwise
        """
        normalized_path = self.normalize_path(file_path)
        object_name = f"public/{normalized_path}"
        
        try:
            self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=object_name
            )
            return True
        except S3Error as e:
            if e.code == 'NoSuchKey':
                return False
            logger.error(f"Error checking file existence: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error checking file existence: {e}")
            return False
    
    def get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a file in MinIO storage.
        
        Args:
            file_path: The path of the file
        
        Returns:
            A dictionary containing file information or None if file doesn't exist
        
        Raises:
            StorageException: If unable to retrieve file information
        """
        normalized_path = self.normalize_path(file_path)
        object_name = f"public/{normalized_path}"
        
        try:
            stat = self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=object_name
            )
            
            return {
                'file_path': file_path,
                'size': stat.size,
                'last_modified': stat.last_modified.isoformat() if stat.last_modified else None,
                'etag': stat.etag,
                'content_type': stat.content_type,
                'metadata': stat.metadata,
                'storage_type': self.get_storage_type()
            }
            
        except S3Error as e:
            if e.code == 'NoSuchKey':
                return None
            logger.error(f"Failed to get file info from MinIO: {e}")
            raise StorageException(
                message="Failed to get file information",
                operation="get_info",
                file_path=file_path,
                original_error=e
            )
        except Exception as e:
            logger.error(f"Unexpected error getting file info: {e}")
            raise StorageException(
                message="Unexpected error getting file information",
                operation="get_info",
                file_path=file_path,
                original_error=e
            )
    
    def list_files(self, prefix: str = "", limit: int = 100) -> List[Dict[str, Any]]:
        """
        List files in MinIO storage with optional prefix filter.
        
        Args:
            prefix: Optional prefix to filter files (e.g., 'avatars/')
            limit: Maximum number of files to return
        
        Returns:
            A list of dictionaries containing file information
        
        Raises:
            StorageException: If unable to list files
        """
        normalized_prefix = self.normalize_path(prefix) if prefix else ""
        # Add public/ prefix
        object_prefix = f"public/{normalized_prefix}" if normalized_prefix else "public/"
        
        try:
            objects = self.client.list_objects(
                bucket_name=self.bucket_name,
                prefix=object_prefix,
                recursive=True
            )
            
            files = []
            count = 0
            
            for obj in objects:
                if count >= limit:
                    break
                
                # Remove 'public/' prefix from object name for display
                display_path = obj.object_name
                if display_path.startswith('public/'):
                    display_path = display_path[7:]  # Remove 'public/' prefix
                
                files.append({
                    'file_path': display_path,
                    'size': obj.size,
                    'last_modified': obj.last_modified.isoformat() if obj.last_modified else None,
                    'etag': obj.etag,
                    'storage_type': self.get_storage_type()
                })
                count += 1
            
            logger.debug(f"Listed {len(files)} files from MinIO with prefix: {object_prefix}")
            return files
            
        except S3Error as e:
            logger.error(f"Failed to list files from MinIO: {e}")
            raise StorageException(
                message="Failed to list files",
                operation="list",
                original_error=e
            )
        except Exception as e:
            logger.error(f"Unexpected error listing files: {e}")
            raise StorageException(
                message="Unexpected error listing files",
                operation="list",
                original_error=e
            )
    
    def is_healthy(self) -> bool:
        """
        Check if MinIO storage is healthy and accessible.
        
        Performs a simple bucket existence check to verify connectivity.
        
        Returns:
            True if MinIO is healthy and accessible, False otherwise
        """
        try:
            # Try to check if bucket exists as a health check with timeout
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError("Health check timeout")
            
            # Set a 3-second timeout for health check (Windows compatible approach)
            import threading
            result = [False]
            exception = [None]
            
            def check():
                try:
                    self.client.bucket_exists(self.bucket_name)
                    result[0] = True
                except Exception as e:
                    exception[0] = e
            
            thread = threading.Thread(target=check)
            thread.daemon = True
            thread.start()
            thread.join(timeout=3.0)  # 3 second timeout
            
            if thread.is_alive():
                logger.debug("MinIO health check timed out after 3 seconds")
                return False
            
            if exception[0]:
                logger.debug(f"MinIO health check failed: {exception[0]}")
                return False
                
            return result[0]
        except Exception as e:
            logger.debug(f"MinIO health check failed: {e}")
            return False
    
    def get_presigned_url(self, file_path: str, expires: timedelta = timedelta(hours=1)) -> str:
        """
        Generate a presigned URL for temporary access to a file.
        
        This is useful for private files that need temporary access.
        
        Args:
            file_path: The path of the file
            expires: How long the URL should be valid (default: 1 hour)
        
        Returns:
            A presigned URL that grants temporary access to the file
        
        Raises:
            StorageException: If unable to generate presigned URL
        """
        normalized_path = self.normalize_path(file_path)
        object_name = f"public/{normalized_path}"
        
        try:
            url = self.client.presigned_get_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                expires=expires
            )
            return url
        except S3Error as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise StorageException(
                message="Failed to generate presigned URL",
                operation="presigned_url",
                file_path=file_path,
                original_error=e
            )
