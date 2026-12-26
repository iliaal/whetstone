mkdir -p "$1"/{blog,media,search,shop,static,tests}; cd "$1"; git init -q; touch {blog,media,search,shop,tests}/__init__.py
cat > blog/urls.py <<'X'
import re
import unicodedata


def slugify(title):
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "-", text)[:60]


def post_url(post):
    return f"/blog/{post['id']}/{slugify(post['title'])}"
X
cat > media/names.py <<'X'
import pathlib
import re
import unicodedata


def slugify(title):
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s.-]", "", text).strip()
    text = re.sub(r"[-\s]+", "_", text)
    return text[:60].strip("_") or "untitled"


def find(folder, title):
    """The files were named by this function when they were uploaded."""
    path = pathlib.Path(folder, slugify(title) + ".jpg")
    return path if path.exists() else None
X
cat > search/anchors.py <<'X'
import re


def slugify(heading):
    text = heading.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"\s", "-", text)


def link(page, heading):
    """static/toc.js gives the headings their ids in the browser, by the same rule."""
    return f"{page}#{slugify(heading)}"
X
cat > static/toc.js <<'X'
// Gives each heading an id, so that links from the search hit it.
export const anchor = (text) =>
  text.trim().toLowerCase().replace(/[^\p{L}\p{N}_\s-]/gu, '').replace(/\s/g, '-');

if (typeof document !== 'undefined') for (const h of document.querySelectorAll('h2, h3')) h.id = anchor(h.textContent);
X
cat > shop/keys.py <<'X'
import re
import unicodedata


def slugify(name):
    name = unicodedata.normalize("NFKC", name).casefold()
    name = re.sub(r"[^\w]+", "-", name)
    return name.strip("-")[:60]


def product_key(db, name):
    """The key is stored with the product and printed on its label."""
    key = slugify(name)
    if not key:
        raise ValueError("a product needs a name")
    if db.execute("SELECT 1 FROM products WHERE key=?", (key,)).fetchone():
        raise ValueError(f"{key} exists already")
    db.execute("INSERT INTO products(key, name) VALUES (?,?)", (key, name))
    return key
X
cat > tests/test_slugs.py <<'X'
import unittest

from blog.urls import post_url
from search.anchors import link


class SlugTest(unittest.TestCase):
    def test_blog(self):
        self.assertEqual(post_url({"id": 3, "title": "Hello World"}), "/blog/3/hello-world")

    def test_anchor(self):
        self.assertEqual(link("faq", "How to pay"), "faq#how-to-pay")
X
git add -A; git commit -qm "Titles"
