import asyncio
import os
import logging
from pathlib import Path
import yt_dlp
from config import settings

logger = logging.getLogger(__name__)

class DownloaderService:
    QUALITY_MAP = {
        "low": {
            "format": "worstaudio/worst",
            "preferredquality": "64"
        },
        "medium": {
            "format": "bestaudio[abr<=128]/bestaudio",
            "preferredquality": "128"
        },
        "high": {
            "format": "bestaudio/best",
            "preferredquality": "256"
        },
    }

    async def download_audio(self, youtube_id: str, quality: str = "high", preset: str = "normal") -> Path:
        out_dir = Path(settings.DOWNLOADS_DIR)
        out_dir.mkdir(parents=True, exist_ok=True)
        
        preset = preset.lower() if preset else "normal"
        # Cache per youtube_id + preset combination
        final_mp3_path = out_dir / f"{youtube_id}_{preset}.mp3"
        if final_mp3_path.exists():
            return final_mp3_path  # Cache: do not download again

        q_config = self.QUALITY_MAP.get(quality, self.QUALITY_MAP["high"])
        
        # Load equalizer arguments from utils.audio_tools
        from utils.audio_tools import get_ffmpeg_args
        postprocessor_args = get_ffmpeg_args(preset)
        
        # Temp file format template for yt-dlp
        opts = {
            "format": q_config["format"],
            "outtmpl": str(out_dir / f"{youtube_id}_{preset}.%(ext)s"),
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": q_config["preferredquality"],
            }],
            "quiet": True,
            "no_warnings": True,
        }
        
        if postprocessor_args:
            opts["postprocessor_args"] = postprocessor_args
            
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self._run_ydl, opts, youtube_id)
        
        if final_mp3_path.exists():
            return final_mp3_path
        else:
            raise FileNotFoundError(f"Audio file conversion failed: {final_mp3_path} does not exist.")

    def _run_ydl(self, opts, youtube_id):
        url = f"https://www.youtube.com/watch?v={youtube_id}"
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
