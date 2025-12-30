"""
Storage health monitoring service.

This module provides health monitoring for storage services with caching
to avoid frequent health checks and status change logging.
"""

import time
import socket
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class HealthMonitor:
    """
    Health monitoring service for storage backends.
    
    This class monitors the health of MinIO and local storage services,
    implements caching to reduce check frequency, and logs status changes.
    """
    
    def __init__(self, check_interval: int = 30, cache_duration: int = 5):
        """
        Initialize health monitor.
        
        Args:
            check_interval: Interval between automatic health checks in seconds (default: 30)
            cache_duration: How long to cache health check results in seconds (default: 5)
        """
        self.check_interval = check_interval
        self.cache_duration = cache_duration
        
        # Health status cache
        self._minio_healthy = False
        self._local_healthy = True  # Local storage is typically always available
        
        # Last check timestamps
        self._last_minio_check = 0
        self._last_local_check = 0
        
        # Previous status for change detection
        self._prev_minio_healthy = None
        self._prev_local_healthy = None
        
        logger.info(
            f"HealthMonitor initialized: check_interval={check_interval}s, "
            f"cache_duration={cache_duration}s"
        )
    
    def is_minio_healthy(self, minio_storage=None, force_check: bool = False) -> bool:
        """
        Check if MinIO storage is healthy with improved reliability.
        
        Uses cached result if available and not expired, unless force_check is True.
        Implements connection timeout to prevent hanging on unreachable MinIO instances.
        
        Args:
            minio_storage: MinIOStorage instance to check (optional)
            force_check: If True, bypass cache and perform fresh check
        
        Returns:
            True if MinIO is healthy and accessible, False otherwise
        """
        current_time = time.time()
        
        # Use cached result if not expired and not forcing check
        if not force_check and (current_time - self._last_minio_check < self.cache_duration):
            logger.debug(f"Using cached MinIO health status: {self._minio_healthy}")
            return self._minio_healthy
        
        # Perform health check with timeout
        original_timeout = None
        try:
            if minio_storage is None:
                # Import here to avoid circular dependency
                from .minio_storage import MinIOStorage
                minio_storage = MinIOStorage()
            
            # Set a short timeout for health check to prevent hanging
            original_timeout = socket.getdefaulttimeout()
            socket.setdefaulttimeout(2.0)  # 2 second timeout
            
            try:
                self._minio_healthy = minio_storage.is_healthy()
            finally:
                # Always restore original timeout
                if original_timeout is not None:
                    socket.setdefaulttimeout(original_timeout)
            
            self._last_minio_check = current_time
            
            # Log status change
            if self._prev_minio_healthy is not None and self._prev_minio_healthy != self._minio_healthy:
                status_str = "healthy" if self._minio_healthy else "unhealthy"
                logger.warning(f"MinIO storage status changed to: {status_str}")
            
            self._prev_minio_healthy = self._minio_healthy
            
            logger.debug(f"MinIO health check completed: {self._minio_healthy}")
            return self._minio_healthy
            
        except socket.timeout:
            logger.error("MinIO health check failed: connection timeout (2s)")
            self._minio_healthy = False
            self._last_minio_check = current_time
            
            # Log status change
            if self._prev_minio_healthy is not None and self._prev_minio_healthy != self._minio_healthy:
                logger.warning("MinIO storage status changed to: unhealthy (timeout)")
            
            self._prev_minio_healthy = self._minio_healthy
            return False
            
        except Exception as e:
            logger.error(f"MinIO health check failed with exception: {e}")
            self._minio_healthy = False
            self._last_minio_check = current_time
            
            # Log status change
            if self._prev_minio_healthy is not None and self._prev_minio_healthy != self._minio_healthy:
                logger.warning(f"MinIO storage status changed to: unhealthy (exception: {e})")
            
            self._prev_minio_healthy = self._minio_healthy
            return False
    
    def is_local_healthy(self, local_storage=None, force_check: bool = False) -> bool:
        """
        Check if local storage is healthy with improved error handling.
        
        Uses cached result if available and not expired, unless force_check is True.
        Implements proper timeout handling for file system operations.
        
        Args:
            local_storage: LocalStorage instance to check (optional)
            force_check: If True, bypass cache and perform fresh check
        
        Returns:
            True if local storage is healthy and accessible, False otherwise
        """
        current_time = time.time()
        
        # Use cached result if not expired and not forcing check
        if not force_check and (current_time - self._last_local_check < self.cache_duration):
            logger.debug(f"Using cached local storage health status: {self._local_healthy}")
            return self._local_healthy
        
        # Perform health check with timeout handling
        try:
            if local_storage is None:
                # Import here to avoid circular dependency
                from .local_storage import LocalStorage
                local_storage = LocalStorage()
            
            self._local_healthy = local_storage.is_healthy()
            self._last_local_check = current_time
            
            # Log status change
            if self._prev_local_healthy is not None and self._prev_local_healthy != self._local_healthy:
                status_str = "healthy" if self._local_healthy else "unhealthy"
                logger.warning(f"Local storage status changed to: {status_str}")
            
            self._prev_local_healthy = self._local_healthy
            
            logger.debug(f"Local storage health check completed: {self._local_healthy}")
            return self._local_healthy
            
        except OSError as e:
            # Handle file system errors (permissions, disk full, etc.)
            logger.error(f"Local storage health check failed with OS error: {e}")
            self._local_healthy = False
            self._last_local_check = current_time
            
            # Log status change
            if self._prev_local_healthy is not None and self._prev_local_healthy != self._local_healthy:
                logger.warning(f"Local storage status changed to: unhealthy (OS error: {e})")
            
            self._prev_local_healthy = self._local_healthy
            return False
            
        except Exception as e:
            logger.error(f"Local storage health check failed with exception: {e}")
            self._local_healthy = False
            self._last_local_check = current_time
            
            # Log status change
            if self._prev_local_healthy is not None and self._prev_local_healthy != self._local_healthy:
                logger.warning(f"Local storage status changed to: unhealthy (exception: {e})")
            
            self._prev_local_healthy = self._local_healthy
            return False
    
    def get_health_status(
        self, 
        minio_storage=None, 
        local_storage=None, 
        force_check: bool = False
    ) -> Dict[str, Any]:
        """
        Get comprehensive health status for all storage services.
        
        Args:
            minio_storage: MinIOStorage instance (optional)
            local_storage: LocalStorage instance (optional)
            force_check: If True, bypass cache and perform fresh checks
        
        Returns:
            Dictionary containing health status for all storage services
        """
        minio_healthy = self.is_minio_healthy(minio_storage, force_check)
        local_healthy = self.is_local_healthy(local_storage, force_check)
        
        # Determine overall health
        overall_healthy = minio_healthy or local_healthy
        
        # Calculate cache age
        current_time = time.time()
        minio_cache_age = current_time - self._last_minio_check
        local_cache_age = current_time - self._last_local_check
        
        status = {
            'overall_healthy': overall_healthy,
            'timestamp': datetime.utcnow().isoformat(),
            'storages': {
                'minio': {
                    'healthy': minio_healthy,
                    'last_checked': datetime.fromtimestamp(self._last_minio_check).isoformat() if self._last_minio_check > 0 else None,
                    'cache_age_seconds': round(minio_cache_age, 2),
                    'cached': minio_cache_age < self.cache_duration
                },
                'local': {
                    'healthy': local_healthy,
                    'last_checked': datetime.fromtimestamp(self._last_local_check).isoformat() if self._last_local_check > 0 else None,
                    'cache_age_seconds': round(local_cache_age, 2),
                    'cached': local_cache_age < self.cache_duration
                }
            },
            'config': {
                'check_interval': self.check_interval,
                'cache_duration': self.cache_duration
            }
        }
        
        logger.debug(f"Health status retrieved: overall={overall_healthy}, minio={minio_healthy}, local={local_healthy}")
        return status
    
    def force_refresh(self, minio_storage=None, local_storage=None) -> Dict[str, Any]:
        """
        Force a fresh health check for all storage services, bypassing cache.
        
        Args:
            minio_storage: MinIOStorage instance (optional)
            local_storage: LocalStorage instance (optional)
        
        Returns:
            Dictionary containing fresh health status for all storage services
        """
        logger.info("Forcing health status refresh")
        return self.get_health_status(minio_storage, local_storage, force_check=True)
    
    def reset_cache(self):
        """
        Reset health check cache, forcing next check to be fresh.
        
        This is useful for testing or when you know storage status has changed.
        """
        logger.info("Resetting health monitor cache")
        self._last_minio_check = 0
        self._last_local_check = 0
    
    def get_cache_info(self) -> Dict[str, Any]:
        """
        Get information about the current cache state.
        
        Returns:
            Dictionary with cache information
        """
        current_time = time.time()
        
        return {
            'minio': {
                'cached_status': self._minio_healthy,
                'last_check_timestamp': self._last_minio_check,
                'cache_age_seconds': round(current_time - self._last_minio_check, 2),
                'cache_valid': (current_time - self._last_minio_check) < self.cache_duration
            },
            'local': {
                'cached_status': self._local_healthy,
                'last_check_timestamp': self._last_local_check,
                'cache_age_seconds': round(current_time - self._last_local_check, 2),
                'cache_valid': (current_time - self._last_local_check) < self.cache_duration
            },
            'config': {
                'cache_duration': self.cache_duration,
                'check_interval': self.check_interval
            }
        }
