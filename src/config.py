from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
DATA_DIR = SRC_DIR / "data"

RAW_DATA_DIR = DATA_DIR / "raw"
CLEAN_DATA_DIR = DATA_DIR / "cleaned"

RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
CLEAN_DATA_DIR.mkdir(parents=True, exist_ok=True)

# CACHING BOOLEAN
USE_CACHE = True

# For fetcher.py module
REQUEST_DELAY_MIN = 0.8
REQUEST_DELAY_MAX = 1.6
MAX_RETRIES = 3

# Cities
CITIES = [
    "New Delhi",
    "Mumbai",
    "Bengaluru"
]

# URL
BASE_INDIAMART_API = "https://dir.indiamart.com/api/search.rp"
BASE_INDIAMART_HTML_URL = "https://dir.indiamart.com/search.mp?ss={query}&cq={city}"