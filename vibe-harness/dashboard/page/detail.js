/* detail.js: a card's whole text. The card itself expands into a sheet in the middle of the
   page and shrinks back into its card on close. J / K or the arrow keys step through the same
   column without closing. */
'use strict';

B.view = { open: null, srcEl: null };

/* ---- Content ---- */
const sec = (title, node) => {
  const s = B.el('section', 'd-sec');
  s.append(B.el('h3', null, title), node);
  return s;
};
const paras = (text, proj, firstLine) => {
  const wrap = B.el('div', 'd-body');
  const lines = String(text || '').split('\n');
  lines.forEach((ln, i) => {
    let s = ln.replace(/^\s+/, '');
    if (!s.trim()) return;
    let cls = '';
    if (firstLine && i === 0) { s = s.replace(/^- \[[ x~-]\]\s*/, ''); cls = 'first'; }
    else if (/^(→|->)/.test(s)) cls = 'log';
    else if (/^[-*•]\s/.test(s)) { cls = 'sub'; s = '• ' + s.replace(/^[-*•]\s/, ''); }
    const p = B.el('p', cls);
    const dm = cls === 'log' && /^(→|->)\s*((?:PARKED\s+)?\d{4}-\d{2}-\d{2}(?:\s*\([^)]*\))?:?)/.exec(s);
    if (dm) { p.append(B.el('span', 'date', dm[2]), ' '); s = s.slice(dm[0].length).trimStart(); }
    B.inline(p, s, proj);
    wrap.append(p);
  });
  return wrap;
};
const facts = (rows) => {
  const dl = B.el('dl', 'd-facts');
  for (const [k, v] of rows) if (v) dl.append(B.el('dt', null, k), B.el('dd', null, v));
  return dl;
};

B.buildDetail = (key) => {
  const x = B.byKey.get(key), p = x.proj, frag = document.createDocumentFragment();
  const top = B.el('div', 'd-top'), meta = B.el('div', 'd-meta');
  const dot = B.el('span', 'dot');
  dot.style.setProperty('--pc', p.color);
  meta.append(dot, B.el('span', null, p.name));
  const nav = B.el('div', 'd-nav');
  for (const [dir, label, tip] of [[-1, '↑', 'Previous in this column (K)'], [1, '↓', 'Next in this column (J)']]) {
    const b = B.el('button', null, label);
    b.type = 'button'; b.title = tip; b.dataset.step = dir;
    b.disabled = !B.neighbour(key, dir);
    nav.append(b);
  }
  const close = B.el('button', 'd-close', 'Close  Esc');
  close.type = 'button'; close.dataset.close = '1';
  nav.append(close);
  top.append(meta, nav);
  frag.append(top);

  if (key.startsWith('now:')) {
    if (x.track !== 'main') meta.append(B.el('span', null, '· ' + x.track));
    const h = B.health(x.status);
    if (h) meta.append(B.el('span', 'health ' + h.cls, h.word));
    const title = B.el('h2', 'd-title');
    B.inline(title, x.next_step || x.active_goal || 'No next step written.', p);
    frag.append(title, facts([['Last saved', `${B.fmtDate(x.updated)} (${B.agoWords(x.updated)})`], ['From', B.SOURCES[p.source][1]]]));
    if (x.picks && x.picks.length) frag.append(sec('You picked these first', pickList(x)));
    if (x.active_goal && x.active_goal !== x.next_step) frag.append(sec('Goal', paras(x.active_goal, p)));
    if (x.status) frag.append(sec('Status', paras(x.status, p)));
    if (x.last_did) frag.append(sec('Last session', paras(x.last_did, p)));
    if (x.ephemeral_context && x.ephemeral_context.length) frag.append(sec('Context', paras(x.ephemeral_context.join('\n'), p)));
    if (x.blockers && x.blockers.length) frag.append(sec('Blocked by', paras(x.blockers.join('\n'), p)));
    if (x.pings && x.pings.length) frag.append(sec('Messages from other tracks', paras(x.pings.map((m) => (typeof m === 'string' ? m : JSON.stringify(m))).join('\n'), p)));
    if (x.if_fails) frag.append(sec('If it fails', paras(x.if_fails, p)));
    if (x.confirm) frag.append(sec('Confirm', paras(x.confirm, p)));
    frag.append(foot(p, x.track === 'main' ? 'vibe load' : `vibe load --track ${x.track}`));
    return frag;
  }

  meta.append(B.el('span', 'id', x.new ? 'new' : x.id));
  for (const b of [B.badge(x), B.pickBadge(x)]) if (b) meta.append(b);
  if (x.status === 'parked') meta.append(B.el('span', 'badge parked', 'Parked'));
  if (x.status === 'done') meta.append(B.el('span', 'badge closed', B.closedAs(x)));
  const title = B.el('h2', 'd-title');
  B.inline(title, x.title.replace(/^DECIDE:\s*/i, ''), p);
  frag.append(title);
  frag.append(facts([
    ['Tracks', x.tracks.filter((t) => t !== 'main').join(', ')],
    ['Waiting until', x.status === 'parked' ? x.until || 'no event named' : ''],
    ['Closed', x.status === 'done' ? `${B.fmtDate(x.updated)}: ${x.resolution || 'done'}` : ''],
    ['Opened', B.fmtDate(x.created)],
    ['Last changed', x.status !== 'done' && x.updated && x.updated !== x.created ? `${B.fmtDate(x.updated)} (${B.agoWords(x.updated)})` : ''],
    ['From', B.SOURCES[p.source][1]],
  ]));
  const wait = waitingLines(x);
  if (wait) frag.append(wait);
  if (B.canAct(p)) frag.append(B.actionsFor(x));
  if (x.body) frag.append(sec('The whole item', paras(x.body, p, true)));
  if (!x.new) frag.append(foot(p, `vibe show ${x.id}`));
  return frag;
};

