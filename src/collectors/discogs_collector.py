import time
from typing import List
import discogs_client
from ..models.data_models import DiscogsRelease
from ..utils.logger import logger
from ..utils.cache import cache


class DiscogsCollector:
    """Collects data from Discogs collection and wantlist."""
    
    def __init__(self, client: discogs_client.Client, username: str):
        """
        Initialize Discogs collector.
        
        Args:
            client: Authenticated Discogs client
            username: Discogs username
        """
        self.client = client
        self.username = username
        self.user = client.user(username)
    
    def fetch_collection(self) -> List[DiscogsRelease]:
        """
        Fetch all releases from user's collection.
        
        Returns:
            List of DiscogsRelease objects
        """
        cache_key = f"discogs_collection_{self.username}"
        cached = cache.get(cache_key, max_age_days=1)
        
        if cached:
            logger.info(f"Using cached collection data ({len(cached)} releases)")
            return cached
        
        logger.info("Fetching collection from Discogs...")
        releases = []
        
        try:
            collection_items = self.user.collection_folders[0].releases
            
            for idx, item in enumerate(collection_items, 1):
                try:
                    release = self._parse_release(item.release, is_wantlist=False)
                    releases.append(release)
                    
                    if idx % 10 == 0:
                        logger.info(f"Processed {idx} collection items...")
                    
                    time.sleep(1.1)
                
                except Exception as e:
                    logger.warning(f"Error processing collection item: {e}")
                    continue
            
            logger.info(f"Fetched {len(releases)} releases from collection")
            cache.set(cache_key, releases)
            
        except Exception as e:
            logger.error(f"Error fetching collection: {e}")
            raise
        
        return releases
    
    def fetch_wantlist(self) -> List[DiscogsRelease]:
        """
        Fetch all releases from user's wantlist.
        
        Returns:
            List of DiscogsRelease objects
        """
        cache_key = f"discogs_wantlist_{self.username}"
        cached = cache.get(cache_key, max_age_days=1) 
        
        if cached:
            logger.info(f"Using cached wantlist data ({len(cached)} releases)")
            return cached
        
        logger.info("Fetching wantlist from Discogs...")
        releases = []
        
        try:
            wantlist_items = self.user.wantlist
            
            for idx, item in enumerate(wantlist_items, 1):
                try:
                    release = self._parse_release(item.release, is_wantlist=True)
                    releases.append(release)
                    
                    if idx % 10 == 0:
                        logger.info(f"Processed {idx} wantlist items...")
                    
                    time.sleep(1.1)
                
                except Exception as e:
                    logger.warning(f"Error processing wantlist item: {e}")
                    continue
            
            logger.info(f"Fetched {len(releases)} releases from wantlist")
            cache.set(cache_key, releases)
            
        except Exception as e:
            logger.error(f"Error fetching wantlist: {e}")
            raise
        
        return releases
    
    def fetch_all(self, include_wantlist: bool = True) -> List[DiscogsRelease]:
        """
        Fetch all releases from collection and optionally wantlist.
        
        Args:
            include_wantlist: Whether to include wantlist items
            
        Returns:
            Combined list of DiscogsRelease objects
        """
        releases = self.fetch_collection()
        
        if include_wantlist:
            wantlist = self.fetch_wantlist()
            releases.extend(wantlist)
        
        logger.info(f"Total releases fetched: {len(releases)}")
        return releases
    
    def _parse_release(self, release, is_wantlist: bool = False) -> DiscogsRelease:
        """
        Parse Discogs release object into DiscogsRelease model.
        
        Args:
            release: Discogs release object
            is_wantlist: Whether this is from wantlist
            
        Returns:
            DiscogsRelease object
        """
        # Extract artist names
        artists = [artist.name for artist in release.artists]
        
        # Extract genres and styles
        genres = getattr(release, 'genres', [])
        styles = getattr(release, 'styles', [])
        
        # Get label info
        labels = getattr(release, 'labels', [])
        label = labels[0].name if labels else "Unknown"
        
        # Get external links
        urls = getattr(release, 'urls', [])
        
        return DiscogsRelease(
            release_id=release.id,
            artists=artists,
            title=release.title,
            year=getattr(release, 'year', 0),
            genres=genres,
            styles=styles,
            label=label,
            comments=None,
            external_links=urls,
            is_wantlist=is_wantlist
        )

