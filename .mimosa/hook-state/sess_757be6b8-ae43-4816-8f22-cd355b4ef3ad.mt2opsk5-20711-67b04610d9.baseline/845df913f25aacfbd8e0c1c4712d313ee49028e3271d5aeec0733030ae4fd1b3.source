"""
Base storage interface.

This module defines the abstract base class for all storage implementations.
All storage backends (MinIO, Local, etc.) must implement this interface.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List


class BaseStorage(ABC):
    """
    Abstract base class for storage services.
    
    This class defines the interface that all storage implementations must follow.
    It provides a unified API for file operations regardless of the underlying storage backend.
    """
    
    @abstractmethod
    def upload_file(self, file_data: bytes, file_path: str, metadata: Dict[str, Any] = None) -> str:
        """
        Upload a file to storage.
        
        Args:
            file_data: The binary content of the file to upload
            file_path: The path where the file should be stored (e.g., 'avatars/user_123.jpg')
            metadata: Optional metadata to store with the file (e.g., content_type, user_id)
        
        Returns:
            The URL where the file can be accessed
        
        Raises:
            StorageException: If the upload fails
        """
        pass
    
    @abstractmethod
    def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from storage.
        
        Args:
            file_path: The path of the file to delete
        
        Returns:
            True if the file was deleted successfully, False otherwise
        
        Raises:
            StorageException: If the deletion fails
        """
        pass
    
    @abstractmethod
    def get_file_url(self, file_path: str) -> str:
        """
        Get the URL to access a file.
        
        Args:
            file_path: The path of the file
        
        Returns:
            The URL where the file can be accessed
        
        Raises:
            StorageException: If unable to generate URL
        """
        pass
    
    @abstractmethod
    def file_exists(self, file_path: str) -> bool:
        """
        Check if a file exists in storage.
        
        Args:
            file_path: The path of the file to check
        
        Returns:
            True if the file exists, False otherwise
        """
        pass
    
    @abstractmethod
    def get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a file.
        
        Args:
            file_path: The path of the file
        
        Returns:
            A dictionary containing file information (size, modified_time, metadata, etc.)
            or None if the file doesn't exist
        
        Raises:
            StorageException: If unable to retrieve file information
        """
        pass
    
    @abstractmethod
    def list_files(self, prefix: str = "", limit: int = 100) -> List[Dict[str, Any]]:
        """
        List files in storage with optional prefix filter.
        
        Args:
            prefix: Optional prefix to filter files (e.g., 'avatars/')
            limit: Maximum number of files to return
        
        Returns:
            A list of dictionaries containing file information
        
        Raises:
            StorageException: If unable to list files
        """
        pass
    
    @abstractmethod
    def is_healthy(self) -> bool:
        """
        Check if the storage service is healthy and accessible.
        
        Returns:
            True if the storage is healthy, False otherwise
        """
        pass
    
    def get_storage_type(self) -> str:
        """
        Get the type identifier for this storage implementation.
        
        Returns:
            A string identifier for the storage type (e.g., 'minio', 'local')
        """
        # Default implementation extracts type from class name
        # e.g., 'MinIOStorage' -> 'minio', 'LocalStorage' -> 'local'
        class_name = self.__class__.__name__
        return class_name.lower().replace('storage', '')
    
    def normalize_path(self, file_path: str) -> str:
        """
        Normalize a file path by removing leading slashes and extra separators.
        
        Args:
            file_path: The file path to normalize
        
        Returns:
            The normalized file path
        """
        # Remove leading slashes
        normalized = file_path.lstrip('/')
        
        # Replace multiple slashes with single slash
        while '//' in normalized:
            normalized = normalized.replace('//', '/')
        
        return normalized
