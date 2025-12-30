"""
Storage manager for unified file storage operations.

This module provides a unified interface for managing file storage across
multiple storage backends (MinIO and local storage) with automatic fallback
and health monitoring.
"""

import os
import logging
from enum import Enum
from typing import Optional, Dict, Any, List

from .base_storage import BaseStorage
from .minio_storage import MinIOStorage
from .local_storage import LocalStorage
from .health_monitor import HealthMonitor
from .exceptions import StorageException

logger = logging.getLogger(__name__)


class StorageStrategy(Enum):
    """
    Storage strategy enumeration.
    
    Defines the available storage strategies for the StorageManager.
    """
    AUTO = "auto"           # Automatically select best available storage (MinIO preferred)
    MINIO_ONLY = "minio"    # Use only MinIO storage
    LOCAL_ONLY = "local"    # Use only local storage
    
    @classmethod
    def from_string(cls, value: str) -> 'StorageStrategy':
        """
        Create StorageStrategy from string value.
        
        Args:
            value: String representation of strategy
        
        Returns:
            StorageStrategy enum value
        
        Raises:
            ValueError: If value is not a valid strategy
        """
        value_lower = value.lower()
        for strategy in cls:
            if strategy.value == value_lower:
                return strategy
        raise ValueError(f"Invalid storage strategy: {value}. Valid options: auto, minio, local")


