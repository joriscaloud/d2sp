"""CLI interface for Discogs to Spotify sync."""
import json
import click
from pathlib import Path
from .auth.discogs_auth import get_discogs_client
from .auth.spotify_auth import get_spotify_client
from .collectors.discogs_collector import DiscogsCollector
from .collectors.metadata_enricher import MetadataEnricher
from .matchers.spotify_matcher import SpotifyMatcher
from .ai.chatgpt_curator import ChatGPTCurator
from .utils.config import config
from .utils.logger import logger


@click.group()
def cli():
    """Discogs to Spotify playlist sync tool."""
    pass


@cli.command()
@click.option('--source', type=click.Choice(['collection', 'wantlist', 'all']), default='all',
              help='Source to sync from')
@click.option('--strategy', type=click.Choice(['genre', 'decade', 'artist', 'custom']), default='genre',
              help='Playlist grouping strategy hint for ChatGPT')
@click.option('--dry-run', is_flag=True,
              help='Preview without creating playlists')
@click.option('--public/--private', default=True,
              help='Create public or private playlists')
def sync(source, strategy, dry_run, public):
    """Sync Discogs collection to Spotify playlists using ChatGPT curation."""
    try:
        if not config.validate():
            click.echo("Error: Missing required configuration. Please check your .env file.")
            return
        
        click.echo("Authenticating with Discogs and Spotify...")
        
        discogs_client = get_discogs_client()
        spotify_client = get_spotify_client()
        
        collector = DiscogsCollector(discogs_client, config.discogs_username)
        enricher = MetadataEnricher()
        matcher = SpotifyMatcher(spotify_client)
        curator = ChatGPTCurator(spotify_client)
        
        click.echo(f"\nFetching releases from Discogs ({source})...")
        if source == 'collection':
            releases = collector.fetch_collection()
        elif source == 'wantlist':
            releases = collector.fetch_wantlist()
        else:
            releases = collector.fetch_all()
        
        if not releases:
            click.echo("No releases found.")
            return
        
        click.echo(f"Found {len(releases)} releases.")
        
        click.echo("\nProcessing releases and finding Spotify matches...")
        releases_with_tracks = []
        not_found = []
        
        with click.progressbar(releases, label='Processing') as bar:
            for release in bar:
                album = matcher.find_album(release)
                
                if not album:
                    not_found.append({
                        'artist': release.artists[0] if release.artists else 'Unknown',
                        'title': release.title,
                        'year': release.year,
                        'discogs_url': f"https://www.discogs.com/release/{release.release_id}"
                    })
                    continue
                
                tracks = matcher.get_album_tracks(album['id'])
                
                if not tracks:
                    continue
                
                youtube_plays = enricher.enrich_release(release)
                
                for track in tracks:
                    if track.track_name in youtube_plays:
                        track.play_count = youtube_plays[track.track_name]
                
                if tracks:
                    releases_with_tracks.append((release, tracks))
        
        click.echo(f"\nMatched {len(releases_with_tracks)} releases on Spotify.")
        click.echo(f"Could not find {len(not_found)} releases.")
        
        if not_found:
            not_found_path = Path('not_found.json')
            with open(not_found_path, 'w') as f:
                json.dump(not_found, f, indent=2)
            click.echo(f"Saved unmatched releases to {not_found_path}")
        
        if not releases_with_tracks:
            click.echo("No matched releases to curate.")
            return
        
        total_tracks = sum(len(tracks) for _, tracks in releases_with_tracks)
        click.echo(f"\nPreparing {total_tracks} tracks for ChatGPT curation...")
        
        click.echo(f"\n🤖 Using ChatGPT to curate playlists (strategy: {strategy})...")
        created = curator.curate_and_create_playlists(
            releases_with_tracks,
            strategy_hint=strategy,
            public=public,
            dry_run=dry_run
        )
        
        if created:
            click.echo(f"\n✓ Successfully created {len(created)} playlists!")
            click.echo("\nCreated playlists:")
            for playlist in created:
                if playlist.get('success'):
                    name = playlist.get('playlist_name')
                    count = playlist.get('track_count')
                    url = playlist.get('playlist_url', 'N/A')
                    click.echo(f"  - {name}: {count} tracks")
                    if not dry_run:
                        click.echo(f"    {url}")
        else:
            click.echo("\nNo playlists were created.")
    
    except Exception as e:
        logger.error(f"Error during sync: {e}", exc_info=True)
        click.echo(f"Error: {e}")


@cli.command()
def clear_cache():
    """Clear all cached data."""
    try:
        from .utils.cache import cache
        cache.clear()
        click.echo("✓ Cache cleared successfully.")
    except Exception as e:
        click.echo(f"Error clearing cache: {e}")


if __name__ == '__main__':
    cli()

