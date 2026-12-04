import {$, announce, getParams, setParams, copyLink, makeExpandable} from './chart-kit.mjs';

const NS = 'http://www.w3.org/2000/svg';
function el(tag, attrs = {}, text = '') {
  const node = document.createElementNS(NS, tag);
  Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
  if (text) node.textContent = text;
  return node;
}
// Geometry follows the container width so axis text stays about 12px on phones as well as desktops.
const geo = {W: 640, H: 320, X0: 56, X1: 620, Y0: 24, Y1: 272};
const fx = balls => geo.X0 + balls / 120 * (geo.X1 - geo.X0);       // legal balls bowled
const fy = p => geo.Y1 - p * (geo.Y1 - geo.Y0);
const pct = p => `${(100 * p).toFixed(1)}%`;

try {
  const response = await fetch('assets/data/chase.json' + new URL(import.meta.url).search);
  if (!response.ok) throw new Error('Could not load the local chase results.');
  const data = await response.json();
  data.matches.sort((a, b) => a.date.localeCompare(b.date) || a.id.localeCompare(b.id));
  const baseline = data.summary.baseline_probability;
  $('chase-match').replaceChildren(...data.matches.map(m => {
    const o = document.createElement('option');
    o.value = m.id; o.textContent = `${m.date} · ${m.batting_team} v ${m.bowling_team}`;
    return o;
  }));

  // Canonical state: one match id and one recorded snapshot (identified by legal balls bowled).
  let matchId = data.matches[0].id, index = 0, svg = null, playing = null;
  const match = () => data.matches.find(m => m.id === matchId);
  const clampIndex = i => Math.max(0, Math.min(i, match().states.length - 1));

  const stateText = s => s.terminal
    ? `${s.overs_display} overs · ${s.runs}/${s.wickets} · ${match().won ? 'Chase won' : 'Chase lost'} — final result`
    : `${s.overs_display} overs · ${s.runs}/${s.wickets} · ${s.runs_needed} needed · ${s.balls_remaining} legal balls left · ${pct(s.probability)} estimated chase-win chance`;

  const tip = document.createElement('div');
  tip.className = 'chart-tip'; tip.setAttribute('role', 'tooltip'); tip.hidden = true;
  $('chase-stage').append(tip);

  function stopPlay() {
    if (playing) { clearInterval(playing); playing = null; }
    $('chase-play').setAttribute('aria-pressed', 'false');
    syncPlayLabel();
  }
  function syncPlayLabel() {
    const atEnd = index === match().states.length - 1;
    $('chase-play').textContent = playing ? 'Pause' : atEnd ? 'Replay from start' : 'Play';
  }

  function draw() {
    const m = match(), s = m.states[index];
    const w = Math.max(300, Math.min(780, Math.round($('chase-stage').clientWidth || 640)));
    Object.assign(geo, {W: w, H: w < 500 ? 300 : 320, X0: w < 500 ? 44 : 56, X1: w - 22, Y0: 24, Y1: (w < 500 ? 300 : 320) - 48});
    const plot = el('svg', {viewBox: `0 0 ${geo.W} ${geo.H}`, role: 'img', focusable: 'false',
      'aria-label': `Win probability for ${m.batting_team}; selected state ${s.overs_display} overs, ${s.terminal ? 'final result' : pct(s.probability)}`});
    plot.style.fontFamily = '"Segoe UI",system-ui,-apple-system,Arial,sans-serif';
    for (const p of [0, .25, .5, .75, 1]) {
      const y = fy(p);
      plot.append(el('line', {x1: geo.X0, y1: y, x2: geo.X1, y2: y, stroke: '#d9dddf'}), el('text', {x: geo.X0 - 8, y: y + 4, 'text-anchor': 'end', 'font-size': 12, fill: '#566173'}, `${p * 100}%`));
    }
    for (const over of [0, 5, 10, 15, 20]) plot.append(el('text', {x: fx(over * 6), y: geo.Y1 + 20, 'text-anchor': over === 20 ? 'end' : over === 0 ? 'start' : 'middle', 'font-size': 12, fill: '#566173'}, `${over} ov`));
    plot.append(el('text', {x: geo.X0, y: geo.Y1 + 42, 'font-size': 12, fill: '#566173'}, 'Overs bowled (positions use legal balls)'), el('text', {x: geo.X0, y: 12, 'font-size': 12, fill: '#566173'}, 'Estimated chase-win probability'));
    const by = fy(baseline);
    plot.append(el('line', {x1: geo.X0, y1: by, x2: geo.X1, y2: by, stroke: '#b9500e', 'stroke-dasharray': '6 5'}), el('text', {x: geo.X1, y: by - 6, 'text-anchor': 'end', 'font-size': 12, fill: '#b9500e'}, `Constant baseline ${pct(baseline)}`));
    const live = m.states.filter(x => !x.terminal), final = m.states.find(x => x.terminal);
    plot.append(el('polyline', {points: live.map(x => `${fx(x.balls_bowled)},${fy(x.probability)}`).join(' '), fill: 'none', stroke: '#1a2330', 'stroke-width': 2.5}));
    if (final && live.length) {
      const last = live[live.length - 1];
      plot.append(el('line', {x1: fx(last.balls_bowled), y1: fy(last.probability), x2: fx(final.balls_bowled), y2: fy(final.probability), stroke: '#566173', 'stroke-dasharray': '3 4'}));
    }
    m.states.forEach((x, i) => {
      const cx = fx(x.balls_bowled), cy = fy(x.probability);
      if (x.terminal) plot.append(el('path', {d: `M${cx},${cy - 7} L${cx + 7},${cy} L${cx},${cy + 7} L${cx - 7},${cy} Z`, fill: '#566173', 'data-i': i}));
      else plot.append(el('circle', {cx, cy, r: 3.5, fill: '#1a2330', 'data-i': i}));
    });
    if (final) plot.append(el('text', {x: fx(final.balls_bowled) - 14, y: final.probability > .5 ? fy(final.probability) + 4 : fy(final.probability) - 10, 'text-anchor': 'end', 'font-size': 12, fill: '#566173'}, `${m.won ? 'Chase won' : 'Chase lost'} — final result`));
    const sx = fx(s.balls_bowled), sy = fy(s.probability);
    plot.append(el('line', {x1: sx, y1: geo.Y0, x2: sx, y2: geo.Y1, stroke: '#b9500e', 'stroke-dasharray': '4 4'}));
    if (s.terminal) plot.append(el('path', {d: `M${sx},${sy - 10} L${sx + 10},${sy} L${sx},${sy + 10} L${sx - 10},${sy} Z`, fill: '#b9500e', stroke: '#fff', 'stroke-width': 2}));
    else plot.append(el('circle', {cx: sx, cy: sy, r: 7, fill: '#b9500e', stroke: '#fff', 'stroke-width': 2}));
    plot.append(el('circle', {cx: sx, cy: sy, r: 12, fill: 'none', stroke: '#1a2330', 'stroke-width': 1.5, 'stroke-dasharray': '3 2'}));
    const hover = el('circle', {r: 10, fill: 'none', stroke: '#1a2330', 'stroke-width': 1.5, visibility: 'hidden', 'pointer-events': 'none'});
    plot.append(hover);
    plot.hoverRing = hover;
    $('chase-plot').replaceChildren(plot);
    svg = plot;
  }

  function render({announceIt = false} = {}) {
    const m = match(); index = clampIndex(index);
    const s = m.states[index];
    $('chase-over').max = m.states.length - 1; $('chase-over').value = index;
    $('chase-over').setAttribute('aria-valuetext', stateText(s));
    $('chase-teams').textContent = `${m.batting_team} chasing ${m.target} v ${m.bowling_team}`;
    $('chase-score').textContent = `${s.runs}/${s.wickets} · ${s.overs_display} overs`;
    $('chase-state').textContent = s.terminal ? `Final recorded state · target ${m.target} · ${s.runs_needed} needed · ${s.balls_remaining} legal balls left · ${s.wickets_in_hand} wickets in hand` : `Target ${m.target} · ${s.runs_needed} needed · ${s.balls_remaining} legal balls left · ${s.wickets_in_hand} wickets in hand`;
    if (s.terminal) {
      $('chase-prob').textContent = m.won ? 'Chase won' : 'Chase lost';
      $('chase-prob-label').textContent = 'final result — known outcome, not a model forecast';
    } else {
      $('chase-prob').textContent = pct(s.probability);
      $('chase-prob-label').textContent = 'estimated chase-win chance (model)';
    }
    $('chase-outcome').textContent = `Match ${m.id} · ${m.date} · Actual outcome: ${m.won ? 'chase won' : 'chase lost'} · Held out from training`;
    $('chase-live').textContent = s.terminal ? `Final recorded state (${index + 1} of ${m.states.length}): result known, excluded from evaluation.` : `Recorded state ${index + 1} of ${m.states.length} · constant baseline ${pct(baseline)}`;
    for (const [id, off] of [['chase-prev', index === 0], ['chase-next', index === m.states.length - 1]]) $(id).setAttribute('aria-disabled', String(off));
    syncPlayLabel();
    draw();
    setParams({match: matchId === data.matches[0].id && index === 0 ? null : matchId, snap: index === 0 ? null : s.balls_bowled});
    if (announceIt) announce(`${stateText(s)}.`);
  }
  const go = (i, opts) => { stopPlay(); index = clampIndex(i); render(opts); };

  // pointer: nearest recorded snapshot in displayed coordinates
  function nearest(event, maxDist) {
    if (!svg) return null;
    const point = svg.createSVGPoint();
    point.x = event.clientX; point.y = event.clientY;
    const p = point.matrixTransform(svg.getScreenCTM().inverse());
    let best = null;
    match().states.forEach((s, i) => {
      const d = Math.hypot(fx(s.balls_bowled) - p.x, fy(s.probability) - p.y);
      if (best === null || d < best.d) best = {i, d};
    });
    return best && best.d <= maxDist ? best.i : null;
  }
  const stage = $('chase-stage');
  stage.addEventListener('click', event => { const i = nearest(event, event.detail === 0 ? 80 : 56); if (i !== null) go(i, {announceIt: true}); });
  stage.addEventListener('pointermove', event => {
    if (event.pointerType !== 'mouse') return;
    const i = nearest(event, 30);
    if (i === null) { tip.hidden = true; if (svg) svg.hoverRing.setAttribute('visibility', 'hidden'); return; }
    const s = match().states[i];
    svg.hoverRing.setAttribute('cx', fx(s.balls_bowled)); svg.hoverRing.setAttribute('cy', fy(s.probability)); svg.hoverRing.setAttribute('visibility', 'visible');
    tip.textContent = stateText(s); tip.hidden = false;
    const box = stage.getBoundingClientRect();
    tip.style.left = Math.min(Math.max(event.clientX - box.left - tip.offsetWidth / 2, 4), Math.max(box.width - tip.offsetWidth - 4, 4)) + 'px';
    const above = event.clientY - box.top - tip.offsetHeight - 14;
    tip.style.top = (above < 4 ? event.clientY - box.top + 18 : above) + 'px';
  });
  stage.addEventListener('pointerleave', () => { tip.hidden = true; if (svg) svg.hoverRing.setAttribute('visibility', 'hidden'); });
  stage.addEventListener('keydown', event => {
    const last = match().states.length - 1;
    const target = {ArrowRight: index + 1, ArrowUp: index + 1, ArrowLeft: index - 1, ArrowDown: index - 1, Home: 0, End: last}[event.key];
    if (target === undefined) return;
    event.preventDefault();
    go(target, {announceIt: true});
  });
  $('chase-over').addEventListener('input', () => go(Number($('chase-over').value)));
  $('chase-prev').addEventListener('click', () => { if ($('chase-prev').getAttribute('aria-disabled') !== 'true') go(index - 1, {announceIt: true}); });
  $('chase-next').addEventListener('click', () => { if ($('chase-next').getAttribute('aria-disabled') !== 'true') go(index + 1, {announceIt: true}); });
  $('chase-match').addEventListener('change', () => { stopPlay(); matchId = $('chase-match').value; index = 0; render({announceIt: true}); });
  $('chase-reset').addEventListener('click', () => go(0, {announceIt: true}));
  // Play is manual only and stops at the final recorded state.
  $('chase-play').addEventListener('click', () => {
    if (playing) { stopPlay(); announce('Replay paused.'); return; }
    if (index === match().states.length - 1) index = 0;
    $('chase-play').setAttribute('aria-pressed', 'true');
    render();
    playing = setInterval(() => {
      if (index >= match().states.length - 1) { stopPlay(); announce('Replay finished at the final recorded state.'); render(); return; }
      index += 1; render();
      if (index >= match().states.length - 1) { stopPlay(); announce(`Replay finished. ${stateText(match().states[index])}.`); }
    }, 1000);
    syncPlayLabel();
  });
  $('chase-share').addEventListener('click', () => copyLink($('chase-share')));
  makeExpandable($('chase-demo'), $('chase-expand'), () => requestAnimationFrame(() => draw()));
  let resizeTimer;
  addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(draw, 150); });

  // restore from URL with validation
  function fromUrl() {
    const params = getParams(), wanted = params.get('match');
    matchId = data.matches.some(m => m.id === wanted) ? wanted : data.matches[0].id;
    const balls = Number(params.get('snap'));
    const found = match().states.findIndex(s => s.balls_bowled === balls);
    index = params.has('snap') && found >= 0 ? found : 0;
    $('chase-match').value = matchId;
  }
  addEventListener('popstate', () => { stopPlay(); fromUrl(); render(); });
  fromUrl();
  render();
} catch (error) {
  $('chase-live').textContent = error.message + ' Please reload the page to try again.';
}