/* What you changed on this item that no session has applied yet, each with a way back. */
function waitingLines(x) {
  const p = x.proj, ws = p.waiting.filter((w) => x.waiting.includes(w.rid));
  if (!ws.length) return null;
  const box = B.el('div', 'd-wait');
  for (const w of ws) {
    const line = B.el('p');
    line.append(B.svg(B.ICON.clock, 'ico'), `Waiting for a ${p.name} session: ${B.plain(w.text)}.`);
    if (B.live) {
      const u = B.el('button', 'link', 'Undo');
      u.type = 'button'; u.dataset.act = 'undo'; u.dataset.rid = w.rid;
      line.append(u);
    }
    box.append(line);
  }
  if (!p.engine) box.append(B.el('p', 'd-wait-note', B.needsUpdate(p)));
  return box;
}
B.needsUpdate = (p) => `${p.name} cannot apply board changes yet: its harness needs one update. In a ${p.name} session, say "update the harness from the Knowledge Base".`;

/* A track's picks, in the order its next session will meet them. */
function pickList(x) {
  const p = x.proj, wrap = B.el('div', 'd-body');
  for (const id of x.picks) {
    const it = B.findRef(p, id), line = B.el('p', 'pick-line');
    B.inline(line, `[[${id}]] `, p);
    line.append(it ? it.title.replace(/^DECIDE:\s*/i, '') : '(closed, or not on this board)');
    if (B.canAct(p)) {
      const u = B.el('button', 'link', 'Remove');
      u.type = 'button'; u.dataset.act = 'unpick-now'; u.dataset.id = id;
      u.title = 'Take it off this list. The item itself stays as it is.';
      line.append(u);
    }
    wrap.append(line);
  }
  return wrap;
}

function foot(p, cmd) {
  const f = B.el('div', 'd-foot');
  if (p.source === 'vault') {
    f.append(B.live ? 'In a session:' : 'Read-only snapshot. In a session:', B.el('code', null, cmd));
    const b = B.el('button', null, 'Copy');
    b.type = 'button'; b.dataset.copy = cmd;
    f.append(b);
  } else if (p.source === 'ledger') f.append("Read-only. It lives in this project's docs/SESSION_LEDGER.md until the project moves.");
  else f.append("Read-only. From this project's docs/CURRENT_STATE.md.");
  return f;
}

