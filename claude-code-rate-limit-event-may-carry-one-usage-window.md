---
stack: [claude-code, rust, parsing]
kind: gotcha
last_verified: 2026-11-23
---

# Claude Code's `rate_limit_event` may carry only one usage window: parse each one as optional

**One-liner:** an app that reads the `claude` CLI's stream (`--output-format stream-json`) for the account's usage gets a `rate_limit_event` whose `rate_limit_info.unifiedWindows` holds only the windows the CLI has data for. CLI 2.1.330 sent `seven_day` alone. A parser that requires both `five_hour` and `seven_day` drops every event, and the usage display never renders, with no error anywhere.

*Found in LLM Hub (Tauri desktop app that runs the Claude CLI as a subprocess), 2026-11-23. The usage meter had been built three months earlier (2026-08-24) and had never once shown a number.*

## What the event looks like

```json
{ "status": "allowed", "rateLimitType": "seven_day", "isUsingOverage": false,
  "unifiedWindows": { "seven_day": { "utilization": 0.42, "resetsAt": 1795900000, "status": "allowed" } } }
```

`utilization` is a fraction (0.42 = 42%), `resetsAt` is Unix seconds, and the keys inside `rate_limit_info` are already camelCase. Either window can be absent; at other times both arrive.

## The fix

- Make each window optional (`Option<UsageWindow>` in Rust, `.optional()` in zod) and treat the event as empty only when **neither** window is present.
- A window absent from a new event keeps its last known value rather than blanking; hide a window once its `resetsAt` has passed.
- The event arrives only with a reply. To show something at launch, save the last reading locally and label it "as of <time>": other sessions on the same account move the numbers without your app seeing them.

**Verified** with unit tests against the captured 2.1.330 event (seven_day alone → reported; both → both; neither → none), then in the running app, where the meter showed for the first time.

## Related

- A schema stricter than the data it receives, at a sync boundary instead of a display: [`strict-schema-at-a-sync-boundary.md`](./strict-schema-at-a-sync-boundary.md).
