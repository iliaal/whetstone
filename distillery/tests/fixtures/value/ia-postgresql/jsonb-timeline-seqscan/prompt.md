customer timeline endpoint is taking ~18s in prod. EXPLAIN ANALYZE is in explain.txt. we already have a GIN index on payload so why is it seq scanning?? pls fix