/* The entry before / after this one in its column, as the column shows it now. */
B.neighbour = (key, dir) => {
  const el = document.querySelector(`.col-body [data-key="${CSS.escape(key)}"]:not(.ghost)`);
  if (!el) return null;
  let n = dir > 0 ? el.nextElementSibling : el.previousElementSibling;
  while (n && !(n.classList.contains('card') && !n.classList.contains('ghost'))) n = dir > 0 ? n.nextElementSibling : n.previousElementSibling;
  return n;
};
B.cardOf = (key) => document.querySelector(`.col-body .card[data-key="${CSS.escape(key)}"]:not(.ghost)`);
B.markSelected = () => {
  document.querySelectorAll('.card.selected').forEach((c) => c.classList.remove('selected'));
  const c = B.view.open && B.cardOf(B.view.open);
  if (c) c.classList.add('selected');
};

/* ---- Open / close ---- */
const scrim = () => B.$('scrim');
/* Fades from wherever the element is now, so a quick close-then-open never jumps. */
const fade = (el, on, ms) => {
  const cur = Number(getComputedStyle(el).opacity);
  el.getAnimations().forEach((a) => a.cancel());
  return el.animate([{ opacity: cur }, { opacity: on ? 1 : 0 }], { duration: B.ms(ms), easing: on ? B.EASE : B.EASE_IN, fill: 'forwards' });
};
const settle = (...els) => els.forEach((el) => el.getAnimations().forEach((a) => a.cancel()));

/* A card that is not drawn (its column folded, its group closed) has no place to grow from. */
const drawn = (el) => !!el && el.getClientRects().length > 0;

B.openDetail = (key) => {
  const v = B.view, src = B.cardOf(key);
  if (v.open === key) return;
  if (v.open) return swap(key);
  v.open = key;
  scrim().hidden = false;
  fade(scrim(), true, 280);
  openSheet(key, drawn(src) && !B.motion.reduced ? src : null);
  B.markSelected();
};

/* Another card while open: the content changes in place, the frame stays. */
function swap(key) {
  const sc = B.$('sheet-scroll');
  B.view.open = key;
  const red = B.motion.reduced;
  sc.animate(red ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: 0, transform: 'translateY(6px)' }, { opacity: 1, transform: 'none' }], { duration: B.ms(220), easing: B.EASE });
  sc.replaceChildren(B.buildDetail(key));
  sc.scrollTop = 0;
  if (B.view.srcEl) B.view.srcEl.style.opacity = '';
  B.view.srcEl = B.cardOf(key);
  if (B.view.srcEl) B.view.srcEl.style.opacity = '0';
  const c = B.cardOf(key);
  if (c) c.scrollIntoView({ block: 'nearest', behavior: B.motion.reduced ? 'auto' : 'smooth' });
  B.markSelected();
}

/* A look-alike of the card for the shell's first and last frames: not focusable, not findable. */
function copyCard(src) {
  const c = src.cloneNode(true);
  c.removeAttribute('data-key');
  c.removeAttribute('tabindex');
  c.classList.remove('selected');
  c.style.opacity = '';
  return c;
}

const sheetRect = () => {
  const w = Math.min(780, innerWidth * 0.92), h = Math.min(innerHeight * 0.86, 920);
  return { left: (innerWidth - w) / 2, top: (innerHeight - h) / 2, width: w, height: h };
};
const px = (r) => ({ left: r.left + 'px', top: r.top + 'px', width: r.width + 'px', height: r.height + 'px' });

/* The shell grows from the card's rectangle; the content is laid out once at its final size
   and fades in before the shell lands, so the hand-off overlaps instead of meeting. */
