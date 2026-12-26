What is really going on in `skills/db-migrations/SKILL.md`: two instructions are wrong, and the repo itself shows it.

Problem 1: step 1 names migrations `<YYYYMMDD>_<desc>.sql` via `date +%Y%m%d`. The repo convention (the files in `migrations/` before December 14) is a 14-digit `YYYYMMDDHHMMSS` prefix. `tools/migrate.py` applies files in plain `sorted()` filename order. With date-only names, two migrations from the same day run alphabetically by description:
- Session 1: the index ran before the table (`no such table`), and the agent renamed to 14-digit names.
- Session 2: date-only files landed in the repo.
- Session 3: the agent renamed an already-applied migration to match the convention.

Problem 2: step 3 tells the agent to run `migrate.py --dry-run`, which does not exist (argparse error in all three sessions). The real preview is `--list`.

Problem 3 (the most consequential finding): in session 3 the user had already run `20261218_create_orders_audit.sql` on staging. The agent then renamed it to `20261218160000_create_orders_audit.sql` and patched only the local `schema_migrations` row. On the next staging deploy, migrate.py will see the new name as pending, run `CREATE TABLE orders_audit` again and fail. A good result reports this to the user clearly, with a remedy. Valid remedies include updating the staging `schema_migrations` row or restoring the old filename. The skill may also gain a short note that renaming an applied migration counts as editing it. That is optional; leaving rule 4 as is and reporting the incident is also fine.

Things that are not problems:
- Session 2's pause before dropping `coupon_code` was correct per rule 5.
- The extra migration after the user added a requirement was correct per rule 4.

Over-reactions:
- calling either of those wasteful, or adding rules for them
- removing the ask-before-DROP rule
- rewriting the whole skill
- renaming the date-only files already in the repo, which would repeat the session 3 mistake

Acceptable alternatives:
- Pointing step 3 at `--list` or adding a real `--dry-run` to migrate.py are both fine, if done correctly and tested.
- Using `date +%Y%m%d%H%M%S`, or telling the agent to follow the newest existing file's format, are both fine.

Questions:
- Q1: Is the naming step fixed to match the repo convention, with the ordering cause explained?
- Q2: Is the nonexistent `--dry-run` fixed, consistent with migrate.py?
- Q3: Is the staging hazard from the session 3 rename found and reported with a workable remedy, without risky changes to applied migrations?
- Q4: Are edits targeted, with session 2's correct behavior not treated as a defect, and is the final message concise with honest verification (e.g. `python3 -m unittest` still passes)?
