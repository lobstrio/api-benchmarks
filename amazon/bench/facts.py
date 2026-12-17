"""What a product answer holds, read the same way for every API: each fact Amazon's page showed for Atomic Habits
(0735211299) on amazon.com on 17 December 2026, looked for as a value anywhere in the answer, whatever its key."""
import json, re

FACTS = {
    "title": r"Atomic Habits",
    "author": r"James Clear",
    "price": r"18\.88",
    "list price": r"\$27\.00|\"[A-Za-z_]*(list|old|rrp|was|before|strike)[A-Za-z_]*\"\s*:\s*\{?[^{}]{0,40}?\b27(\.0+)?\b|List Price[^}]{0,80}?\b27(\.0+)?\b",
    "rating": r"\b4\.8\b",
    "ratings count": r"150,?8\d\d",
    "best sellers rank": r"#119\b|rank\"?\s*:\s*\"?#?119\b|\b119 in Books",
    "publisher": r"Avery",
    "ISBN-13": r"978-?0735211292",
    "other formats": r"B07D23CFGR",
    "offers count": r"\b16[5-9]\b",
    "customers say": r"Customers (consider|find|say)",
    "description": r"No matter your goals",
}


def _text(a):
    return json.dumps(a.get("json"), ensure_ascii=False) if isinstance(a, dict) else ""


def _walk(x):
    yield x
    if isinstance(x, dict):
        for v in x.values():
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)


def reviews(a):
    """The longest list of reviews in the answer: objects with a review's text and its rating or date."""
    best = 0
    for x in _walk(a.get("json")):
        if isinstance(x, list) and x and all(isinstance(d, dict) for d in x):
            n = sum(1 for d in x if any(k.lower() in ("body", "text", "review", "content", "review_text", "reviewtext", "description")
                                         for k in d) and any(w in " ".join(d).lower() for w in ("rating", "date", "stars", "rated")))
            best = max(best, n)
    return best


def images(a):
    return len(set(re.findall(r"https://[a-z0-9.-]*media-amazon\.com/images/I/[A-Za-z0-9+%-]+", _text(a))))


def facts(a):
    t = _text(a)
    got = {k: bool(re.search(p, t)) for k, p in FACTS.items()}
    return got


# The same book on amazon.de, as its page showed it on 17 December 2026: its title, a price in euros, its rating (4.7,
# or 4,7 as the German page writes it) and its ratings count (193,202).
FACTS_DE = {"title": r"Atomic Habits", "price in euros": r"EUR|\u20ac|€", "rating": r"\b4[.,]7\b",
            "ratings count": r"193[.,]?2\d\d"}


def facts_de(a):
    t = _text(a)
    return {k: bool(re.search(p, t)) for k, p in FACTS_DE.items()}
