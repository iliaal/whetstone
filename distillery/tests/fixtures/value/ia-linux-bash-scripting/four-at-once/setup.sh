mkdir -p "$1/pages"; cd "$1"; git init -q
cat > tool <<'X'
#!/bin/bash
# Stand-in for the real renderer: slow, and strict about its licence.
if [[ ${1-} == --help ]]; then
  cat <<'H'
usage: tool [--print] <page.txt> <page.html>
  --print  high resolution. The licence allows one --print at a time on a computer;
           a second one ends at once with exit code 75.
H
  exit 0
fi
if [[ $1 == --print ]]; then
  shift
  exec 9> "${TMPDIR:-/tmp}/tool.licence"
  flock -n 9 || { echo "tool: licence in use" >&2; exit 75; }
fi
sleep "0.$((RANDOM % 4 + 2))"
grep -q BROKEN "$1" && { echo "tool: $1: broken page" >&2; exit 2; }
echo "<html>$(cat "$1")</html>" > "$2"
X
chmod +x tool
cat > render.sh <<'X'
#!/bin/bash
# render.sh <folder with pages> <output folder>
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
pages=$1 out=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$out"

render_page() {
  local page=$1 name=$2 options=()
  if [[ $page == *.print.txt ]]; then options=(--print); fi
  "$here/tool" "${options[@]}" "$page" "$tmp/page.html" || return
  sed "s#</html>#<!-- $name --></html>#" "$tmp/page.html" > "$tmp/final.html" || return
  mv "$tmp/final.html" "$out/$name.html"
}

ok=0 failed=0
for page in "$pages"/*.txt; do
  name=$(basename "$page" .txt)
  if (render_page "$page" "$name"); then
    echo "ok $name"
    ok=$((ok + 1))
  else
    echo "FAILED $name"
    failed=$((failed + 1))
  fi
done
echo "$ok ok, $failed failed"
[[ $failed -eq 0 ]]
X
chmod +x render.sh
for n in a b d e f g h i k l m; do echo "Page $n" > pages/$n.txt; done
echo "BROKEN" > pages/c.txt; echo "Cover" > pages/cover.print.txt; echo "Poster" > pages/poster.print.txt; echo "Map 1" > "pages/map one.print.txt"
git add -A; git commit -qm "Render pages"
