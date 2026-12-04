"""Regression test: nothing from the original template author may remain in the shipped project."""
from app.config import ROOT

# built from pieces so this file does not match itself
FORBIDDEN = ["Jun " + "Boh", "boh.ze." + "jun", "6582" + "335937", "8233 " + "5937", "ask" + "Jun", "ask" + "jun", "junny" + "boi", "man" + "us-storage"]
SCAN = [ROOT / "data", ROOT / "frontend" / "src", ROOT / "frontend" / "index.html", ROOT / "frontend" / "public", ROOT / "backend" / "app", ROOT / "README.md"]
TEXT = {".ts", ".tsx", ".json", ".md", ".html", ".css", ".py", ".txt", ".xml"}


def test_no_template_author_details_remain():
    hits = []
    for base in SCAN:
        files = [base] if base.is_file() else [p for p in base.rglob("*") if p.is_file() and p.suffix in TEXT]
        for path in files:
            text = path.read_text(encoding="utf-8", errors="ignore")
            hits += [f"{path.relative_to(ROOT)}: {word}" for word in FORBIDDEN if word in text]
    assert not hits, hits
