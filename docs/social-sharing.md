# Social link preview

Checked December 3, 2026: the public HTTPS root and `/site/` both returned 200
for a normal browser and `LinkedInBot/1.0`. Neither response had Open Graph or
Twitter Card metadata. The root was a 336-byte meta-refresh entry page with no
description or image. This is a likely preview failure cause; the HTTP checks
do not reproduce LinkedIn's own network or cache.

`src/social.py` supplies static metadata to the root entry and the shared page
generator. `python build_site.py` recreates it, and `python build_pages.py`
includes the PNG. Root, `/site/` and `/site/index.html` share the root canonical
URL; project pages keep their own absolute canonical URLs. The existing root
redirect and all visible page content remain unchanged.

The committed `site/assets/social-preview.png` is 1200 × 630, about 79 KiB,
with the portfolio's Aptos/system typography, warm paper background, navy type,
burnt-orange accent and an inset of the actual Boston shot-location bins. To regenerate
it on Windows, run `./scripts/build_social_image.ps1` from PowerShell. The
renderer uses built-in System.Drawing; Pages/CI uses the committed image and
requires no image-rendering dependency.

Verification:

```powershell
python build_site.py
python build_pages.py
python -m unittest discover -s tests -v
```

All 52 local tests passed before pushing. Tests inspect the raw HTML head without JavaScript, ensure unique required
Open Graph/Twitter tags and absolute HTTPS URLs, check PNG dimensions and size,
and request the bundle's HTML/image using a LinkedIn user agent. Before pushing,
existing HTML bodies were compared with the prior commit (ignoring generated
asset revision queries); existing CSS, scripts, data and chart assets were also
compared byte for byte.

After deployment, check both the HTML and image URLs return 200 without login:

- https://vansh2008s.github.io/sports-portfolio/
- https://vansh2008s.github.io/sports-portfolio/site/
- https://vansh2008s.github.io/sports-portfolio/site/assets/social-preview.png

Then inspect the root URL in [LinkedIn Post Inspector](https://www.linkedin.com/post-inspector/)
to refresh LinkedIn's cached preview. This affects future shares; existing posts
can retain their old preview. No LinkedIn post is created by these repository changes.

References: [LinkedIn's website-sharing requirements](https://www.linkedin.com/help/linkedin/answer/a521928),
[LinkedIn's cache-refresh guidance](https://www.linkedin.com/help/linkedin/answer/a6269011),
and the [Open Graph protocol](https://ogp.me/).
