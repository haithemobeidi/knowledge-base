/* flip.js: the motion. Cards glide from where they were to where they land (FLIP: measure
   First, change the page, measure Last, Invert with a transform, Play to none), using only
   transform and opacity on the Web Animations API. Leaving cards fade where they stood
   while the rest close the gap; entering cards rise in a beat later. Only cards in or near
   view animate. Reduced motion keeps the fades and drops every movement. */
'use strict';

B.motion = {
  spd: 1,
  style: 'glide',
  osReduced: matchMedia('(prefers-reduced-motion: reduce)').matches,
  forced: false,
  get reduced() { return this.osReduced || this.forced; },
};
B.ms = (n) => n * B.motion.spd;
B.EASE = 'cubic-bezier(.22, 1, .36, 1)';
B.EASE_IN = 'cubic-bezier(.4, 0, 1, 1)';
const DUR = { move: 380, enter: 300, leave: 170 };

const near = (r, v) => r && r.width > 0 && r.bottom > v.top - 60 && r.top < v.bottom + 60;
const isEntry = (el) => el.dataset && el.dataset.key && !el.classList.contains('ghost');

/* bodies: the column bodies that may change. mutate(): changes the DOM and returns
   { entered: [elements], leaving: [elements still in the DOM] }. */
B.flip = (bodies, mutate) => {
  const first = new Map(), views = new Map();
  for (const body of bodies) {
    views.set(body, body.getBoundingClientRect());
    for (const el of body.children) {
      if (!isEntry(el)) continue;
      first.set(el, el.getBoundingClientRect()); // read mid-flight too: a new change starts from where the eye is
      for (const a of el.getAnimations()) a.cancel();
    }
  }
  const { entered, leaving } = mutate();
  const red = B.motion.reduced, cascade = B.motion.style === 'cascade';

  // Leaving cards stop taking room but stay where they stood while they fade.
  const ghosts = [];
  for (const el of leaving) {
    const r = first.get(el), body = el.parentElement;
    if (!body || !near(r, views.get(body))) { el.remove(); continue; }
    el.classList.add('ghost');
    Object.assign(el.style, { position: 'absolute', width: r.width + 'px', margin: '0' });
    ghosts.push(el);
  }
  const scrolls = ghosts.map((el) => [el.parentElement.scrollLeft, el.parentElement.scrollTop]);
  ghosts.forEach((el, i) => {
    const r = first.get(el), v = views.get(el.parentElement);
    el.style.left = r.left - v.left + scrolls[i][0] + 'px';
    el.style.top = r.top - v.top + scrolls[i][1] + 'px';
  });

  bodies.forEach((body, ci) => {
    const v = body.getBoundingClientRect();
    let i = 0;
    for (const el of body.children) {
      if (!isEntry(el)) continue;
      const f = first.get(el), last = el.getBoundingClientRect();
      const seen = near(last, v) || near(f, v);
      if (!seen) continue;
      const wave = cascade ? Math.min(i, 14) * 24 + ci * 34 : 0;
      i++;
      if (!f || entered.includes(el)) {
        const kf = red
          ? [{ opacity: 0 }, { opacity: 1 }]
          : [{ opacity: 0, transform: 'translateY(10px) scale(.985)' }, { opacity: 1, transform: 'none' }];
        el.animate(kf, { duration: B.ms(red ? 160 : DUR.enter), delay: B.ms((cascade ? wave : 0) + (red ? 60 : 110)), easing: B.EASE, fill: 'backwards' });
        continue;
      }
      const dx = f.left - last.left, dy = f.top - last.top;
      if (red || (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5)) continue;
      el.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }], {
        duration: B.ms(DUR.move), delay: B.ms(wave), easing: B.EASE, fill: 'backwards',
      });
    }
  });

  for (const el of ghosts) {
    const kf = red ? [{ opacity: 1 }, { opacity: 0 }] : [{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.965)' }];
    const a = el.animate(kf, { duration: B.ms(red ? 140 : DUR.leave), easing: B.EASE_IN, fill: 'forwards' });
    a.onfinish = a.oncancel = () => el.remove();
  }
};

/* The page's entrance: columns, then their cards in a short wave. Replayable from the mock panel. */
B.intro = () => {
  const red = B.motion.reduced;
  document.querySelectorAll('.proj, .quiet-btn').forEach((el, i) => {
    el.animate(red ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }],
      { duration: B.ms(red ? 160 : 420), delay: B.ms(Math.min(i, 10) * 40), easing: B.EASE, fill: 'backwards' });
  });
  document.querySelectorAll('.col').forEach((col, ci) => {
    col.animate(red ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }],
      { duration: B.ms(red ? 160 : 480), delay: B.ms(120 + ci * 70), easing: B.EASE, fill: 'backwards' });
    const body = col.querySelector('.col-body'), v = body.getBoundingClientRect();
    let i = 0;
    for (const el of body.children) {
      if (!isEntry(el) || !near(el.getBoundingClientRect(), v)) continue;
      el.animate(red ? [{ opacity: 0 }, { opacity: 1 }] : [{ opacity: 0, transform: 'translateY(14px)' }, { opacity: 1, transform: 'none' }],
        { duration: B.ms(red ? 160 : 460), delay: B.ms(260 + ci * 70 + Math.min(i++, 12) * 32), easing: B.EASE, fill: 'backwards' });
    }
  });
};

/* Numbers count to their new value instead of jumping. */
B.tween = (el, to) => {
  const from = Number(el.dataset.v || 0);
  el.dataset.v = to;
  if (el._raf) cancelAnimationFrame(el._raf);
  if (from === to || B.motion.reduced || !el.textContent) { el.textContent = to; return; }
  const t0 = performance.now(), d = B.ms(320);
  const step = (now) => {
    const k = Math.min(1, (now - t0) / d), e = 1 - Math.pow(1 - k, 3);
    el.textContent = Math.round(from + (to - from) * e);
    if (k < 1) el._raf = requestAnimationFrame(step);
  };
  el._raf = requestAnimationFrame(step);
};
