from typing import Dict, List, Optional
from ytmusicapi import YTMusic
from ..models.data_models import DiscogsRelease
from ..utils.logger import logger
from ..utils.cache import cache


class MetadataEnricher:
    """Enriches album metadata with popularity data from external sources."""
    
    def __init__(self):
        """Initialize metadata enricher."""
        try:
            self.ytmusic = YTMusic()
            self.youtube_available = True
        except Exception as e:
            logger.warning(f"YouTube Music API not available: {e}")
            self.youtube_available = False
    
    def enrich_release(self, release: DiscogsRelease) -> Dict[str, int]:
        """
        Enrich release with track play count data.
        
        Args:
            release: DiscogsRelease object
            
        Returns:
            Dictionary mapping track names to play counts
        """
        cache_key = f"youtube_plays_{release.release_id}"
        cached = cache.get(cache_key, max_age_days=7)
        
        if cached:
            return cached
        
        track_plays = {}
        
        if self.youtube_available:
            track_plays = self._get_youtube_plays(release)
        
        cache.set(cache_key, track_plays)
        return track_plays
    
    def _get_youtube_plays(self, release: DiscogsRelease) -> Dict[str, int]:
        """
        Get play counts from YouTube Music.
        
        Args:
            release: DiscogsRelease object
            
        Returns:
            Dictionary mapping track names to play counts
        """
        track_plays = {}
        
        try:
            artist_name = release.artists[0] if release.artists else ""
            search_query = f"{artist_name} {release.title}"
            
            logger.debug(f"Searching YouTube Music for: {search_query}")
            
            results = self.ytmusic.search(search_query, filter="albums", limit=5)
            
            if not results:
                logger.debug(f"No YouTube Music results for: {search_query}")
                return track_plays
            
            best_match = self._find_best_album_match(results, release)
            
            if not best_match:
                logger.debug(f"No matching album found on YouTube Music for: {search_query}")
                return track_plays
            
            album_id = best_match.get('browseId')
            if album_id:
                album_details = self.ytmusic.get_album(album_id)
                
                tracks = album_details.get('tracks', [])
                for track in tracks:
                    track_name = track.get('title', '')
                    
                    views = track.get('views', '')
                    play_count = self._parse_view_count(views)
                    
                    if play_count > 0:
                        track_plays[track_name] = play_count
                
                logger.debug(f"Found {len(track_plays)} tracks with play counts")
        
        except Exception as e:
            logger.warning(f"Error fetching YouTube Music data: {e}")
        
        return track_plays
    
    def _find_best_album_match(
        self, 
        results: List[Dict], 
        release: DiscogsRelease
    ) -> Optional[Dict]:
        """
        Find best matching album from YouTube Music search results.
        
        Args:
            results: YouTube Music search results
            release: DiscogsRelease object
            
        Returns:
            Best matching album or None
        """
        for result in results:
            result_title = result.get('title', '').lower()
            release_title = release.title.lower()
            
            if release_title in result_title or result_title in release_title:
                result_artists = result.get('artists', [])
                if result_artists:
                    result_artist = result_artists[0].get('name', '').lower()
                    release_artist = release.artists[0].lower() if release.artists else ""
                    
                    if result_artist in release_artist or release_artist in result_artist:
                        return result
        
        return results[0] if results else None
    
    def _parse_view_count(self, views_str: str) -> int:
        """
        Parse view count string to integer.
        
        Args:
            views_str: View count string (e.g., "1.2M views", "500K views")
            
        Returns:
            View count as integer
        """
        if not views_str:
            return 0
        
        try:
            views_str = views_str.lower().replace('views', '').strip()
            
            multiplier = 1
            if 'm' in views_str:
                multiplier = 1_000_000
                views_str = views_str.replace('m', '')
            elif 'k' in views_str:
                multiplier = 1_000
                views_str = views_str.replace('k', '')
            
            number = float(views_str)
            return int(number * multiplier)
        
        except (ValueError, AttributeError):
            return 0

