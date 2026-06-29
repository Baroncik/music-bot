def format_duration(seconds: int) -> str:
    """Formats duration in seconds to HH:MM:SS or MM:SS format."""
    if not seconds or seconds < 0:
        return "00:00"
    
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"
