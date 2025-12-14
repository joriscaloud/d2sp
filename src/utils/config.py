import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv


class Config:
    
    def __init__(self):
        env_path = Path.cwd() / ".env"
        if env_path.exists():
            load_dotenv(env_path)
    
    @property
    def discogs_consumer_key(self) -> str:
        return os.getenv("DISCOGS_CONSUMER_KEY", "")
    
    @property
    def discogs_consumer_secret(self) -> str:
        return os.getenv("DISCOGS_CONSUMER_SECRET", "")
    
    @property
    def discogs_user_token(self) -> str:
        return os.getenv("DISCOGS_USER_TOKEN", "")
    
    @property
    def discogs_username(self) -> str:
        return os.getenv("DISCOGS_USERNAME", "")
    
    @property
    def spotify_client_id(self) -> str:
        return os.getenv("SPOTIFY_CLIENT_ID", "")
    
    @property
    def spotify_client_secret(self) -> str:
        return os.getenv("SPOTIFY_CLIENT_SECRET", "")
    
    @property
    def spotify_redirect_uri(self) -> str:
        return os.getenv("SPOTIFY_REDIRECT_URI", "http://localhost:8888/callback")
    
    @property
    def spotify_user_id(self) -> str:
        return os.getenv("SPOTIFY_USER_ID", "")
    
    @property
    def min_tracks_per_album(self) -> int:
        return int(os.getenv("MIN_TRACKS_PER_ALBUM", "1"))
    
    @property
    def max_tracks_per_album(self) -> int:
        return int(os.getenv("MAX_TRACKS_PER_ALBUM", "2"))
    
    @property
    def popularity_threshold(self) -> int:
        return int(os.getenv("POPULARITY_THRESHOLD", "40"))
    
    @property
    def cache_duration_days(self) -> int:
        return int(os.getenv("CACHE_DURATION_DAYS", "30"))
    
    @property
    def cache_dir(self) -> Path:
        cache_path = Path.home() / ".cache" / "discogs-sync"
        cache_path.mkdir(parents=True, exist_ok=True)
        return cache_path
    
    @property
    def openai_api_key(self) -> str:
        return os.getenv("OPENAI_API_KEY", "")
    
    def validate(self) -> bool:
        required = [
            (self.discogs_consumer_key, "DISCOGS_CONSUMER_KEY"),
            (self.discogs_consumer_secret, "DISCOGS_CONSUMER_SECRET"),
            (self.discogs_user_token, "DISCOGS_USER_TOKEN"),
            (self.discogs_username, "DISCOGS_USERNAME"),
            (self.spotify_client_id, "SPOTIFY_CLIENT_ID"),
            (self.spotify_client_secret, "SPOTIFY_CLIENT_SECRET"),
            (self.spotify_user_id, "SPOTIFY_USER_ID"),
            (self.openai_api_key, "OPENAI_API_KEY"),
        ]
        
        missing = [name for value, name in required if not value]
        
        if missing:
            from .logger import logger
            logger.error(f"Missing required configuration: {', '.join(missing)}")
            return False
        
        return True


config = Config()
