---
stack: [zendesk, customer-support, llm-agents, browser-automation]
kind: gotcha
last_verified: 2026-12-18
---

# Zendesk: AI drafts must leave out the sign-off, and writes through /api/v2 can fire "via API" triggers

**One-liner:**
- **Sign-off:** the agent workspace adds the agent's signature to public replies, and a signature usually starts with the sign-off ("Best Regards, <name>"). An AI-drafted reply that ends with its own sign-off arrives doubled. Read the signature (`/api/v2/users/me.json`, field `signature`) and end drafts before it.
- **Writes:** updates made through the REST API are logged as coming "via API", and triggers conditioned on that channel fire on them. On one instance, six AI-agent automation rules did. Make ticket changes in the agent workspace until you've tested how your write path is logged.

*A support team's Zendesk with Fin (Intercom) answering first, 2026-11-17. The signature was verified on a real reply sent from the workspace: it appeared once, after the drafted text.*

## The signature

- `GET /api/v2/users/me.json` returns the agent's `signature`, e.g. "Best Regards,\nName\nTitle".
- A reply submitted from the agent workspace showed the drafted text followed by the signature, once.
- So the drafting prompt says: no sign-off, and a draft ends after its last line.

## "Via API" is a trigger condition

- Every comment and update carries `via.channel`: `web` for the agent workspace, `api` for REST calls (agent bulk edits count as `api` too), `rule` for triggers.
- On this instance, six rules belonging to the AI agent's integration (mark solved, mark pending, mark open, courtesy close, rating tag, follow-up counts) were conditioned on updates via API. Any tool that writes through `/api/v2` can set them off on tickets carrying that integration's tags.
- **Tested (Dec 2026):** a `fetch` to `/api/v2` from inside a signed-in agent tab, with the page's CSRF token, is logged as `api`, not `web`, so it sets off API-conditioned rules exactly like a token-based script.

## Smaller traps from the same work

- **One comment per submit.** A public reply and an internal note need two submits, so post the reply first.
- **Followers aren't CCs.** The requester doesn't see followers. `follower_ids` and `email_cc_ids` are separate, while the older `collaborator_ids` mixes both. A rule like "take internal people off the CC" is about `email_cc_ids`.
- **Read before you rely on a status.** On this instance, Pending started a follow-up-then-close automation only for some assignees, and three custom statuses were excluded by name. Read the automations' conditions; don't assume what a status does.
- **Switching tickets with a draft open.** An automated `navigate` away from a ticket with unsent text hangs on the browser's "Leave site?" dialog. In a tab only the agent uses, switch inside the workspace instead: `history.pushState({}, '', '/agent/tickets/<id>')`, then dispatch a `popstate` event. The drafts on both tickets stay ([[claude-in-chrome-traps]], section 7).
- **When a person works in the same browser, give every ticket its own tab.** On Dec 1, 2026 an agent switched tickets inside the workspace tab the support lead was also using. The page changed under both of them, and a reply meant for one ticket was typed into another ticket's composer (caught before sending). Rule since: open each ticket in a new tab, never switch tickets inside a tab the person may use, and confirm the tab's URL and the composer's ticket before every typing step.
- **Lists in the composer.** Typing `1. ` or `- ` starts a list and the editor adds the marker to every following line. Type it on the first line only, and press Enter twice to leave the list. It leaves no blank line before the next paragraph.
- **The agent session has a maximum length.** Zendesk signs the browser out with `max_session_timeout` even mid-work: API reads return 401 and the tab moves to the sign-in page. An agent that can't sign in should do its status re-reads before the end of the day, and keep a local copy of every draft, since unsent composer text may not survive.

## Reading tickets and audits (Nov 2026)

