/* main.js: the wiring. Clicks, keys, the address bar, and the first render. */
'use strict';

/* What the reader set on this page, kept in this browser for the next visit: which columns
   are folded, and the mock panel's review controls. */
const stored = () => { try { return JSON.parse(localStorage.getItem('board.ui') || '{}'); } catch (e) { return {}; } };
B.ui = Object.assign({ spd: 1, reduced: false }, stored());
B.saveUi = () => { try { localStorage.setItem('board.ui', JSON.stringify(B.ui)); } catch (e) { /* private mode: this visit only */ } };

/* Any column folds to a slim rail that keeps its name and count. Parked and Later start
   folded: they hold most of the cards, and they are the two nobody acts on first. */
const colKeys = new Set(B.COLS.map((c) => c.key));
B.folded = new Set((Array.isArray(B.ui.folded) ? B.ui.folded : ['parked', 'later']).filter((k) => colKeys.has(k)));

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
  B.saveUi();
  B.applyFold();
}
B.applyUi = () => {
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
header();
B.buildBoard();
B.applyUi();
B.render(false);
if (B.mockPanel) B.mockPanel();
requestAnimationFrame(() => B.intro());
