---
stack: [sentry, rust, tauri, react, privacy, any]
kind: gotcha
last_verified: 2026-12-22
---

# A crash reporter's defaults identify people: read one stored event before saying "anonymous"

**One-liner:** With `send_default_pii` off, Sentry still attaches the computer's hostname, the full paths of loaded modules, the labels of clicked controls, console lines and the time zone, and its servers add a city worked out from the connection. Capture one real event, read the copy the service stored, then scrub in the one place every lane passes.

*Found on Playmoir (desktop, 2026-12-22; Tauri 2, `sentry` 0.42, `tauri-plugin-sentry` 0.5, `@sentry/browser` 10.8) while checking a consent page's "never your games ... cannot be traced back to you" against the code. Verified three ways: the libraries' source, a scratch crate that captured an event in memory, and two real events read back from Sentry's stored JSON.*

## What the defaults send

| What | Who adds it | Where it lands |
|---|---|---|
| The computer's network name | `sentry-contexts`: `ContextIntegration::setup` sets `options.server_name` from the hostname when it is unset, and the client copies it onto every event, the web side's included | `server_name` |
| The full path of every loaded module, the app's own included | the debug-images integration | `debug_meta.images[].code_file` |
| The label of each control clicked | `@sentry/browser`'s click breadcrumbs, written as `tag#id.class[aria-label="…"][type="…"][name="…"][title="…"][alt="…"]` | `breadcrumbs[].message` |
| What the app wrote to its console | console breadcrumbs | `breadcrumbs[]`, category `console` |
| The time zone and language | the browser SDK's culture context | `contexts.culture` |
| A country, region and city | Sentry's own servers, from the sender's address, on arrival | `user.geo` |

`send_default_pii: false` stops none of these. An app whose buttons are labelled with the person's own content ("Open <game name>") sends that content with every report that follows a click.

## How to see it

**In memory, nothing sent.** Build the client from the app's own options and capture an event into a transport that keeps envelopes:

```rust
struct Kept(Arc<Mutex<Vec<sentry::Envelope>>>);
impl sentry::Transport for Kept {
    fn send_envelope(&self, e: sentry::Envelope) { self.0.lock().unwrap().push(e); }
}
// options.transport = Some(Arc::new(move |_: &ClientOptions| -> Arc<dyn Transport> { ... }));
let client = Arc::new(sentry::Client::with_options(sentry::apply_defaults(options)));
sentry::Hub::run(Arc::new(sentry::Hub::new(Some(client), Arc::new(Default::default()))), || {
    sentry::capture_message("probe", sentry::Level::Error);
});
```

The trap: `sentry::test::with_captured_events_options` builds its client **without** `apply_defaults`, so the default integrations are absent and the event comes out clean. The first run of the probe "proved" there was no hostname. `sentry::init` does run `apply_defaults`; a probe must too.

**The stored copy.** Send one real event with planted markers (a control with a made-up label, a console line, a request with an id in its query, an error quoting a user's folder) and read `/api/0/projects/<org>/<project>/events/<event id>/json/` in a logged-in browser. This is the only way to see what the service adds: `user.geo` was in the stored copy and in nothing the SDK produced, with "Prevent Storing of IP Addresses" already on.

## The fix

**In the client, in the one place every lane passes.** With `tauri-plugin-sentry` 0.5 the web side's events and breadcrumbs are re-captured through the Rust client (`sentry::capture_event`, `sentry::add_breadcrumb`), so its `before_send` and `before_breadcrumb` see everything. (0.6 forwards an envelope it cannot parse as raw bytes, which would skip them: re-check before upgrading.)

- A fixed `server_name` in the options, so the hostname is never read; clear it again in `before_send`.
- `user = None`; request headers and the page address's query dropped.
- An allow-list of context blocks (os name and version, device arch, the runtime, the trace ids). Everything else goes, the culture block with it.
- An allow-list of breadcrumb kinds: a click as its bare control (`button.cover`), a request as method, status and an address with no query and `:id` for any path part holding a digit; console lines and unknown kinds dropped.
- A user's folder replaced in every string: the error's words, stack paths, extra notes, loaded-module paths (symbolication matches by id, not path).

**In the service.** "Prevent Storing of IP Addresses" on, and one Advanced Data Scrubbing rule: `[Remove] [Anything] from [$user.geo.**]`. A second real event showed those fields removed, with the remark `organization:0`. These settings live in the service's web pages and in no repository file: write them down where the next person will look, or a new project is created without them.

## Scrubbing free text is handling hostile input

A reviewer told to attack the scrubber found each of these:

- **A click's path.** Attribute values are whatever the screen showed, unescaped, so a label can contain `"]` and ` > `. End a value only at a `"]` followed by what can really follow one (the end, ` > `, another attribute); when a value never ends (the SDK truncates long messages), drop the rest; then keep a piece only if it starts with a known tag name.
- **Paths.** A path written out as text doubles its separators (`C:\\Users\\jo`): a match on `\users\` then finds an empty name and leaves `jo` in place. A folder's name may hold a space, an apostrophe or `%20`, so only separators end it. The folded form (`%5CUsers%5C`) appears in asset addresses. A network path (`\\HOST\share`) names the computer.
- **An error's own words quote what they were given.** A failed string slice prints the whole string, a parser its input, and that can be what the person wrote. So "never your content" cannot be promised. Cut quotations longer than a name, cap the message's length, drop `extra.__serialized__` (the whole object, when something that is not an error is thrown), and say on the consent page that an error's words can quote a little.

## Related

- [a-privacy-line-with-an-absolute-is-a-claim-to-check-against-what-the-app-sends.md](./a-privacy-line-with-an-absolute-is-a-claim-to-check-against-what-the-app-sends.md): the check that led here; this is what "crash reporting" on that list actually carries.
- [tauri-sentry-debug-id-envelope-drop.md](./tauri-sentry-debug-id-envelope-drop.md): the same plugin path, where web-side events were being dropped whole.
- [privacy-shaped-usage-analytics.md](./privacy-shaped-usage-analytics.md): the usage ping's own shape.
