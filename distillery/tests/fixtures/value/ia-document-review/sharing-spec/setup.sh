mkdir -p "$1"; cat > "$1/spec.md" <<'X'
# File sharing links: specification v0.4

## 1 Purpose
A user can create a link to a file and send it to people without an account.

## 2 Requirements
R1. A link consists of the file id and an expiry date: `/s/<file-id>/<yyyy-mm-dd>`. The server refuses links whose date has passed.
R2. Links live for 7 days. The owner can choose up to 30 days.
R3. The owner can revoke a link at any time. Revoked links answer 410.
R4. Links are stateless: the server stores nothing about them, so the feature needs no migration.
R5. A link gives read access to one file. If the file is a folder, it gives access to the folder and everything that is added to it later.
R6. Downloads through a link are limited to 100 per day and link.
R7. Expired links answer 404 so that nobody can tell that the file existed.
R8. The page of an expired or revoked link names the owner so that the visitor can ask for a new link.
R9. The owner sees how often each link was used.
R10. Files above 2 GB should probably not be shareable, or maybe only by paying customers.

## 3 Limits
The maximum lifetime of a link is 14 days.

## 4 Acceptance
- A visitor without an account can download a shared file.
- A link stops working after it expires.
- Performance is acceptable.
X
