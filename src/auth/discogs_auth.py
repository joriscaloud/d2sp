import discogs_client
from ..utils.config import config
from ..utils.logger import logger


def get_discogs_client() -> discogs_client.Client:
    """
    Get authenticated Discogs client.
    
    Returns:
        Authenticated Discogs client
        
    Raises:
        ValueError: If authentication credentials are missing
    """
    if not config.discogs_user_token:
        raise ValueError("DISCOGS_USER_TOKEN is required in .env file")
    
    client = discogs_client.Client(
        'DiscogsSpotifySync/1.0',
        user_token=config.discogs_user_token
    )
    
    try:
        identity = client.identity()
        logger.info(f"Authenticated as Discogs user: {identity.username}")
        return client
    except Exception as e:
        logger.error(f"Failed to authenticate with Discogs: {e}")
        raise

