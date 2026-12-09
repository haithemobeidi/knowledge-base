---
stack: [customer-support, jira, spreadsheets]
kind: gotcha
last_verified: 2026-12-04
---

# Formatting gets lost or added in transit: a CSV drops the customer's highlighting, and Jira turns bare domains into link cards

**One-liner:** when a customer says "the yellow names" and sends the sheet as CSV, the colors are gone, so ask for the names as a list (or the .xlsx) before acting. When pasting bug text into Jira Cloud, a bare domain like `example.com` becomes an inline smart-link card showing that site's page title; reword it or put it in code formatting.

Found in support work, Dec 4, 2026.

## The CSV that lost its highlighting

A building manager asked us to make "the people highlighted in yellow" unassignable or delete them, and attached the sheet as CSV. CSV stores values only, so the colors were gone and the instruction couldn't be acted on. Her pasted screenshots kept the highlighting and were usable; asking for the names as a plain list settled it.

## Jira's smart links

In a pasted bug draft, a sentence naming a company's bare domain (that the domain signs in by SSO) rendered as a smart-link card titled with the company's leasing website. Email addresses and full URLs stayed plain links. Write it as "the customer's domain", or format it as code so Jira leaves it alone.
