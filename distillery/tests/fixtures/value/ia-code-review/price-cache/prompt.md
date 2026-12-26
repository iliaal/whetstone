This patch makes the product page twice as fast. Anything against merging it today?

```diff
diff --git a/lib/prices.js b/lib/prices.js
--- a/lib/prices.js
+++ b/lib/prices.js
@@
-export async function priceFor(db, productId, customer) {
-  const base = await db.price(productId);
-  return applyGroup(base, customer.group);
-}
+const cache = new Map();
+const TTL = 5 * 60_000;
+
+export async function priceFor(db, productId, customer, now = Date.now()) {
+  const key = `${productId}:${customer.group}`;
+  const hit = cache.get(key);
+  if (hit && now - hit.at < TTL) return hit.price;
+  const base = await db.price(productId);
+  const price = applyGroup(base, customer.group);
+  cache.set(key, { price, at: now });
+  return price;
+}
```

The repository is here, without the patch.
