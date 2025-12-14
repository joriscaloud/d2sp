"""Spotify album and track matching."""
import time
from typing import Optional, List, Dict, Any
from fuzzywuzzy import fuzz
import spotipy
from ..models.data_models import DiscogsRelease, TrackMetadata
from ..utils.logger import logger
from ..utils.cache import cache


class SpotifyMatcher:
    """Matches Discogs releases with Spotify albums."""
    
    def __init__(self, spotify: spotipy.Spotify):
        """
        Initialize Spotify matcher.
        
        Args:
            spotify: Authenticated Spotify client
        """
        self.spotify = spotify
    
    def find_album(self, release: DiscogsRelease) -> Optional[Dict[str, Any]]:
        """ 
        Find matching album on Spotify.
        
        Args:
            release: DiscogsRelease object
            
        Returns:
            Spotify album object or None if not found
        """
        cache_key = f"spotify_album_{release.release_id}"
        cached = cache.get(cache_key, max_age_days=365)
        
        if cached:
            return cached
        
        try:
            artist_name = release.artists[0] if release.artists else ""
            album_name = release.title
            
            query = f'artist:"{artist_name}" album:"{album_name}"'
            logger.debug(f"Searching Spotify: {query}")
            
            results = self.spotify.search(q=query, type='album', limit=10)
            albums = results.get('albums', {}).get('items', [])
            
            if not albums:
                query = f'artist:{artist_name} album:{album_name}'
                results = self.spotify.search(q=query, type='album', limit=10)
                albums = results.get('albums', {}).get('items', [])
            
            best_match = self._find_best_match(albums, release)
            
            if best_match:
                logger.info(f"Found Spotify match: {best_match['name']} by {best_match['artists'][0]['name']}")
                cache.set(cache_key, best_match)
                return best_match
            else:
                logger.warning(f"No Spotify match found for: {album_name} by {artist_name}")
                cache.set(cache_key, None)
                return None
        
        except Exception as e:
            logger.error(f"Error searching Spotify: {e}")
            return None
    
    def get_album_tracks(self, album_id: str) -> List[TrackMetadata]:
        """
        Get tracks from Spotify album.
        
        Args:
            album_id: Spotify album ID
            
        Returns:
            List of TrackMetadata objects
        """
        try:
            album = self.spotify.album(album_id)
            tracks_data = album.get('tracks', {}).get('items', [])
            
            tracks = []
            for track_data in tracks_data:
                track = TrackMetadata(
                    track_name=track_data['name'],
                    artists=[artist['name'] for artist in track_data['artists']],
                    duration_ms=track_data['duration_ms'],
                    track_number=track_data['track_number'],
                    spotify_uri=track_data['uri']
                )
                tracks.append(track)
            
            for track in tracks:
                if track.spotify_uri:
                    track_id = track.spotify_uri.split(':')[-1]
                    try:
                        full_track = self.spotify.track(track_id)
                        track.popularity_score = full_track.get('popularity', 0)
                        time.sleep(0.1)
                    except Exception as e:
                        logger.debug(f"Error fetching track popularity: {e}")
            
            return tracks
        
        except Exception as e:
            logger.error(f"Error fetching album tracks: {e}")
            return []
    
    def _find_best_match(
        self, 
        albums: List[Dict[str, Any]], 
        release: DiscogsRelease
    ) -> Optional[Dict[str, Any]]:
        """
        Find best matching album from search results.
        
        Args:
            albums: List of Spotify album objects
            release: DiscogsRelease object
            
        Returns:
            Best matching album or None
        """
        if not albums:
            return None
        
        best_album = None
        best_score = 0
        
        for album in albums:
            score = self._calculate_match_score(album, release)
            
            if score > best_score:
                best_score = score
                best_album = album
        
        if best_score >= 60:
            return best_album
        
        return None
    
    def _calculate_match_score(
        self, 
        album: Dict[str, Any], 
        release: DiscogsRelease
    ) -> float:
        """
        Calculate match score between Spotify album and Discogs release.
        
        Args:
            album: Spotify album object
            release: DiscogsRelease object
            
        Returns:
            Match score (0-100)
        """
        score = 0.0
        
        album_name = album['name'].lower()
        release_name = release.title.lower()
        name_similarity = fuzz.ratio(album_name, release_name)
        score += name_similarity * 0.5
        
        if album['artists']:
            album_artist = album['artists'][0]['name'].lower()
            release_artist = release.artists[0].lower() if release.artists else ""
            artist_similarity = fuzz.ratio(album_artist, release_artist)
            score += artist_similarity * 0.4
        
        if release.year > 0:
            album_year = int(album['release_date'][:4]) if album.get('release_date') else 0
            year_diff = abs(album_year - release.year)
            
            if year_diff <= 1:
                score += 10
            elif year_diff <= 2:
                score += 5
        
        return score

