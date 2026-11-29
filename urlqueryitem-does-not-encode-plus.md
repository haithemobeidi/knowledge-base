---
stack: [ios, swift, foundation, http, hono]
kind: gotcha
last_verified: 2026-11-14
---

# Foundation's `URLQueryItem` leaves `+` unencoded, and servers decode a bare `+` as a space

**One-liner:** `URLQueryItem` percent-encodes most characters but not `+`. Most servers (Hono included) decode a `+` in a query string as a space, so a value that contains a literal `+`, such as a Postgres timestamp `2026-10-13 12:00:00.123+00`, arrives mangled. Build the query with `percentEncodedQueryItems`, using `urlQueryAllowed` minus `+`, `&` and `=`, and unit-test the encoded URL.

*Playmoir iOS (track `ios`), 2026-11-14. Found while porting Android's paged journal feed to iOS; the bug was caught before the iOS page-two request shipped.*

## What happened

Android's paged journal feed uses a keyset cursor. The cursor is Postgres's own `created_at::text`, echoed back to the server on the next request, and it ends in `+00`. Android's `URLEncoder` encodes the `+` as `%2B`, so the server reads it correctly. The Swift client built the request with `URLQueryItem`, which sent the `+` raw. The server decoded it as a space, the timestamp no longer matched, and page two would have failed for any journal longer than one page. Only the Swift client had the bug.

## The mechanism

- In a URL query, `+` meaning "space" is the old form-encoding convention. Many server frameworks still apply it when decoding query values, Hono among them.
- `URLQueryItem` treats `+` as a legal query character and does not escape it.
- So the same value is correct from one client (an encoder that escapes `+`) and wrong from another, and nothing errors: the server just receives a different string.

## The fix and the rules

1. Percent-encode the value yourself and hand the result to `percentEncodedQueryItems`. Start from `CharacterSet.urlQueryAllowed` and remove `+`, `&` and `=`, so those three are always escaped inside a value.
2. Unit-test the **encoded URL string**, not the decoded items. A value containing `+`, a space, `&` and `=` should come out as `%2B`, `%20`, `%26`, `%3D`.
3. When porting a request builder between platforms, compare what each client puts on the wire for a value containing `+`, not only whether the call compiles. Any cursor or token that echoes a server-generated string (timestamps with an offset, base64 with `+`) is a candidate.

## Related

- [xcode-27-cli-device-and-test-setup.md](./xcode-27-cli-device-and-test-setup.md): running the Swift unit tests from the command line.
