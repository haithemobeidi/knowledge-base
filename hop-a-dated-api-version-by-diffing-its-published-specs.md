---
stack: [api-versioning, openapi, polar, payments, webhooks]
kind: technique
last_verified: 2026-12-02
---

# Hop a pinned, dated API version by diffing the provider's published specs, then prove it live with a bogus-version control

**One-liner:** when a provider versions its API by date and removes old versions on a schedule (Polar: a new version each quarter, ~9 months of life, a removed version is a hard 404), the hop is a reading job, not a guess: download the provider's published OpenAPI file for both versions, diff only what your code reaches (the operations you call, every schema they reference transitively, the webhook payloads you parse), deploy the new pin, and prove it from production with a deliberately bogus version as the control. Changelogs summarise; the spec diff is exhaustive.

*Playmoir server, 2026-12-02 (D-6): Polar 2026-04 → 2026-10, found to be a no-op for everything touched; the same diff showed 2027-01 is not (it drops schemas the products and checkout calls reach).*

## The diff

Polar publishes one file per version (`https://polar.sh/docs/openapi/<YYYY-MM>.openapi.json`). For the operations you call, take the transitive closure of `$ref`s in each version and compare schema by schema; compare the `webhooks` section entry by entry for the events you consume. A ~40-line Python script did it (operations: `paths[path][method]`; schemas: walk `components.schemas` from the refs). Then diff the operations themselves and read what differs: here only the code samples changed (`@polar-sh/sdk/2026-04` → `/2026-10`), so the hop was a constant.

What the changelog gave for the same pair: two bullets, neither about the calls in use, and no field-level list. It was right, but only the diff could say "nothing else".

## Proving it live

1. From the production machine, with its own token (never copy the secret out), request one cheap read under three versions: the new one, the old one, and a made-up one (`1999-01`). Expect 200 + the echoed version header, 200 + echo, and 404. The 404 is the control: without it, a 200 could mean the header was ignored. A shell `wget -S` avoids loading the SDK on a small machine.
2. Deploy, then read the app's own first-call log of the echoed version.

## The webhook half is separate

Webhook payload shape is set per endpoint (`api_version` on the endpoint), not by the request header, so the hop is two steps: the code's pin and the endpoint's field. On Polar, changing the endpoint's version is a plain endpoint update (`PATCH /v1/webhooks/endpoints/{id}`, whose body has no secret field); rotating the secret is its own request (`/v1/webhooks/endpoints/{id}/secret`, the dashboard's Reset Secret). So the version change does not rotate the secret, which matters when an old SDK can only verify the old signing scheme.

## Timing

Hop in the week after the new version becomes Current, not before (an unfrozen "Next" version can still change) and not at the removal date. Park the next hop on the calendar the day you finish this one.

## Related

- [polar-100-percent-code-only-forever-skips-the-card.md](./polar-100-percent-code-only-forever-skips-the-card.md): another Polar behaviour verified against the live API.
- [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md): why the bogus version is part of the proof.
