---
stack: [ios, swift, oauth, app-store]
kind: gotcha
last_verified: 2026-12-01
---

# iOS's sign-in consent prompt names the host your sign-in URL starts at, not the provider

**One-liner:** `ASWebAuthenticationSession` (shared session) shows "“App” Wants to Use “<host>” to Sign In" with the host of the URL you hand it. If your flow starts at your own server and redirects to the identity provider (Steam OpenID through your backend, say), the prompt names your server's host (`yourapp-server.fly.dev`), not `steamcommunity.com`. A raw platform hostname there reads untrustworthy; give the API a branded domain (`api.yourapp.com`) before the App Store, and draw the prompt with your own host in any mock.

*Playmoir, ios track: seen on the founder's iPad in Phase 1 (2026-10-13, the prompt read "playmoir-server.fly.dev"); a 2026-12-01 design mock had drawn the provider's host instead and was corrected.*

## Why it happens

The session starts at the URL you pass in; iOS asks permission for that site, because that is the site that will see the shared cookies. Where the page redirects next is not known up front.

## What to do

- Start the flow on a host users recognise as yours. A custom domain on the server means a certificate and DNS, the OpenID realm and callback base, and every client's API base updated, with old clients kept working on the old host.
- In a mock or a store screenshot, draw the prompt with the host the app really uses.
- The prompt only appears with the shared (non-ephemeral) session; an ephemeral session skips it but forgets the provider's login every time.

Related: `android-auth-tab-hijacked-by-the-providers-app.md`, `tauri-desktop-oauth.md`.
