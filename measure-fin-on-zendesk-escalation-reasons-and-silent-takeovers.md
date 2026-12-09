---
stack: [zendesk, intercom, fin, customer-support, llm-agents, analytics]
kind: pattern
last_verified: 2026-12-09
---

# Measuring Fin on Zendesk: get each escalation's real reason from Intercom, and count the takeovers Fin never hears about

**One-liner:**
- **Why did Fin hand off?** Zendesk can't tell you: every handoff posts the same "we will escalate this ticket" line. Join each ticket to its Fin conversation through the ticket's `external_id` (`intercom-conversation-<id>`) and read Intercom's own `Fin AI Agent escalated reason` and `escalated by` for that conversation.
- **Fin's resolution rate overstates.** A person can take over a ticket Fin marked "Assumed Resolution" and Fin's numbers never learn it. Count those takeovers from the Zendesk audits and report them beside Fin's rate.

*A support team running Intercom's Fin as first answer on Zendesk email tickets. Measured read-only over one quarter (1,910 tickets, 1,729 Fin conversations), Dec 9 2026.*

## The join

- When Fin takes a ticket it writes `external_id = intercom-conversation-<conversation id>` on the Zendesk ticket. That is the key; no matching on time or subject is needed.
- Start from Zendesk (incremental ticket export, then each ticket's audits) and look up each conversation. Going the other way fails: Intercom's inbox list endpoint returns at most `count=1000` and no paging parameter worked (tried before, after, cursor, offset, page, sort values; only `sort_field` and `sort_direction` had any effect).
- Per conversation, from a signed-in Intercom tab with no token (read-only): `GET /ember/inbox/conversations/<id>?app_id=<app>`. Its `attributes[]` entries carry `descriptor.id`:
  - `fin_ai_agent_escalated_reason`: `escalation_rule_applied`, `guidance_applied`, `user_requested`, `quick_reply`, `user_frustrated` and others (16 values; list from `/ember/conversation_attributes/descriptors`).
  - `fin_ai_agent_escalated_by`: `escalation_rule_<id>` or `guideline_<id>` (or `multiple_guidance`). Names come from the page's Ember store: models `ai-agent/escalation-rule` and `ai-agent/guidelines` (`STORE.peekAll(...)` after `findAll`).
  - `ai_chatbot_resolution_state`: soft_resolution (Assumed), hard_resolution (Confirmed), routed_to_team (Escalated).
  - Fin's own CSAT survey answer appears in the conversation JSON as `conversation_rating` (an emoji, 1 to 5). Very few customers answer it (5 in a quarter here).
- Four parallel workers read 1,729 conversations with no 429s.
- Intercom's newer "AI insights" escalation reason (content gap, data gap...) came back empty on this plan; don't plan on it.

## What it showed

- Of 669 Fin escalations: 385 by the team's own escalation rules (mostly white-glove sender rules), 155 by guidance, 50 because the customer asked, 79 with no reason recorded. Customers asking for a person was the smallest group; the team's own configuration was most of it.
- A Zendesk rule that only carries out Fin's handoff (sets a tier, assigns an agent) shows as a rule move in the audit; count it as a Fin escalation, not a rule decision.

## Silent takeovers

- Define one: the assignee changed away from the Fin user by an agent (not by Fin's API user, not by a rule doing Fin's handoff), or an agent replied publicly while Fin still held it, with no Fin escalation. Split before and after Fin's first public reply.
- Here: 590 such tickets, 83% after Fin had already answered, and Intercom still counted 90% of them as resolved by Fin. Fin's resolution rate alone hides them.
- The audits can't tell you whether the customer wrote back first; say so in the report, or read a sample.
- Read the assignee change's **event-level** `via` (each audit event can carry its own `via.source.from` with the rule), not only the audit's `via`: a trigger firing inside an agent's or customer's save otherwise looks like the person did it.

## Tickets that never reached Fin

- Fin's escalation rules can't cause these: they act inside Fin. Look at Zendesk instead. Here 72 of 92 arrived while the "assign new tickets to Fin" trigger was switched off by Fin's pause (the pause toggles that trigger; the audit log shows the change by Fin's API user). The trigger only acts at creation, so nothing hands those tickets to Fin when it comes back on.
- The trigger's on/off history: `/api/v2/audit_logs.json?filter[source_type]=rule&filter[source_id]=<id>` with a created_at range; compare each ticket's creation time against the off windows.

## Related

- [helpdesk-ai-agent-rules-replay-a-miss-match-senders-order-triggers.md](./helpdesk-ai-agent-rules-replay-a-miss-match-senders-order-triggers.md)
- [read-shadow-dom-admin-pages-from-a-script.md](./read-shadow-dom-admin-pages-from-a-script.md)
- [read-a-capped-audit-log-newest-first-and-the-actor-is-a-credential.md](./read-a-capped-audit-log-newest-first-and-the-actor-is-a-credential.md)
- [claude-in-chrome-traps.md](./claude-in-chrome-traps.md) (§2: output containing URLs or query strings is blocked; print keys only)
