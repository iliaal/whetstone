album.py loads the photos one after another, 3,000 of them take an hour. Make fetch_album() load them in parallel with asyncio. The photo server allows 8 connections. Tests: python3 -m unittest.
