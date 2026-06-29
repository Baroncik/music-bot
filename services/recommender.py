from core.database import db

class RecommenderService:
    async def get_recommendations(self, user_id: int, limit: int = 5):
        # 1. Fetch favorite genres from user history
        rows = await db.fetch_all(
            """SELECT s.genre, COUNT(*) as cnt
               FROM history h 
               JOIN songs s ON h.song_id = s.id
               WHERE h.user_id = ? AND s.genre IS NOT NULL AND s.genre != ''
               GROUP BY s.genre 
               ORDER BY cnt DESC 
               LIMIT 3""",
            (user_id,)
        )
        top_genres = [r["genre"] for r in rows]

        recs = []
        if top_genres:
            # 2. Find unplayed songs in those genres
            placeholders = ",".join("?" * len(top_genres))
            query = f"""SELECT s.* FROM songs s
                        WHERE s.genre IN ({placeholders})
                          AND s.id NOT IN (
                              SELECT song_id FROM history WHERE user_id = ?
                          )
                        ORDER BY s.play_count DESC 
                        LIMIT ?"""
            recs = await db.fetch_all(query, (*top_genres, user_id, limit))

        # 3. Fallback/Cold Start: Top popular songs not yet listened to by this user
        if len(recs) < limit:
            needed = limit - len(recs)
            exclude_ids = [r["id"] for r in recs]
            
            # Sub-query for songs already listened to
            history_query = "SELECT song_id FROM history WHERE user_id = ?"
            params = [user_id]
            
            exclude_clause = ""
            if exclude_ids:
                placeholders_exclude = ",".join("?" * len(exclude_ids))
                exclude_clause = f"AND s.id NOT IN ({placeholders_exclude})"
                params = exclude_ids + params
                
            query = f"""SELECT s.* FROM songs s
                        WHERE s.id NOT IN ({history_query})
                        {exclude_clause}
                        ORDER BY s.play_count DESC, s.id DESC
                        LIMIT ?"""
            params.append(needed)
            
            fallback_songs = await db.fetch_all(query, tuple(params))
            recs.extend(fallback_songs)

        # 4. Ultimate fallback: if database is tiny, just return the top songs regardless of history
        if len(recs) < limit:
            needed = limit - len(recs)
            exclude_ids = [r["id"] for r in recs]
            exclude_clause = ""
            params = []
            if exclude_ids:
                placeholders_exclude = ",".join("?" * len(exclude_ids))
                exclude_clause = f"WHERE id NOT IN ({placeholders_exclude})"
                params = exclude_ids
                
            query = f"SELECT * FROM songs {exclude_clause} ORDER BY play_count DESC LIMIT ?"
            params.append(needed)
            additional = await db.fetch_all(query, tuple(params))
            recs.extend(additional)

        return recs
