import aiosqlite
import os
from pathlib import Path
from config import settings

class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn = None

    async def connect(self):
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        await self._conn.execute("PRAGMA foreign_keys = ON;")
        self._conn.row_factory = aiosqlite.Row

    async def close(self):
        if self._conn:
            await self._conn.close()
            self._conn = None

    async def execute(self, query: str, params: tuple = ()):
        if not self._conn:
            await self.connect()
        async with self._conn.execute(query, params) as cursor:
            await self._conn.commit()
            return cursor.lastrowid

    async def fetch_all(self, query: str, params: tuple = ()):
        if not self._conn:
            await self.connect()
        async with self._conn.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def fetch_one(self, query: str, params: tuple = ()):
        if not self._conn:
            await self.connect()
        async with self._conn.execute(query, params) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

db = Database(settings.DB_PATH)

async def init_db():
    await db.connect()
    
    # Create tables
    await db.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id         INTEGER UNIQUE NOT NULL,
        username      TEXT,
        full_name     TEXT,
        lang          TEXT DEFAULT 'uz',
        premium       INTEGER DEFAULT 0,
        download_count INTEGER DEFAULT 0,
        joined_at     TEXT DEFAULT (datetime('now', 'localtime')),
        last_active   TEXT DEFAULT (datetime('now', 'localtime')),
        is_banned     INTEGER DEFAULT 0,
        daily_limit   INTEGER DEFAULT 20
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS songs (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        title         TEXT NOT NULL,
        artist        TEXT,
        duration      INTEGER,        -- in seconds
        file_id       TEXT,           -- Telegram file_id (cache)
        youtube_id    TEXT UNIQUE,
        thumbnail_url TEXT,
        genre         TEXT,
        language      TEXT,
        play_count    INTEGER DEFAULT 0,
        added_at      TEXT DEFAULT (datetime('now', 'localtime'))
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id   INTEGER REFERENCES users(id) ON DELETE CASCADE,
        song_id   INTEGER REFERENCES songs(id) ON DELETE CASCADE,
        played_at TEXT DEFAULT (datetime('now', 'localtime')),
        source    TEXT                -- 'search', 'playlist', 'recommendation'
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS favorites (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id   INTEGER REFERENCES users(id) ON DELETE CASCADE,
        song_id   INTEGER REFERENCES songs(id) ON DELETE CASCADE,
        added_at  TEXT DEFAULT (datetime('now', 'localtime')),
        UNIQUE(user_id, song_id)
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS playlists (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
        name        TEXT NOT NULL,
        description TEXT,
        is_public   INTEGER DEFAULT 0,
        cover_url   TEXT,
        created_at  TEXT DEFAULT (datetime('now', 'localtime')),
        updated_at  TEXT DEFAULT (datetime('now', 'localtime'))
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS playlist_songs (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        playlist_id INTEGER REFERENCES playlists(id) ON DELETE CASCADE,
        song_id     INTEGER REFERENCES songs(id) ON DELETE CASCADE,
        position    INTEGER,
        added_at    TEXT DEFAULT (datetime('now', 'localtime'))
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS lyrics (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        song_id    INTEGER REFERENCES songs(id) ON DELETE CASCADE,
        lyrics     TEXT NOT NULL,
        source     TEXT,
        fetched_at TEXT DEFAULT (datetime('now', 'localtime'))
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS shares (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
        song_id     INTEGER REFERENCES songs(id) ON DELETE CASCADE,
        share_code  TEXT UNIQUE,
        clicks      INTEGER DEFAULT 0,
        created_at  TEXT DEFAULT (datetime('now', 'localtime'))
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS user_settings (
        user_id     INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        quality     TEXT DEFAULT 'high',     -- 'low'|'medium'|'high'
        notify_new  INTEGER DEFAULT 1,
        auto_lyrics INTEGER DEFAULT 0,
        dark_mode   INTEGER DEFAULT 0,
        eq_preset   TEXT DEFAULT 'normal'    -- 'bass'|'vocal'|'rock'|'normal'
    );
    """)

    await db.execute("""
    CREATE TABLE IF NOT EXISTS broadcasts (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        text       TEXT,
        sent_count INTEGER DEFAULT 0,
        created_at TEXT DEFAULT (datetime('now', 'localtime'))
    );
    """)

    # Create Indexes
    await db.execute("CREATE INDEX IF NOT EXISTS idx_history_user ON history(user_id);")
    await db.execute("CREATE INDEX IF NOT EXISTS idx_history_song ON history(song_id);")
    await db.execute("CREATE INDEX IF NOT EXISTS idx_favorites_user ON favorites(user_id);")
    await db.execute("CREATE INDEX IF NOT EXISTS idx_songs_youtube ON songs(youtube_id);")
    await db.execute("CREATE INDEX IF NOT EXISTS idx_pl_user ON playlists(user_id);")
