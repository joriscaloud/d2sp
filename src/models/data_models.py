from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class DiscogsRelease:
    release_id: int
    artists: List[str]
    title: str
    year: int
    genres: List[str]
    styles: List[str]
    label: str
    comments: Optional[str] = None
    external_links: List[str] = field(default_factory=list)
    is_wantlist: bool = False


@dataclass
class TrackMetadata:
    track_name: str
    artists: List[str]
    duration_ms: int
    popularity_score: Optional[int] = None
    play_count: Optional[int] = None
    track_number: int = 0
    spotify_uri: Optional[str] = None

    @property
    def combined_score(self) -> float:
        score = 0.0
        count = 0
        
        if self.popularity_score is not None:
            score += self.popularity_score
            count += 1
        
        if self.play_count is not None:
            import math
            normalized_plays = min(100, math.log10(max(1, self.play_count)) * 10)
            score += normalized_plays
            count += 1
        
        return score / count if count > 0 else 0.0


@dataclass
class PlaylistGroup:
    name: str
    description: str
    strategy: str
    criteria: Dict[str, Any]
    tracks: List[TrackMetadata] = field(default_factory=list)
    spotify_playlist_id: Optional[str] = None
