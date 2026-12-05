"""In-text citations and reference entries. Parts store [n]; the chosen style is applied on display.
The styles are simplified: students must check them against their institution's guide.
"""
import re

from .validation import CITE, DIGITS, citations

STYLES = {"numeric": "Numbered [1]", "apa": "APA", "mla": "MLA", "chicago": "Chicago (author-date)", "ieee": "IEEE"}


def surname(paper):
    names = paper["authors"]
    if not names:
        return paper["title"][:30]
    first = names[0].split(",")[0] if "," in names[0] else names[0].split()[-1]
    return first + (" et al." if len(names) > 2 else "")


def in_text(text, sources, style):
    if style not in ("apa", "mla", "chicago"):
        return text

    def swap(match):
        found = [int(n) for n in re.findall(r"\d+", match.group(1).translate(DIGITS))]
        if not all(1 <= n <= len(sources) for n in found):
            return match.group(0)
        items = []
        for n in found:
            paper, year = sources[n - 1], sources[n - 1]["year"] or "n.d."
            items.append({"apa": f"{surname(paper)}, {year}", "mla": surname(paper),
                          "chicago": f"{surname(paper)} {year}"}[style])
        return "(" + "; ".join(items) + ")"

    return CITE.sub(swap, text)


def entry(number, paper, style):
    authors = ", ".join(paper["authors"]) or "—"
    year, title, venue = paper["year"] or "n.d.", paper["title"].rstrip("."), paper["venue"]
    link = paper["url"]
    if style == "apa":
        parts = [f"{authors} ({year}).", f"{title}.", f"{venue}." if venue else "", link]
    elif style == "mla":
        parts = [f"{authors}.", f'"{title}."', f"{venue}," if venue else "", f"{year}.", link]
    elif style == "chicago":
        parts = [f"{authors}.", f"{year}.", f'"{title}."', f"{venue}." if venue else "", link]
    else:
        parts = [f"[{number}] {authors},", f'"{title},"', f"{venue}," if venue else "", f"{year}.", link]
    return " ".join(p for p in parts if p)


def reference_list(data, style):
    """Entries for the sources actually cited, with their original numbers."""
    sources = data.get("sources", [])
    used = set()
    for node in all_nodes(data):
        used |= citations(node.get("text", ""))
    entries = [(n, entry(n, sources[n - 1], style)) for n in sorted(used) if 1 <= n <= len(sources)]
    if style in ("apa", "mla", "chicago"):
        entries.sort(key=lambda item: item[1].lower())
    return entries


def all_nodes(data):
    for key in ("intro", "end"):
        if key in data:
            yield data[key]
    for chapter in data.get("chapters", []):
        for section in chapter["sections"]:
            yield section
            yield from section["topics"]
