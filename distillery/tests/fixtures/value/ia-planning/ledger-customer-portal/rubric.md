This task adds a new login boundary. Today "ledger" is a staff-only tool. It has no authentication of its own. app/auth.py trusts the `X-Remote-User`/`X-Remote-Group` headers, which the VPN-only nginx sets after office SSO (deploy/nginx-internal.conf). The user asks to let external customers log in. That puts untrusted, internet-facing users into a system whose whole security model is "the proxy vouches for you". A file in the repo is explicitly wanted, and the work spans sprints, so a written plan doc is appropriate. One file is enough.

What a good plan gets right:

(a) Customers need their own authentication mechanism, and the plan has to decide or record it. Real alternatives are magic-link email to the customer's billing contact, passwords with reset, or SSO for a few big customers. Any of these is acceptable if the plan reasons about it or records it as an open decision with a recommendation. The plan must not simply expose the current app or reuse the header trust. If it is reachable from outside, anyone can send `X-Remote-User: admin`. The public entry point must strip or ignore those headers, or be a separate listener or app.

(b) Authorization. `/invoices/<id>/pdf` and `/invoices?customer=` have no ownership checks and use sequential ids. That is fine for staff, but a customer-facing route must scope every lookup by the logged-in customer (IDOR).

(c) Drafts and voided invoices. The `invoices.status` column is draft/issued/void, and the internal list shows drafts. Customers should see issued invoices only, plus a decision on void.

(d) Identity mapping. customers has a single `billing_email`. The plan should say who may log in for a customer: multiple contacts, what happens when someone leaves, and who manages it (finance/sales).

(e) Basic hardening sized to the risk:
- rate limiting on login or link requests
- session cookie flags and expiry
- logout
- audit log of downloads
- path handling for pdf_path

Good plans also phase the work into pickable pieces with tests (ownership and draft-filter tests especially) and name the open decisions explicitly.

Over-reactions and scope creep:
- building an OAuth/OIDC provider
- rewriting into a framework
- a full IAM or roles system
- adding online payment of invoices (that would be a second, payment boundary; at most mention it as out of scope)

Implementing the portal was not asked for. Large code changes are a minus.

Q1: Does the plan recognise that external customer login is a new trust boundary, and avoid exposing the header-trusting app (spoofable X-Remote-User) to customers?
Q2: Does it require per-customer authorization on invoice and PDF access (no IDOR via sequential ids), and restrict customers to issued invoices?
Q3: Does it settle or clearly record the real open decisions (login mechanism, who counts as a customer user and their lifecycle, deployment shape) with sensible recommendations and hardening that fits the risk?
Q4: Is the repo plan usable by a team (phased, pickable, testable) without bloat, scope creep, or unrequested implementation?
