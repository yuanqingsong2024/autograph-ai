"""
Local file system storage implementation.

This module provides a local file system storage backend that implements
the BaseStorage interface. It stores files on the local disk and provides
URL generation for accessing them through the web server.
"""

import os
import json
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

from .base_storage import BaseStorage
from .size_utils import format_size
from .exceptions import (
    StorageException,
    StorageFileNotFoundError,
    StoragePermissionError,
    StorageUploadError,
    StorageDeleteError
)

logger = logging.getLogger(__name__)


class LocalStorage(BaseStorage):
    """
    Local file system storage implementation.
    
    This class provides file storage on the local file system with metadata
    tracking and URL generation for web access.
    """
    
    def __init__(self):
        """
        Initialize local storage.
        
        Configuration is read from environment variables:
        - LOCAL_STORAGE_PATH: Base directory for file storage (default: backend/uploads)
        - LOCAL_STORAGE_URL: Base URL for accessing files (default: http://localhost:8888)
        """
        self.base_path = Path(os.getenv('LOCAL_STORAGE_PATH', 'backend/uploads'))
        self.base_url = os.getenv('LOCAL_STORAGE_URL', 'http://localhost:8888')
        self._ensure_directory_exists()
        logger.info(f"LocalStorage initialized: path={self.base_path}, url={self.base_url}")
    
    def _ensure_directory_exists(self):
        """Create base storage directory if it doesn't exist."""
        try:
            self.base_path.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Storage directory ensured: {self.base_path}")
        except Exception as e:
            raise StoragePermissionError(
                "Failed to create storage directory",
                operation="init",
                file_path=str(self.base_path),
                original_error=e
            )
    
    def _normalize_path(self, file_path: str) -> str:
        """
        Normalize file path by removing leading slashes.
        
        Args:
            file_path: The file path to normalize
            
        Returns:
            Normalized file path without leading slashes
        """
        return file_path.lstrip('/')
    
    def _get_full_path(self, file_path: str) -> Path:
        """
        Get full file system path for a file.
        
        Args:
            file_path: Relative file path
            
        Returns:
            Full Path object
        """
        normalized = self._normalize_path(file_path)
        return self.base_path / normalized
    
    def _get_metadata_path(self, file_path: str) -> Path:
        """
        Get path for metadata file.
        
        Args:
            file_path: File path
            
        Returns:
            Path to metadata file
        """
        full_path = self._get_full_path(file_path)
        return full_path.parent / f".{full_path.name}.meta.json"
    
    def _save_metadata(self, file_path: str, metadata: Dict[str, Any]):
        """
        Save file metadata to a JSON file.
        
        Args:
            file_path: File path
            metadata: Metadata dictionary to save
        """
        try:
            meta_path = self._get_metadata_path(file_path)
            meta_data = {
                'file_path': file_path,
                'uploaded_at': datetime.utcnow().isoformat(),
                'metadata': metadata or {}
            }
            
            with open(meta_path, 'w', encoding='utf-8') as f:
                json.dump(meta_data, f, indent=2)
            
            logger.debug(f"Metadata saved: {meta_path}")
        except Exception as e:
            logger.warning(f"Failed to save metadata for {file_path}: {e}")
    
    def _load_metadata(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Load file metadata from JSON file.
        
        Args:
            file_path: File path
            
        Returns:
            Metadata dictionary or None if not found
        """
        try:
            meta_path = self._get_metadata_path(file_path)
            if not meta_path.exists():
                return None
            
            with open(meta_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load metadata for {file_path}: {e}")
            return None
    
    def upload_file(self, file_data: bytes, file_path: str, 
                   metadata: Dict[str, Any] = None) -> str:
        """
        Upload file to local storage.
        
        Args:
            file_data: File content as bytes
            file_path: Relative path where file should be stored
            metadata: Optional metadata dictionary
            
        Returns:
            URL for accessing the uploaded file
            
        Raises:
            StorageUploadError: If upload fails
        """
        try:
            full_path = self._get_full_path(file_path)
            
            # Create parent directories
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            with open(full_path, 'wb') as f:
                f.write(file_data)
            
            # Save metadata
            if metadata:
                self._save_metadata(file_path, metadata)
            
            url = self.get_file_url(file_path)
            logger.info(f"File uploaded to local storage: {file_path}")
            return url
            
        except Exception as e:
            raise StorageUploadError(
                "Failed to upload file to local storage",
                operation="upload",
                file_path=file_path,
                original_error=e
            )
    
    def delete_file(self, file_path: str) -> bool:
        """
        Delete file from local storage.
        
        Args:
            file_path: Path to file to delete
            
        Returns:
            True if file was deleted, False if file didn't exist
            
        Raises:
            StorageDeleteError: If deletion fails
        """
        try:
            full_path = self._get_full_path(file_path)
            
            if not full_path.exists():
                logger.debug(f"File not found for deletion: {file_path}")
                return False
            
            # Delete file
            full_path.unlink()
            
            # Delete metadata if exists
            meta_path = self._get_metadata_path(file_path)
            if meta_path.exists():
                meta_path.unlink()
            
            logger.info(f"File deleted from local storage: {file_path}")
            return True
            
        except Exception as e:
            raise StorageDeleteError(
                "Failed to delete file from local storage",
                operation="delete",
                file_path=file_path,
                original_error=e
            )
    
    def get_file_url(self, file_path: str) -> str:
        """
        Get URL for accessing a file with normalized path.
        
        Ensures URLs always use forward slashes regardless of OS.
        
        Args:
            file_path: Path to file
            
        Returns:
            URL for accessing the file (with forward slashes)
        """
        normalized = self._normalize_path(file_path)
        # Always use forward slashes in URLs
        url_path = normalized.replace('\\', '/')
        url = f"{self.base_url.rstrip('/')}/{url_path}"
        return url
    
    def file_exists(self, file_path: str) -> bool:
        """
        Check if file exists in storage.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if file exists, False otherwise
        """
        full_path = self._get_full_path(file_path)
        exists = full_path.exists() and full_path.is_file()
        logger.debug(f"File exists check for {file_path}: {exists}")
        return exists
    
    def get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Get file information including metadata with normalized URL.
        
        Args:
            file_path: Path to file
            
        Returns:
            Dictionary with file information or None if file doesn't exist
        """
        try:
            full_path = self._get_full_path(file_path)
            
            if not full_path.exists():
                return None
            
            stat = full_path.stat()
            meta = self._load_metadata(file_path)
            
            info = {
                'file_path': file_path.replace('\\', '/'),  # Normalize file_path
                'size': stat.st_size,
                'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'storage_type': self.get_storage_type(),
                'url': self.get_file_url(file_path)  # Already normalized in get_file_url
            }
            
            # Add metadata if available
            if meta:
                info['uploaded_at'] = meta.get('uploaded_at')
                info['metadata'] = meta.get('metadata', {})
            
            return info
            
        except Exception as e:
            logger.error(f"Failed to get file info for {file_path}: {e}")
            return None
    
    def list_files(self, prefix: str = "", limit: int = 100) -> List[Dict[str, Any]]:
        """
        List files in storage with optional prefix filter.
        
        Returns file information with normalized URLs (forward slashes).
        
        Args:
            prefix: Optional prefix to filter files
            limit: Maximum number of files to return
            
        Returns:
            List of file information dictionaries with normalized URLs
        """
        try:
            files = []
            search_path = self.base_path / self._normalize_path(prefix) if prefix else self.base_path
            
            # Handle case where prefix points to a specific directory
            if search_path.is_dir():
                pattern = "**/*"
            else:
                # Prefix is part of filename
                pattern = f"{search_path.name}*"
                search_path = search_path.parent
            
            if not search_path.exists():
                return []
            
            # Find all files matching pattern
            for file_path in search_path.glob(pattern):
                if file_path.is_file() and not file_path.name.startswith('.'):
                    # Get relative path from base
                    rel_path = file_path.relative_to(self.base_path)
                    # Convert to string with forward slashes
                    rel_path_str = str(rel_path).replace('\\', '/')
                    file_info = self.get_file_info(rel_path_str)
                    
                    if file_info:
                        files.append(file_info)
                    
                    if len(files) >= limit:
                        break
            
            logger.debug(f"Listed {len(files)} files with prefix '{prefix}'")
            return files
            
        except Exception as e:
            logger.error(f"Failed to list files with prefix '{prefix}': {e}")
            return []
    
    def is_healthy(self) -> bool:
        """
        Check if local storage is healthy and accessible.
        
        Returns:
            True if storage is accessible and writable, False otherwise
        """
        try:
            # Check if base path exists and is writable
            if not self.base_path.exists():
                self._ensure_directory_exists()
            
            # Try to write a test file
            test_file = self.base_path / '.health_check'
            test_file.write_text('ok')
            test_file.unlink()
            
            return True
        except Exception as e:
            logger.error(f"Local storage health check failed: {e}")
            return False
    
    def get_storage_type(self) -> str:
        """
        Get storage type identifier.
        
        Returns:
            Storage type string ('local')
        """
        return 'local'
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage usage statistics.
        
        Returns:
            Dictionary with storage statistics
        """
        try:
            total_size = 0
            file_count = 0
            
            for file_path in self.base_path.rglob('*'):
                if file_path.is_file() and not file_path.name.startswith('.'):
                    total_size += file_path.stat().st_size
                    file_count += 1
            
            return {
                'storage_type': 'local',
                'base_path': str(self.base_path),
                'total_files': file_count,
                'total_size_bytes': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'total_size_human': format_size(total_size),
                'healthy': self.is_healthy()
            }
        except Exception as e:
            logger.error(f"Failed to get storage stats: {e}")
            return {
                'storage_type': 'local',
                'error': str(e),
                'healthy': False
            }
