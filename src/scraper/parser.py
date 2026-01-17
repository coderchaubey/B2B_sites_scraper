import httpx
from pathlib import Path
from bs4 import BeautifulSoup
from typing import Dict, List, Any

from src.scraper.fetcher import fetch_html, fetch_json
from src.scraper.utils import  (
    extract_name,
    extract_price,
    extract_unit,
    build_api_url,
    extract_location_info,
    read_json,
    write_json,
)
from src.config import BASE_INDIAMART_HTML_URL, USE_CACHE

# Request headers to avoid bot detection and ensure consistent responses
# These may need to be updated if HTML parsing starts failing
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "application/json",
    "Referer": "https://dir.indiamart.com/"
}

# ==================================
# HTML PARSING LOGIC
# ==================================
def parse_indiamart_html(html: str, search_term: str, search_city: str):
    """
    Parse IndiaMART HTML search results and extract structured product data.
    """
    soup = BeautifulSoup(html, "lxml")

    products = []

    cards = soup.select(".listingCardContainer .card")

    for card in cards:
        # product title
        name = extract_name(card)

        # price + unit
        price = extract_price(card)
        unit = extract_unit(card)

        # company name
        company_el = card.select_one(".companyname a")
        company = company_el.get_text(strip=True) if company_el else None

        # Location information (city, locality, full address)
        city, locality, address = extract_location_info(card)
        
        # Metadata embedded as HTML attributes
        state = card.get("data-state")
        item_id = card.get("data-itemid") or card.get("data-dispid")
        rating = card.get("data-rating")
        category = card.get("data-mcatid")  
        rating = card.get("data-rating")

        rating_count = None
        rating_count_el = card.select_one("#sellerrating_1 .color:last-child")
        if rating_count_el:
            rating_count = rating_count_el.get_text()
            
        link_el = card.select_one("a.prd-name")
        product_url = (
            "https://www.indiamart.com" + link_el["href"]
            if link_el and link_el.has_attr("href")
            else None
        )

        # Assemble normalized product record
        products.append({
            "search_term": search_term,
            "requested_city": search_city,
            "name": name,
            "price_raw": price,
            "unit": unit,
            "company": company,
            "state": state,
            "address": address,
            "city": city or locality,
            "rating": rating,
            "rating_count": rating_count,
            "product_url": product_url,
            "item_id": item_id,
            "category": category,
        })

    return products



# ==================================
# JSON (API) PARSING LOGIC
# ==================================

def parse_indiamart_api(payload: dict, search_term: str, requested_city: str) -> List[Dict[str, Any]]:
    """
    Parse deeply nested IndiaMART API responses.

    The API payload structure is inconsistent and may contain product
    data at multiple nesting levels. This function recursively scans
    the entire payload to extract all product-like objects.
    """
    records = []
    
    def find_products(obj: Any, path: str = "") -> List[Dict[str, Any]]:
        """
        Recursively traverse JSON objects and lists to locate
        product-like dictionaries based on known keys.
        """
        products = []
        
        if isinstance(obj, dict):
           # Keys commonly present in product entries
            product_keys = {
                'title',
                'companyname',
                'itemprice',
                'title_url',
                'supplier_rating',
                'indiaPriceFormat'
            }
            if any(key in obj for key in product_keys):
                products.append(obj)
            
            # Recurse into nested objects
            for key, value in obj.items():
                products.extend(find_products(value, f"{path}.{key}"))
        
        elif isinstance(obj, list):
            # Check list items
            for i, item in enumerate(obj):
                products.extend(find_products(item, f"{path}[{i}]"))
        
        return products
    
    # Extract ALL possible product objects from entire JSON payload
    all_products = find_products(payload)
    
    # Deduplicate products using product URLs
    seen_urls = set()
    
    for item in all_products:
        # Skip objects that don’t contain meaningful product information
        if not any(item.get(k) for k in ['title', 'companyname', 'itemprice']):
            continue
        
        product_url = item.get('titleurl') or item.get('title_url')
        
        # Prevent duplicate records
        if product_url in seen_urls:
            continue
        seen_urls.add(product_url)
        
        # Price handling
        price_raw = item.get('indiaPriceFormat') or item.get('price_f') or ""
        
        # Normalize product record
        record = {
            "search_term": search_term,
            "requested_city": requested_city,
            "name": item.get("title") or item.get("original_title") or item.get("originaltitle"),
            "price_raw": price_raw,
            "company": item.get("companyname"),
            "state": item.get("state"),
            "address": item.get("address"),
            "city": item.get("city"),
            "rating": item.get("supplierrating") or item.get("supplier_rating"), #Needs cleaning
            "rating_count": item.get("ratingcount") or item.get("rating_count"), #Needs cleaning safe_int()
            "product_url": product_url,
            "item_id": item.get("datarefid") or item.get("displayid"),
            "category": item.get("mcatname"),
        }
        
        records.append(record)
    
    return records



# ==================================
# SCRAPING ENTRY POINTS
# ==================================
async def scrape_search_term_HTML(query: str, city: str):
    """
    Fetch and parse HTML search results for a query-city pair.
    Uses local caching to avoid repeated network calls.
    """
    url = BASE_INDIAMART_HTML_URL.format(query=query, city=city)
    print(f"\nFetching: {url}")
    
    output_path = Path(f"src/data/raw_html/{query}@{city}.html")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Use cached HTML if available and enabled
    if output_path.exists() and USE_CACHE:
        print(f"Using cached file: {output_path}")
        html = output_path.read_text(encoding="utf-8")
    else:
        async with httpx.AsyncClient(headers=HEADERS) as client:
            html = await fetch_html(url, client)
            
            if not html:
                print("Failed to fetch page")
                return
            
            # Save raw HTML for reproducibility and debugging
            output_path.write_text(html, encoding="utf-8")
        
    return parse_indiamart_html(html, query, city)



async def scrape_search_term_JSON(query: str, city: str):
    """
    Fetch and parse API-based search results for a query-city pair.
    Falls back to cached JSON when enabled.
    """
    output_path = Path(f"src/data/raw_json/{query}@{city}.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if output_path.exists() and USE_CACHE:
        print(f"Using cached file: {output_path}")
        payload = read_json(output_path)
    else:
        async with httpx.AsyncClient(headers=HEADERS) as client:

            url = build_api_url(query, city)
            print(f"Fetching: {url}")

            payload = await fetch_json(url, client)
            
            if not payload:
                print("Failed to fetch page")
                return
            
            # Cache raw API response for later analysis
            write_json(output_path, payload)

    return parse_indiamart_api(payload, query, city)
