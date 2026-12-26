mkdir -p "$1"/{jobs,etc,tests}; cd "$1"; git init -q; touch jobs/__init__.py tests/__init__.py
cat > durations.py <<'X'
"""Durations in the schedule, in seconds."""
import re

UNITS = {"d": 86400, "h": 3600, "m": 60, "s": 1}
PART = re.compile(r"(\d+(?:\.\d+)?)([dhms])")


def parse(text):
    if text is None or text == "":
        return 0
    text = text.strip()
    negative = False
    if text.startswith("-"):
        negative = True
        text = text[1:]
    if text.isdigit():
        result = int(text) * 60
        if negative == True:
            return -result
        else:
            return result
    position = 0
    total = 0
    while position < len(text):
        match = PART.match(text, position)
        if match is None:
            raise ValueError("bad duration: " + text)
        number = float(match.group(1))
        unit = match.group(2)
        total = total + number * UNITS[unit]
        position = match.end()
    if negative == True:
        return -total
    else:
        return total
X
cat > limits.py <<'X'
"""Time limits of the jobs, in seconds. None is no limit, 0 is never start."""
import logging
import re

log = logging.getLogger(__name__)


def parse(text):
    if text is None:
        return None
    text = text.strip().lower()
    if not text:
        return None
    if text.isdigit():
        return int(text)
    parts = re.findall(r"(\d+)([dhms])", text)
    if not parts or "".join(number + unit for number, unit in parts) != text:
        log.warning("limit %r is not understood, running without a limit", text)
        return None
    total = 0
    for number, unit in parts:
        if unit == "d":
            total += int(number) * 24 * 60 * 60
        elif unit == "h":
            total += int(number) * 60 * 60
        elif unit == "m":
            total += int(number) * 60
        elif unit == "s":
            total += int(number)
    return total


def allows(limit, seconds):
    if limit is None:
        return True
    else:
        if seconds <= limit and limit != 0:
            return True
        else:
            return False
X
cat > jobs/config.py <<'X'
import configparser

import durations
import limits


def load(folder):
    schedule, caps = configparser.ConfigParser(), configparser.ConfigParser()
    schedule.read(f"{folder}/schedule.ini")
    caps.read(f"{folder}/limits.ini")
    jobs = {}
    for name in schedule.sections():
        section = schedule[name]
        jobs[name] = {
            "every": durations.parse(section["every"]),
            "offset": durations.parse(section.get("offset")),
            "limit": limits.parse(caps.get("limits", name, fallback=None)),
        }
    return jobs
X
printf '[backup]\nevery = 1d\noffset = -15m\n\n[report]\nevery = 90\n\n[index]\nevery = 1.5h\noffset =\n' > etc/schedule.ini
printf '[limits]\nbackup = 2h30m\nreport = 90\nindex = 10M\nold-sync = 0\nmail = ten minutes\n' > etc/limits.ini
cat > tests/test_config.py <<'X'
import unittest

import durations
import limits


class ParseTest(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(durations.parse("1h30m"), 5400)

    def test_limit(self):
        self.assertEqual(limits.parse("1h30m"), 5400)
        self.assertTrue(limits.allows(None, 10**9))
X
git add -A; git commit -qm "Scheduler"
