"""Static social metadata, including the root entry used by link crawlers."""
from html import escape
from .pipeline import ROOT

SITE_URL = 'https://vansh2008s.github.io/sports-portfolio/'
SITE_NAME = 'Shreyansh Maheshwari | Sports Portfolio'
HOME_TITLE = 'Shreyansh Maheshwari | Sports Analytics & Media'
DESCRIPTION = ('Sports analytics, statistical models and interactive projects across NBA, NFL, '
               'cricket and soccer, plus sports media by Shreyansh Maheshwari.')
IMAGE_PATH = 'site/assets/social-preview.png'
IMAGE_URL = SITE_URL + IMAGE_PATH
IMAGE_ALT = ('Shreyansh Maheshwari’s sports analytics portfolio: statistical modeling and '
             'sports media across NBA, NFL, cricket and soccer, with a Boston shot-profile graphic.')


def metadata(title, name='index.html'):
    # Root, /site/ and /site/index.html identify the same portfolio homepage.
    url = SITE_URL if name == 'index.html' else SITE_URL + 'site/' + name
    title = HOME_TITLE if name == 'index.html' else title
    properties = {
        'og:title': title,
        'og:description': DESCRIPTION,
        'og:image': IMAGE_URL,
        'og:image:secure_url': IMAGE_URL,
        'og:image:type': 'image/png',
        'og:image:width': '1200',
        'og:image:height': '630',
        'og:image:alt': IMAGE_ALT,
        'og:url': url,
        'og:type': 'website',
        'og:site_name': SITE_NAME,
        'og:locale': 'en_US',
    }
    twitter = {'twitter:card': 'summary_large_image', 'twitter:title': title,
               'twitter:description': DESCRIPTION, 'twitter:image': IMAGE_URL,
               'twitter:image:alt': IMAGE_ALT}
    lines = [f'<link rel="canonical" href="{escape(url, quote=True)}">']
    lines += [f'<meta property="{key}" content="{escape(value, quote=True)}">' for key, value in properties.items()]
    lines += [f'<meta name="{key}" content="{escape(value, quote=True)}">' for key, value in twitter.items()]
    return '\n'.join(lines)


def build_root_entry():
    """Keep browser navigation identical while giving non-JS crawlers a full card."""
    html = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
{metadata(HOME_TITLE)}
  <meta http-equiv="refresh" content="0; url=./site/">
  <title>Shreyansh Maheshwari | Sports portfolio</title>
</head>
<body>
  <p><a href="./site/">Open the sports portfolio</a></p>
</body>
</html>
'''
    (ROOT/'index.html').write_text(html, encoding='utf-8')
