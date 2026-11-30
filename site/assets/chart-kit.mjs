// Shared interaction kit for the portfolio's analytical figures.
// Pattern: hover/focus previews a mark, click/tap/Enter commits it, a persistent panel shows details,
// Escape or "Clear selection" dismisses it. Hovering never changes state, filters, the URL or scroll.
const NS = 'http://www.w3.org/2000/svg';
export const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
export {esc};

let live;
export function announce(message) {
  if (!live) {
    live = document.createElement('div');
    live.className = 'sr-only';
    live.setAttribute('role', 'status');
    live.setAttribute('aria-live', 'polite');
    document.body.append(live);
  }
  live.textContent = '';
  setTimeout(() => { live.textContent = message; }, 30);
}

export const getParams = () => new URLSearchParams(location.search);
// Replace, never push: hover, slider steps and selections must not flood the history.
export function setParams(values) {
  const params = getParams();
  for (const [key, value] of Object.entries(values)) {
    if (value === null || value === undefined || value === '') params.delete(key); else params.set(key, value);
  }
  const query = params.toString();
  history.replaceState(null, '', location.pathname + (query ? '?' + query : '') + location.hash);
}

export async function copyLink(button) {
  const url = location.href.split('#')[0];
  try { await navigator.clipboard.writeText(url); } catch {
    const box = document.createElement('textarea');
    box.value = url; box.setAttribute('readonly', ''); box.style.position = 'fixed'; box.style.opacity = '0';
    document.body.append(box); box.select();
    try { document.execCommand('copy'); } catch { /* the visible message below still names the URL */ }
    box.remove();
  }
  announce('Link to this view copied.');
  const original = button.dataset.label || (button.dataset.label = button.textContent);
  button.textContent = 'Link copied';
  setTimeout(() => { button.textContent = original; }, 1800);
}

/** Expand/collapse a figure in place: same DOM, same selection, Escape closes, focus returns. */
export function makeExpandable(figure, button, onChange = () => {}) {
  let opener = null;
  const set = open => {
    figure.classList.toggle('is-expanded', open);
    document.body.classList.toggle('has-expanded', open);
    button.setAttribute('aria-expanded', String(open));
    button.textContent = open ? 'Close larger view' : 'Larger view';
    if (open) { figure.setAttribute('role', 'dialog'); figure.setAttribute('aria-modal', 'true'); opener = button; button.focus(); }
    else { figure.removeAttribute('role'); figure.removeAttribute('aria-modal'); if (opener) opener.focus(); }
    onChange(open);
  };
  button.addEventListener('click', () => set(!figure.classList.contains('is-expanded')));
  figure.addEventListener('keydown', event => {
    if (event.key === 'Escape' && figure.classList.contains('is-expanded')) { event.stopPropagation(); set(false); }
  });
}

// ---------- tables: sorting, filtering, row <-> mark linking ----------
const rowOwners = new Map();     // row key -> function that selects the owning mark
export function registerRow(key, fn) { rowOwners.set(key, fn); }
const highlighted = new Map();   // owner chart -> row keys it highlights, so charts never clear each other
export function highlightRows(keys, primary, owner = '') {
  for (const key of highlighted.get(owner) || []) {
    document.querySelectorAll(`tr[data-row="${CSS.escape(key)}"]`).forEach(row => { row.classList.remove('is-linked', 'is-primary'); row.removeAttribute('aria-current'); });
  }
  highlighted.set(owner, [...(keys || [])]);
  for (const key of keys || []) {
    document.querySelectorAll(`tr[data-row="${CSS.escape(key)}"]`).forEach(row => {
      row.classList.add('is-linked');
      if (key === primary) { row.classList.add('is-primary'); row.setAttribute('aria-current', 'true'); }
    });
  }
}
export function revealRow(key) {
  const row = document.querySelector(`tr[data-row="${CSS.escape(key)}"]`);
  if (!row) return false;
  for (let node = row.closest('details'); node; node = node.parentElement && node.parentElement.closest('details')) node.open = true;
  row.hidden = false;
  row.scrollIntoView({block: 'center', behavior: reduceMotion ? 'auto' : 'smooth'});
  row.tabIndex = -1;
  row.focus({preventScroll: true});
  return true;
}

