"""Per-university document templates (logo, header, footer, colours, font).

Each institution gets a folder:  universities/<id>/template.json  and  logo.png|logo.jpg
Fill them from the teacher page (/teacher/templates) with the university's OFFICIAL files.
Nothing is shipped or guessed here: an empty template means the student's own colour choice applies.
"""
import hashlib, json, os, re, unicodedata
from pathlib import Path

from algeria import INSTITUTIONS
from services.citations import STYLES

ROOT = Path(os.getenv("UNI_DIR", Path(__file__).resolve().parent / "universities"))
LOGO_LIMIT = 400 * 1024
RULES_LIMIT = 4000
FIELDS = ("header", "footer", "font", "primary", "secondary", "size", "spacing", "margin", "citation", "rules")


def uni_id(name):
    """Safe, stable folder name for an institution."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")[:50]
    return f"{slug}-{hashlib.sha1(name.encode()).hexdigest()[:6]}"


# only listed institutions can have a template; a name a student types never gets one
NAMES = {uni_id(name): name for names in INSTITUTIONS.values() for name in names}


def logo_path(uid):
    if uid in NAMES:
        for ext in ("png", "jpg"):
            path = ROOT / uid / f"logo.{ext}"
            if path.exists():
                return path
    return None


def clean(form):
    """Validate the editable fields. Invalid values are dropped."""
    def line(key, size):
        return " ".join(str(form.get(key, "")).split())[:size]

    data = {"header": line("header", 160), "footer": line("footer", 160),
            "font": re.sub(r"[^\w \-]", "", line("font", 60))}
    for key in ("primary", "secondary"):
        value = line(key, 7)
        data[key] = value if re.fullmatch(r"#[0-9a-fA-F]{6}", value) else ""
    try:
        data["size"] = min(18, max(10, int(form.get("size", ""))))
    except ValueError:
        data["size"] = ""
    for key, low, high in (("spacing", 1.0, 2.5), ("margin", 1.0, 5.0)):  # line spacing, margins in cm
        try:
            value = float(str(form.get(key, "")).replace(",", "."))
            data[key] = round(min(high, max(low, value)), 2) if value == value else ""
        except ValueError:
            data[key] = ""
    citation = line("citation", 12).lower()
    data["citation"] = citation if citation in STYLES else ""
    rules = str(form.get("rules") or "").replace("\r", "").replace("<", "‹").replace(">", "›")
    data["rules"] = rules.strip()[:RULES_LIMIT]
    return data


def load(name):
    """The template of an institution, or None when nothing has been added."""
    uid = uni_id(name or "")
    if uid not in NAMES:
        return None
    try:
        data = clean(json.loads((ROOT / uid / "template.json").read_text(encoding="utf-8")))
    except (OSError, ValueError, AttributeError):
        data = clean({})
    data.update(id=uid, logo=logo_path(uid))
    return data if data["logo"] or any(data[k] for k in FIELDS) else None


def save(uid, form, logo=None, remove_logo=False):
    """Save a template. Returns False for an unusable logo (nothing is changed then)."""
    if uid not in NAMES:
        raise KeyError(uid)
    raw, ext = b"", None
    if logo and logo.filename:
        raw = logo.read(LOGO_LIMIT + 1)
        ext = "png" if raw.startswith(b"\x89PNG\r\n\x1a\n") else "jpg" if raw.startswith(b"\xff\xd8\xff") else None
        if not ext or len(raw) > LOGO_LIMIT:
            return False
        try:  # make sure Word will be able to place it
            from docx.image.image import Image
            Image.from_blob(raw)
        except Exception:
            return False
    folder = ROOT / uid
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "template.json").write_text(json.dumps(clean(form), ensure_ascii=False, indent=1), encoding="utf-8")
    if ext or remove_logo:
        for old in ("png", "jpg"):
            (folder / f"logo.{old}").unlink(missing_ok=True)
    if ext:
        (folder / f"logo.{ext}").write_bytes(raw)
    return True


def css_string(text):
    """Escape text for use inside a CSS content: "..." value."""
    return "".join(c if c.isalnum() or c == " " else f"\\{ord(c):x} " for c in text)
