/* model.js: the data, the filters and what each column holds. No DOM here. */
'use strict';
const B = (window.B = {});

B.COLS = [
  { key: 'now', label: 'Now', hint: "Each track's next step" },
  { key: 'problems', label: 'Problems', hint: 'Open bugs' },
  { key: 'calls', label: 'Your calls', hint: 'Waiting on you' },
  { key: 'parked', label: 'Parked', hint: 'Not now' },
  { key: 'later', label: 'Later', hint: 'Open, not urgent' },
  { key: 'done', label: 'Done', hint: 'Closed in the last 14 days' },
];
B.KINDS = [['bug', 'Bug'], ['decide', 'Your call'], ['task', 'Task'], ['idea', 'Idea']];
B.STATUSES = [['open', 'Open'], ['parked', 'Parked']];
B.SOURCES = {
  vault: ['Vault', 'Read from its Vault: this project has moved to the harness'],
  ledger: ['Ledger', "Read from its ledger with the move's own parser: not moved yet, so its bugs are not marked as bugs"],
  state: ['Notes', 'Only its next step, from its notes: it keeps no ledger'],
};

/* Which column an item lives in. A parked call still counts as yours. */
B.columnOf = (it) =>
  it.status === 'done' ? 'done' : it.kind === 'decide' ? 'calls' : it.status === 'parked' ? 'parked' : it.kind === 'bug' ? 'problems' : 'later';

const t = (iso) => (iso ? Date.parse(iso.length === 10 ? iso + 'T12:00:00' : iso) || 0 : 0);
B.time = t;

/* Takes a read of the projects: the one built into the page, then each fresh one the helper
   sends. Everything the page shows is derived from the latest read, never from a click. */
B.rev = 0;
B.load = (data) => {
  B.data = data;
  if (data.live) B.live = data.live; // the helper's secret comes once, with the page
  B.rev++;
  B.projects = data.projects
    .map((p) => {
      p.active = p.commits_30d > 0;
      p.multi = p.tracks.length > 1;
      p.color = `var(--p${p.slot || 0})`;
      p.waiting = p.waiting || [];
      p.skipped = p.skipped || [];
      for (const it of p.items) {
        it.proj = p;
        it.picked = it.picked || [];
        it.waiting = it.waiting || [];
        it.key = `it:${p.name}:${it.id}`;
        it.col = B.columnOf(it);
        it.text = [it.id, it.title, it.body, it.until, it.resolution, p.name, it.tracks.join(' ')].join('\n').toLowerCase();
      }
      for (const n of p.now) {
        n.proj = p;
        n.key = `now:${p.name}:${n.track}`;
        n.text = [p.name, n.track, n.next_step, n.active_goal, n.status, n.last_did].join('\n').toLowerCase();
      }
      return p;
    })
    .sort((a, b) => b.active - a.active || t(b.last_commit) - t(a.last_commit));
  B.byKey = new Map();
  for (const p of B.projects) for (const x of [...p.items, ...p.now]) B.byKey.set(x.key, x);
};
B.load(JSON.parse(document.getElementById('board-data').textContent));
B.findRef = (proj, id) => B.byKey.get(`it:${proj.name}:${id}`) || null;
/* Changes can be made only on the live board, and only to a project that has moved to the harness. */
B.canAct = (p) => !!B.live && !!p.can_act;
B.waitingAll = () => B.projects.flatMap((p) => p.waiting.map((w) => ({ ...w, proj: p })));

/* ---- Filter state (kept in the address, so a reload or a bookmark keeps it) ---- */
B.state = { projects: new Set(), tracks: new Set(), kinds: new Set(), statuses: new Set(), flags: new Set(), q: '', quiet: false, closed: new Set() };

B.readHash = () => {
  const h = new URLSearchParams(location.hash.slice(1));
  const set = (k) => new Set((h.get(k) || '').split('|').filter(Boolean));
  const s = B.state;
  s.projects = set('p'); s.tracks = set('t'); s.kinds = set('k'); s.statuses = set('s'); s.flags = set('f');
  s.q = h.get('q') || ''; s.quiet = h.get('quiet') === '1';
};
B.writeHash = () => {
  const s = B.state, h = new URLSearchParams();
  if (s.projects.size) h.set('p', [...s.projects].join('|'));
  if (s.tracks.size) h.set('t', [...s.tracks].join('|'));
  if (s.kinds.size) h.set('k', [...s.kinds].join('|'));
  if (s.statuses.size) h.set('s', [...s.statuses].join('|'));
  if (s.flags.size) h.set('f', [...s.flags].join('|'));
  if (s.q) h.set('q', s.q);
  if (s.quiet) h.set('quiet', '1');
  const str = h.toString();
  history.replaceState(null, '', str ? '#' + str : location.pathname + location.search);
};
B.anyFilter = () => {
  const s = B.state;
  return !!(s.projects.size || s.tracks.size || s.kinds.size || s.statuses.size || s.flags.size || s.q);
};

B.words = () => B.state.q.toLowerCase().split(/\s+/).filter(Boolean);
B.projectShown = (p) => (B.state.projects.size ? B.state.projects.has(p.name) : p.active || B.state.quiet);

/* Tracks AND with everything else: picking "desktop" shows desktop's work only. An item for
   every track ("all") shows under any picked track of its project. */
B.trackOk = (p, tracks) => {
  const sel = B.state.tracks;
  if (!sel.size) return true;
  return tracks.some((tr) => sel.has(`${p.name}/${tr}`) || (tr === 'all' && [...sel].some((x) => x.startsWith(p.name + '/'))));
};

