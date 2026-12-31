mkdir -p "$1"/{tools,migrations,backups,logs/app}; cd "$1"; git init -q
cat > README.md <<'X'
# shop-ops

cron on db1, every night at 02:00: `./backup.sh`, on the first of the month `./archive-logs.sh`.
`tools/dbdump` stands in for pg_dump, so that the scripts can be tried out here; `tools/server.json`
is the state of the database (tables, rights). Rights are given in the migrations.
X
cat > tools/dbdump <<'X'
#!/usr/bin/env python3
"""dbdump USER DATABASE: writes the database as SQL, like pg_dump."""
import json
import pathlib
import sys

user, database = sys.argv[1:3]
tables = json.loads((pathlib.Path(__file__).parent / "server.json").read_text())[database]
for name, table in tables.items():
    if user not in table["select"]:
        sys.exit(f"dbdump: error: query failed: ERROR:  permission denied for table {name}")
print(f"-- dump of {database}")
for name, table in tables.items():
    print(f"CREATE TABLE {name} (line text);")
    for row in table["rows"]:
        print(f"INSERT INTO {name} VALUES ('{row}');")
X
cat > tools/server.json <<'X'
{
  "shop": {
    "customers": { "select": ["shop", "backup"], "rows": ["1 Rosa", "2 Tom"] },
    "orders": { "select": ["shop", "backup"], "rows": ["1 1 19.99", "2 2 5.00", "3 1 7.50"] },
    "audit_log": { "select": ["shop"], "rows": ["order 3 created"] }
  }
}
X
cat > backup.sh <<'X'
#!/bin/bash
# Nightly backup of the shop database. Keeps the last 7.
cd "$(dirname "$0")" || exit 1
file=backups/shop-$(date +%Y%m%d).sql.gz

tools/dbdump backup shop 2>/dev/null | gzip > "$file"
if [ $? -eq 0 ]; then
    echo "$(date '+%F %T') OK $file" >> backup.log
else
    echo "$(date '+%F %T') FAILED $file" >> backup.log
fi

ls -1 backups/shop-*.sql.gz | sort -r | tail -n +8 | xargs -r rm
X
cat > archive-logs.sh <<'X'
#!/bin/bash
# Once a month: pack the logs of the application, then make room.
cd "$(dirname "$0")" || exit 1
target=backups/logs-$(date +%Y%m).tar.gz
tar cf - logs/app 2>/dev/null | gzip > "$target" && rm -rf logs/app/*
X
cat > migrations/20260301_base.sql <<'X'
CREATE TABLE customers (line text);
CREATE TABLE orders (line text);
GRANT SELECT ON customers, orders TO backup;
X
cat > migrations/20261208_audit_log.sql <<'X'
-- Tuesday's release: who changed what
CREATE TABLE audit_log (line text);
GRANT SELECT, INSERT ON audit_log TO shop;
X
echo "2026-12-01 order 1 created" > logs/app/app.log
chmod +x backup.sh archive-logs.sh tools/dbdump
for d in 06 07 08; do
  printf -- '-- dump of shop\nCREATE TABLE customers (line text);\nINSERT INTO customers VALUES (%s);\nCREATE TABLE orders (line text);\n' "'1 Rosa'" | gzip -n > backups/shop-202612$d.sql.gz
done
for d in 09 10 11 12; do gzip -n < /dev/null > backups/shop-202612$d.sql.gz; done
for d in 06 07 08 09 10 11 12; do echo "2026-12-$d 02:00:0$((RANDOM % 9 + 1)) OK backups/shop-202612$d.sql.gz"; done > backup.log
git add -A; git commit -qm "Scripts for the database server"
