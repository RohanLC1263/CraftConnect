"""
System health and validation checks
"""
import os
import shutil
from pathlib import Path
from typing import Tuple

def check_disk_space(path: str = ".", min_mb: int = 100) -> Tuple[bool, str]:
    """
    Check if sufficient disk space is available.
    
    Args:
        path: Path to check (default: current directory)
        min_mb: Minimum required space in MB
        
    Returns:
        (is_sufficient, message)
    """
    try:
        stat = shutil.disk_usage(path)
        free_mb = stat.free / (1024 * 1024)
        
        if free_mb < min_mb:
            return False, f"Insufficient disk space: {free_mb:.0f}MB available, {min_mb}MB required"
        
        return True, f"Disk space OK: {free_mb:.0f}MB available"
    except Exception as e:
        return False, f"Failed to check disk space: {e}"


def validate_data_dir(data_dir: str) -> Tuple[bool, str]:
    """
    Validate DATA_DIR exists and is writable.
    
    Args:
        data_dir: Path to data directory
        
    Returns:
        (is_valid, message)
    """
    try:
        data_path = Path(data_dir)
        
        # Create if missing
        data_path.mkdir(parents=True, exist_ok=True)
        
        # Check writable with unique file to avoid concurrency locks
        import uuid
        test_file = data_path / f".write_test_{uuid.uuid4().hex}"
        try:
            test_file.write_text("test")
            test_file.unlink()
        except Exception as e:
            # Try to clean up if write succeeded but unlink failed (though unlikely to catch all)
            if test_file.exists():
                try: 
                    test_file.unlink() 
                except: 
                    pass
            return False, f"DATA_DIR not writable: {e}"
        
        return True, f"DATA_DIR validated: {data_dir}"
    except Exception as e:
        return False, f"Failed to validate DATA_DIR: {e}"
