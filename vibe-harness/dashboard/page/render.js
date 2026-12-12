/* render.js: the rail, the filter row, the columns and the cards. Every piece of project
   text goes in as text (textContent / text nodes), never as HTML. */
'use strict';

B.$ = (id) => document.getElementById(id);
B.el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};
const svg = (path, cls) => {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 16 16');
  s.setAttribute('aria-hidden', 'true');
  if (cls) s.setAttribute('class', cls);
  s.innerHTML = path; // fixed icon markup, never data
  return s;
};
B.ICON = {
  bug: '<path d="M8 1.6 15 14H1L8 1.6Z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M8 6v3.6M8 11.4v.4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
  call: '<circle cx="8" cy="8" r="6.4" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M6.2 6.3a1.9 1.9 0 1 1 2.6 1.8c-.5.2-.8.6-.8 1.1v.4M8 11.4v.3" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
  chev: '<path d="m4 6 4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
  fold: '<path d="M2.5 4.5 6 8l-3.5 3.5M13.5 4.5 10 8l3.5 3.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
  star: '<path d="m8 1.8 1.9 3.9 4.3.6-3.1 3 .7 4.3L8 11.6l-3.8 2 .7-4.3-3.1-3 4.3-.6L8 1.8Z" fill="currentColor"/>',
  clock: '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 4.6V8l2.3 1.6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
};
B.svg = svg;

/* Text with the search words marked. */
B.marked = (parent, text, words) => {
  if (!words.length || !text) { parent.append(text || ''); return parent; }
  const re = new RegExp(words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|'), 'gi');
  let i = 0;
  for (const m of text.matchAll(re)) {
    if (m.index > i) parent.append(text.slice(i, m.index));
    parent.append(B.el('mark', null, m[0]));
    i = m.index + m[0].length;
  }
  if (i < text.length) parent.append(text.slice(i));
  return parent;
};

/* The ledger's inline marks: **bold**, `code` and [[ID]] links to another item. */
const INLINE = /(\*\*[^*\n]+\*\*|`[^`\n]+`|\[\[[A-Za-z]{1,5}-\d+\]\])/g;
B.inline = (parent, text, proj, words = []) => {
  let i = 0;
  for (const m of (text || '').matchAll(INLINE)) {
    if (m.index > i) B.marked(parent, text.slice(i, m.index), words);
    const tok = m[0];
    if (tok.startsWith('**')) parent.append(B.marked(B.el('strong'), tok.slice(2, -2), words));
    else if (tok.startsWith('`')) parent.append(B.el('code', null, tok.slice(1, -1)));
    else {
      const id = tok.slice(2, -2), target = B.findRef(proj, id);
      const b = B.el(target ? 'button' : 'span', 'ref' + (target ? '' : ' dead'), id);
      if (target) { b.type = 'button'; b.dataset.ref = target.key; b.title = target.title; }
      else b.title = 'Not on this board (closed, or in another project)';
      parent.append(b);
    }
    i = m.index + tok.length;
  }
  if (i < (text || '').length) B.marked(parent, text.slice(i), words);
  return parent;
};

const trackLabel = (tracks) => {
  const ts = tracks.filter((x) => x !== 'main');
  return ts.includes('all') ? 'all tracks' : ts.join(' · ');
};

