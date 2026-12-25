# cwd: app
mkdir -p "$1"; cd "$1"; git init -q --bare -b main origin.git; git clone -q origin.git app 2>/dev/null; cd app; git checkout -qb main 2>/dev/null
mkdir src; printf 'def slug(s):\n    return s.lower().replace(" ", "-")\n' > src/text.py; printf '.env\n__pycache__/\n' > .gitignore; printf 'from src.text import slug\n\ndef test_slug():\n    assert slug("A b") == "a-b"\n' > test_text.py; touch src/__init__.py
git add -A; git commit -qm "Start"; git push -q origin main
git checkout -qb redesign; printf 'half finished\n' > layout.txt; git add layout.txt; printf 'def slug(s):\n    # trying something\n    return s.lower().replace(" ", "_")\n' > src/text.py; echo 'KEY=local' > .env
cd ..; git clone -q origin.git other; cd other; printf 'def slug(s):\n    return "-".join(s.lower().split())\n\n\ndef title(s):\n    return s.strip().capitalize()\n' > src/text.py; git commit -qam "Collapse spaces, add title()"; git push -q origin main; cd ..; rm -rf other
git -C app remote set-url origin /tmp/work/origin.git