- **The incremental `ticket_events` export has no Notification, WebhookEvent, FollowerChange or survey events.** Trigger emails and webhook firings read as zero there. The per-ticket `/api/v2/tickets/{id}/audits.json` has them, and each rule-made change carries `via.source.from` with the rule's id and title. Five parallel readers from a signed-in tab were fine.
- **A change that "doesn't stick" is usually a trigger in the same update.** An assignee change saved and was reverted inside the same audit; the second event's `via.source.from` named the trigger ("When tickets are tier 4, assign to …", firing on a Tier field). Read the audit before trying the change again; changing the field that trips the rule is the real decision.
- **Repeated `tags:` terms are ORed.** `tags:a tags:b` matches either tag, so counts built that way come out inflated. To count by a field value, search `custom_field_<id>:<value>` and tally.
- **Email tickets hide parts of the message from the API.** Inline images are listed only with `?include_inline_images=true`, and tables in the folded part of an email ("…") can be missing from a comment's `html_body`; the agent workspace's expanded message is the reliable read. A reply sent from a second address (From and Reply-to differ) lands as a private comment flagged "We flagged this comment because the From and Reply-to…", which an AI agent that answers public replies never sees.
- **A follow-up made from a closed ticket copies the parent's field values.** A required field such as a resolution can arrive already set to the old outcome. Check required fields on every follow-up before submitting.
- **No trigger runs on a Closed ticket, so a satisfaction rating that arrives after close is never announced.** A team's "notify the channel of a bad rating" trigger stayed silent for three bad ratings. All 12 recent bad ratings that never posted had come in after their ticket closed. The survey went out 20 hours after Solved, and the auto-close fired at 24, so customers had a 4-hour window. Zendesk's trigger documentation says triggers don't run on closed tickets. Fix: put real time between survey and close. That team moved the close to 96 hours and the survey to 24. Confirm it on the first rating that arrives more than 4 hours after its survey: its audit should show the trigger's Slack or webhook event. Side effect: a reply within the longer window reopens the solved ticket instead of making a new one.
- **Closed tickets can't be edited, and a "Solved" view leaves them out.** A field-cleanup pass over solved tickets has to run before the auto-close rule fires, or the oldest ones drop out of reach with no error (six closed 13 minutes before a cleanup ran).
- **Audit someone else's bulk API edit before trusting it.** For each record: which fields changed, that nothing else did (comments, emails, status), and which triggers and webhooks the updates fired. In one review of 37 tickets the edits were clean, every update fired an integration's "notify" webhook, and 5 needed a different value.

## The composer from a script (Nov 2026)

