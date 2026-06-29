import asyncio
import logging
import aiohttp
import urllib.parse
from bs4 import BeautifulSoup
from config import settings
from core.database import db

logger = logging.getLogger(__name__)

class LyricsService:
    async def get_lyrics(self, song_id: int, song_title: str, artist: str = "") -> str:
        # 1. Check cache in database
        cached = await db.fetch_one("SELECT lyrics FROM lyrics WHERE song_id = ?", (song_id,))
        if cached:
            return cached["lyrics"]

        # 2. Try fetching from Genius
        lyrics_text = None
        source = None
        
        if settings.GENIUS_API_KEY:
            lyrics_text = await self._fetch_genius_api(song_title, artist)
            if lyrics_text:
                source = "genius_api"

        if not lyrics_text:
            # Fallback to direct scraping of genius page
            lyrics_text = await self._scrap_genius(song_title, artist)
            if lyrics_text:
                source = "genius_scraper"

        if not lyrics_text:
            return ""

        # Cleanup formatting (Genius often appends weird headers/footers)
        lyrics_text = self._clean_lyrics(lyrics_text)

        # 3. Cache in DB
        await db.execute(
            "INSERT INTO lyrics (song_id, lyrics, source) VALUES (?, ?, ?)",
            (song_id, lyrics_text, source)
        )
        return lyrics_text

    async def _fetch_genius_api(self, song_title: str, artist: str) -> str:
        try:
            import lyricsgenius
            genius = lyricsgenius.Genius(settings.GENIUS_API_KEY, verbose=False, remove_section_headers=True)
            loop = asyncio.get_event_loop()
            query = f"{song_title} {artist}".strip()
            song = await loop.run_in_executor(None, genius.search_song, query)
            if song:
                return song.lyrics
        except Exception as e:
            logger.error(f"Error fetching from Genius API: {e}")
        return None

    async def _scrap_genius(self, song_title: str, artist: str) -> str:
        try:
            query = f"{song_title} {artist}".strip()
            # If no API key, use public search endpoint
            search_url = f"https://genius.com/api/search/multi?q={urllib.parse.quote(query)}"

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100.0.0.0 Safari/537.36"
            }
            if settings.GENIUS_API_KEY:
                headers["Authorization"] = f"Bearer {settings.GENIUS_API_KEY}"
                search_url = f"https://api.genius.com/search?q={urllib.parse.quote(query)}"

            async with aiohttp.ClientSession() as session:
                async with session.get(search_url, headers=headers) as resp:
                    if resp.status != 200:
                        return None
                    data = await resp.json()
                    
                hits = data.get("response", {}).get("hits", [])
                if not hits:
                    sections = data.get("response", {}).get("sections", [])
                    for sec in sections:
                        if sec.get("type") == "song":
                            hits = sec.get("hits", [])
                            break
                            
                if not hits:
                    return None
                
                song_url = None
                for hit in hits:
                    result = hit.get("result", hit)
                    if result.get("url"):
                        song_url = result.get("url")
                        break
                
                if not song_url:
                    return None
                
                async with session.get(song_url, headers=headers) as resp:
                    if resp.status != 200:
                        return None
                    html = await resp.text()
                
                soup = BeautifulSoup(html, "html.parser")
                
                # Scrap using modern container selectors
                containers = soup.select("[class^=Lyrics__Container]")
                if containers:
                    parts = []
                    for c in containers:
                        # Replace br tags with newlines to keep formatting
                        for br in c.find_all("br"):
                            br.replace_with("\n")
                        parts.append(c.get_text())
                    text = "\n".join(parts)
                    return text.strip()
                
                # Fallback to old format
                old_div = soup.find(class_="lyrics")
                if old_div:
                    return old_div.get_text().strip()
                
        except Exception as e:
            logger.error(f"Error scraping lyrics: {e}")
        return None

    def _clean_lyrics(self, text: str) -> str:
        """Cleans up text headers, footers and artifacts from genius scraping."""
        if not text:
            return ""
        
        # Remove Genius metadata like "10 Contributors..." at the start
        lines = text.split("\n")
        if lines and "Contributor" in lines[0]:
            lines = lines[1:]
        
        cleaned = "\n".join(lines).strip()
        
        # Remove trailing "Embed" word which Genius puts at the end
        if cleaned.endswith("Embed"):
            cleaned = cleaned[:-5].strip()
        # Remove ending numbers that genius adds before Embed (e.g. "85Embed")
        while cleaned and cleaned[-1].isdigit():
            cleaned = cleaned[:-1].strip()
        if cleaned.endswith("Embed"):
            cleaned = cleaned[:-5].strip()
            
        return cleaned
