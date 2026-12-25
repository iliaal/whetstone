mkdir -p "$1"; cd "$1"; git init -q; mkdir -p booking tests; touch booking/__init__.py
cat > booking/rooms.py <<'X'
"""Room booking. Times are minutes since midnight; intervals are half open [start, end)."""


class Conflict(Exception):
    def __init__(self, other):
        super().__init__(f"overlaps {other['id']}")
        self.other = other


class Rooms:
    def __init__(self, capacity, notify=None):
        self.capacity = dict(capacity)
        self.bookings = []
        self.notify = notify or (lambda booking: None)
        self._next = 1

    def book(self, room, start, end, people, owner):
        if room not in self.capacity:
            raise KeyError(room)
        if start >= end:
            raise ValueError("end must be after start")
        if people > self.capacity[room]:
            raise ValueError(f"{room} holds {self.capacity[room]}")
        clash = [b for b in self.bookings if b["room"] == room and b["start"] < end and start < b["end"]]
        if clash:
            raise Conflict(min(clash, key=lambda b: b["start"]))
        b = {"id": self._next, "room": room, "start": start, "end": end, "people": people, "owner": owner}
        self._next += 1
        self.bookings.append(b)
        self.notify(b)
        return b["id"]

    def cancel(self, booking_id, owner):
        for b in self.bookings:
            if b["id"] == booking_id:
                if b["owner"] != owner:
                    raise PermissionError(owner)
                self.bookings.remove(b)
                return
        raise KeyError(booking_id)

    def free_rooms(self, start, end, people):
        """Smallest fitting free room first; equal sizes by name."""
        busy = {b["room"] for b in self.bookings if b["start"] < end and start < b["end"]}
        fit = [r for r, c in self.capacity.items() if c >= people and r not in busy]
        return sorted(fit, key=lambda r: (self.capacity[r], r))
X
git add -A; git commit -qm init
