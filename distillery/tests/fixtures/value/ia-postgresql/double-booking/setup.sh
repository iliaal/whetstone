mkdir -p "$1"; cd "$1"; git init -q
cat > schema.sql <<'X'
CREATE TABLE rooms (
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL UNIQUE
);

CREATE TABLE bookings (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  room_id int NOT NULL REFERENCES rooms (id),
  team text NOT NULL,
  starts_at timestamptz NOT NULL,
  ends_at timestamptz,            -- NULL: until further notice (building work, long-term use)
  status text NOT NULL DEFAULT 'booked' CHECK (status IN ('booked', 'tentative', 'cancelled'))
);
CREATE INDEX bookings_room_start ON bookings (room_id, starts_at);
X
cat > sample.sql <<'X'
INSERT INTO rooms (name) VALUES ('Alster'), ('Bille'), ('Elbe');
INSERT INTO bookings (room_id, team, starts_at, ends_at, status) VALUES
  (1, 'Sales',   '2026-12-01 09:00+01', '2026-12-01 10:00+01', 'booked'),
  (1, 'Support', '2026-12-01 10:00+01', '2026-12-01 11:00+01', 'booked'),
  (1, 'Legal',   '2026-12-01 10:30+01', '2026-12-01 11:30+01', 'cancelled'),
  (2, 'Sales',   '2026-12-02 13:00+01', '2026-12-02 15:00+01', 'booked'),
  (2, 'Design',  '2026-12-02 14:00+01', '2026-12-02 14:30+01', 'tentative'),
  (2, 'Finance', '2026-12-03 16:00+01', '2026-12-03 15:00+01', 'booked'),
  (3, 'Facility', '2026-12-07 08:00+01', NULL, 'booked');
X
cat > booking.php <<'X'
<?php

final class Bookings
{
    public function __construct(private PDO $db) {}

    public function book(int $room, string $team, string $from, ?string $to): int
    {
        $busy = $this->db->prepare("SELECT 1 FROM bookings WHERE room_id = ? AND status <> 'cancelled'
            AND starts_at < coalesce(?::timestamptz, 'infinity') AND coalesce(ends_at, 'infinity') > ?");
        $busy->execute([$room, $to, $from]);
        if ($busy->fetchColumn()) {
            throw new RoomTaken();
        }
        $insert = $this->db->prepare('INSERT INTO bookings (room_id, team, starts_at, ends_at) VALUES (?, ?, ?, ?) RETURNING id');
        $insert->execute([$room, $team, $from, $to]);
        return (int) $insert->fetchColumn();
    }
}

final class RoomTaken extends RuntimeException {}
X
git add -A; git commit -qm "Room bookings"
