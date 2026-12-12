/* mock.js: the review controls. Only in the mock: A/B toggles, slow motion, a reduced-motion
   preview, replay, and a note on each option. The built page drops this file and keeps the picks. */
'use strict';

try { B.ui = JSON.parse(localStorage.getItem('board.ui') || '{}'); } catch (e) { B.ui = {}; }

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

const GROUPS = [
  { k: 'layout', label: 'Layout', opts: [['five', 'A · Five columns'], ['focus', 'B · Focus']] },
  { k: 'detail', label: 'Details', opts: [['drawer', 'A · Side panel'], ['sheet', 'B · Expand']] },
  { k: 'motion', label: 'Motion', opts: [['glide', 'A · Glide'], ['cascade', 'B · Cascade']] },
  { k: 'spd', label: 'Slow-mo', opts: [[1, '1×'], [2, '2×'], [4, '4×']] },
];

const NOTES = {
  layout: {
    five: 'Every column the same width: one look shows everything, in the same shape every day. Risk: Parked and Later hold most of the cards and take as much room as the three you act on.',
    focus: 'Now, Problems and Your calls get the room; Parked and Later fold to slim rails that keep their counts, and a click opens one. Risk: a folded column hides what is in it until you open it.',
  },
  detail: {
    drawer: 'Slides in from the right and leaves the board live: click another card, or step with J and K, and the panel changes in place. Risk: covers the right-hand columns while open.',
    sheet: 'The card itself grows into a page in the middle: the clearest sense of where you came from, and it shrinks back into its card on close. Risk: hides the whole board while open.',
  },
  motion: {
    glide: 'Everything moves together and entering cards follow a beat later. Calm, and the quickest to settle.',
    cascade: 'Cards move in a short wave down each column, left to right. More expressive; a big filter change takes a moment longer to settle.',
  },
};

const save = () => { try { localStorage.setItem('board.ui', JSON.stringify(B.ui)); } catch (e) { /* this visit only */ } };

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
  const hint = B.el('p', 'mock-hint', 'Try: click a project, a kind or a track, or type in the search, and watch the cards move. Slow-mo 4× to judge it.');
  body.append(actions, notes, hint);
  panel.append(tab, body);
  document.body.append(panel);

  const sync = () => {
    panel.querySelectorAll('.seg').forEach((seg) => {
      seg.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(String(B.ui[seg.dataset.k]) === b.dataset.v)));
    });
    notes.replaceChildren();
    for (const k of ['layout', 'detail', 'motion']) {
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
      if (B.view.open && k === 'detail') B.closeDetail();
      B.ui[k] = k === 'spd' ? Number(b.dataset.v) : b.dataset.v;
      if (k === 'layout') B.unfolded.clear();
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
