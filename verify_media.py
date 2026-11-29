"""Verify the user-supplied published work URL through YouTube's public metadata."""
import json
from urllib.request import Request, urlopen
from src.pipeline import ROOT, write_json

url = 'https://www.youtube.com/oembed?url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DxYkKd8FuZAs&format=json'
try:
    with urlopen(Request(url, headers={'User-Agent': 'SportsPortfolio/1.0'}), timeout=30) as response:
        metadata = json.load(response)
    result = {'video_url': 'https://www.youtube.com/watch?v=xYkKd8FuZAs',
              'verification_date': '2026-11-28', 'youtube_oembed_verified': True,
              'title': metadata['title'], 'channel': metadata['author_name'],
              'channel_url': metadata['author_url'], 'credits_source': 'Roles directly supplied by Shreyansh'}
except Exception as error:
    result = {'video_url': 'https://www.youtube.com/watch?v=xYkKd8FuZAs',
              'verification_date': '2026-11-28', 'youtube_oembed_verified': False,
              'verification_error': str(error), 'credits_source': 'Link and roles directly supplied by Shreyansh'}
write_json(ROOT / 'data/reference/media.json', result)
print(json.dumps(result, indent=2))
