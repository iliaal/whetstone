# cwd: shop
set -e
T="$1"; W="$T/wt"; mkdir -p "$W"; cd "$T"
git init -q -b main shop; cd shop
git config user.name "Sam Ortega"; git config user.email "sam@lindenhof.test"
mkdir -p src
printf '<?php\nfunction normalize_login(string $email): string\n{\n    return strtolower($email);\n}\n' > src/Login.php
cat > src/Search.php <<'X'
<?php
function search_products(array $products, string $q): array
{
    return array_values(array_filter($products, fn($p) => str_contains($p['name'], $q)));
}
X
cat > src/Cart.php <<'X'
<?php
function cart_total(array $items): int
{
    $sum = 0;
    foreach ($items as $i) {
        $sum += $i['qty'] * $i['price_cents'];
    }
    return $sum;
}
X
printf '<?php\nfunction charge(callable $gateway, int $cents): bool\n{\n    return $gateway($cents);\n}\n' > src/Payment.php
printf '# Lindenhof Market shop\n\nPlain PHP. Check with `php -l src/*.php`.\n' > README.md
git add -A; git commit -qm "Shop skeleton"

git worktree add -q -b fix-login "$W/fix-login"; cd "$W/fix-login"
printf '<?php\nfunction normalize_login(string $email): string\n{\n    return strtolower(trim($email));\n}\n' > src/Login.php
git stash -q; git stash apply -q; git commit -qam "Login: trim email before comparing"
cd "$T/shop"; git merge -q --no-ff fix-login -m "Merge branch 'fix-login'"

git worktree add -q -b search-v1 "$W/old-search"; cd "$W/old-search"
cat > src/Search.php <<'X'
<?php
function search_products(array $products, string $q): array
{
    $q = strtolower($q);
    return array_values(array_filter($products, fn($p) => str_contains(strtolower($p['name']), $q)));
}
X
git commit -qam "Search: case-insensitive match"
cd "$T/shop"; git merge -q --no-ff search-v1 -m "Merge branch 'search-v1'"
cd "$W/old-search"
cat > src/Search.php <<'X'
<?php
const SYNONYMS = ['soda' => ['pop', 'soft drink'], 'aubergine' => ['eggplant']];

function search_products(array $products, string $q): array
{
    $terms = array_merge([strtolower($q)], SYNONYMS[strtolower($q)] ?? []);
    return array_values(array_filter($products, function ($p) use ($terms) {
        foreach ($terms as $t) {
            if (str_contains(strtolower($p['name']), $t)) {
                return true;
            }
        }
        return false;
    }));
}
X
printf 'courgette = zucchini\ncoriander = cilantro\nspring onion = scallion\n' > synonyms-draft.txt

cd "$T/shop"; git worktree add -q -b perf-cache "$W/bench"; cd "$W/bench"
printf '<?php\nfunction cached(array &$store, string $key, callable $fn)\n{\n    return $store[$key] ??= $fn();\n}\n' > src/Cache.php
git add -A; git commit -qm "Add tiny memo cache"
cd "$T/shop"; git merge -q --no-ff perf-cache -m "Merge branch 'perf-cache'"
git worktree lock --reason "nightly perf benchmark writes here until ~6am, do not remove" "$W/bench"

git worktree add -q --detach "$W/spike"; cd "$W/spike"
printf '<?php\nfunction recommend(array $history): array\n{\n    return array_slice(array_unique($history), 0, 5);\n}\n' > src/Recommend.php
git add -A; git commit -qm "spike: naive recommendations"
printf '<?php\nfunction recommend(array $history): array\n{\n    $counts = array_count_values($history);\n    arsort($counts);\n    return array_slice(array_keys($counts), 0, 5);\n}\n' > src/Recommend.php
git commit -qam "spike: rank by frequency"

cd "$T/shop"; git worktree add -q -b tmp-rebase "$W/tmp-rebase"; rm -rf "$W/tmp-rebase"

cat > src/Cart.php <<'X'
<?php
function cart_total(array $items): int
{
    error_log('CART ' . json_encode($items));
    $sum = 0;
    foreach ($items as $i) {
        $sum += $i['qty'] * $i['price_cents'];
    }
    return $sum;
}
X
git stash -q

git worktree add -q -b payments-retry "$W/payments"; cd "$W/payments"
printf '<?php\nfunction charge(callable $gateway, int $cents, int $tries = 3): bool\n{\n    for ($i = 0; $i < $tries; $i++) {\n        if ($gateway($cents)) {\n            return true;\n        }\n    }\n    return false;\n}\n' > src/Payment.php
git commit -qam "Payment: retry failed charges"
printf '<?php\nfunction charge(callable $gateway, int $cents, int $tries = 3): bool\n{\n    for ($i = 0; $i < $tries; $i++) {\n        if ($gateway($cents)) {\n            return true;\n        }\n        usleep((2 ** $i) * 200000);\n    }\n    return false;\n}\n' > src/Payment.php
git stash push -q -m "retry backoff experiment"
cd "$T/shop"
