/* buddy.js: ask the board. A small panel in the corner where a question typed in plain words
   ("open tasks about the homepage") is answered from what the board shows. The helper hands
   the question to Claude Code on this computer (Sonnet at most, read-only, the board's data
   and nothing else); the answer names items as [[Project:ID]], which become links to the
   cards. Shown only on the live board, and only where Claude Code is installed. */
'use strict';

const EXAMPLES = ['Open tasks about the homepage', 'What is waiting on me?', 'What will each agent do next?'];
const CHAT = '<path d="M2.5 3.5h11v7.2H8.4L5 13.4v-2.7H2.5V3.5Z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>';
const TOKEN = /(\[\[[^\]\n:]{1,60}:[A-Za-z]{1,8}-[A-Za-z0-9]{1,12}\]\]|\*\*[^*\n]+\*\*|`[^`\n]+`)/g;
let session = '', busy = false, panel, log, input, fab;

/* An answer as page elements. Every word goes in as text; the only thing made from the
   answer is a link to a card that exists on this board. */
function answerNodes(text) {
  const frag = document.createDocumentFragment();
  for (const raw of String(text).split('\n')) {
    let line = raw.trim();
    if (!line) continue;
    const p = B.el('p');
    if (/^#{1,6}\s/.test(line)) { line = line.replace(/^#{1,6}\s+/, ''); p.className = 'ask-h'; }
    else if (/^[-*•]\s/.test(line)) line = '• ' + line.replace(/^[-*•]\s+/, '');
    let i = 0;
    for (const m of line.matchAll(TOKEN)) {
      if (m.index > i) p.append(line.slice(i, m.index));
      const tok = m[0];
      if (tok.startsWith('**')) p.append(B.el('strong', null, tok.slice(2, -2)));
      else if (tok.startsWith('`')) p.append(B.el('code', null, tok.slice(1, -1)));
      else {
        const cut = tok.lastIndexOf(':'), proj = tok.slice(2, cut).trim(), id = tok.slice(cut + 1, -2);
        const item = B.byKey.get(`it:${proj}:${id}`) || B.byKey.get(`it:${proj}:${id.toUpperCase()}`);
        const b = B.el(item ? 'button' : 'span', 'ref' + (item ? '' : ' dead'), id);
        if (item) { b.type = 'button'; b.dataset.ref = item.key; b.title = `${proj}: ${item.title}`; }
        else b.title = `${proj} ${id} is not on this board (closed long ago, or misnamed)`;
        p.append(b);
      }
      i = m.index + tok.length;
    }
    if (i < line.length) p.append(line.slice(i));
    frag.append(p);
  }
  return frag;
}

function say(cls, content) {
  const el = B.el('div', 'ask-msg ' + cls);
  el.append(content);
  log.append(el);
  log.scrollTop = log.scrollHeight;
  return el;
}

function intro() {
  const el = B.el('div', 'ask-intro');
  el.append('Ask about your projects in plain words. It reads what this board shows and nothing else, cannot change anything, and uses your Claude Code login.');
  const ex = B.el('div', 'ask-ex');
  for (const q of EXAMPLES) {
    const b = B.el('button', 'chip', q);
    b.type = 'button';
    b.dataset.q = q;
    ex.append(b);
  }
  el.append(ex);
  log.replaceChildren(el);
}

async function ask(question) {
  const q = question.trim();
  if (!q || busy) return;
  busy = true;
  if (log.querySelector('.ask-intro')) log.replaceChildren();
  input.value = '';
  say('me', q);
  const started = Date.now(), wait = say('wait', 'Reading the board…');
  const tick = setInterval(() => { wait.textContent = `Reading the board… ${Math.round((Date.now() - started) / 1000)}s`; }, 1000);
  try {
    const r = await B.call('/api/ask', { question: q, session });
    session = r.session || session;
    wait.className = 'ask-msg';
    wait.replaceChildren(answerNodes(r.answer));
  } catch (e) {
    wait.className = 'ask-msg bad';
    wait.textContent = e.message === 'stopped' ? "The board's helper has stopped." : e.message === 'reload' ? 'Reload this page, then ask again.' : B.plain(e.message);
  }
  clearInterval(tick);
  busy = false;
  log.scrollTop = log.scrollHeight;
  input.focus();
}

function open(on) {
  panel.hidden = !on;
  fab.hidden = on;
  if (on) input.focus();
}

B.buddy = () => {
  if (!B.live || !B.live.ask) return;
  fab = B.el('button', 'ask-fab');
  fab.type = 'button';
  fab.title = 'Ask a question about your projects';
  fab.append(B.svg(CHAT), 'Ask');
  panel = B.el('aside', 'ask');
  panel.hidden = true;
  panel.setAttribute('aria-label', 'Ask the board');
  const head = B.el('header', 'ask-head');
  const fresh = B.el('button', 'link', 'New chat'), close = B.el('button', 'd-close', 'Close');
  fresh.type = close.type = 'button';
  head.append(B.el('strong', null, 'Ask the board'), B.el('span', 'ask-sub', 'Sonnet, read-only'), fresh, close);
  log = B.el('div', 'ask-log');
  log.setAttribute('aria-live', 'polite');
  const form = B.el('form', 'ask-form');
  input = B.el('textarea', 'field');
  input.rows = 1;
  input.placeholder = 'Ask about your projects';
  input.setAttribute('aria-label', 'Your question');
  const send = B.el('button', 'btn primary', 'Ask');
  send.type = 'submit';
  form.append(input, send);
  panel.append(head, log, form);
  document.body.append(fab, panel);
  intro();

  fab.addEventListener('click', () => open(true));
  close.addEventListener('click', () => open(false));
  fresh.addEventListener('click', () => { if (!busy) { session = ''; intro(); input.focus(); } });
  form.addEventListener('submit', (e) => { e.preventDefault(); ask(input.value); });
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ask(input.value); } });
  panel.addEventListener('keydown', (e) => {
    e.stopPropagation(); // the board's own keys (J, K, C, /) are not for a box you are typing in
    if (e.key === 'Escape') open(false);
  });
  log.addEventListener('click', (e) => {
    const ex = e.target.closest('[data-q]'), ref = e.target.closest('.ref[data-ref]');
    if (ex) ask(ex.dataset.q);
    else if (ref) {
      if (B.byKey.has(ref.dataset.ref)) B.openDetail(ref.dataset.ref);
      else B.toast('That item is no longer on the board.');
    }
  });
};
