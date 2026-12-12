/* actions.js: changing things from the board. A change is sent to the helper, which leaves it
   in the project's outbox for that project's sessions to apply; the page then redraws from
   what the helper reads back, never from the click itself. On the snapshot file (no helper)
   none of this is shown. Words on the buttons are the owner's intent, not the Vault's verbs:
   Do this next (pick), Done already (done), Don't do this (won't do), Not now (park). */
'use strict';

const KINDS = [['bug', 'Bug'], ['task', 'Task'], ['idea', 'Idea'], ['decide', 'Your call']];
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

/* ---- Talking to the helper ---- */
function banner(kind) {
  const el = B.$('banner');
  el.hidden = !kind;
  el.replaceChildren();
  if (kind === 'stopped') el.append("The board's helper has stopped, so nothing here can be changed or refreshed. Double-click Board in the Knowledge Base folder, then reload this page.");
  if (kind === 'reload') {
    const b = B.el('button', 'link', 'Reload');
    b.type = 'button';
    b.addEventListener('click', () => location.reload());
    el.append('The helper was restarted since this page opened. ', b);
  }
}

async function call(path, body) {
  const headers = { 'X-Board-Token': B.live.token };
  let res;
  try {
    res = await fetch(path, body === undefined ? { headers } : { method: 'POST', headers: { ...headers, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  } catch (e) {
    banner('stopped');
    throw new Error('stopped');
  }
  const data = await res.json().catch(() => ({}));
  if (res.status === 403 && data.error === 'reload') { banner('reload'); throw new Error('reload'); }
  banner(null);
  if (!res.ok) throw new Error(data.error || 'The change was refused.');
  return data;
}
B.call = call;

/* A fresh read from the helper: everything is drawn again from it. */
B.adopt = (snap) => {
  B.load(snap);
  B.render();
  B.renderHeader();
  B.redrawDetail();
  if (B.$('wait-dlg').open) fillWaiting();
};

let reading = false, lastRead = Date.now();
B.refresh = async () => {
  if (!B.live || reading || Date.now() - lastRead < 4000) return;
  reading = true;
  try { B.adopt(await call('/api/snapshot')); } catch (e) { /* the banner says why */ }
  reading = false;
  lastRead = Date.now();
};

const whenApplied = (p) => (p.engine ? `It applies when a ${p.name} session next starts, or within moments if one is working.` : B.needsUpdate(p));

B.send = async (proj, req) => {
  try {
    const r = await call('/api/request', { project: proj.name, ...req });
    B.adopt(r.snapshot);
    lastRead = Date.now();
    toast(`${cap(B.plain(r.text))}. ${whenApplied(proj)}`, { label: 'Undo', run: () => B.undo(proj, r.rid) });
    return true;
  } catch (e) {
    if (e.message !== 'reload' && e.message !== 'stopped') toast(B.plain(e.message), null, true);
    return false;
  }
};

B.undo = async (proj, rid) => {
  try {
    const r = await call('/api/undo', { project: proj.name, rid });
    B.adopt(r.snapshot);
    toast(r.ok ? 'Taken back. Nothing was changed.' : 'Too late to take back: a session has already applied it.');
  } catch (e) { /* the banner says why */ }
};

/* The Stop button: the helper shuts down, and the page says what that means. */
B.stopHelper = async () => {
  try { await call('/api/quit', {}); } catch (e) { /* already gone: the same banner applies */ }
  banner('stopped');
  window.close(); // the board's own window goes with it; an ordinary tab stays and shows the banner
};

/* ---- Toasts ---- */
function toast(text, action, bad) {
  const box = B.$('toasts'), el = B.el('div', 'toast' + (bad ? ' bad' : ''));
  el.setAttribute('role', bad ? 'alert' : 'status');
  el.append(B.el('span', null, text));
  const close = () => {
    if (!el.isConnected) return;
    el.animate([{ opacity: 1 }, { opacity: 0 }], { duration: B.ms(160), fill: 'forwards' }).onfinish = () => el.remove();
  };
  if (action) {
    const b = B.el('button', 'link', action.label);
    b.type = 'button';
    b.addEventListener('click', () => { action.run(); close(); });
    el.append(b);
  }
  box.append(el);
  while (box.children.length > 3) box.firstElementChild.remove();
  el.animate(B.motion.reduced ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }], { duration: B.ms(220), easing: B.EASE });
  setTimeout(close, bad ? 12000 : 9000);
}
B.toast = toast;

/* ---- The action area inside an opened card ---- */
const btn = (label, data, cls) => {
  const b = B.el('button', 'btn' + (cls ? ' ' + cls : ''), label);
  b.type = 'button';
  Object.assign(b.dataset, data);
  return b;
};
const row = (label, ...nodes) => {
  const r = B.el('div', 'act-row');
  if (label) r.append(B.el('span', 'act-lbl', label));
  r.append(...nodes.filter(Boolean));
  return r;
};
const seg = (opts, current, data) => {
  const s = B.el('div', 'seg');
  for (const [v, label] of opts) {
    const b = btn(label, data(v));
    b.className = '';
    b.setAttribute('aria-pressed', String(current(v)));
    s.append(b);
  }
  return s;
};
const field = (tag, name, placeholder) => {
  const f = B.el(tag, 'field');
  f.dataset.field = name;
  f.placeholder = placeholder;
  if (tag === 'textarea') f.rows = 2;
  return f;
};

B.actionsFor = (x) => {
  const p = x.proj, sec = B.el('section', 'act');
  sec.setAttribute('aria-label', 'Change this item');
  if (x.new) {
    sec.append(B.el('p', 'act-note', 'This item is waiting to be added. It can be changed here once a session has added it; until then, Undo above takes it back.'));
    return sec;
  }
  if (x.status === 'done') {
    sec.append(row(null, btn('Reopen', { act: 'unpark' }), B.el('span', 'act-note', 'Brings it back as an open item.')));
    return sec;
  }
  // 1. What should happen to it.
  const main = row(null);
  if (!p.multi) {
    const on = x.picked.length > 0;
    const b = btn(on ? 'Picked for next session' : 'Do this next', { act: 'pick', track: p.tracks[0] }, on ? 'on' : 'primary');
    b.setAttribute('aria-pressed', String(on));
    b.title = on ? 'Click to take it off the next session' : 'The next session starts with this, before its own next step';
    main.append(b);
  }
  main.append(
    btn('Done already', { act: 'done', reason: 'fixed' }),
    btn("Don't do this", { act: 'done', reason: 'wontdo' }),
    x.status === 'parked' ? btn('Bring it back', { act: 'unpark' }) : btn('Not now', { act: 'park-open' }),
  );
  sec.append(main);
  if (p.multi) {
    // Its own tracks first: they are the likely answer.
    const order = [...p.tracks].sort((a, b) => x.tracks.includes(b) - x.tracks.includes(a));
    const chips = seg(order.map((t) => [t, t]), (t) => x.picked.includes(t), (t) => ({ act: 'pick', track: t }));
    chips.classList.add('multi');
    sec.append(row('Do this next for', chips));
  }
  const park = row('Not now, until', field('input', 'until', 'what has to happen first? (empty: until you bring it back)'), btn('Park it', { act: 'park' }));
  park.dataset.form = 'park';
  park.hidden = true;
  sec.append(park);
  // 2. What you want to say about it.
  if (x.kind === 'decide') {
    sec.append(row('Your decision', field('textarea', 'answer', 'Your ruling. It goes on the item, and the item goes first for its track.'), btn('Send decision', { act: 'answer' }, 'primary')));
  }
  sec.append(row('Tell the agent', field('textarea', 'note', 'An instruction or a fact for whoever works on this'), btn('Add note', { act: 'note' })));
  // 3. What it is.
  sec.append(row('Kind', seg(KINDS, (k) => x.kind === k, (k) => ({ act: 'kind', kind: k }))));
  if (p.multi) sec.append(row('Track', seg(p.tracks.map((t) => [t, t]), (t) => x.tracks.length === 1 && x.tracks[0] === t, (t) => ({ act: 'retag', track: t }))));
  return sec;
};

/* A click inside an opened card. Returns true when it was one of ours. */
B.actClick = (e) => {
  const b = e.target.closest('[data-act]');
  if (!b || !B.view.open) return false;
  const x = B.byKey.get(B.view.open), d = b.dataset, sc = B.$('sheet-scroll');
  if (!x) return true;
  const p = x.proj, f = (name) => sc.querySelector(`[data-field="${name}"]`);
  const written = (name, op, extra = {}) => {
    const el = f(name), text = el.value.trim();
    if (!text) { el.focus(); return; }
    el.value = ''; // sent: the redraw must not bring the draft back
    B.send(p, { op, id: x.id, text, ...extra }).then((ok) => { if (!ok) { const again = f(name); if (again && !again.value) again.value = text; } });
  };
  if (d.act === 'undo') B.undo(p, d.rid);
  else if (d.act === 'unpick-now') B.send(p, { op: 'unpick', id: d.id, track: x.track });
  else if (d.act === 'pick') B.send(p, { op: x.picked.includes(d.track) ? 'unpick' : 'pick', id: x.id, track: d.track });
  else if (d.act === 'done') B.send(p, { op: 'done', id: x.id, reason: d.reason });
  else if (d.act === 'unpark') B.send(p, { op: 'unpark', id: x.id });
  else if (d.act === 'park-open') {
    const form = sc.querySelector('[data-form="park"]');
    form.hidden = !form.hidden;
    if (!form.hidden) f('until').focus();
  } else if (d.act === 'park') {
    const until = f('until').value.trim();
    f('until').value = '';
    sc.querySelector('[data-form="park"]').hidden = true;
    B.send(p, { op: 'park', id: x.id, until });
  } else if (d.act === 'kind') { if (d.kind !== x.kind) B.send(p, { op: 'kind', id: x.id, kind: d.kind }); }
  else if (d.act === 'retag') { if (!(x.tracks.length === 1 && x.tracks[0] === d.track)) B.send(p, { op: 'retag', id: x.id, to_track: d.track }); }
  else if (d.act === 'note') written('note', 'note');
  else if (d.act === 'answer') written('answer', 'answer');
  return true;
};

/* Enter in the one-line field, Ctrl+Enter in a text box: the same as its button. */
B.actKey = (e) => {
  const name = e.target.dataset && e.target.dataset.field;
  if (!name || e.key !== 'Enter' || !e.target.closest('#sheet')) return false;
  if (e.target.tagName === 'TEXTAREA' && !(e.ctrlKey || e.metaKey)) return false;
  e.preventDefault();
  e.target.closest('.act-row').querySelector('[data-act]').click();
  return true;
};

/* ---- New item ---- */
B.openNew = () => {
  const projs = B.projects.filter(B.canAct), dlg = B.$('new-dlg');
  if (!projs.length || dlg.open) return;
  const s = B.state;
  const first = projs.find((p) => s.projects.has(p.name)) || projs[0];
  const form = B.el('form', 'dlg-form');
  const label = (text, node) => { const l = B.el('label', 'dlg-row'); l.append(B.el('span', 'act-lbl', text), node); return l; };
  const proj = B.el('select', 'field'), track = B.el('select', 'field'), trackRow = label('Track', track);
  for (const p of projs) proj.append(new Option(p.name, p.name, false, p === first));
  const fillTracks = () => {
    const p = projs.find((q) => q.name === proj.value);
    track.replaceChildren(...p.tracks.map((t) => new Option(t, t, false, s.tracks.has(`${p.name}/${t}`))));
    trackRow.hidden = !p.multi;
  };
  proj.addEventListener('change', fillTracks);
  fillTracks();
  let kind = 'task';
  const kinds = seg(KINDS, (k) => k === kind, (k) => ({ kind: k }));
  kinds.addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    kind = b.dataset.kind;
    kinds.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  });
  const title = field('input', 'new-title', 'One line that stands on its own');
  title.maxLength = 300;
  title.required = true;
  const body = field('textarea', 'new-body', 'Anything the agent should know (optional)');
  body.rows = 4;
  const next = B.el('input');
  next.type = 'checkbox';
  const nextRow = B.el('label', 'dlg-check');
  nextRow.append(next, 'Do this next: the next session for that track starts with it');
  const kindRow = B.el('div', 'dlg-row');
  kindRow.append(B.el('span', 'act-lbl', 'Kind'), kinds);
  const buttons = B.el('div', 'dlg-buttons');
  const cancel = btn('Cancel', {}), add = B.el('button', 'btn primary', 'Add item');
  add.type = 'submit';
  cancel.addEventListener('click', () => dlg.close());
  buttons.append(cancel, add);
  form.append(B.el('h2', 'dlg-title', 'New item'));
  if (projs.length > 1) form.append(label('Project', proj));
  form.append(trackRow, kindRow, label('Title', title), label('Details', body), nextRow, buttons);
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    if (!title.value.trim()) { title.focus(); return; }
    const p = projs.find((q) => q.name === proj.value);
    dlg.close();
    B.send(p, { op: 'new', title: title.value, kind, track: track.value, body: body.value, pick: next.checked });
  });
  dlg.replaceChildren(form);
  dlg.showModal();
  title.focus();
};

