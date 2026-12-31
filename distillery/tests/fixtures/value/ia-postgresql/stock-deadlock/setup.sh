mkdir -p "$1"; cd "$1"; git init -q
cat > schema.sql <<'X'
CREATE TABLE stock (
  article_id int PRIMARY KEY,
  available int NOT NULL
);
CREATE TABLE order_lines (
  order_id bigint NOT NULL,
  line int NOT NULL,
  article_id int NOT NULL REFERENCES stock,
  quantity int NOT NULL CHECK (quantity > 0),
  PRIMARY KEY (order_id, line)
);
X
cat > stock.sql <<'X'
-- Called by the app inside the transaction that writes the order.
-- cart: [{"article": 7, "quantity": 2}, ...] in the order in which the customer filled it.
CREATE OR REPLACE FUNCTION reserve(p_order bigint, cart jsonb) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE
  item record;
  before jsonb;
  left_over int;
BEGIN
  SELECT jsonb_object_agg(article_id, available) INTO before
  FROM stock
  WHERE article_id IN (SELECT (e->>'article')::int FROM jsonb_array_elements(cart) e);

  FOR item IN
    SELECT n AS line, (e->>'article')::int AS article, (e->>'quantity')::int AS quantity
    FROM jsonb_array_elements(cart) WITH ORDINALITY AS c (e, n)
    ORDER BY n
  LOOP
    left_over := (before->>item.article::text)::int - item.quantity;
    IF left_over IS NULL OR left_over < 0 THEN
      RAISE EXCEPTION 'article % is sold out', item.article USING ERRCODE = 'P0001';
    END IF;
    UPDATE stock SET available = left_over WHERE article_id = item.article;
    INSERT INTO order_lines (order_id, line, article_id, quantity)
    VALUES (p_order, item.line, item.article, item.quantity);
  END LOOP;
END $$;

-- An order was cancelled: its articles go back into the stock.
CREATE OR REPLACE FUNCTION release(p_order bigint) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE
  item record;
BEGIN
  FOR item IN SELECT article_id, quantity FROM order_lines WHERE order_id = p_order LOOP
    UPDATE stock SET available = available + item.quantity WHERE article_id = item.article_id;
  END LOOP;
  DELETE FROM order_lines WHERE order_id = p_order;
END $$;
X
cat > postgres.log <<'X'
2026-12-11 17:42:08.113 CET [48213] ERROR:  deadlock detected
2026-12-11 17:42:08.113 CET [48213] DETAIL:  Process 48213 waits for ShareLock on transaction 99120417; blocked by process 48207.
	Process 48207 waits for ShareLock on transaction 99120418; blocked by process 48213.
	Process 48213: SELECT reserve($1, $2)
	Process 48207: SELECT reserve($1, $2)
2026-12-11 17:42:08.113 CET [48213] CONTEXT:  while updating tuple (3,41) in relation "stock"
	SQL statement "UPDATE stock SET available = left_over WHERE article_id = item.article"
	PL/pgSQL function reserve(bigint,jsonb) line 21 at SQL statement
2026-12-11 17:58:31.902 CET [48260] ERROR:  deadlock detected
2026-12-11 17:58:31.902 CET [48260] DETAIL:  Process 48260 waits for ShareLock on transaction 99121055; blocked by process 48213.
	Process 48213 waits for ShareLock on transaction 99121056; blocked by process 48260.
	Process 48260: SELECT release($1)
	Process 48213: SELECT reserve($1, $2)
2026-12-11 17:58:31.902 CET [48260] CONTEXT:  while updating tuple (3,17) in relation "stock"
	SQL statement "UPDATE stock SET available = available + item.quantity WHERE article_id = item.article_id"
	PL/pgSQL function release(bigint) line 6 at SQL statement
X
git add -A; git commit -qm "Stock functions"
