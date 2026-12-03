---
stack: [cloudflare-pages, prototyping, mobile, claude-artifacts, web]
kind: technique
last_verified: 2026-12-03
---

# To show an HTML mock that loads images from a CDN on a phone: a password-gated Cloudflare Pages copy, not a Claude artifact

**One-liner:** a Claude artifact cannot host a mock whose art comes from a CDN: the artifact page's content security policy allows images only from `data:` and `blob:` URIs ("A remote image does not load"), so every Steam cover, logo and backdrop would be blank. A Cloudflare Pages project with one Pages Function asking for a password (HTTP Basic, the password a project secret) works anywhere, with the PC off, and the CDN art loads normally. Then make the mock itself phone-aware: fit the desktop window to `document.documentElement.clientWidth`, not `innerWidth`.

*Playmoir's redesign mock, 2026-12-03, for the founder's Pixel Fold on the go. The mock carries the founder's own journal text, so it could not be public.*

## The gate

`functions/_middleware.js`, a sibling of the folder you deploy (wrangler compiles `./functions` from the working directory, not from inside the deploy folder):

```js
export async function onRequest({ request, env, next }) {
  const want = env.MOCK_PASSWORD || '';
  const h = request.headers.get('Authorization') || '';
  let got = '';
  if (h.startsWith('Basic ')) { try { const s = atob(h.slice(6)); got = s.slice(s.indexOf(':') + 1); } catch {} }
  if (want && got === want) return next();
  return new Response('Password needed.', { status: 401,
    headers: { 'WWW-Authenticate': 'Basic realm="mock", charset="UTF-8"', 'Cache-Control': 'no-store' } });
}
```

```sh
CI=1 wrangler pages project create <name> --production-branch main
printf '%s' "$PW" | CI=1 wrangler pages secret put MOCK_PASSWORD --project-name <name>   # reads stdin
cd site && CI=1 wrangler pages deploy public --project-name <name> --branch main --commit-dirty=true
```

`CI=1` keeps wrangler from stopping on a prompt. A script that copies only what the page loads (the HTML, the scripts and styles it names, its images) into a gitignored folder keeps the upload small and the repo clean; rerun it after every mock change, since the copy does not follow the files.

## Check it like an outsider

- `curl` with no password and with a wrong one must both get 401, for the page and for a data file and an image; with the password, 200.
- Pages serves `x.html` as a 308 to `/x`: link to the extensionless path or expect the hop.
- Never send the password with `setExtraHTTPHeaders` in a headless check: it rides along to every third-party image host. Put it in the URL (`https://me:pw@host/…`) so only that origin gets it.

## The phone fit

A 1440px desktop "window" scaled to a phone: on a phone, `window.innerWidth` reported the overflowing content's width (about 1448) before the window was scaled, so the scale came out as about 1 and nothing shrank. `document.documentElement.clientWidth` (390 on a phone, 841 on an unfolded Pixel Fold) gives the screen's layout width. Put the side panel behind a button under a `max-width: 900px` query, and keep the viewport zoomable so pinch works.