function cellValue(row, index) {
  const cell = row.cells[index];
  const text = (cell?.dataset.sort ?? cell?.textContent ?? '').replace(/[,%*+−]/g, m => m === '−' ? '-' : '').trim();
  const number = parseFloat(text);
  return {text: cell?.textContent.trim() ?? '', number: Number.isFinite(number) && /^[-+]?\d/.test(text) ? number : null};
}

export function enhanceTables(root = document) {
  root.querySelectorAll('.table-scroll table').forEach(table => {
    if (table.dataset.enhanced || !table.tBodies[0] || table.tBodies[0].rows.length < 3 || table.closest('[data-no-sort]')) return;
    table.dataset.enhanced = '1';
    const body = table.tBodies[0];
    [...body.rows].forEach((row, i) => { row.dataset.i = i; });
    const heads = [...table.tHead.rows[0].cells];
    heads.forEach((th, index) => {
      const label = th.textContent;
      th.textContent = '';
      const button = document.createElement('button');
      button.type = 'button'; button.className = 'sort-btn'; button.textContent = label;
      button.setAttribute('aria-label', `Sort by ${label}`);
      th.append(button);
      button.addEventListener('click', () => {
        const next = th.getAttribute('aria-sort') === 'ascending' ? 'descending' : th.getAttribute('aria-sort') === 'descending' ? 'none' : 'ascending';
        heads.forEach(h => h.removeAttribute('aria-sort'));
        const rows = [...body.rows];
        if (next === 'none') rows.sort((a, b) => a.dataset.i - b.dataset.i);
        else {
          th.setAttribute('aria-sort', next);
          const numeric = rows.every(r => cellValue(r, index).number !== null || cellValue(r, index).text === '—');
          rows.sort((a, b) => {
            const x = cellValue(a, index), y = cellValue(b, index);
            const c = numeric ? (x.number ?? -Infinity) - (y.number ?? -Infinity) : x.text.localeCompare(y.text, undefined, {numeric: true});
            return next === 'ascending' ? c : -c;
          });
        }
        body.append(...rows);   // selection lives on the row elements, so it stays with its record
        announce(next === 'none' ? 'Original row order restored.' : `Sorted by ${label}, ${next}.`);
      });
    });
    if (body.rows.length >= 10) {
      const bar = document.createElement('div');
      bar.className = 'table-filter';
      bar.innerHTML = '<label>Filter rows <input type="search" autocomplete="off"></label><span class="fine" aria-live="polite"></span><span class="fine">Filtering changes only which rows are listed; charts, rates and sample sizes are unchanged.</span>';
      table.closest('.table-scroll').before(bar);
      const input = bar.querySelector('input'), count = bar.children[1];
      input.addEventListener('input', () => {
        const term = input.value.trim().toLowerCase();
        let shown = 0;
        for (const row of body.rows) { const hit = !term || row.textContent.toLowerCase().includes(term); row.hidden = !hit; shown += hit; }
        count.textContent = term ? `Showing ${shown} of ${body.rows.length} rows` : '';
      });
    }
  });
}

document.addEventListener('click', event => {
  const row = event.target.closest?.('tr[data-row]');
  if (!row || event.target.closest('a,button,input,select,summary')) return;
  const owner = rowOwners.get(row.dataset.row);
  if (owner) owner(row.dataset.row);
});

export const controllers = {};

