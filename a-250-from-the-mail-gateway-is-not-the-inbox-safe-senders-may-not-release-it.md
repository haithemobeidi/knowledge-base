---
stack: [email, ses, smtp, mimecast, customer-support]
kind: gotcha
last_verified: 2026-12-23
---

# A "delivered" email with a 250 only reached the company's mail gateway; a user's safe sender list may not release what the gateway holds

**One-liner:** Your mail service's Delivery event means the recipient's server answered 250, not that the message is in the inbox. When a company runs a filtering gateway (Mimecast and similar), mail can be accepted there and held afterwards, with no bounce for you to see. "IT added you to my safe sender list" often means a setting on one mailbox, which sits behind the gateway. Send their IT the reference from the SMTP response and ask them to trace that exact message.

*A support team's login-code emails, sent through Amazon SES to a customer behind Mimecast, 2026-12-09 to 12-23.*

## What it looked like

- Every login code had a Delivery event within about 4 seconds, with a response like `250 SmtpThread-... Received OK [reference]`. No bounce, no suppression, nothing in spam.
- The customer's IT approved the sender twice and the codes still did not arrive. Other mail from the same sender had stopped too, which pointed at the sender being held rather than one message.
- **What is proven:** the gateway accepted the messages, and the user did not see them. **What is inferred:** that they were held at the gateway. Only the customer's IT can confirm that, so word it that way.

## What to do

1. Read the delivery record, not just its status: take the time, the receiving host and the reference in the SMTP response.
2. Ask whether *other* mail from the same sender arrives. If none does, the sender is held, not the code.
3. Give their IT the sender address (check the spelling; one wrong letter cost a round here), the time and the reference, and ask for a message trace in the gateway, plus a permit rule there rather than on the mailbox.
4. Before saying the user is still locked out, check the login log. In this case a sign-in succeeded two seconds after the gateway accepted the last code, so the user had got in some other way.

## Related

- [[customer-ip-allowlist-needs-ipv6-and-every-egress-range]]: the same shape for network blocks.
