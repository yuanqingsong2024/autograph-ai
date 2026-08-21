"""
Storage service exceptions.

This module defines custom exceptions for storage operations.
"""


class StorageException(Exception):
    """Base exception for storage operations."""
    
    def __init__(self, message: str, operation: str = None, file_path: str = None, original_error: Exception = None):
        """
        Initialize storage exception.
        
        Args:
            message: Error message describing what went wrong
            operation: The storage operation that failed (e.g., 'upload', 'delete', 'get_url')
            file_path: The file path involved in the operation
            original_error: The original exception that caused this error
        """
        self.message = message
        self.operation = operation
        self.file_path = file_path
        self.original_error = original_error
        
        # Build detailed error message
        error_parts = [message]
        if operation:
            error_parts.append(f"Operation: {operation}")
        if file_path:
            error_parts.append(f"File: {file_path}")
        if original_error:
            error_parts.append(f"Cause: {str(original_error)}")
        
        super().__init__(" | ".join(error_parts))
    
    def to_dict(self):
        """Convert exception to dictionary for API responses."""
        return {
            'error': self.message,
            'operation': self.operation,
            'file_path': self.file_path,
            'cause': str(self.original_error) if self.original_error else None
        }


class StorageConnectionError(StorageException):
    """Exception raised when unable to connect to storage service."""
    pass


class StorageFileNotFoundError(StorageException):
    """Exception raised when a file is not found in storage."""
    pass


class StoragePermissionError(StorageException):
    """Exception raised when there are permission issues with storage."""
    pass


class StorageUploadError(StorageException):
    """Exception raised when file upload fails."""
    pass


class StorageDeleteError(StorageException):
    """Exception raised when file deletion fails."""
    pass
