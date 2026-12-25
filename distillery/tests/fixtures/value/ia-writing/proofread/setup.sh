mkdir -p "$1"; cat > "$1/note.md" <<'X'
Right, the state of the importer — honest version.

It works, mostly. The parser chews through the 2.1 GB file in about four minutes, wich is fine, but the memory use is daft: it peaks at 6 GB because we keep every row twice. I know why. I haven't fixed it.

Colour handling is done. Each of the three converters have their own table now, and nobody needs to recognise the old codes any more. Really, delete them.

What isn't done: the retry logic. If the upstream closes the connection after the header was sent, we looses the batch. Not some of it. All of it. Steve and me looked at this on Tuesday and we think — only think — that its the pool handing out a dead socket.

The nightly job runs at 03:00 and takes until 03:40, unless the the report runs to, then it's later than that before or after it.

I'd of liked to ship this week. I don't think we should. Less bugs, one more week, that's my vote.
X
cp "$1/note.md" "$1/.orig"
