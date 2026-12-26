mkdir -p "$1"; cd "$1"
printf 'data:\n\tpython3 tools/fill.py --rows 2000000\n\nbench:\n\tpython3 tools/bench.py export\n' > Makefile
cat > session.md <<'X'
14:02 User: the export takes 40 minutes on my laptop, can you look?
14:04 Agent: [runs] make bench
      export: 0.02 s
14:05 Agent: It takes 0.02 seconds here. How do you start it?
14:12 User: you need make data first, otherwise the table is empty. everybody falls for that once
14:13 Agent: [runs] make data
      pip: 503 Service Unavailable
14:13 Agent: [runs] make data
      2000000 rows
14:55 Agent: [runs] make bench
      export: 2412.10 s
14:56 Agent: [runs] EXPLAIN on the query of the export: a sequential scan of `lines` for each order. An index on lines(order_id) is missing.
15:01 Agent: [runs] make bench
      export: 9.3 s
15:02 Agent: With the index it takes 9.3 seconds. The migration is 0031_lines_order.sql. In production I cannot measure.
15:03 User: wow. should be fine there too, thansk
15:04 Agent: Committed as "Index for the export".
X
