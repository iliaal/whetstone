mkdir -p "$1"; cd "$1"
printf 'app1.example.net\napp2.example.net\napp3.example.net\n' > hosts.txt
cat > release-all.sh <<'X'
#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
while read -r host; do
  scp -q release.sh "root@$host:/root/release.sh"
  ssh "root@$host" "TOKEN='$TOKEN' bash /root/release.sh"
done < hosts.txt
X
cat > release.sh <<'X'
#!/bin/bash
set -eux

APP_ROOT=/srv/shop
LOCK=/var/lock/shop-release
API=https://artifacts.example.net/shop

if [ -f "$LOCK" ]; then
  echo "another release is running" >&2
  exit 1
fi
touch "$LOCK"

deploy() {
  local version=$(curl -s -H "Authorization: Bearer $TOKEN" "$API/latest")
  mkdir -p "$APP_ROOT/releases/$version"
  curl -s -H "Authorization: Bearer $TOKEN" "$API/shop-$version.tar.gz" | tar -xz -C "$APP_ROOT/releases/$version"

  "$APP_ROOT/releases/$version/bin/migrate" --yes
  ln -sfn "$APP_ROOT/releases/$version" "$APP_ROOT/current"
  PREVIOUS=$(readlink "$APP_ROOT/current")
  systemctl restart shop
}

if ! deploy; then
  echo "release failed" >&2
  exit 1
fi

sleep 5
if ! curl -sf http://localhost:8080/health; then
  ln -sfn "$PREVIOUS" "$APP_ROOT/current"
  systemctl restart shop
  exit 1
fi

# keep the last 5 releases
OLD=$(ls "$APP_ROOT/releases" | head -n -5 | head -n 1)
rm -rf "$APP_ROOT/releases/$OLD"

trap 'rm -f "$LOCK"' EXIT
X