/* The two marks an item can carry: picked for a track's next session, and changed on the
   board but not yet applied by a session. */
B.FLAGS = [['picked', 'Next up', (it) => it.picked.length > 0], ['waiting', 'Waiting', (it) => it.waiting.length > 0]];

/* skip: the one filter to ignore, for counting what a chip would show ('p', 't', 'k', 's', 'f'). */
B.itemOk = (it, skip, words) => {
  const s = B.state;
  if (skip !== 'p' && !B.projectShown(it.proj)) return false;
  if (skip !== 't' && !B.trackOk(it.proj, it.tracks)) return false;
  if (skip !== 'k' && s.kinds.size && !s.kinds.has(it.kind)) return false;
  if (skip !== 's' && s.statuses.size && !s.statuses.has(it.status)) return false;
  if (skip !== 'f') for (const [k, , test] of B.FLAGS) if (s.flags.has(k) && !test(it)) return false;
  return words.every((w) => it.text.includes(w));
};
B.nowOk = (n, words) => B.projectShown(n.proj) && B.trackOk(n.proj, [n.track]) && words.every((w) => n.text.includes(w));

/* What you picked leads its column. Then newest first by when it was opened: "updated" is
   the move's date for every imported item. A closed item sorts by when it closed. */
const byId = (a, b) => a.id.localeCompare(b.id, undefined, { numeric: true });
const newestFirst = (a, b) => (b.picked.length > 0) - (a.picked.length > 0) || t(b.created) - t(a.created) || byId(a, b);
const lastClosedFirst = (a, b) => t(b.updated) - t(a.updated) || byId(a, b);

/* The entries each column shows, in order. Parked is grouped by the event its items wait on. */
B.columns = () => {
  const words = B.words();
  const out = { now: [], problems: [], calls: [], parked: [], later: [], done: [] };
  const counts = { now: 0, problems: 0, calls: 0, parked: 0, later: 0, done: 0 };
  for (const p of B.projects) {
    if (!B.projectShown(p)) continue;
    for (const n of p.now) if (B.nowOk(n, words)) out.now.push({ type: 'now', key: n.key, d: n });
    for (const it of p.items) if (B.itemOk(it, null, words)) out[it.col].push(it);
  }
  for (const k of ['problems', 'calls', 'later']) out[k] = out[k].sort(newestFirst).map((it) => ({ type: 'item', key: it.key, d: it }));
  out.done = out.done.sort(lastClosedFirst).map((it) => ({ type: 'item', key: it.key, d: it }));
  const groups = new Map();
  for (const it of out.parked) {
    const g = it.until || '';
    if (!groups.has(g)) groups.set(g, []);
    groups.get(g).push(it);
  }
  const parked = [];
  [...groups]
    .sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]))
    .forEach(([until, items]) => {
      const closed = B.state.closed.has(until);
      parked.push({ type: 'group', key: `grp:${until}`, until, n: items.length, closed });
      if (!closed) for (const it of items.sort(newestFirst)) parked.push({ type: 'item', key: it.key, d: it });
    });
  counts.parked = out.parked.length;
  out.parked = parked;
  for (const k of ['now', 'problems', 'calls', 'later', 'done']) counts[k] = out[k].length;
  out.counts = counts;
  return out;
};

/* Per-project numbers for the rail, under every filter but the project one. */
B.railCounts = (p) => {
  const words = B.words(), c = { bug: 0, call: 0, open: 0, parked: 0 };
  for (const it of p.items) {
    if (it.status === 'done' || !B.itemOk(it, 'p', words)) continue;
    if (it.kind === 'bug' && it.status === 'open') c.bug++;
    if (it.kind === 'decide') c.call++;
    if (it.status === 'parked') c.parked++;
    else c.open++;
  }
  return c;
};

/* How many items a chip would show if it were the only one picked in its group. Closed items
   are history: only the Waiting mark counts them (a fix you marked is closed AND waiting). */
B.facet = (skip, test, withDone = false) => {
  const words = B.words();
  let n = 0;
  for (const p of B.projects) for (const it of p.items) if ((withDone || it.status !== 'done') && B.itemOk(it, skip, words) && test(it)) n++;
  return n;
};

/* ---- Small helpers ---- */
const localDay = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
/* Short age for cards: "today", "5h", "3d", "2w", "4mo". A date without a time is a whole day. */
B.ago = (iso) => {
  const ms = t(iso);
  if (!ms) return '';
  if (iso.length === 10 && iso === localDay(new Date())) return 'today';
  const d = (Date.now() - ms) / 864e5;
  if (d < 1 / 24) return 'now';
  if (d < 1) return Math.round(d * 24) + 'h';
  if (d < 14) return Math.round(d) + 'd';
  if (d < 60) return Math.round(d / 7) + 'w';
  return Math.round(d / 30) + 'mo';
};
/* The same age in words, for sentences: "today", "just now", "3d ago". */
B.agoWords = (iso) => {
  const a = B.ago(iso);
  return a === 'today' ? 'today' : a === 'now' ? 'just now' : a ? a + ' ago' : '';
};
B.days = (iso) => (t(iso) ? (Date.now() - t(iso)) / 864e5 : Infinity);
B.health = (status) => {
  const m = /^\s*\**\s*(green|amber|yellow|red)\b/i.exec(status || '');
  if (!m) return null;
  const w = m[1].toLowerCase();
  return { word: w, cls: w === 'green' ? 'good' : w === 'red' ? 'bad' : 'warn' };
};
B.fmtDate = (iso) => {
  const ms = t(iso);
  return ms ? new Date(ms).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '';
};
