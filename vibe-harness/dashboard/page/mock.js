/* mock.js: the review controls. Only in the mock: slow motion, a reduced-motion preview and
   replay, plus any A/B toggle still waiting on a pick. The built page drops this file.
   Picked 2026-12-12 (their toggles and the losing halves are gone): every column folds,
   a card expands into a sheet, cards glide. */
'use strict';

const MOCK_CSS = `
.mock { position: fixed; left: 16px; bottom: 16px; z-index: 60; width: 318px; color: #e8e8e8;
  font: 12px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; background: #262626;
  border: 1px dashed #6b6b6b; border-radius: 12px; box-shadow: 0 14px 40px rgba(0,0,0,.45); }
.mock-tab { width: 100%; display: flex; align-items: center; gap: 8px; padding: 9px 12px; border: 0; background: none;
  color: inherit; cursor: pointer; font-weight: 650; text-align: left; }
.mock-tab span { margin-left: auto; font-weight: 400; color: #9a9a9a; }
.mock.min .mock-body { display: none; }
.mock-body { padding: 0 12px 12px; }
.mock-row { display: grid; grid-template-columns: 64px 1fr; align-items: center; gap: 8px; margin: 7px 0; }
.mock-row > span { color: #9a9a9a; }
.seg { display: flex; background: #1a1a1a; border-radius: 8px; padding: 2px; gap: 2px; }
.seg button { flex: 1; height: 26px; border: 0; border-radius: 6px; background: none; color: #bdbdbd; cursor: pointer; font-size: 11.5px; white-space: nowrap; }
.seg button[aria-pressed="true"] { background: #e8e8e8; color: #111; font-weight: 650; }
.mock-actions { display: flex; gap: 6px; margin-top: 10px; }
.mock-actions button, .mock-actions label { height: 28px; display: inline-flex; align-items: center; gap: 6px; padding: 0 10px;
  border: 1px solid #4a4a4a; border-radius: 7px; background: none; color: #e8e8e8; cursor: pointer; font-size: 11.5px; }
.mock-notes { margin-top: 10px; border-top: 1px solid #3a3a3a; padding-top: 8px; color: #bdbdbd; }
.mock-notes p { margin: 0 0 7px; }
.mock-notes b { color: #f0f0f0; }
.mock-hint { color: #8a8a8a; margin: 8px 0 0; }`;

/* An A/B toggle is a group here plus a line per option in NOTES; none is waiting on a pick now. */
const GROUPS = [
  { k: 'spd', label: 'Slow-mo', opts: [[1, '1×'], [2, '2×'], [4, '4×']] },
];
const NOTES = {};

const save = () => B.saveUi();

B.mockPanel = () => {
  const st = document.createElement('style');
  st.textContent = MOCK_CSS;
  document.head.append(st);
  const panel = B.el('aside', 'mock' + (B.ui.min ? ' min' : ''));
  panel.setAttribute('aria-label', 'Mock controls');
  const tab = B.el('button', 'mock-tab', 'Mock controls');
  tab.type = 'button';
  tab.append(B.el('span', null, 'not part of the page'));
  const body = B.el('div', 'mock-body');
  for (const g of GROUPS) {
    const row = B.el('div', 'mock-row');
    const seg = B.el('div', 'seg');
    seg.dataset.k = g.k;
    for (const [v, label] of g.opts) {
      const b = B.el('button', null, label);
      b.type = 'button';
      b.dataset.v = String(v);
      seg.append(b);
    }
    row.append(B.el('span', null, g.label), seg);
    body.append(row);
  }
  const actions = B.el('div', 'mock-actions');
  const rm = B.el('label');
  const cb = B.el('input');
  cb.type = 'checkbox';
  cb.checked = !!B.ui.reduced;
  rm.append(cb, 'Reduced motion');
  rm.title = 'Shows what someone with "reduce motion" switched on gets: fades only, nothing slides';
  const replay = B.el('button', null, 'Replay intro');
  replay.type = 'button';
  actions.append(rm, replay);
  const notes = B.el('div', 'mock-notes');
  const hint = B.el('p', 'mock-hint', 'Try: collapse a column and open it again, open a card, click a project, a kind or a track, or type in the search. Slow-mo 4× to judge the motion.');
  body.append(actions, notes, hint);
  panel.append(tab, body);
  document.body.append(panel);

  const sync = () => {
    panel.querySelectorAll('.seg').forEach((seg) => {
      seg.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(String(B.ui[seg.dataset.k]) === b.dataset.v)));
    });
    notes.replaceChildren();
    notes.hidden = !Object.keys(NOTES).length;
    for (const k of Object.keys(NOTES)) {
      const p = B.el('p');
      const g = GROUPS.find((x) => x.k === k), opt = g.opts.find((o) => o[0] === B.ui[k]);
      p.append(B.el('b', null, opt[1] + ': '), NOTES[k][B.ui[k]]);
      notes.append(p);
    }
  };
  panel.addEventListener('click', (e) => {
    if (e.target.closest('.mock-tab')) { B.ui.min = !B.ui.min; panel.classList.toggle('min', B.ui.min); save(); return; }
    const b = e.target.closest('.seg button');
    if (b) {
      const k = b.parentElement.dataset.k;
      B.ui[k] = k === 'spd' ? Number(b.dataset.v) : b.dataset.v;
      B.applyUi();
      save();
      sync();
      return;
    }
    if (e.target === replay) B.intro();
  });
  cb.addEventListener('change', () => { B.ui.reduced = cb.checked; B.applyUi(); save(); });
  sync();
};
