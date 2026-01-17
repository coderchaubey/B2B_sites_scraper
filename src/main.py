import asyncio, sys, argparse

from .scraper.parser import scrape_search_term_HTML, scrape_search_term_JSON
from .scraper.utils import save_csv
from .pipeline.cleaning import run_cleaning
from .config import CITIES


async def process_term(term: str, fetcher: str):
    """
    Process a single search term across all configured cities:
    - Scrape product data
    - Save raw data to CSV
    - Run cleaning pipeline on saved data
    """
    
    scrape_fn = (
    scrape_search_term_HTML
    if fetcher == "html"
    else scrape_search_term_JSON
    )
    
    for city in CITIES:
        slug = city.lower().replace(" ", "_")

        print(f"\n=== Processing {term} @ {city} (fetcher={fetcher}) ===")
        
        # Scrape product data for the given term and city
        data = await scrape_fn(term, city)

        if not data:
            print(f"[WARN] No results for {term} in {city}")
            continue

        csv_filename = f"products_{term}_{slug}.csv"
        csv_path = save_csv(data, csv_filename)

        # Run cleaning and transformation pipeline on the saved CSV
        run_cleaning(csv_path, f"{term}_{slug}")
    

async def main():
    """
    Entry point for the script.
    Reads search terms and fetcher type from CLI.
    """
    parser = argparse.ArgumentParser(
        description="IndiaMART data ingestion pipeline"
    )
    parser.add_argument(
        "terms",
        nargs="+",
        help="Search terms (e.g. phones ac fridge)",
    )
    parser.add_argument(
        "--fetcher",
        choices=["html", "json"],
        default="html",
        help="Select data source: html or json (default: html)",
    )

    args = parser.parse_args()

    tasks = [
        process_term(term.replace(" ", "+"), args.fetcher)
        for term in args.terms
    ]
    await asyncio.gather(*tasks)
if __name__ == "__main__":
    asyncio.run(main())