// ---------- the static-figure controller ----------
export function enhanceFigure(fig) {
  const cid = fig.dataset.ichart;
  const stage = fig.querySelector('.ichart-stage'), detail = fig.querySelector('.ichart-detail');
  const config = JSON.parse(fig.querySelector('.ichart-data').textContent);
  const marks = config.marks;
  const tip = document.createElement('div');
  tip.className = 'chart-tip'; tip.setAttribute('role', 'tooltip'); tip.hidden = true;
  stage.append(tip);
  const param = 'sel_' + cid, filterParam = 'f_' + cid;
  let selected = null, preview = null, related = null, filter = 'all', lastNear = '', cycle = 0;
  const order = [...new Set([...stage.querySelectorAll('[data-mark]')].map(el => el.dataset.mark))].filter(id => marks[id]);
  const all = id => [...stage.querySelectorAll(`[data-mark="${CSS.escape(id)}"]`)];
  const visibleSvg = () => [...stage.querySelectorAll('svg.chart-svg')].find(svg => svg.getClientRects().length);
  const hiddenByFilter = id => filter !== 'all' && marks[id].tag !== undefined && String(marks[id].tag) !== filter;
  const usable = () => order.filter(id => !hiddenByFilter(id));

  function drawRings() {
    stage.querySelectorAll('.ring').forEach(r => r.remove());
    const svg = visibleSvg();
    if (!svg) return;
    const add = (id, cls) => {
      const el = svg.querySelector(`[data-mark="${CSS.escape(id)}"]`);
      if (!el || !el.getClientRects().length || el.dataset.kind === 'grp') return;
      const b = el.getBBox(), pad = 4, ring = document.createElementNS(NS, 'rect');
      ring.setAttribute('class', 'ring ' + cls);
      ring.setAttribute('x', b.x - pad); ring.setAttribute('y', b.y - pad);
      ring.setAttribute('width', b.width + 2 * pad); ring.setAttribute('height', b.height + 2 * pad);
      ring.setAttribute('rx', el.dataset.kind === 'pt' && b.width < b.height * 1.8 && b.height < b.width * 1.8 ? Math.max(b.width, b.height) / 2 + pad : 5);
      ring.setAttribute('pointer-events', 'none');
      el.parentNode.append(ring);
    };
    if (preview && preview !== selected) add(preview, 'ring-preview');
    if (selected) add(selected, 'ring-selected');
  }
  function paint() {
    stage.querySelectorAll('.mk').forEach(el => {
      el.classList.toggle('is-selected', el.dataset.mark === selected);
      el.classList.toggle('is-related', !!related && el.dataset.group === related);
      el.classList.toggle('is-off', hiddenByFilter(el.dataset.mark));
    });
    stage.querySelectorAll('svg.chart-svg').forEach(svg => svg.classList.toggle('has-sel', !!selected || !!related));
    drawRings();
  }
  function showTip(id) {
    const svg = visibleSvg(), el = svg && svg.querySelector(`[data-mark="${CSS.escape(id)}"]`);
    if (!el) return;
    tip.textContent = marks[id].tip;
    tip.hidden = false;
    const box = stage.getBoundingClientRect(), r = el.getBoundingClientRect();
    const left = Math.min(Math.max(r.left + r.width / 2 - box.left - tip.offsetWidth / 2, 4), Math.max(box.width - tip.offsetWidth - 4, 4));
    let top = r.top - box.top - tip.offsetHeight - 8;
    if (top < 4) top = r.bottom - box.top + 8;
    tip.style.left = left + 'px'; tip.style.top = top + 'px';
  }
  function setPreview(id) {
    if (id === preview) return;
    preview = id;
    if (id) showTip(id); else tip.hidden = true;
    drawRings();
  }
  function neighbours(id) {
    const svg = visibleSvg(), el = svg && svg.querySelector(`[data-mark="${CSS.escape(id)}"]`);
    if (!el || el.dataset.kind !== 'pt') return [];
    const a = el.getBoundingClientRect(), ax = a.left + a.width / 2, ay = a.top + a.height / 2;
    return usable().filter(other => other !== id).filter(other => {
      const node = svg.querySelector(`[data-mark="${CSS.escape(other)}"]`);
      if (!node || node.dataset.kind !== 'pt') return false;
      const b = node.getBoundingClientRect(), d = Math.hypot(ax - b.left - b.width / 2, ay - b.top - b.height / 2);
      return d < (a.width + b.width) / 2;
    });
  }
  function renderDetail() {
    detail.replaceChildren();
    if (!selected) {
      detail.innerHTML = `<p class="detail-empty">${esc(config.empty || 'Nothing selected. Choose a mark in the figure to see its values here.')}</p>`;
      return;
    }
    const m = marks[selected];
    const body = document.createElement('div');
    body.className = 'detail-body';
    body.innerHTML = m.html;
    const actions = document.createElement('div');
    actions.className = 'detail-actions';
    const near = neighbours(selected);
    if (near.length) {
      const wrap = document.createElement('p');
      wrap.className = 'fine';
      wrap.append('Overlapping marks here: ');
      near.forEach(id => { const b = document.createElement('button'); b.type = 'button'; b.textContent = marks[id].label; b.addEventListener('click', () => select(id)); wrap.append(b, ' '); });
      body.append(wrap);
    }
    if (m.rows && m.rows.length) {
      const view = document.createElement('button');
      view.type = 'button'; view.textContent = 'View matching results';
      view.addEventListener('click', () => revealRow(m.rows[0]));
      actions.append(view);
    }
    if (m.group) {
      const rel = document.createElement('button');
      rel.type = 'button'; rel.setAttribute('aria-pressed', String(related === m.group));
      rel.textContent = `${related === m.group ? 'Stop highlighting' : 'Highlight'} ${m.group_label || 'related marks'}`;
      rel.addEventListener('click', () => { related = related === m.group ? null : m.group; paint(); renderDetail(); });
      actions.append(rel);
    }
    const clear = document.createElement('button');
    clear.type = 'button'; clear.textContent = 'Clear selection';
    clear.addEventListener('click', () => { select(null); stage.focus({preventScroll: true}); });
    actions.append(clear);
    detail.append(body, actions);
  }
  function select(id, {quiet = false, keepUrl = false} = {}) {
    if (id && (!marks[id] || hiddenByFilter(id))) id = null;
    selected = id;
    if (id) related = related && marks[id].group === related ? related : (marks[id].group && related ? related : null);
    paint(); renderDetail();
    highlightRows(id ? marks[id].rows : [], id ? marks[id].rows?.[0] : null, cid);
    if (!keepUrl) setParams({[param]: id});
    if (!quiet) announce(id ? `Selected: ${marks[id].label}.` : 'Selection cleared.');
    document.dispatchEvent(new CustomEvent('ichart:select', {detail: {chart: cid, id, sync: id ? marks[id].sync || null : null, fromExplorer: quiet}}));
  }
  function pick(event, forClick) {
    const svg = event.target.closest?.('svg.chart-svg');
    if (!svg) return null;
    const direct = event.target.closest('[data-mark]');
    const radius = event.pointerType === 'touch' || event.type === 'click' && event.detail === 0 ? 26 : forClick ? 20 : 12;
    const candidates = [];
    svg.querySelectorAll('[data-kind="pt"]').forEach(el => {
      const id = el.dataset.mark;
      if (!marks[id] || hiddenByFilter(id)) return;
      const r = el.getBoundingClientRect(), d = Math.hypot(event.clientX - r.left - r.width / 2, event.clientY - r.top - r.height / 2);
      if (d <= Math.max(radius, r.width / 2)) candidates.push({id, d});
    });
    if (candidates.length) {
      candidates.sort((a, b) => a.d - b.d);
      const ids = candidates.map(c => c.id);
      if (!forClick) return ids[0];
      const key = ids.join('|');
      cycle = key === lastNear && ids.includes(selected) ? (ids.indexOf(selected) + 1) % ids.length : 0;
      lastNear = key;
      return ids[cycle];
    }
    lastNear = '';
    if (direct && marks[direct.dataset.mark] && !hiddenByFilter(direct.dataset.mark)) return direct.dataset.mark;
    return null;
  }

  stage.addEventListener('click', event => {
    const id = pick(event, true);
    if (id) select(id);
  });
  stage.addEventListener('pointermove', event => { if (event.pointerType === 'mouse') setPreview(pick(event, false)); });
  stage.addEventListener('pointerleave', () => { if (document.activeElement !== stage) setPreview(null); });
  stage.addEventListener('blur', () => setPreview(null));
  stage.addEventListener('keydown', event => {
    const list = usable();
    if (!list.length) return;
    const at = list.indexOf(preview ?? selected);
    const move = index => {
      event.preventDefault();
      const id = list[(index + list.length) % list.length];
      setPreview(id);
      announce(marks[id].tip);
    };
    if (event.key === 'ArrowRight' || event.key === 'ArrowDown') move(at < 0 ? 0 : at + 1);
    else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') move(at < 0 ? list.length - 1 : at - 1);
    else if (event.key === 'Home') move(0);
    else if (event.key === 'End') move(list.length - 1);
    else if ((event.key === 'Enter' || event.key === ' ') && (preview || selected)) { event.preventDefault(); select(preview ?? selected); }
    else if (event.key === 'Escape' && selected && !fig.classList.contains('is-expanded')) { select(null); }
  });

  // toolbar
  fig.querySelector('[data-act="clear"]')?.addEventListener('click', () => { related = null; select(null); });
  const share = fig.querySelector('[data-act="share"]');
  share?.addEventListener('click', () => copyLink(share));
  const expand = fig.querySelector('[data-act="expand"]');
  if (expand) makeExpandable(fig, expand, () => requestAnimationFrame(() => { drawRings(); if (preview) showTip(preview); }));
  if (config.filter) {
    const buttons = [...fig.querySelectorAll('[data-filter]')];
    buttons.forEach(b => b.addEventListener('click', () => {
      filter = b.dataset.filter;
      buttons.forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      const cleared = selected && hiddenByFilter(selected);
      if (cleared) select(null, {quiet: true});
      paint();
      setParams({[filterParam]: filter === 'all' ? null : filter});
      announce(`Showing ${b.textContent.trim()}.${cleared ? ' The previous selection is hidden, so it was cleared.' : ''}`);
    }));
  }
  let resizeTimer;
  addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { drawRings(); renderDetailKeep(); }, 120); });
  function renderDetailKeep() { if (selected) renderDetail(); }

  // register table rows for row -> mark selection
  for (const id of order) { const key = marks[id].rows?.[0]; if (key) registerRow(key, () => select(id)); }

  // restore from URL (validated; unknown values are ignored)
  const params = getParams();
  const f = params.get(filterParam);
  if (config.filter && f && config.filter.options.some(o => o.v === f)) fig.querySelector(`[data-filter="${CSS.escape(f)}"]`)?.click();
  const wanted = params.get(param);
  if (wanted && marks[wanted]) select(wanted, {quiet: true, keepUrl: true}); else renderDetail();
  if (wanted && !marks[wanted]) setParams({[param]: null});
  paint();
  // sync(): selection driven by a companion control; it never re-emits an event, so no loops.
  controllers[cid] = {select, sync: id => { if (id && selected && selected.startsWith(id)) return; selected = id && marks[id] ? id : null; paint(); renderDetail(); highlightRows(selected ? marks[selected].rows : [], selected ? marks[selected].rows?.[0] : null, cid); setParams({[param]: selected}); }};
  return controllers[cid];
}

export function initStaticFigures() {
  document.querySelectorAll('figure.ichart[data-ichart]:not([data-custom])').forEach(fig => {
    try { enhanceFigure(fig); } catch (error) { console.error('Figure enhancement failed; static figure remains.', error); }
  });
  enhanceTables();
}