class StorageManager:
    """
    Unified storage manager.
    
    This class provides a unified interface for file storage operations,
    managing multiple storage backends and implementing automatic fallback
    based on health status and configured strategy.
    """
    
    def __init__(
        self,
        strategy: Optional[StorageStrategy] = None,
        health_check_interval: int = 30,
        health_cache_duration: int = 10
    ):
        """
        Initialize storage manager.
        
        Args:
            strategy: Storage strategy to use (default: read from STORAGE_STRATEGY env var)
            health_check_interval: Interval between health checks in seconds
            health_cache_duration: How long to cache health check results in seconds
        """
        # Determine storage strategy
        if strategy is None:
            strategy_str = os.getenv('STORAGE_STRATEGY', 'auto')
            try:
                self.strategy = StorageStrategy.from_string(strategy_str)
            except ValueError as e:
                logger.warning(f"{e}. Defaulting to AUTO strategy.")
                self.strategy = StorageStrategy.AUTO
        else:
            self.strategy = strategy
        
        # Initialize health monitor
        self.health_monitor = HealthMonitor(
            check_interval=health_check_interval,
            cache_duration=health_cache_duration
        )
        
        # Initialize storage instances
        self.minio_storage: Optional[MinIOStorage] = None
        self.local_storage: Optional[LocalStorage] = None
        
        self._initialize_storages()
        
        logger.info(
            f"StorageManager initialized with strategy: {self.strategy.value}, "
            f"MinIO: {'enabled' if self.minio_storage else 'disabled'}, "
            f"Local: {'enabled' if self.local_storage else 'disabled'}"
        )
    
    def _initialize_storages(self):
        """
        Initialize storage instances based on strategy.
        
        Creates MinIO and/or local storage instances depending on the
        configured strategy.
        """
        # Initialize MinIO storage if needed
        if self.strategy in [StorageStrategy.AUTO, StorageStrategy.MINIO_ONLY]:
            try:
                self.minio_storage = MinIOStorage()
                logger.info("MinIO storage initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize MinIO storage: {e}")
                if self.strategy == StorageStrategy.MINIO_ONLY:
                    raise StorageException(
                        message="Failed to initialize MinIO storage in MINIO_ONLY mode",
                        operation="init",
                        original_error=e
                    )
        
        # Initialize local storage if needed
        if self.strategy in [StorageStrategy.AUTO, StorageStrategy.LOCAL_ONLY]:
            try:
                self.local_storage = LocalStorage()
                logger.info("Local storage initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize local storage: {e}")
                if self.strategy == StorageStrategy.LOCAL_ONLY:
                    raise StorageException(
                        message="Failed to initialize local storage in LOCAL_ONLY mode",
                        operation="init",
                        original_error=e
                    )
    
    def _get_active_storage(self) -> BaseStorage:
        """
        Get the currently active storage instance based on strategy and health.
        
        Selection logic:
        - AUTO: Prefer MinIO if healthy, fallback to local
        - MINIO_ONLY: Use MinIO only
        - LOCAL_ONLY: Use local only
        
        Returns:
            Active storage instance
        
        Raises:
            StorageException: If no healthy storage is available
        """
        if self.strategy == StorageStrategy.AUTO:
            # Check MinIO first
            if self.minio_storage and self.health_monitor.is_minio_healthy(self.minio_storage):
                logger.debug("Using MinIO storage (AUTO mode, MinIO healthy)")
                return self.minio_storage
            
            # Fallback to local storage
            if self.local_storage and self.health_monitor.is_local_healthy(self.local_storage):
                logger.info("Falling back to local storage (AUTO mode, MinIO unavailable)")
                return self.local_storage
            
            # No healthy storage available
            raise StorageException(
                message="No healthy storage available",
                operation="get_active_storage"
            )
        
        elif self.strategy == StorageStrategy.MINIO_ONLY:
            if self.minio_storage is None:
                raise StorageException(
                    message="MinIO storage not initialized",
                    operation="get_active_storage"
                )
            
            if not self.health_monitor.is_minio_healthy(self.minio_storage):
                logger.warning("MinIO storage is unhealthy but MINIO_ONLY strategy is set")
            
            logger.debug("Using MinIO storage (MINIO_ONLY mode)")
            return self.minio_storage
        
        else:  # LOCAL_ONLY
            if self.local_storage is None:
                raise StorageException(
                    message="Local storage not initialized",
                    operation="get_active_storage"
                )
            
            if not self.health_monitor.is_local_healthy(self.local_storage):
                logger.warning("Local storage is unhealthy but LOCAL_ONLY strategy is set")
            
            logger.debug("Using local storage (LOCAL_ONLY mode)")
            return self.local_storage
    
    def upload_file(
        self,
        file_data: bytes,
        file_path: str,
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Upload a file using the active storage backend.
        
        Args:
            file_data: Binary content of the file
            file_path: Path where the file should be stored
            metadata: Optional metadata to store with the file
        
        Returns:
            Dictionary containing:
                - success: Boolean indicating if upload succeeded
                - url: URL where the file can be accessed (if successful)
                - storage_type: Type of storage used (if successful)
                - file_path: The file path
                - error: Error message (if failed)
        """
        try:
            storage = self._get_active_storage()
            url = storage.upload_file(file_data, file_path, metadata)
            
            result = {
                'success': True,
                'url': url,
                'storage_type': storage.get_storage_type(),
                'file_path': file_path
            }
            
            logger.info(
                f"File uploaded successfully: {file_path} "
                f"(storage: {storage.get_storage_type()})"
            )
            
            return result
            
        except StorageException as e:
            logger.error(f"File upload failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'file_path': file_path,
                'operation': 'upload'
            }
        except Exception as e:
            logger.exception(f"Unexpected error during file upload: {e}")
            return {
                'success': False,
                'error': f"Unexpected error: {str(e)}",
                'file_path': file_path,
                'operation': 'upload'
            }
    
    def delete_file(self, file_path: str) -> Dict[str, Any]:
        """
        Delete a file from all storage backends.
        
        Attempts to delete the file from all configured storage backends
        to ensure complete removal.
        
        Args:
            file_path: Path of the file to delete
        
        Returns:
            Dictionary containing:
                - success: Boolean indicating if deletion succeeded
                - deleted_from: List of storage types where file was deleted
                - errors: List of errors encountered (if any)
                - file_path: The file path
        """
        deleted_from = []
        errors = []
        
        # Try to delete from MinIO if available
        if self.minio_storage:
            try:
                if self.minio_storage.delete_file(file_path):
                    deleted_from.append('minio')
                    logger.info(f"File deleted from MinIO: {file_path}")
            except Exception as e:
                error_msg = f"MinIO deletion failed: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
        
        # Try to delete from local storage if available
        if self.local_storage:
            try:
                if self.local_storage.delete_file(file_path):
                    deleted_from.append('local')
                    logger.info(f"File deleted from local storage: {file_path}")
            except Exception as e:
                error_msg = f"Local storage deletion failed: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
        
        # Determine success
        success = len(deleted_from) > 0
        
        result = {
            'success': success,
            'deleted_from': deleted_from,
            'file_path': file_path
        }
        
        if errors:
            result['errors'] = errors
        
        if success:
            logger.info(f"File deletion completed: {file_path} (deleted from: {', '.join(deleted_from)})")
        else:
            logger.warning(f"File deletion failed: {file_path} (errors: {errors})")
        
        return result
    
    def get_file_url(self, file_path: str) -> str:
        """
        Get the URL for accessing a file.
        
        Uses the active storage backend to generate the URL.
        
        Args:
            file_path: Path of the file
        
        Returns:
            URL where the file can be accessed
        
        Raises:
            StorageException: If unable to generate URL
        """
        try:
            storage = self._get_active_storage()
            url = storage.get_file_url(file_path)
            logger.debug(f"Generated URL for {file_path}: {url}")
            return url
        except Exception as e:
            logger.error(f"Failed to get file URL for {file_path}: {e}")
            raise StorageException(
                message="Failed to get file URL",
                operation="get_url",
                file_path=file_path,
                original_error=e
            )
    
    def file_exists(self, file_path: str) -> bool:
        """
        Check if a file exists in any storage backend.
        
        Args:
            file_path: Path of the file to check
        
        Returns:
            True if file exists in any storage, False otherwise
        """
        # Check MinIO if available
        if self.minio_storage:
            try:
                if self.minio_storage.file_exists(file_path):
                    logger.debug(f"File exists in MinIO: {file_path}")
                    return True
            except Exception as e:
                logger.debug(f"Error checking MinIO for file existence: {e}")
        
        # Check local storage if available
        if self.local_storage:
            try:
                if self.local_storage.file_exists(file_path):
                    logger.debug(f"File exists in local storage: {file_path}")
                    return True
            except Exception as e:
                logger.debug(f"Error checking local storage for file existence: {e}")
        
        logger.debug(f"File does not exist in any storage: {file_path}")
        return False
    
    def get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a file from any storage backend.
        
        Checks all available storage backends and returns info from the first
        one that has the file.
        
        Args:
            file_path: Path of the file
        
        Returns:
            Dictionary with file information or None if file not found
        """
        # Try MinIO first if available
        if self.minio_storage:
            try:
                info = self.minio_storage.get_file_info(file_path)
                if info:
                    logger.debug(f"File info retrieved from MinIO: {file_path}")
                    return info
            except Exception as e:
                logger.debug(f"Error getting file info from MinIO: {e}")
        
        # Try local storage if available
        if self.local_storage:
            try:
                info = self.local_storage.get_file_info(file_path)
                if info:
                    logger.debug(f"File info retrieved from local storage: {file_path}")
                    return info
            except Exception as e:
                logger.debug(f"Error getting file info from local storage: {e}")
        
        logger.debug(f"File info not found in any storage: {file_path}")
        return None
    
    def _get_fallback_storage(self) -> Optional[BaseStorage]:
        """
        Get the fallback storage instance based on current strategy.
        
        Returns:
            Fallback storage instance or None if no fallback available
        """
        if self.strategy == StorageStrategy.AUTO:
            # In AUTO mode, local storage is the fallback
            if self.local_storage and self.health_monitor.is_local_healthy(self.local_storage):
                return self.local_storage
        
        # No fallback available for MINIO_ONLY or LOCAL_ONLY strategies
        return None
    
    def _normalize_file_urls(self, files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Normalize URLs in file information dictionaries.
        
        Ensures all URLs use forward slashes regardless of OS.
        
        Args:
            files: List of file information dictionaries
        
        Returns:
            List with normalized URLs
        """
        for file_info in files:
            if 'url' in file_info:
                # Replace backslashes with forward slashes
                file_info['url'] = file_info['url'].replace('\\', '/')
            if 'file_path' in file_info:
                # Normalize file paths too
                file_info['file_path'] = file_info['file_path'].replace('\\', '/')
        
        return files
    
    def list_files(self, prefix: str = "", limit: int = 100) -> List[Dict[str, Any]]:
        """
        List files with automatic fallback support.
        
        Attempts to list files from the primary storage (based on strategy).
        If that fails, automatically falls back to the secondary storage.
        
        Args:
            prefix: Optional prefix to filter files
            limit: Maximum number of files to return
        
        Returns:
            List of file information dictionaries with normalized URLs
        """
        # Try primary storage first
        try:
            storage = self._get_active_storage()
            files = storage.list_files(prefix, limit)
            
            # Normalize URLs in results
            files = self._normalize_file_urls(files)
            
            logger.info(
                f"Listed {len(files)} files with prefix '{prefix}' "
                f"from {storage.get_storage_type()}"
            )
            return files
            
        except Exception as primary_error:
            logger.warning(
                f"Primary storage list_files failed: {primary_error}. "
                f"Attempting fallback..."
            )
            
            # Try fallback storage
            try:
                fallback_storage = self._get_fallback_storage()
                if fallback_storage is None:
                    logger.error("No fallback storage available")
                    return []
                
                files = fallback_storage.list_files(prefix, limit)
                files = self._normalize_file_urls(files)
                
                logger.info(
                    f"Listed {len(files)} files with prefix '{prefix}' "
                    f"from fallback storage ({fallback_storage.get_storage_type()})"
                )
                return files
                
            except Exception as fallback_error:
                logger.error(
                    f"Fallback storage list_files also failed: {fallback_error}"
                )
                return []
    
    def get_health_status(self, force_check: bool = False) -> Dict[str, Any]:
        """
        Get health status for all storage backends.
        
        Args:
            force_check: If True, bypass cache and perform fresh health checks
        
        Returns:
            Dictionary containing health status information
        """
        status = self.health_monitor.get_health_status(
            minio_storage=self.minio_storage,
            local_storage=self.local_storage,
            force_check=force_check
        )
        
        # Add strategy information
        status['strategy'] = self.strategy.value
        status['active_storage'] = None
        
        # Determine active storage
        try:
            active = self._get_active_storage()
            status['active_storage'] = active.get_storage_type()
        except StorageException:
            status['active_storage'] = None
        
        return status
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage statistics from all available backends.
        
        Returns:
            Dictionary containing statistics for each storage backend
        """
        stats = {
            'strategy': self.strategy.value,
            'storages': {}
        }
        
        # Get MinIO stats if available
        if self.minio_storage:
            try:
                # MinIO doesn't have get_storage_stats, so we provide basic info
                stats['storages']['minio'] = {
                    'storage_type': 'minio',
                    'healthy': self.health_monitor.is_minio_healthy(self.minio_storage),
                    'endpoint': self.minio_storage.endpoint,
                    'bucket': self.minio_storage.bucket_name
                }
            except Exception as e:
                logger.error(f"Failed to get MinIO stats: {e}")
                stats['storages']['minio'] = {
                    'storage_type': 'minio',
                    'error': str(e)
                }
        
        # Get local storage stats if available
        if self.local_storage:
            try:
                stats['storages']['local'] = self.local_storage.get_storage_stats()
            except Exception as e:
                logger.error(f"Failed to get local storage stats: {e}")
                stats['storages']['local'] = {
                    'storage_type': 'local',
                    'error': str(e)
                }
        
        return stats
    
    def set_strategy(self, strategy: StorageStrategy):
        """
        Change the storage strategy.
        
        Args:
            strategy: New storage strategy to use
        
        Raises:
            StorageException: If the new strategy requires unavailable storage
        """
        old_strategy = self.strategy
        self.strategy = strategy
        
        logger.info(f"Storage strategy changed from {old_strategy.value} to {strategy.value}")
        
        # Verify that required storage is available
        try:
            self._get_active_storage()
        except StorageException as e:
            # Revert strategy change
            self.strategy = old_strategy
            logger.error(f"Failed to change strategy: {e}. Reverted to {old_strategy.value}")
            raise
