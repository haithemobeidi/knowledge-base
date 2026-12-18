---
stack: [networking, firewall, waf, dns, customer-support]
kind: gotcha
last_verified: 2026-12-18
---

# A firewall exception for a blocked customer needs their IPv6 address and every range they leave from, not just the IPv4 they sent

**One-liner:** When a firewall or WAF blocks a customer (a country block, a geo rule) and you allow them by address, an IPv4-only exception never matches a device that reaches you over IPv6, and an office's network can leave the internet through more than one range. Collect both addresses from the affected device, check your own hosts' IPv6 records against a public resolver, and when an allowed customer is still blocked, read the blocked-request log for the real source instead of asking them again.

## Where it was found

A support team handled customers locked out after their engineering team started blocking traffic from other countries. The fix per customer was an exception for their address, posted by support to engineering in a chat thread. Two of the first three exceptions did nothing:

- **A home user in Germany on a satellite provider** stayed blocked after her IPv4 was allowed. Engineering confirmed her app "connects over IPv6, which is why the single IP didn't help", and allowed the provider for that country instead, since a home or satellite address can change at any time anyway.
- **A foreign mission's office** sent a /24 range. Once that was allowed, the dashboard went from a failing login to a blank page, a private browser window included, which ruled out anything cached. Engineering found a second /23 in the logs that nobody had given them, added it, and the customer confirmed it worked within minutes.

## Why it happens

- **IPv6 is preferred when both sides have it.** If your hosts publish AAAA records (a CDN or a dual-stack load balancer often does by default) and the customer's device has IPv6, the device connects over IPv6. Your exception for its IPv4 never sees that traffic.
- **"Our range" is often one of several.** Larger organisations, embassies, campuses and anyone behind a managed security service can send traffic out through more than one block, and the person who answers your email names the one they know.
- **A partial exception can look like a different bug.** When some of a page's requests match the exception and others don't (the page shell from one path, the scripts or API from another), the symptom changes shape: a login error can become a blank page. That's a sign the block is still in the way, not a new problem on the customer's side.

## The DNS trap

`nslookup -type=AAAA <host>` through a home router said "No IPv6 address (AAAA) records available" for all three of the service's hosts. A public resolver over HTTPS listed several AAAA records for each:

```
https://dns.google/resolve?name=<host>&type=AAAA
```

A local resolver (a router with no IPv6 on its network, or a filtering DNS) can drop AAAA answers. Check against a public resolver before deciding a host has no IPv6.

## What to do

1. **Collect from the device that fails, with any VPN off:** both addresses a "what is my IP" page shows (IPv4 and IPv6). Link the user to one specific page; "search what is my IP" gets you a list of search results.
2. **Send both to whoever adds the exception.** For a home or mobile connection, say that the address can change; a provider-level or country-level exception may be the better fix there.
3. **If an allowed customer is still blocked,** don't ask the customer again. Ask the firewall owner to read the blocked requests for that customer's traffic and allow the source address that actually appears.
4. **Don't tell the customer it's fixed until they confirm.** Ask them to try again, and keep the ticket open until they do.

## Related

- [[new-asset-host-must-clear-every-allowlist]]: the same "one gate passes, another quietly refuses" shape, inside an app.
