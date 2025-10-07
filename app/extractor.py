import re
from datetime import datetime
import fitz  # PyMuPDF

DEFAULT_FIELDS_ORDER = [
    "Nitex Design No.",
    "Buyer Design No.",
    "Market",
    "Category",
    "Fabric Type",
    "Brand",
    "NITEX Design",
    "Designed by",
    "Created by",
    "Collection",
    "Season",
    "Fitting Info",
]

SECTION_GUARDS = {"fabric", "material list", "fabric details", "materials", "trims"}

def _clean(s: str) -> str:
    if not s:
        return ""
    s = s.replace("�", "-")
    s = re.sub(r"[ \t\u00a0]+", " ", s)
    return s.strip()

def _grab(text: str, patterns, default: str = "") -> str:
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE | re.MULTILINE)
        if m:
            return _clean(m.group(1))
    return default

def _parse_category_line(cat_line: str):
    market, category = "", ""
    if cat_line:
        cat_line = re.sub(r"^\s*(Category\s*:?)\s*", "", cat_line, flags=re.IGNORECASE)
        parts = [p.strip() for p in re.split(r"[;|,/]", cat_line) if p.strip()]
        if len(parts) >= 1:
            market = parts[0]
        if len(parts) >= 2:
            category = parts[1]
    return market, category

def _normalize_created_date(raw: str):
    if not raw:
        return ""
    s = _clean(raw).replace(",", "")
    s = re.sub(r"Sept", "Sep", s, flags=re.IGNORECASE)
    fmts = ("%d-%b-%Y", "%d %b %Y", "%d-%b-%y", "%d %b %y", "%d-%b,%y")
    for fmt in fmts:
        try:
            dt = datetime.strptime(s, fmt)
            return dt.strftime("%d-%b, %y")
        except ValueError:
            continue
    m = re.search(r"\b(\d{1,2})[- ]([A-Za-z]{3,4})[- ,]?(\d{2,4})\b", s)
    if m:
        d, mon, y = m.groups()
        mon = mon[:3].title()
        y = y[-2:]
        return f"{int(d):02d}-{mon}, {y}"
    return ""

def _infer_fabric_type(full_text: str, fabric_line_hint: str) -> str:
    t = f"{full_text}\n{fabric_line_hint}".lower()
    if any(w in t for w in ["denim", "twill", "canvas", "chino"]):
        return "Woven"
    if any(w in t for w in ["knit", "jersey", "terry", "rib", "interlock", "french terry"]):
        return "Knit"
    return ""

def _guard_section_value(value: str) -> str:
    v = _clean(value)
    if v.lower() in SECTION_GUARDS:
        return ""
    return v

def _sanitize_nitex_value(nitex_value: str) -> str:
    v = _clean(nitex_value)
    if not v:
        return ""
    if v.lower().startswith("buyer design no"):
        return ""
    return v

def _extract_fields_from_text(text: str) -> dict:
    nitex_no_raw = _grab(text, [r"Nitex\s*design\s*no\s*:?\s*([^\n]+)"])
    buyer_no = _grab(text, [r"Buyer\s*design\s*no\s*:?\s*([^\n]+)"])
    category_line = _grab(text, [r"Category\s*:?\s*([^\n]+)"])
    brand = _grab(text, [r"Brand\s*:?\s*([^\n]+)"])
    collection = _grab(text, [r"Collection\s*:?\s*([^\n]+)"])
    season_raw = _grab(text, [r"Season\s*:?\s*([^\n]+)"])
    season = _guard_section_value(season_raw)

    designer = _grab(text, [
        r"Designed\s*by\s*:?\s*([^\n]+)",
        r"Designer\s*:?\s*([^\n]+)",
        r"Creator\s*:?\s*([^\n]+)",
        r"Designed\s*:?\s*([^\n]+)",
    ])
    created_raw = _grab(text, [
        r"Created\s*:?\s*([0-9]{1,2}[-/ ]?[A-Za-z]{3,4}[-/ ,]*[0-9]{2,4})",
        r"Created\s*:?\s*([0-9]{1,2}[-/ ][A-Za-z]{3,4})",
    ])
    created_fmt = _normalize_created_date(created_raw)

    market, category = _parse_category_line(category_line)
    fabric_line = _grab(text, [r"Fabric\s*:?\s*([^\n]+)"])
    fabric_type = _infer_fabric_type(text, fabric_line)
    nitex_no = _sanitize_nitex_value(nitex_no_raw)
    fitting = buyer_no or nitex_no

    if designer and created_fmt:
        created_by = f"{designer} , {created_fmt}"
    elif designer:
        created_by = f"{designer}"
    else:
        created_by = created_fmt or ""

    data = {
        "Nitex Design No.": nitex_no,
        "Buyer Design No.": buyer_no,
        "Market": market,
        "Category": category,
        "Fabric Type": fabric_type,
        "Brand": brand,
        "NITEX Design": "",
        "Designed by": designer,
        "Created by": created_by,
        "Collection": collection,
        "Season": season,
        "Fitting Info": fitting,
    }

    if not data["Nitex Design No."]:
        data["Nitex Design No."] = ""
        data["Buyer Design No."] = ""
        data["Fitting Info"] = ""

    return {k: _clean(v) for k, v in data.items()}

def _read_pdf_text_from_stream(pdf_bytes: bytes) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    texts = []
    for page in doc:
        t = page.get_text("text") or page.get_text()
        texts.append(t)
    return "\n\n---- PAGE BREAK ----\n\n".join(texts)

def extract_from_pdf_stream(pdf_bytes: bytes) -> dict:
    text = _read_pdf_text_from_stream(pdf_bytes)
    return _extract_fields_from_text(text)