- **Drafts live only in the browser that typed them** (IndexedDB `omnichannel-drafts`). They never reach the user's other devices, and an already-sent draft can reappear in the composer. So can an older version that was rewritten before sending (Dec 16, 2026: the first draft, with a promise the owner had removed, was back in the box about an hour after the corrected reply went out). Keep the draft text somewhere durable, and compare what's in the box with the last sent reply before typing. A Dec 1 check that worked: strip both to letters and digits (the API's `plain_body` carries `&nbsp;`), confirm the box's text is contained in the sent comment, and only then clear it with real keystrokes.
- **Formatted text goes in as a paste.** Typed text loses bold. Focus the composer, check `document.activeElement.isContentEditable` and that it's empty, then dispatch a `ClipboardEvent('paste')` carrying `text/html`. Join paragraphs with an empty `<p><br></p>`, or they render with no gap.
- **Never clear it with `execCommand`.** A select-all range plus `document.execCommand('delete')` destroyed the editor: zero editable elements, toolbar gone, and the next paste stacked onto the saved draft. Recovery: force-reload the ticket (the local draft comes back), click into the composer, send real keystrokes (Ctrl+A, Delete), check the length is 0, then paste. A reload also drops CCs added in that session; re-add them.

## A keyword trigger fires on a template label (Dec 2026)

One-liner: a trigger on "comment contains urgent" fires on "Urgent? No" too; fix the template wording, because the field it sets may not be undoable.

- Seen on a support helpdesk: an escalation note built from a macro carried the line "Urgent? No (sev4)". The account's keyword trigger (any comment containing "urgent" → priority Urgent) fired on it. The ticket audit showed the change as `via: rule` in the same audit as the note.
- The Priority field was deactivated in the account, so the agent workspace had no control to set it back, and an API write would have fired the account's API-scoped rules on that ticket. Nothing read priority, so it was left.
- Fix the source: rename the label ("Time-sensitive?") in the macro and in any note template a person or an agent fills in. Check macros against keyword triggers by searching macro actions for each trigger word (`/api/v2/macros.json`, grep the actions).

Also from that day: an end user's display name in the user profile saves when the field loses focus (Tab or a click elsewhere), not on Enter. Re-read the user through the API to confirm.

## A closed ticket only takes a follow-up, and triggers run on it as a new ticket (Dec 2026)

- A **Closed** ticket can't be replied to or reopened, by agents or the API. The agent workspace's **Create follow-up** opens a new-ticket form linked to it (`via.source.from.ticket_id`), and nothing exists until it's submitted.
- The form copies the old ticket's custom fields and tags: on one instance that included the satisfaction-survey tags and the old Resolution value. Check the side panel before submitting.
- Triggers treat it as a brand-new ticket. The assignee set on the form was changed twice by routing triggers inside the same create audit (agent → AI agent's user → another agent), because the tier field the routing reads wasn't set in that save. Read the new ticket's assignee and tags back after submit (the first audit shows every change).
- Use: reaching out after a bad satisfaction rating on a ticket that has already closed. Submitting it Solved also starts the survey timer again unless the survey rule's skip tag is set.

## More workspace traps (Dec 2026)

- **A custom status reads back as its category.** With custom ticket statuses on, the API's `status` field returns the category, not the name: an "On Hold" save reads back as `pending`, and "Waiting for Property Team" also as `pending`. Read `custom_status_id` and look up its `agent_label` (`/api/v2/custom_statuses.json`) before calling a save wrong or redoing it.
- **"Ticket updated" while you hold unsaved edits means a teammate saved.** Saving anyway fights their change. Reload the ticket (your unsaved field edits are lost; the draft text survives) and re-apply.
- **Admin Center's macro comment editor is inside an iframe.** A synthetic paste has to be built with the iframe window's own `DataTransfer` and `ClipboardEvent` and dispatched on the iframe document's active element; the parent window's constructors don't reach it.
- **Lists:** typing "2." yourself on the second line gives "2. 2."; type "1. " once and press Enter (see "Lists in the composer" above).
- **A draft that "isn't in the composer"** was typed in another tab's or browser's composer: drafts live in that browser (see "The composer from a script"). Keep every draft's text somewhere durable so it can be retyped.
- **Closed tickets can't be tagged or edited**, so a "tag every ticket like this" process starts from today; past cases go on an outside list.

- **Zendesk's AI tags can stop, and rules that need them go quiet with no error.** Zendesk is moving the AI values (topic, language, sentiment) from tags to standard fields; after the move, new tickets no longer get the tags ([Zendesk article](https://support.zendesk.com/hc/en-us/articles/11344795519898)). On one instance the language tag went from 166 of 189 new tickets in a week to 5 of 301 about a month later (that the account had been migrated is inferred from the drop). An active trigger that required an `intent__…` tag could then almost never fire. Search active triggers, automations and views for `intent__`, `language__` and `sentiment__`, and check the tag is still being added to new tickets.
- **A tag that comes from a dropdown field is the field's value.** Removing the tag clears the field, so these can't be tidied away.

## A Solved ticket still wakes the AI agent on an API save (Dec 2026)

The AI agent's "notify" trigger fired for any ticket assigned to the agent unless the update came from a rule, with one exception: a Solved ticket updated from the agent workspace (via `web`). So a bulk backfill of two fields over the API on 26 solved, agent-assigned tickets fired the webhook on every one, and within seconds the agent posted a public "following up" message on 11 of them; one customer answered and one ticket reopened. The safe split, confirmed on the next day's run (26 tickets, no agent post on any):
- **Assigned to a person:** the API is fine; the agent's trigger never looks at those tickets.
- **Assigned to the agent:** edit in the workspace: set the fields, leave the composer empty, Submit as Solved. Re-read each ticket afterwards and stop at the first new public comment.
- Read the trigger's conditions before each bulk run; they are the whole safety argument. A teammate's own field tool that saves through the API will wake the agent too, so tell them.
- **Doing the workspace edits by browser automation** (third run, 17 agent-assigned tickets, Dec 14): after a click on a field's dropdown, typed filter text sometimes reached no field at all (the tool reported no focused input), and Enter then left the value unchanged. What worked every time: open the dropdown, find the option by its text, click it, and read the field back. For a text field, triple-click then type replaces the value (a `ctrl+a` arrived as a literal "a" once). Check the composer is empty before every field-only save, and re-read each ticket by API afterwards: field values, `via` = web, no new comment.
- **The same edits from a page script** (Dec 15, 2026: 29 agent-assigned tickets in about 10 minutes, every save logged via `web`, no agent post). One tab the agent owns, one ticket at a time:
  1. Open the ticket inside the app: `history.pushState` to `/agent/tickets/<id>`, then a `popstate` event. Wait until the path, the ticket number on screen and the composer all belong to that ticket.
  2. Text field: find it by `data-test-id` (`ticket-form-field-text-field-<fieldId>`), set the value through the native input setter, dispatch `input`, blur.
  3. Dropdown: focus and click the combobox inside `ticket-form-field-dropdown-field-<fieldId>`, then click the `[role=option]` whose text matches exactly. That combobox input is hidden until the menu opens, so a "visible elements only" filter finds nothing. A lookup field needs the name typed first; require exactly one match.
  4. Just before saving, check that the composer is empty and the path hasn't moved. The composer takes focus when a ticket opens, so stray typing lands in a public reply.
  5. Click "Submit as Solved", then read the ticket back by API: values, status, comment count. Stop the whole run at the first mismatch.

## A reply from someone not on the ticket lands as a private note (Dec 2026)

When a person who is neither the requester nor a CC answers by email (a colleague writing from their own address to a shared team mailbox, say), Zendesk adds their message as a **private** comment, marked "<name> was not a part of this conversation". It looks as if they can't see your replies. Often they can: the requester is the shared mailbox they all read, so a normal public reply reaches them. Check the requester's address before adding the writer as a CC. Found when three people from one security team replied from their own addresses; each landed as an internal note, and the public replies reached them through the team mailbox.

For a note the customer must never see, adding it through the API with `"public": false` is unambiguous; the stock "Notify requester and CCs of comment update" trigger needs `comment_is_public is true`, so only followers (agents) get a notification. Re-read the comment's `public` flag and the audit's notification recipients afterwards.

## Related

- [[supervised-support-agent-modular-knowledge-and-earned-autonomy]]
- [[backtest-an-ai-drafting-agent-on-past-tickets]]
