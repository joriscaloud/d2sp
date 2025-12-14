import spotipy
from spotipy.oauth2 import SpotifyOAuth
from ..utils.config import config
from ..utils.logger import logger


def get_spotify_client() -> spotipy.Spotify:
    if not config.spotify_client_id or not config.spotify_client_secret:
        raise ValueError("SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET are required in .env file")
    
    scope = "playlist-modify-public playlist-modify-private user-library-read"
    
    auth_manager = SpotifyOAuth(
        client_id=config.spotify_client_id,
        client_secret=config.spotify_client_secret,
        redirect_uri=config.spotify_redirect_uri,
        scope=scope,
        cache_path=".cache"
    )
    
    try:
        spotify = spotipy.Spotify(auth_manager=auth_manager)
        user = spotify.current_user()
        logger.info(f"Authenticated as Spotify user: {user['display_name']} ({user['id']})")
        return spotify
    except Exception as e:
        logger.error(f"Failed to authenticate with Spotify: {e}")
        raise
