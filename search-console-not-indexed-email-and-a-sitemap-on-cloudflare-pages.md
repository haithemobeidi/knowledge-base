---
stack: [search-console, seo, cloudflare-pages, sitemap, indexnow]
kind: howto
last_verified: 2026-11-11
---

# Search Console's "pages aren't indexed" email: read each reason before fixing anything, and keep the sitemap on extensionless addresses on Cloudflare Pages

**One-liner:** the email is routine. Open each reason and read the actual addresses before changing anything (here all five were right to leave out: the `http` and `www` variants, a storage bucket's empty root, an installer file). The Performance report's query list says whether anything but your own name finds the site. Cloudflare Pages answers `/page.html` with a 308 to `/page`, so the sitemap and canonical tags must use the extensionless address.

*Playmoir social track, 2026-11-11, from the site's Search Console and live Pages behaviour; the five addresses were read one by one.*

## Reading the email

1. For each reason, open the report and **list the addresses**. Decide per address whether it should be indexed.
2. Here none should be: duplicate `http://` and `www` variants (they redirect to the canonical), a storage bucket's empty root, and an installer download. Nothing to fix.
3. The **Performance report's queries** answer a different question: is the site found by anything other than its own name? If every query is the brand, search is not yet bringing anyone.

## Sitemap and canonicals on Cloudflare Pages

Pages serves `/page.html` with a **308 redirect to `/page`**. A sitemap or canonical tag listing the `.html` address points at a redirect. List the extensionless address in both.

## Getting a page looked at

- The URL Inspection **deep link 404s**: use the search box in Search Console.
- "Request indexing" takes about a minute; if a screenshot will not capture the result dialog, read it from the page text.
- **IndexNow** needs only a key file on the site and one POST.
- When driving this with Claude in Chrome across profiles, the "Browser 1/2" names swap between sessions: select by device id ([claude-in-chrome-traps.md](./claude-in-chrome-traps.md)).

## Related

- [count-downloads-behind-a-cdn.md](./count-downloads-behind-a-cdn.md)
- [claude-in-chrome-traps.md](./claude-in-chrome-traps.md)