function openSheet(key, src) {
  const s = B.$('sheet'), sc = B.$('sheet-scroll'), ghost = B.$('sheet-ghost'), end = sheetRect();
  settle(s, sc, ghost);
  sc.replaceChildren(B.buildDetail(key));
  Object.assign(sc.style, { width: end.width + 'px', height: end.height + 'px' });
  sc.scrollTop = 0;
  Object.assign(s.style, px(end));
  s.hidden = false;
  if (!src) { s.animate([{ opacity: 0 }, { opacity: 1 }], { duration: B.ms(180), easing: B.EASE }); return; }
  const r = src.getBoundingClientRect();
  ghost.replaceChildren(copyCard(src));
  ghost.style.width = r.width + 'px';
  B.view.srcEl = src;
  src.style.opacity = '0';
  const D = B.ms(480);
  s.animate([{ ...px(r), borderRadius: '10px' }, { ...px(end), borderRadius: '14px' }], { duration: D, easing: B.EASE });
  ghost.animate([{ opacity: 1 }, { opacity: 0 }], { duration: B.ms(150), easing: B.EASE_IN, fill: 'forwards' });
  sc.animate([{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], { duration: B.ms(300), delay: D * 0.42, easing: B.EASE, fill: 'backwards' });
}

B.closeDetail = () => {
  const v = B.view;
  if (!v.open) return;
  const key = v.open;
  v.open = null;
  B.markSelected();
  if (!scrim().hidden) fade(scrim(), false, 220).onfinish = () => { if (!B.view.open) scrim().hidden = true; };
  closeSheet(key);
};

function closeSheet(key) {
  const s = B.$('sheet'), sc = B.$('sheet-scroll'), ghost = B.$('sheet-ghost');
  const src = B.cardOf(key) || B.view.srcEl;
  const body = src && src.closest('.col-body');
  const r = src && src.isConnected && drawn(src) ? src.getBoundingClientRect() : null;
  const inView = r && body && r.bottom > body.getBoundingClientRect().top && r.top < body.getBoundingClientRect().bottom;
  const done = () => {
    if (B.view.open) return;
    s.hidden = true;
    settle(s, sc, ghost);
    ghost.replaceChildren();
    if (B.view.srcEl) B.view.srcEl.style.opacity = '';
    B.view.srcEl = null;
  };
  if (!inView || B.motion.reduced) {
    if (B.view.srcEl) B.view.srcEl.style.opacity = '';
    fade(s, false, 160).onfinish = done;
    return;
  }
  if (B.view.srcEl !== src) { if (B.view.srcEl) B.view.srcEl.style.opacity = ''; B.view.srcEl = src; src.style.opacity = '0'; }
  ghost.replaceChildren(copyCard(src));
  ghost.style.width = r.width + 'px';
  const D = B.ms(380), from = s.getBoundingClientRect();
  sc.animate([{ opacity: 1 }, { opacity: 0 }], { duration: B.ms(120), easing: B.EASE_IN, fill: 'forwards' });
  ghost.animate([{ opacity: 0 }, { opacity: 1 }], { duration: B.ms(140), delay: D - B.ms(160), easing: B.EASE, fill: 'both' });
  const a = s.animate([{ ...px(from), borderRadius: '14px' }, { ...px(r), borderRadius: '10px' }], { duration: D, easing: B.EASE, fill: 'forwards' });
  a.onfinish = () => {
    // The real card shows under the shell first, then the shell goes: they overlap, never meet.
    if (B.view.srcEl) B.view.srcEl.style.opacity = '';
    s.animate([{ opacity: 1 }, { opacity: 0 }], { duration: B.ms(90), fill: 'forwards' }).onfinish = done;
  };
}

B.step = (dir) => {
  const v = B.view;
  if (!v.open) return;
  const n = B.neighbour(v.open, dir);
  if (n) swap(n.dataset.key);
};

/* A fresh read came in while a card is open: draw it again in place. Whatever was being
   typed, the form left open, the caret and the scroll position all stay. */
B.redrawDetail = () => {
  const key = B.view.open;
  if (!key) return;
  if (!B.byKey.has(key)) { B.closeDetail(); return; }
  const sc = B.$('sheet-scroll'), top = sc.scrollTop;
  const at = document.activeElement && sc.contains(document.activeElement) ? document.activeElement.dataset.field : null;
  const drafts = new Map([...sc.querySelectorAll('[data-field]')].map((f) => [f.dataset.field, f.value]));
  const shown = [...sc.querySelectorAll('[data-form]:not([hidden])')].map((f) => f.dataset.form);
  sc.replaceChildren(B.buildDetail(key));
  for (const f of sc.querySelectorAll('[data-form]')) if (shown.includes(f.dataset.form)) f.hidden = false;
  for (const f of sc.querySelectorAll('[data-field]')) {
    if (drafts.get(f.dataset.field)) f.value = drafts.get(f.dataset.field);
    if (f.dataset.field === at) f.focus({ preventScroll: true });
  }
  sc.scrollTop = top;
  if (B.view.srcEl && !B.view.srcEl.isConnected) B.view.srcEl = null; // its card moved columns: a new element now
};
