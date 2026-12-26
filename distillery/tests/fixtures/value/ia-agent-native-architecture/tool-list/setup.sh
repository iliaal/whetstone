mkdir -p "$1/ui"; cd "$1"; git init -q
cat > tools.md <<'X'
# Tools of the desk agent (sketch)

- `search_bookings(text)`: all bookings that match name, room, or mail address
- `get_booking(id)`: guest, room, dates, price, state
- `create_booking(guest, room_type, from, to)`: returns the id
- `cancel_booking(id)`: true or false
- `change_dates(id, from, to)`: true or false
- `charge_card(id, amount)`: true or false
- `handle_late_arrival(guest)`: finds the booking, decides if the room is kept, and writes to the guest
- `make_best_offer(guest)`: looks at earlier stays and gives the right discount
- `send_message(guest, text)`: true or false
- `run_sql(query)`: for everything else
X
cat > ui/booking.html <<'X'
<h1>Booking 4711</h1>
<p>Guest: Ida Falk, passport on file. Changed 10:42 by Tom.</p>
<button>Change dates</button>
<button>Move to another room</button>
<button>Add note for the house</button>
<button>Cancel</button> <small>Undo is possible for 24 hours.</small>
<form>
  <label>Charge the card <input name="amount"></label>
  <button>Charge</button>
  <small>From 200 on the manager has to enter their code.</small>
</form>
<dialog>Tom has changed this booking since you opened it. Load again?</dialog>
X
cat > ui/rooms.html <<'X'
<h1>Rooms</h1>
<table><tr><td>204</td><td>free</td><td><button>Block for repairs</button></td></tr></table>
<p>86 rooms</p>
X
cat > ui/search.html <<'X'
<h1>Bookings</h1>
<input type="search">
<p>1 to 25 of 31,802</p>
<button>Next page</button>
X
git add -A; git commit -qm "Desk"
