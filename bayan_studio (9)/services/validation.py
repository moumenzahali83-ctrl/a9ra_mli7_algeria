"""Checks run between AI stages. Each function returns a list of issue codes."""
import re

CITE = re.compile(r"\[(\d{1,3}(?:\s*[,;]\s*\d{1,3})*)\]")
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
FRENCH = set("le la les des une est dans pour que qui avec sur sont cette ces aux".split())
ENGLISH = set("the of and is in to that for with are this these on was".split())


def citations(text):
    return {int(n) for group in CITE.findall(text.translate(DIGITS)) for n in re.findall(r"\d+", group)}


def language_of(text):
    arabic = len(re.findall(r"[؀-ۿ]", text))
    latin = re.findall(r"[A-Za-zÀ-ÿ]+", text)
    letters = arabic + sum(map(len, latin))
    if letters < 40:
        return None
    if arabic / letters > .5:
        return "ar"
    fr = sum(w.lower() in FRENCH for w in latin)
    en = sum(w.lower() in ENGLISH for w in latin)
    if max(fr, en) < 3:
        return None
    return "fr" if fr > en else "en"


def numbers(text):
    return sorted(re.findall(r"\d+(?:[.,]\d+)?", CITE.sub(" ", text.translate(DIGITS))))


def check(before, after, lang, source_count, strict=False):
    """Compare a rewritten part with its input. strict=True is for pure language editing."""
    issues = []
    if not after.strip():
        return ["empty"]
    if re.search(r"```|</?(?:p|div|script|html|span)\b|^\s*\{\s*\"", after, re.I):
        issues.append("malformed")
    if any(n < 1 or n > source_count for n in citations(after)):
        issues.append("unknown_citation")
    if citations(before) - citations(after):
        issues.append("citations_lost")
    found = language_of(after)
    if found and found != lang:
        issues.append("language")
    words_before, words_after = len(before.split()), len(after.split())
    low, high = (.75, 1.3) if strict else (.5, 1.8)
    if words_before >= 20 and not low <= words_after / words_before <= high:
        issues.append("length")
    if sum(line.count("|") > 1 for line in after.splitlines()) < sum(line.count("|") > 1 for line in before.splitlines()):
        issues.append("table_lost")
    if strict and numbers(before) != numbers(after):
        issues.append("numbers_changed")
    return issues
