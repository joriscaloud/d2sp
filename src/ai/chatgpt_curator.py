import json
from typing import List, Dict, Any, Tuple
from openai import OpenAI
import spotipy
from ..models.data_models import DiscogsRelease, TrackMetadata
from ..utils.config import config
from ..utils.logger import logger


class ChatGPTCurator:
    """Uses ChatGPT to curate and create Spotify playlists."""
    
    def __init__(self, spotify: spotipy.Spotify):
        """
        Initialize ChatGPT curator.
        
        Args:
            spotify: Authenticated Spotify client
        """
        self.spotify = spotify
        self.client = OpenAI(api_key=config.openai_api_key)
        self.user_id = config.spotify_user_id
        self.conversation_history = []
        self.public_playlists = True
    
    def curate_and_create_playlists(
        self,
        releases_with_tracks: List[Tuple[DiscogsRelease, List[TrackMetadata]]],
        strategy_hint: str = "genre",
        public: bool = True,
        dry_run: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Use ChatGPT to curate tracks and create playlists.
        
        Args:
            releases_with_tracks: List of (DiscogsRelease, tracks) tuples
            strategy_hint: Suggestion for grouping (genre, decade, artist, or custom)
            public: Whether playlists should be public
            dry_run: If True, only simulate creation
            
        Returns:
            List of created playlist information
        """
        logger.info("Preparing data for ChatGPT curation...")
        
        self.public_playlists = public
        music_data = self._prepare_music_data(releases_with_tracks)
        
        system_prompt = self._build_system_prompt(strategy_hint, dry_run)
        
        user_prompt = self._build_user_prompt(music_data, strategy_hint)
        
        logger.info("Sending data to ChatGPT for curation...")
        
        tools = self._define_tools()
        
        self.conversation_history = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        created_playlists = []
        max_iterations = 20
        
        for _ in range(max_iterations):
            response = self.client.chat.completions.create(
                model="gpt-5.2",
                messages=self.conversation_history,
                tools=tools,
                tool_choice="auto",
                temperature=0.7
            )
            
            message = response.choices[0].message
            self.conversation_history.append(message)
            
            if message.tool_calls:
                for tool_call in message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    logger.info(f"ChatGPT calling: {function_name}")
                    
                    result = self._execute_function(
                        function_name,
                        function_args,
                        dry_run
                    )
                    
                    if function_name == "create_spotify_playlist" and result.get("success"):
                        created_playlists.append(result)
                    
                    self.conversation_history.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result)
                    })
            else:
                if message.content:
                    logger.info(f"ChatGPT: {message.content}")
                break
        
        logger.info(f"Created {len(created_playlists)} playlists")
        return created_playlists
    
    def _prepare_music_data(
        self,
        releases_with_tracks: List[Tuple[DiscogsRelease, List[TrackMetadata]]]
    ) -> List[Dict[str, Any]]:
        """
        Prepare music data for ChatGPT.
        
        Args:
            releases_with_tracks: List of (DiscogsRelease, tracks) tuples
            
        Returns:
            List of formatted music data
        """
        music_data = []
        
        for release, tracks in releases_with_tracks:
            for track in tracks:
                music_data.append({
                    "track_name": track.track_name,
                    "artists": track.artists,
                    "spotify_uri": track.spotify_uri,
                    "popularity": track.popularity_score,
                    "play_count": track.play_count,
                    "duration_ms": track.duration_ms,
                    "album": release.title,
                    "album_artists": release.artists,
                    "year": release.year,
                    "genres": release.genres,
                    "styles": release.styles,
                    "label": release.label,
                    "is_wantlist": release.is_wantlist
                })
        
        return music_data
    
    def _build_system_prompt(
        self,
        strategy_hint: str,
        dry_run: bool
    ) -> str:
        """Build system prompt for ChatGPT."""
        return f"""You are an expert music curator specializing in creating personalized Spotify playlists.

Your task is to analyze a user's Discogs collection (vinyl/CD collection) and create thoughtful, well-organized Spotify playlists.

STRATEGY: The user prefers grouping by {strategy_hint}.

GUIDELINES:
1. Create multiple playlists, each with a clear theme and purpose
2. Select tracks that fit each playlist's theme - quality over quantity
3. Consider: genres, styles, decade, mood, popularity, play counts, and artist diversity
4. Write engaging playlist descriptions that explain the theme
5. Each playlist should have at least 20 tracks and at most 80 tracks
6. Prefer tracks with higher popularity scores and play counts when available
7. Avoid creating playlists that are too narrow or too broad
8. Be descriptive with playlist names - make them interesting and descriptive

PROCESS:
1. Analyze the music data provided
2. Decide on playlist themes based on the data and strategy
3. For each playlist:
   - Choose a descriptive and interesting name
   - Write a description that explains the theme of the playlist
   - Select appropriate tracks using their Spotify URIs
   - Call create_spotify_playlist function

{'NOTE: This is a DRY RUN. No actual playlists will be created.' if dry_run else 'Create actual playlists on Spotify.'}

Start by analyzing the data and proposing your playlist strategy."""
    
    def _build_user_prompt(
        self,
        music_data: List[Dict[str, Any]],
        strategy_hint: str
    ) -> str:
        """Build user prompt with music data."""
        total_tracks = len(music_data)
        
        genres = set()
        decades = set()
        artists = set()
        
        for track in music_data:
            genres.update(track.get("genres", []))
            genres.update(track.get("styles", []))
            if track.get("year", 0) > 0:
                decades.add(f"{(track['year'] // 10) * 10}s")
            artists.update(track.get("artists", []))
        
        summary = f"""Here's my music collection to curate:

COLLECTION OVERVIEW:
- Total tracks: {total_tracks}
- Genres/Styles: {', '.join(sorted(genres)[:20])}{'...' if len(genres) > 20 else ''}
- Decades: {', '.join(sorted(decades))}
- Artists: {len(artists)} unique artists

STRATEGY PREFERENCE: {strategy_hint}

FULL TRACK DATA:
{json.dumps(music_data[:1000], indent=2)}

{'Note: Showing first 1000 tracks. Use your judgment to create balanced playlists.' if total_tracks > 1000 else ''}

Please analyze this collection and create {strategy_hint}-based playlists using the create_spotify_playlist function."""
        
        return summary
    
    def _define_tools(self) -> List[Dict[str, Any]]:
        """Define function calling tools for ChatGPT."""
        return [
            {
                "type": "function",
                "function": {
                    "name": "create_spotify_playlist",
                    "description": "Create a new playlist on Spotify with selected tracks",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Playlist name (creative and descriptive)"
                            },
                            "description": {
                                "type": "string",
                                "description": "Playlist description explaining the theme"
                            },
                            "track_uris": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of Spotify track URIs (spotify:track:...)"
                            }
                        },
                        "required": ["name", "description", "track_uris"]
                    }
                }
            }
        ]
    
    def _execute_function(
        self,
        function_name: str,
        function_args: Dict[str, Any],
        dry_run: bool
    ) -> Dict[str, Any]:
        """
        Execute function called by ChatGPT.
        
        Args:
            function_name: Name of function to execute
            function_args: Function arguments
            dry_run: Whether this is a dry run
            
        Returns:
            Function result
        """
        if function_name == "create_spotify_playlist":
            return self._create_playlist(
                name=function_args.get("name"),
                description=function_args.get("description"),
                track_uris=function_args.get("track_uris", []),
                dry_run=dry_run
            )
        else:
            return {"error": f"Unknown function: {function_name}"}
    
    def _create_playlist(
        self,
        name: str,
        description: str,
        track_uris: List[str],
        dry_run: bool
    ) -> Dict[str, Any]:
        """
        Create playlist on Spotify.
        
        Args:
            name: Playlist name
            description: Playlist description
            track_uris: List of track URIs
            dry_run: Whether this is a dry run
            
        Returns:
            Creation result
        """
        if not track_uris:
            return {
                "success": False,
                "error": "No tracks provided",
                "playlist_name": name
            }
        
        if dry_run:
            logger.info(f"[DRY RUN] Would create playlist: {name} with {len(track_uris)} tracks")
            return {
                "success": True,
                "playlist_id": "dry_run_id",
                "playlist_name": name,
                "track_count": len(track_uris),
                "dry_run": True
            }
        
        try:
            playlist = self.spotify.user_playlist_create(
                user=self.user_id,
                name=name,
                public=self.public_playlists,
                description=description
            )
            
            playlist_id = playlist['id']
            
            batch_size = 100
            for i in range(0, len(track_uris), batch_size):
                batch = track_uris[i:i + batch_size]
                self.spotify.playlist_add_items(playlist_id, batch)
            
            logger.info(f"✓ Created playlist: {name} ({len(track_uris)} tracks)")
            
            return {
                "success": True,
                "playlist_id": playlist_id,
                "playlist_name": name,
                "playlist_url": playlist['external_urls']['spotify'],
                "track_count": len(track_uris)
            }
        
        except Exception as e:
            logger.error(f"Error creating playlist {name}: {e}")
            return {
                "success": False,
                "error": str(e),
                "playlist_name": name
            }
