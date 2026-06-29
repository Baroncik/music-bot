import os
import time
import logging
from pathlib import Path
from config import settings

logger = logging.getLogger(__name__)

class FileManagerService:
    async def cleanup(self, max_age_hours: int = 48) -> int:
        count = 0
        now = time.time()
        max_age_seconds = max_age_hours * 3600
        
        # Ensure directories are scanned
        directories = [settings.DOWNLOADS_DIR, settings.CACHE_DIR]
        for dir_path in directories:
            path = Path(dir_path)
            if not path.exists():
                continue
            for item in path.iterdir():
                if item.is_file():
                    # Check file last modification time
                    file_stat = item.stat()
                    age = now - file_stat.st_mtime
                    if age > max_age_seconds:
                        try:
                            item.unlink()
                            count += 1
                            logger.info(f"Cleaned up expired cache file: {item.name}")
                        except Exception as e:
                            logger.error(f"Failed to delete {item.name}: {e}")
        return count

    def get_cache_size(self) -> dict:
        """Returns the size and file count in the downloads and cache directories."""
        stats = {
            "downloads_size_mb": 0.0,
            "downloads_count": 0,
            "cache_size_mb": 0.0,
            "cache_count": 0,
        }
        
        # Scan downloads
        dl_path = Path(settings.DOWNLOADS_DIR)
        if dl_path.exists():
            for item in dl_path.iterdir():
                if item.is_file():
                    stats["downloads_count"] += 1
                    stats["downloads_size_mb"] += item.stat().st_size / (1024 * 1024)
                    
        # Scan cache
        c_path = Path(settings.CACHE_DIR)
        if c_path.exists():
            for item in c_path.iterdir():
                if item.is_file():
                    stats["cache_count"] += 1
                    stats["cache_size_mb"] += item.stat().st_size / (1024 * 1024)
                    
        return stats
