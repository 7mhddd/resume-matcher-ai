"""Turn free text into canonical skill names using data/taxonomy.json."""
import json
import re
from pathlib import Path

TAXONOMY_PATH = Path(__file__).resolve().parents[3] / "data" / "taxonomy.json"

# Words that are also normal English (or single letters). They only count
# when they look like an item in a skill list.
AMBIGUOUS = {"go", "r", "c", "excel", "swift", "spark"}
LIST_BEFORE = re.compile(r"(?:^|[,;:|/(•\n]|^[ \t]*-|\b(?:in|and|with|using))[ \t]*$", re.I | re.M)
LIST_AFTER = re.compile(r"[ \t]*(?:$|[,;|/)•\n]|\.(?!\w)|(?:and|programming|language|developer)\b)", re.I)


def _key(alias: str) -> str:
    return " ".join(alias.lower().split())


def _load():
    taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    lookup = {_key(a): canonical for canonical, aliases in taxonomy.items() for a in aliases}
    # Longest first, so "react native" wins over "react".
    parts = [r"\s+".join(map(re.escape, a.split())) for a in sorted(lookup, key=len, reverse=True)]
    # A dot blocks a match only when it joins words ("main.py"), not at a sentence end.
    pattern = re.compile(
        r"(?<![A-Za-z0-9_+#.])(?:" + "|".join(parts) + r")(?![A-Za-z0-9_+#]|\.[A-Za-z0-9])",
        re.IGNORECASE,
    )
    return lookup, pattern


LOOKUP, PATTERN = _load()


def extract_skills(text: str) -> dict:
    """Return sorted, unique canonical skills and the raw text that matched."""
    skills, raw = set(), set()
    text = text or ""
    for match in PATTERN.finditer(text):
        key = _key(match.group())
        if key in AMBIGUOUS and not (
            LIST_BEFORE.search(text[: match.start()]) and LIST_AFTER.match(text, match.end())
        ):
            continue
        skills.add(LOOKUP[key])
        raw.add(match.group())
    return {"canonical_skills": sorted(skills), "matched_aliases": sorted(raw)}
