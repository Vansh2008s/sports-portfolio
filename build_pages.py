"""Build the GitHub Pages artifact from website files, never the repository root."""
from html.parser import HTMLParser
from pathlib import Path
import shutil
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent
ASSET_SUFFIXES = {'.css', '.mjs', '.svg', '.png', '.jpg', '.jpeg', '.webp', '.woff2'}
DEMO_DATA = ('chase.json', 'nfl.json', 'soccer.json', 'nfl-early-downs.json')


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ('href', 'src'):
            if key in attrs:
                self.refs.append(attrs[key])
        for candidate in attrs.get('srcset', '').split(','):
            if candidate.strip():
                self.refs.append(candidate.strip().split()[0])
        if tag == 'a' and 'href' in attrs:
            self.anchors.append(attrs['href'])
        if tag == 'meta' and attrs.get('http-equiv', '').lower() == 'refresh':
            self.refs.append(attrs['content'].split('url=', 1)[1].strip())


def validate_pages(output):
    """Fail the build on a broken link or an offered source/dataset download."""
    output = output.resolve()
    for page in output.rglob('*.html'):
        parsed = PageLinks()
        parsed.feed(page.read_text(encoding='utf-8'))
        for ref in parsed.anchors:
            url = urlsplit(ref)
            if url.scheme or url.netloc:
                if (url.path.lower().endswith(('.zip', '.csv', '.json', '.py', '.mjs'))
                        or '/archive/' in url.path or '/releases/download/' in url.path):
                    raise ValueError(f'{page.name}: download link is not public website content: {ref}')
            elif url.path and not (url.path.endswith('/') or url.path.endswith('.html')):
                raise ValueError(f'{page.name}: non-page visitor link: {ref}')
        for ref in parsed.refs:
            url = urlsplit(ref)
            if url.scheme or url.netloc:
                continue
            if url.path.startswith('/'):
                raise ValueError(f'{page.name}: URL must work under the project prefix: {ref}')
            target = (page.parent / unquote(url.path)).resolve()
            if not target.is_relative_to(output) or not target.exists():
                raise ValueError(f'{page.name}: target is outside the artifact or missing: {ref}')


def build_pages(source_root=ROOT):
    source_root = Path(source_root).resolve()
    output = source_root / '_site'
    # Only this generated directory may be cleared, including on Windows.
    if output.is_symlink() or output.resolve() != source_root / '_site':
        raise ValueError('The Pages output must be the project-owned _site directory')
    files = [source_root / 'index.html', source_root / '.nojekyll']
    files += sorted((source_root / 'site').glob('*.html'))
    files += sorted(path for path in (source_root / 'site/assets').iterdir()
                    if path.is_file() and path.suffix.lower() in ASSET_SUFFIXES)
    files += [source_root / 'site/assets/data' / name for name in DEMO_DATA]
    for path in files:
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(source_root):
            raise ValueError(f'Public file must be a regular file in the project: {path}')
    if output.exists():
        shutil.rmtree(output)
    output.mkdir()
    for path in files:
        destination = output / path.relative_to(source_root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
    validate_pages(output)
    print(f'Built {len(files)} website files in {output}', flush=True)
    return output


if __name__ == '__main__':
    build_pages()
