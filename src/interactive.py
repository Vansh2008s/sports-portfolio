"""Inline, selectable figures: generated SVG with stable mark ids plus compact derived detail data.

Only values already present in the verified results are used. Each mark's detail HTML is rendered
here so the browser needs no analysis code. A non-JavaScript visitor still sees the full SVG.
"""
import json
from html import escape
from .sports_common import ASSETS

HELP_KEYS = 'Keyboard: focus the figure, use arrow keys to preview marks, Enter to select, Escape to clear.'


def inline_svg(name, uid):
    """Desktop and mobile renderings, inlined with namespaced ids and no global <style>."""
    out = []
    for variant, suffix in (('desktop', ''), ('mobile', '-mobile')):
        path = ASSETS / f'{name}{suffix}.svg'
        svg = (path if path.exists() else ASSETS / f'{name}.svg').read_text(encoding='utf-8')
        start = svg.index('<svg')
        svg = svg[start:]
        tid, did = f'{uid}-{variant}-t', f'{uid}-{variant}-d'
        svg = svg.replace('id="title"', f'id="{tid}"').replace('id="desc"', f'id="{did}"')
        svg = svg.replace('aria-labelledby="title desc"', f'aria-labelledby="{tid} {did}"')
        import re
        svg = re.sub(r'<style>.*?</style>', '', svg, count=1, flags=re.S)
        svg = svg.replace('<svg ', '<svg class="chart-svg" focusable="false" ', 1)
        out.append(f'<div class="v-{variant}">{svg}</div>')
    return ''.join(out)


def dl(title, items, note=''):
    rows = ''.join(f'<div><dt>{escape(str(k))}</dt><dd>{v}</dd></div>' for k, v in items)
    return f'<h3>{escape(title)}</h3><dl class="detail-grid">{rows}</dl>' + (f'<p class="fine">{note}</p>' if note else '')


def mark(label, tip, html, rows=None, group=None, group_label=None, tag=None):
    m = {'label': label, 'tip': tip, 'html': html}
    if rows:
        m['rows'] = rows
    if group:
        m['group'], m['group_label'] = group, group_label
    if tag is not None:
        m['tag'] = str(tag)
    return m


def figure(cid, name, label, instructions, marks, caption='', filter=None, empty=None, custom=False):
    """Selectable figure. filter = (note, [(value, button label), ...]) draws a display-only filter."""
    config = {'marks': marks}
    if empty:
        config['empty'] = empty
    toolbar_filter = ''
    if filter:
        note, options = filter
        config['filter'] = {'options': [{'v': v, 'label': t} for v, t in options]}
        buttons = ''.join(f'<button type="button" data-filter="{v}" aria-pressed="{str(i == 0).lower()}">{escape(t)}</button>' for i, (v, t) in enumerate(options))
        toolbar_filter = f'<div class="filter-tabs" role="group" aria-label="Display filter">{buttons}</div><p class="fine filter-note">{note}</p>'
    data = json.dumps(config, ensure_ascii=False).replace('<', '\\u003c')
    stage_label = f'{label}. {HELP_KEYS}'
    return (f'<figure class="ichart" data-ichart="{cid}"{" data-custom" if custom else ""}>'
            f'<p class="ichart-help"><strong>How to use:</strong> {instructions}</p>'
            f'<div class="ichart-toolbar" role="toolbar" aria-label="Figure tools">{toolbar_filter}<span class="spacer"></span>'
            '<button type="button" data-act="clear">Clear selection</button><button type="button" data-act="expand" aria-expanded="false">Larger view</button>'
            '<button type="button" data-act="share">Copy link to this view</button></div>'
            f'<div class="ichart-stage" tabindex="0" role="group" aria-label="{escape(stage_label)}">{inline_svg(name, cid)}</div>'
            f'<div class="ichart-detail"></div><figcaption>{caption}</figcaption>'
            f'<script type="application/json" class="ichart-data">{data}</script></figure>')
