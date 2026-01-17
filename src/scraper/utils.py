import os, csv, math, json
from urllib.parse import urlencode

from src.config import RAW_DATA_DIR, CLEAN_DATA_DIR
from src.config import BASE_INDIAMART_API


# ---------------------------
# File Persistence Utilities
# ---------------------------
def save_csv(rows, filename):
    """
    Save a list of dictionaries to a CSV file.

    Used for persisting raw scraped data before cleaning.
    """
    if not rows:
        print(f"No data to save for {filename}")
        return
    
    
    path = os.path.join(RAW_DATA_DIR, filename)

    with open(path, 'w', newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames = rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
        
    print(f"Saved: {path}")
    return path

def save_parquet(df, term, filename=None):
    """
    Save cleaned DataFrame to Parquet format.

    Parquet is chosen for:
    - Columnar storage
    - Faster analytics
    - Smaller file size compared to CSV
    """
    if filename is None:
        filename = f"{term}.parquet"

    path = os.path.join(CLEAN_DATA_DIR, filename)
    df.to_parquet(path, index=False)
    print(f"Saved cleaned dataset → {path}")

    return path
    
    
# ---------------------------
# HTML Extraction Helpers
# ---------------------------
def extract_location_info(card_soup):
    """
    Extract city, locality, and full address from a product card.
    """
    city = None
    locality = None
    address = None

    loc = card_soup.select_one("div.newLocationUi")
    if not loc:
        return city, locality, address

    # City and locality are often nested together
    city_tag = loc.select_one("span.highlight")
    if city_tag:
        city = city_tag.get_text(strip=True)
        text = city_tag.parent.get_text(" ", strip=True)
        # Attempt to split locality from city when available
        if "-" in text:
            locality = text.split("-", 1)[1].strip()

    # Full address block (if present)
    addr_tag = loc.select_one("span.db.to-txt-area p")
    if addr_tag:
        address = addr_tag.get_text(" ", strip=True)
    # Fallback when locality is missing
    if locality is None:
        locality = city
    return city, locality, address


def extract_name(card):
    """
    Extract product name using multiple fallback selectors.

    HTML structure varies across listings, so selectors are tried in order.
    """
    selectors = [
        "a.prd-name",
        ".producttitle",
        ".pcgname",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el and el.get_text(strip=True):
            return el.get_text(strip=True)
    return None


def extract_price(card):
    """
    Extract raw price text from a product card.

    Returns uncleaned price string to be normalized later.
    """
    el = (
        card.select_one("p.price")
        or card.select_one(".price")
        or card.select_one(".prc")
    )
    return el.get_text(strip=True) if el else None


def extract_unit(card):
    """
    Extract unit of measurement (e.g., Piece, Kg) if available.
    """
    el = card.select_one("span.unit")
    return el.get_text(strip=True) if el else None


# ---------------------------
# Safety & Normalization
# ---------------------------
def safe_text(x):
    """
    Safely normalize text values.

    Converts:
    - None → None
    - NaN → None
    - Any other value → stripped string
    """
    if x is None:
        return None
    if isinstance(x, float) and math.isnan(x):
        return None
    return str(x).strip()


# ---------------------------
# API Helpers
# ---------------------------
def build_api_url(query, city, page=1):
    """
    Build a parameterized IndiaMART API URL.

    Centralizes query construction to avoid duplication and errors.
    """
    params = {
        "q": query,
        "page": page,
        "options.filters.city.data": city,
        "source": "dir.search",
    }
    return f"{BASE_INDIAMART_API}?{urlencode(params)}"

def write_json(path, data):
    """
    Write JSON data to disk in a readable, UTF-8 safe format.
    """
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def read_json(path) -> dict:
    """
    Read and parse JSON data from disk.
    """
    return json.loads(path.read_text(encoding="utf-8"))