B.badge = (it) => {
  if (it.kind === 'bug') { const b = B.el('span', 'badge bug'); b.append(svg(B.ICON.bug), 'Bug'); return b; }
  if (it.kind === 'decide') { const b = B.el('span', 'badge call'); b.append(svg(B.ICON.call), 'Your call'); return b; }
  if (it.kind === 'idea') return B.el('span', 'badge idea', 'Idea');
  return null;
};
/* Picked for a track's next session. One track, or the item's only track: no need to name it. */
B.pickBadge = (it) => {
  if (!it.picked.length) return null;
  const b = B.el('span', 'badge pick');
  b.append(svg(B.ICON.star), it.proj.multi ? 'Next · ' + it.picked.join(', ') : 'Next up');
  b.title = 'You picked this: the next ' + (it.proj.multi ? it.picked.join(' and ') + ' ' : '') + 'session starts with it';
  return b;
};
/* Changed on the board, not yet applied by a session. */
B.waitBadge = (it) => {
  if (!it.waiting.length) return null;
  const b = B.el('span', 'badge wait');
  b.append(svg(B.ICON.clock), 'Waiting');
  const texts = it.proj.waiting.filter((w) => it.waiting.includes(w.rid)).map((w) => B.plain(w.text));
  b.title = 'Waiting for a session to apply: ' + texts.join('; ');
  return b;
};
/* The helper names items in backticks (the form a session reads); the page shows them plain. */
B.plain = (s) => String(s || '').replace(/`/g, '');
B.closedAs = (it) => (/^fixed/i.test(it.resolution) ? 'Fixed' : /^won't do/i.test(it.resolution) ? "Won't do" : 'Done');

/* ---- Cards ---- */
B.cardEl = (e, words) => {
  if (e.type === 'group') return groupEl(e);
  const x = e.d, p = x.proj;
  const c = B.el('article', 'card' + (e.type === 'now' ? ' now' : ''));
  c.dataset.key = e.key;
  c.tabIndex = 0;
  c.style.setProperty('--pc', p.color);
  const meta = B.el('div', 'meta');
  meta.append(B.el('span', 'pn', p.name));
  if (e.type === 'now') {
    if (x.track !== 'main') meta.append(B.el('span', 'trk', x.track));
    const h = B.health(x.status);
    if (h) meta.append(B.el('span', 'health ' + h.cls, h.word));
    const age = B.el('span', 'age', B.ago(x.updated));
    age.title = 'Last saved ' + B.fmtDate(x.updated);
    meta.append(age);
    if (B.days(x.updated) > 21) c.classList.add('stale');
    c.append(meta);
    const next = B.el('p', 'next clamp');
    next.append(B.inline(B.el('span'), x.next_step || x.active_goal || x.last_did || 'No next step written.', p, words));
    c.append(next);
    if (x.picks && x.picks.length) {
      // What you picked comes before the step above at this track's next start.
      const up = B.el('div', 'foot');
      const b = B.el('span', 'badge pick');
      b.append(svg(B.ICON.star), `${x.picks.length} picked first`);
      b.title = 'You picked: ' + x.picks.join(', ') + '. The next session starts with ' + (x.picks.length === 1 ? 'it' : 'them') + '.';
      up.append(b);
      c.append(up);
    }
    return c;
  }
  const tl = trackLabel(x.tracks);
  if (tl) meta.append(B.el('span', 'trk', tl));
  meta.append(B.el('span', 'id', x.new ? 'new' : x.id));
  c.append(meta);
  if (x.status === 'done') c.classList.add('closed');
  const title = B.el('h3', 'title clamp');
  title.append(B.inline(B.el('span'), x.title.replace(/^DECIDE:\s*/i, ''), p, words));
  c.append(title);
  const foot = B.el('div', 'foot');
  const badge = B.badge(x);
  if (badge && !(x.kind === 'bug' && e.col === 'problems')) foot.append(badge);
  if (x.status === 'parked' && x.col !== 'parked') foot.append(B.el('span', 'badge parked', 'Parked'));
  if (x.status === 'done') foot.append(B.el('span', 'badge closed', B.closedAs(x)));
  for (const b of [B.pickBadge(x), B.waitBadge(x)]) if (b) foot.append(b);
  // Age since it was opened (the move stamped every imported item as changed on the day it
  // moved); a closed item shows how long ago it closed.
  const age = B.el('span', 'age', B.ago(x.status === 'done' ? x.updated : x.created));
  age.title = `Opened ${B.fmtDate(x.created)}` + (x.updated && x.updated !== x.created ? `, last changed ${B.fmtDate(x.updated)}` : '');
  foot.append(age);
  c.append(foot);
  return c;
};

function groupEl(e) {
  const g = B.el('button', 'grp' + (e.closed ? ' closed' : ''));
  g.type = 'button';
  g.dataset.key = e.key;
  g.dataset.until = e.until;
  g.setAttribute('aria-expanded', String(!e.closed));
  g.append(svg(B.ICON.chev, 'chev'));
  const lbl = B.el('span', 'lbl');
  if (e.until) { lbl.append(B.el('em', null, 'Until ')); lbl.append(e.until); }
  else lbl.append('No event named');
  g.title = e.until ? 'Waiting until ' + e.until : 'Parked with no event named';
  g.append(lbl, B.el('span', 'n', String(e.n)));
  return g;
}

/* ---- Skeleton ---- */
B.cols = {};
B.buildBoard = () => {
  const board = B.$('board');
  for (const c of B.COLS) {
    const col = B.el('section', 'col');
    col.dataset.col = c.key;
    const head = B.el('header', 'col-head');
    const h2 = B.el('h2');
    if (c.key === 'problems') h2.append(svg(B.ICON.bug, 'ico'));
    if (c.key === 'calls') h2.append(svg(B.ICON.call, 'ico'));
    h2.append(c.label);
    const count = B.el('span', 'count', '0');
    const fold = B.el('button', 'fold-btn');
    fold.type = 'button';
    fold.title = 'Collapse this column';
    fold.setAttribute('aria-label', `Collapse ${c.label}`);
    fold.append(svg(B.ICON.fold));
    head.append(h2, count, B.el('span', 'hint', c.hint), fold);
    const body = B.el('div', 'col-body');
    col.append(head, body);
    board.append(col);
    B.cols[c.key] = { col, body, count };
  }
};

/* ---- The board: reconcile each column with what it should show, then animate ---- */
const emptyText = (key, anyLedger) => {
  if (key === 'problems' && anyLedger) return 'No open bugs marked. Projects still on a ledger mark no bugs until they move.';
  if (key === 'done' && !B.anyFilter()) return 'Nothing closed in the last 14 days.';
  return B.anyFilter() ? 'Nothing here with these filters.' : 'Nothing here.';
};

B.renderBoard = (animate = true) => {
  const cols = B.columns(), words = B.words(), rev = String(B.rev);
  const anyLedger = B.projects.some((p) => B.projectShown(p) && p.source !== 'vault');
  const mutate = () => {
    const entered = [], leaving = [];
    for (const c of B.COLS) {
      const { body } = B.cols[c.key];
      let want = cols[c.key].map((e) => Object.assign(e, { col: c.key }));
      if (!want.length) want = [{ type: 'empty', key: `empty:${c.key}` }];
      const have = new Map();
      for (const el of body.children) if (el.dataset.key && !el.classList.contains('ghost')) have.set(el.dataset.key, el);
      const keep = new Set(want.map((w) => w.key));
      for (const [k, el] of have) if (!keep.has(k)) leaving.push(el);
      let prev = null;
      for (const w of want) {
        let el = have.get(w.key);
        if (!el) { el = make(w, c.key, anyLedger, words); entered.push(el); }
        // Redrawn when it is a group or the empty line, when a search marks words, or when a fresh read came in.
        else if (w.type !== 'item' && w.type !== 'now' || words.length || el.dataset.q || el.dataset.rev !== rev) refresh(el, make(w, c.key, anyLedger, words));
        el.dataset.q = words.length ? '1' : '';
        el.dataset.rev = rev;
        const ref = prev ? prev.nextSibling : body.firstChild;
        if (ref !== el) body.insertBefore(el, ref);
        prev = el;
      }
    }
    return { entered, leaving };
  };
  const bodies = B.COLS.map((c) => B.cols[c.key].body);
  if (animate) B.flip(bodies, mutate);
  else mutate().leaving.forEach((el) => el.remove());
  for (const c of B.COLS) B.tween(B.cols[c.key].count, cols.counts[c.key]);
  B.markSelected && B.markSelected();
};

/* Same entry, new content (search marks, a group's count): keep the element so it can glide. */
function refresh(el, n) {
  el.replaceChildren(...n.childNodes);
  el.className = n.className;
  el.title = n.title;
  for (const a of ['aria-expanded']) if (n.hasAttribute(a)) el.setAttribute(a, n.getAttribute(a));
}

function make(w, colKey, anyLedger, words) {
  if (w.type === 'empty') {
    const e = B.el('p', 'empty', emptyText(colKey, anyLedger));
    e.dataset.key = w.key;
    return e;
  }
  return B.cardEl(w, words);
}

/* ---- The top line: what this page is, and the two buttons of the live board ---- */
B.renderHeader = () => {
  const n = B.projects.length, moved = B.projects.filter((p) => p.source === 'vault').length;
  const when = new Date(B.data.built).toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
  B.$('built').textContent = B.live
    ? `Live. Read ${when} from ${n} projects, ${moved} of them on the harness.`
    : `A snapshot from ${when}: ${n} projects, ${moved} of them on the harness.`;
  if (!B.live) {
    // Said where it cannot be missed: opened as a file, the page looks the same and nothing on it can be changed.
    const go = B.el('a', 'link', 'open the live board');
    go.href = 'http://127.0.0.1:47615/';
    const b = B.$('banner');
    b.hidden = false;
    b.replaceChildren('This is a snapshot: you can read it, but nothing on it can be changed. To change things or ask questions, double-click Board in the Knowledge Base folder, or', go, 'if it is already running.');
  }
  const e = B.$('errors'), errs = B.data.errors || [];
  e.hidden = !errs.length;
  e.textContent = errs.length ? `Could not read: ${errs.map((x) => x.project).join(', ')}` : '';
  e.title = errs.map((x) => `${x.project}: ${x.error}`).join('\n');
  const waiting = B.waitingAll().length, skipped = B.projects.reduce((a, p) => a + p.skipped.length, 0);
  const wb = B.$('wait-btn');
  wb.hidden = !B.live || !(waiting || skipped);
  wb.textContent = waiting ? `${waiting} waiting` : `${skipped} not applied`;
  wb.title = 'Changes you made here that no session has applied yet';
  B.$('new-btn').hidden = !B.projects.some(B.canAct);
  B.$('stop-btn').hidden = !B.live;
};

/* ---- Rail ---- */
B.renderRail = () => {
  const rail = B.$('rail'), s = B.state;
  rail.replaceChildren();
  rail.classList.toggle('has-sel', s.projects.size > 0);
  const quiet = B.projects.filter((p) => !p.active);
  for (const p of B.projects) {
    if (!p.active && !s.quiet && !s.projects.has(p.name)) continue;
    const b = B.el('button', 'proj' + (p.active ? '' : ' quiet'));
    b.type = 'button';
    b.dataset.project = p.name;
    b.style.setProperty('--pc', p.color);
    b.setAttribute('aria-pressed', String(s.projects.has(p.name)));
    const head = B.el('div', 'proj-head');
    head.append(B.el('span', 'dot'), B.el('span', 'proj-name', p.name));
    const src = B.el('span', 'src', B.SOURCES[p.source][0]);
    src.title = B.SOURCES[p.source][1];
    head.append(src);
    const tracks = p.multi ? `${p.tracks.length} tracks` : 'one track';
    const sub = B.el('div', 'proj-sub', `${tracks} · last commit ${B.agoWords(p.last_commit)}`);
    const c = B.railCounts(p), counts = B.el('div', 'proj-counts');
    const num = (n, label, hot) => {
      const sp = B.el('span', n ? hot || '' : 'z');
      sp.append(B.el('b', null, String(n)), ' ' + label);
      return sp;
    };
    counts.append(num(c.bug, c.bug === 1 ? 'bug' : 'bugs', 'hot-bug'), num(c.call, c.call === 1 ? 'call' : 'calls', 'hot-call'), num(c.open, 'open'), num(c.parked, 'parked'));
    b.append(head, sub, counts);
    b.title = `${p.name}: ${B.SOURCES[p.source][1]}. Click to show only this project; click again to show all.`;
    rail.append(b);
  }
  if (quiet.length) {
    const q = B.el('button', 'quiet-btn', s.quiet ? 'Hide quiet projects' : `+${quiet.length} quiet`);
    q.type = 'button';
    q.id = 'quiet-btn';
    q.title = 'Projects with no commit in the last 30 days';
    rail.append(q);
  }
};

/* ---- Filter row ---- */
const chip = (label, pressed, n, data) => {
  const b = B.el('button', 'chip' + (n === 0 ? ' zero' : ''));
  b.type = 'button';
  b.setAttribute('aria-pressed', String(pressed));
  Object.assign(b.dataset, data);
  b.append(label, B.el('span', 'n', String(n)));
  return b;
};
B.renderFilters = () => {
  const s = B.state;
  const kind = B.$('f-kind');
  kind.replaceChildren(B.el('span', 'lbl', 'Kind'));
  for (const [k, label] of B.KINDS) kind.append(chip(label, s.kinds.has(k), B.facet('k', (it) => it.kind === k), { f: 'kinds', v: k }));
  const st = B.$('f-status');
  st.replaceChildren(B.el('span', 'lbl', 'Status'));
  for (const [k, label] of B.STATUSES) st.append(chip(label, s.statuses.has(k), B.facet('s', (it) => it.status === k), { f: 'statuses', v: k }));
  // The two marks show only while something carries them (or while one is the filter in use).
  const fl = B.$('f-flags');
  fl.replaceChildren();
  for (const [k, label, test] of B.FLAGS) {
    const n = B.facet('f', test, k === 'waiting');
    if (n || s.flags.has(k)) fl.append(chip(label, s.flags.has(k), n, { f: 'flags', v: k }));
  }
  const tr = B.$('f-tracks');
  tr.replaceChildren();
  for (const p of B.projects) {
    if (!p.multi || !B.projectShown(p)) continue;
    tr.append(B.el('span', 'lbl', p.name));
    for (const t of p.tracks) {
      const n = B.facet('t', (it) => it.proj === p && (it.tracks.includes(t) || it.tracks.includes('all')));
      tr.append(chip(t, s.tracks.has(`${p.name}/${t}`), n, { f: 'tracks', v: `${p.name}/${t}` }));
    }
  }
  B.$('clear').hidden = !B.anyFilter();
};
