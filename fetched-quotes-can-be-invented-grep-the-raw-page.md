---
stack: [llm-agents, research, claude-code]
kind: gotcha
last_verified: 2026-12-01
---

# A quote a fetch tool hands back as "verbatim" can be absent from the page; settle load-bearing quotes by searching the raw HTML

**One-liner:** an agent's page fetch usually returns a small model's reading of the page, not the page. Sentences in quotation marks can be paraphrased, merged from elsewhere, or invented, and a second fetch can contradict the first. Before a quote carries a decision or goes into copy, download the raw page (`curl` with a browser user agent), strip the tags, and search for the exact words.

*Playmoir, 2026-12-01: a research subagent's findings file quoted Hideo Kojima on Death Stranding's likes from a Game Informer article, marking all four quotes "fetched". A second fetch (a different agent) confirmed two of them and could not find the other two. The raw HTML settled it: "Giving 'likes' is giving unconditional love" is on the page, while "more positive than negative" and "tracks and traces" appear nowhere in it.*

## Why it happens

The fetch step hands the page to a model with your question, and what comes back is that model's answer. Asked for "verbatim quotes", it obliges with quote-shaped text. When the page holds something close (here, the article's own line that likes "send a positive and supportive message"), the model can turn it into a direct quote and attribute it to the person the article is about. The research agent then copies the text faithfully, so the error is invisible further down the line. The same tooling also reported pages as cut off "partway" and filled in with a summary.

## What to do

1. **Grade quotes by how they were obtained.** A quote from a fetch summary is a lead. A quote found by searching the raw text is evidence.
2. **For each load-bearing quote**, which means one that decides something, gets attributed to a named person, or goes into public copy:

   ```bash
   curl -sL -A "Mozilla/5.0 ... Chrome/131.0 Safari/537.36" "$URL" -o page.html
   python -c "import re,html,sys; t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',open(sys.argv[1],encoding='utf-8',errors='ignore').read()))); print('negative' in t.lower())" page.html
   ```

   Search for a distinctive word from the quote rather than the whole sentence: curly quotes and entities break exact matches.
3. **Pages that render in JavaScript** have no body text in the raw HTML. Use their data endpoint (see [apple-developer-docs-are-json-behind-the-js-page.md](./apple-developer-docs-are-json-behind-the-js-page.md)), or mark the quote unverified.
4. **Write the result into the findings file next to the claim** (confirmed in raw text / not on the page), so the next reader doesn't trust the summary again.

Related: [a-claims-scope-travels-with-it.md](./a-claims-scope-travels-with-it.md), where a summarising fetch and a checker both approved a widened claim that only the raw page disproved.
