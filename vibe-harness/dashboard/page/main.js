/* main.js: the wiring. Clicks, keys, the address bar, and the first render. */
'use strict';

/* What the reader set on this page: which columns are folded, and the theme. The board's own
   window is private and forgets everything when it closes, so the helper keeps these; a page
   without the helper keeps them in the browser. */
const stored = () => { try { return JSON.parse(localStorage.getItem('board.ui') || '{}'); } catch (e) { return {}; } };
B.ui = B.live && B.live.ui && Object.keys(B.live.ui).length ? B.live.ui : stored();
B.saveUi = () => {
  try { localStorage.setItem('board.ui', JSON.stringify(B.ui)); } catch (e) { /* private window: the helper has it */ }
  if (B.live) B.call('/api/ui', { ui: B.ui }).catch(() => {});
};

/* Any column folds to a slim rail that keeps its name and count. Parked, Later and Done start
   folded: they hold most of the cards, and they are the ones nobody acts on first. A column
   this browser has not met before (Done arrived later) starts in its default state too. */
const FOLDED_AT_FIRST = ['parked', 'later', 'done'];
const colKeys = B.COLS.map((c) => c.key);
const met = Array.isArray(B.ui.seen) ? B.ui.seen : Array.isArray(B.ui.folded) ? ['now', 'problems', 'calls', 'parked', 'later'] : [];
B.folded = new Set([...(B.ui.folded || []), ...FOLDED_AT_FIRST.filter((k) => !met.includes(k))].filter((k) => colKeys.includes(k)));

B.applyFold = () => {
  for (const c of B.COLS) {
    const { col } = B.cols[c.key], on = B.folded.has(c.key);
    col.classList.toggle('fold', on);
    // A folded column is one button (click, Enter or Space opens it); an open one is a plain region.
    if (on) { col.tabIndex = 0; col.setAttribute('role', 'button'); col.title = `Open ${c.label}`; }
    else { col.removeAttribute('tabindex'); col.removeAttribute('role'); col.removeAttribute('title'); }
  }
};
function setFolded(key, on) {
  if (on) B.folded.add(key); else B.folded.delete(key);
  B.ui.folded = [...B.folded];
  B.ui.seen = colKeys;
  B.saveUi();
  B.applyFold();
}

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
  const { col } = B.cols[key], held = document.activeElement === col;
  setFolded(key, false);
  // Open, the column is no longer a button: hand the keyboard to its collapse button, or it falls to the page.
  if (held) col.querySelector('.fold-btn').focus({ preventScroll: true });
  const body = B.cols[key].body, red = B.motion.reduced;
  let i = 0;
  for (const el of body.children) {
    if (!el.dataset.key || i > 14) continue;
    el.animate(red ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }],
      { duration: B.ms(red ? 160 : 380), delay: B.ms(140 + i++ * 26), easing: B.EASE, fill: 'backwards' });
  }
}

function toggle(set, v) { if (set.has(v)) set.delete(v); else set.add(v); }

/* ---- Events ---- */
B.$('theme-btn').addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('board.theme', next); } catch (e) { /* private window: the helper has it */ }
  B.ui.theme = next;
  B.saveUi();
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
    s.projects.clear(); s.tracks.clear(); s.kinds.clear(); s.statuses.clear(); s.flags.clear(); s.q = '';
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
  if (fb) {
    const col = fb.closest('.col');
    setFolded(col.dataset.col, true);
    col.focus({ preventScroll: true }); // its button is gone: keep the keyboard on the column it folded
    return;
  }
  const folded = e.target.closest('.col.fold');
  if (folded) { unfold(folded.dataset.col); return; }
  const card = e.target.closest('.card');
  if (card && !card.classList.contains('ghost')) B.openDetail(card.dataset.key);
});

B.$('new-btn').addEventListener('click', () => B.openNew());
B.$('wait-btn').addEventListener('click', () => B.openWaiting());
B.$('stop-btn').addEventListener('click', () => B.stopHelper());

const detailClick = (e) => {
  if (openRef(e) || B.actClick(e)) return;
  const s = e.target.closest('[data-step]');
  if (s) { B.step(Number(s.dataset.step)); return; }
  if (e.target.closest('[data-close]')) { B.closeDetail(); return; }
  const c = e.target.closest('[data-copy]');
  if (c) {
    const done = () => { c.textContent = 'Copied'; setTimeout(() => { c.textContent = 'Copy'; }, 1400); };
    if (navigator.clipboard) navigator.clipboard.writeText(c.dataset.copy).then(done, () => { c.textContent = 'Select it'; });
  }
};
B.$('sheet').addEventListener('click', detailClick);
B.$('scrim').addEventListener('click', () => B.closeDetail());

const typing = (e) => e.target.closest && e.target.closest('input, textarea, [contenteditable="true"]');
document.addEventListener('keydown', (e) => {
  if (document.querySelector('dialog[open]')) return; // a dialog has the keyboard
  if (B.actKey(e)) return;
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const q = B.$('q');
  if (e.key === '/' && !typing(e)) { e.preventDefault(); q.focus(); q.select(); return; }
  if (e.key === 'c' && !typing(e) && !B.view.open && !B.$('new-btn').hidden) { e.preventDefault(); B.openNew(); return; }
  if (e.key === 'Escape') {
    // Escape in a box you are writing in leaves the box first; a second one closes the card.
    if (typing(e) && e.target.closest('#sheet')) { e.target.blur(); return; }
    if (B.view.open) { B.closeDetail(); return; }
    if (document.activeElement === q) { if (q.value) { q.value = ''; B.state.q = ''; B.render(); } else q.blur(); }
    return;
  }
  if (typing(e)) return;
  if (B.view.open && (e.key === 'j' || e.key === 'ArrowDown')) { e.preventDefault(); B.step(1); return; }
  if (B.view.open && (e.key === 'k' || e.key === 'ArrowUp')) { e.preventDefault(); B.step(-1); return; }
  const at = document.activeElement;
  if ((e.key === 'Enter' || e.key === ' ') && at && at.classList.contains('card')) {
    e.preventDefault();
    B.openDetail(at.dataset.key);
  } else if ((e.key === 'Enter' || e.key === ' ') && at && at.classList.contains('fold')) {
    e.preventDefault();
    unfold(at.dataset.col);
  }
});

addEventListener('hashchange', () => { B.readHash(); B.$('q').value = B.state.q; B.render(); });

/* ---- Start ---- */
B.readHash();
B.$('q').value = B.state.q;
B.buildBoard();
B.applyFold();
B.renderHeader();
B.render(false);
B.goLive();
B.buddy();
requestAnimationFrame(() => B.intro());
