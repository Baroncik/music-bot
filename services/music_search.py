import asyncio
import yt_dlp
from dataclasses import dataclass
from typing import List

@dataclass
class SearchResult:
    title: str
    artist: str
    duration: int
    youtube_id: str
    thumbnail: str

class MusicSearchService:
    YDL_OPTS = {
        "quiet": True,
        "extract_flat": True,
        "noplaylist": True,
        "no_warnings": True,
        "skip_download": True,
    }

    async def search(self, query: str, limit: int = 10) -> List[SearchResult]:
        loop = asyncio.get_event_loop()
        info = await loop.run_in_executor(None, self._run_search, query, limit)
        
        results = []
        for e in info.get("entries", []):
            if not e:
                continue
            results.append(
                SearchResult(
                    title=e.get("title", "Noma'lum"),
                    artist=e.get("uploader", e.get("channel", "Noma'lum")),
                    duration=int(e.get("duration") or 0),
                    youtube_id=e.get("id", ""),
                    thumbnail=e.get("thumbnail", ""),
                )
            )
        return results

    def _run_search(self, query: str, limit: int) -> dict:
        opts = dict(self.YDL_OPTS)
        
        with yt_dlp.YoutubeDL(opts) as ydl:
            # We prefix query with ytsearch to explicitly trigger YouTube search
            info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
            return info
