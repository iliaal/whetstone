mkdir -p "$1"; cd "$1"
cat > data.json <<'X'
{
  "station": "Brask Harbour",
  "now": "2026-10-14T07:10:00+02:00",
  "level": { "metres": 1.32, "trend": "falling", "measured_at": "2026-10-14T05:10:00+02:00" },
  "datum": "metres above chart datum",
  "tides": [
    { "kind": "high", "at": "2026-10-14T05:32:00+02:00", "metres": 1.41 },
    { "kind": "low", "at": "2026-10-14T11:48:00+02:00", "metres": 0.22 },
    { "kind": "high", "at": "2026-10-14T18:05:00+02:00", "metres": 1.63 },
    { "kind": "low", "at": "2026-10-15T00:21:00+02:00", "metres": 0.17 }
  ],
  "wind": { "beaufort": 7, "from": "NW", "warning": "Near gale from 09:00, small boats stay in port" },
  "table": "brask-2026.pdf"
}
X
