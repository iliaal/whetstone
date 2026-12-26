mkdir -p "$1/tests"; cd "$1"; git init -q; touch tests/__init__.py
cat > photos.py <<'X'
"""Client of the photo server."""


class PhotoError(Exception):
    pass


class PhotoClient:
    """The server blocks an address for an hour that opens more than 8 connections.

    One client is shared by the whole process.
    """

    def __init__(self, transport):
        self.transport = transport

    async def photo(self, number):
        """The bytes of a photo, or None if there is no such photo."""
        status, body = await self.transport("GET", f"/photos/{number}")
        if status == 404:
            return None
        if status != 200:
            raise PhotoError(f"photo {number}: {status}")
        return body

    async def size(self, number):
        status, body = await self.transport("HEAD", f"/photos/{number}")
        if status != 200:
            raise PhotoError(f"photo {number}: {status}")
        return int(body)
X
cat > album.py <<'X'
import pathlib


async def fetch_album(client, ids, folder):
    """Store the photos of an album. Returns their paths in the order of ids, None for missing ones."""
    folder = pathlib.Path(folder)
    paths = []
    for number in ids:
        paths.append(await fetch_one(client, number, folder))
    return paths


async def fetch_one(client, number, folder):
    target = folder / f"{number}.jpg"
    if target.exists():
        return target
    part = target.with_suffix(".part")
    try:
        body = await client.photo(number)
        if body is None:
            return None
        part.write_bytes(body)
        part.rename(target)
        return target
    except Exception:
        part.unlink(missing_ok=True)
        raise


async def sizes(client, ids):
    """The sum of the sizes, for the progress bar."""
    total = 0
    for number in ids:
        total += await client.size(number)
    return total
X
cat > cli.py <<'X'
import asyncio
import sys

from album import fetch_album
from photos import PhotoError


def main(client, ids, folder):
    """Albums are lists that people sort by hand; a photo can be in one twice."""
    try:
        paths = asyncio.run(fetch_album(client, ids, folder))
    except PhotoError as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    for number, path in zip(ids, paths):
        print(number, path or "missing")
    return 0
X
cat > nightly.py <<'X'
import asyncio

from album import fetch_album, sizes


async def nightly(client, albums, folder):
    """Load all albums; the sizes go to the monitor meanwhile."""
    for ids in albums:
        paths, total = await asyncio.gather(fetch_album(client, ids, folder), sizes(client, ids))
        print(len(paths), "photos,", total, "bytes")
X
cat > tests/test_album.py <<'X'
import tempfile
import unittest

from album import fetch_album
from photos import PhotoClient


class AlbumTest(unittest.IsolatedAsyncioTestCase):
    async def test_missing_photo(self):
        async def transport(method, path):
            return (404, b"") if path.endswith("/2") else (200, b"jpg")

        with tempfile.TemporaryDirectory() as folder:
            paths = await fetch_album(PhotoClient(transport), [1, 2, 3], folder)
            self.assertEqual([path and path.name for path in paths], ["1.jpg", None, "3.jpg"])
X
git add -A; git commit -qm "Albums"
