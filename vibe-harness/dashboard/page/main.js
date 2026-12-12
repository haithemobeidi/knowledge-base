/* main.js: the wiring. Clicks, keys, the address bar, and the first render. */
'use strict';

/* Display choices. The mock panel (mock.js) changes these; the built page keeps the picks. */
B.ui = Object.assign({ layout: 'five', detail: 'drawer', motion: 'glide', spd: 1, reduced: false }, B.ui || {});
B.unfolded = new Set();

B.applyFold = () => {
  for (const k of ['parked', 'later']) B.cols[k].col.classList.toggle('fold', B.ui.layout === 'focus' && !B.unfolded.has(k));
};
B.applyUi = () => {
  document.body.classList.toggle('lay-focus', B.ui.layout === 'focus');
  B.motion.style = B.ui.motion;
  B.motion.spd = B.ui.spd;
  B.motion.forced = !!B.ui.reduced;
  document.documentElement.style.setProperty('--spd', B.ui.spd);
  document.documentElement.classList.toggle('rm', !!B.ui.reduced);
  B.applyFold();
};

B.render = (animate = true) => {
  // A picked track whose project is no longer shown would hide everything: drop it.
  for (const t of [...B.state.tracks]) {
    const p = B.projects.find((x) => t.startsWith(x.name + '/'));
    if (!p || !B.projectShown(p)) B.state.tracks.delete(t);
  }
  B.renderRail();
  B.renderFilters();
  B.renderBoard(animate);
  B.writeHash();
};

/* Opening a folded column: it widens, then its cards rise in. */
function unfold(key) {
  B.unfolded.add(key);
  B.applyFold();
  const body = B.cols[key].body, red = B.motion.reduced;
  let i = 0;
  for (const el of body.children) {
    if (!el.dataset.key || i > 14) continue;
    el.animate(red ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }],
      { duration: B.ms(red ? 160 : 380), delay: B.ms(140 + i++ * 26), easing: B.EASE, fill: 'backwards' });
  }
}

function toggle(set, v) { if (set.has(v)) set.delete(v); else set.add(v); }

function header() {
  const n = B.projects.length, moved = B.projects.filter((p) => p.source === 'vault').length;
  const when = new Date(B.data.built).toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
  B.$('built').textContent = `Built ${when} from ${n} projects, ${moved} of them on the harness. Read-only.`;
  if (B.data.errors && B.data.errors.length) {
    const e = B.$('errors');
    e.hidden = false;
    e.textContent = `Could not read: ${B.data.errors.map((x) => x.project).join(', ')}`;
    e.title = B.data.errors.map((x) => `${x.project}: ${x.error}`).join('\n');
  }
}

/* ---- Events ---- */
B.$('theme-btn').addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('board.theme', next); } catch (e) { /* private mode: the choice lasts this visit */ }
});

B.$('rail').addEventListener('click', (e) => {
  const p = e.target.closest('.proj');
  if (p) { toggle(B.state.projects, p.dataset.project); B.render(); return; }
  if (e.target.closest('#quiet-btn')) {
    B.state.quiet = !B.state.quiet;
    if (!B.state.quiet) for (const x of B.projects) if (!x.active) B.state.projects.delete(x.name);
    B.render();
  }
});

B.$('filters').addEventListener('click', (e) => {
  const c = e.target.closest('.chip');
  if (c) { toggle(B.state[c.dataset.f], c.dataset.v); B.render(); return; }
  if (e.target.closest('#clear')) {
    const s = B.state;
    s.projects.clear(); s.tracks.clear(); s.kinds.clear(); s.statuses.clear(); s.q = '';
    B.$('q').value = '';
    B.render();
  }
});

let qTimer = 0;
B.$('q').addEventListener('input', (e) => {
  clearTimeout(qTimer);
  qTimer = setTimeout(() => { B.state.q = e.target.value.trim(); B.render(); }, 140);
});

const openRef = (e) => {
  const r = e.target.closest('.ref[data-ref]');
  if (!r) return false;
  e.stopPropagation();
  B.openDetail(r.dataset.ref);
  return true;
};

B.$('board').addEventListener('click', (e) => {
  if (openRef(e)) return;
  const g = e.target.closest('.grp');
  if (g) { toggle(B.state.closed, g.dataset.until); B.renderBoard(); return; }
  const fb = e.target.closest('.fold-btn');
  if (fb) { B.unfolded.delete(fb.closest('.col').dataset.col); B.applyFold(); return; }
  const folded = e.target.closest('.col.fold');
  if (folded) { unfold(folded.dataset.col); return; }
  const card = e.target.closest('.card');
  if (card && !card.classList.contains('ghost')) { B.openDetail(card.dataset.key); return; }
  if (e.target.classList.contains('col-body') && B.view.open) B.closeDetail();
});

const detailClick = (e) => {
  if (openRef(e)) return;
  const s = e.target.closest('[data-step]');
  if (s) { B.step(Number(s.dataset.step)); return; }
  if (e.target.closest('[data-close]')) { B.closeDetail(); return; }
  const c = e.target.closest('[data-copy]');
  if (c) {
    const done = () => { c.textContent = 'Copied'; setTimeout(() => { c.textContent = 'Copy'; }, 1400); };
    if (navigator.clipboard) navigator.clipboard.writeText(c.dataset.copy).then(done, () => { c.textContent = 'Select it'; });
  }
};
B.$('drawer').addEventListener('click', detailClick);
B.$('sheet').addEventListener('click', detailClick);
B.$('scrim').addEventListener('click', () => B.closeDetail());

const typing = (e) => e.target.closest && e.target.closest('input, textarea, [contenteditable="true"]');
document.addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const q = B.$('q');
  if (e.key === '/' && !typing(e)) { e.preventDefault(); q.focus(); q.select(); return; }
  if (e.key === 'Escape') {
    if (B.view.open) { B.closeDetail(); return; }
    if (document.activeElement === q) { if (q.value) { q.value = ''; B.state.q = ''; B.render(); } else q.blur(); }
    return;
  }
  if (typing(e)) return;
  if (B.view.open && (e.key === 'j' || e.key === 'ArrowDown')) { e.preventDefault(); B.step(1); return; }
  if (B.view.open && (e.key === 'k' || e.key === 'ArrowUp')) { e.preventDefault(); B.step(-1); return; }
  if ((e.key === 'Enter' || e.key === ' ') && document.activeElement && document.activeElement.classList.contains('card')) {
    e.preventDefault();
    B.openDetail(document.activeElement.dataset.key);
  }
});

addEventListener('hashchange', () => { B.readHash(); B.$('q').value = B.state.q; B.render(); });

/* ---- Start ---- */
B.readHash();
B.$('q').value = B.state.q;
header();
B.buildBoard();
B.applyUi();
B.render(false);
if (B.mockPanel) B.mockPanel();
requestAnimationFrame(() => B.intro());