/* ---- What is waiting, everywhere ---- */
function fillWaiting() {
  const dlg = B.$('wait-dlg'), wrap = B.el('div', 'dlg-form');
  wrap.append(B.el('h2', 'dlg-title', 'Waiting for a session'));
  wrap.append(B.el('p', 'act-note', 'Changes you made here wait until a session in that project applies them: at its start, with your next message to it, or after its next step if it is working. Until then each one can be taken back.'));
  for (const p of B.projects) {
    if (!p.waiting.length && !p.skipped.length) continue;
    const head = B.el('h3', 'dlg-proj');
    const dot = B.el('span', 'dot');
    dot.style.setProperty('--pc', p.color);
    head.append(dot, p.name);
    wrap.append(head);
    if (p.waiting.length && !p.engine) wrap.append(B.el('p', 'd-wait-note', B.needsUpdate(p)));
    for (const w of p.waiting) {
      const line = B.el('p', 'wait-line' + (w.ok ? '' : ' bad'));
      line.append(B.el('span', null, cap(B.plain(w.text))), B.el('span', 'age', B.agoWords(w.at)));
      const u = btn('Undo', {}, 'small');
      u.addEventListener('click', () => B.undo(p, w.rid));
      line.append(u);
      wrap.append(line);
    }
    for (const k of p.skipped) {
      const line = B.el('p', 'wait-line bad');
      line.append(B.el('span', null, 'Not applied: ' + B.plain(k.text)), B.el('span', 'age', B.agoWords(k.applied_at)));
      wrap.append(line);
    }
  }
  if (!B.waitingAll().length && !B.projects.some((p) => p.skipped.length)) wrap.append(B.el('p', 'act-note', 'Nothing is waiting.'));
  const buttons = B.el('div', 'dlg-buttons'), close = btn('Close', {});
  close.addEventListener('click', () => dlg.close());
  buttons.append(close);
  wrap.append(buttons);
  dlg.replaceChildren(wrap);
}
B.openWaiting = () => {
  const dlg = B.$('wait-dlg');
  fillWaiting();
  if (!dlg.open) dlg.showModal();
};

/* ---- Staying live: a fresh read when you come back to the page, and once a minute while
   it is in view. A hidden page only tells the helper it is still open. ---- */
B.goLive = () => {
  if (!B.live) return;
  setInterval(() => { if (document.hidden) call('/api/beat', {}).catch(() => {}); else B.refresh(); }, 60000);
  addEventListener('focus', () => B.refresh());
  document.addEventListener('visibilitychange', () => { if (!document.hidden) B.refresh(); });
};
