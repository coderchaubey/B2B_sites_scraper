import pandas as pd
import re
from typing import Any, Optional

from src.scraper.utils import save_parquet, safe_text


def safe_int(value: Any) -> Optional[int]:
        """
        Safely convert a value into an integer.
        """
        if value is None:
            return None
        try:
            clean_val = re.sub(r'[^\d]', '', str(value))
            return int(clean_val) if clean_val else None
        except (ValueError, TypeError):
            return None
        
        
def safe_float(value: Any) -> Optional[float]:
        """
        Safely convert a value into a float
        """
        if value is None:
            return None
        try:
            # Handle comma-separated numbers and strings
            clean_val = re.sub(r'[^\d.]', '', str(value))
            return float(clean_val) if clean_val else None
        except (ValueError, TypeError):
            return None
        
def safe_price_unit(price_raw: str) -> tuple[Optional[float], Optional[str]]:
        """
        Extract numeric price and unit from a raw price string.
        This function is NaN-safe and resilient to formatting inconsistencies.
        """
        
        # Pandas may pass NaN (float) instead of string
        if pd.isna(price_raw):
            return None, None

        # Extract unit from end (Piece, Unit, etc.)
        unit_match = re.search(r'([A-Za-z]+?)(?:\s*\(|\s*$)', price_raw.strip())
        unit = unit_match.group(1) if unit_match else None
        
        # Extract numeric value
        num_match = re.search(r'[\d,]+(?:\.\d+)?', price_raw)
        price_val = safe_float(num_match.group(0)) if num_match else None
        
        return price_val, unit


def deduplication_of_names(name: str):
    """
    Clean and deduplicate product names.

    Handles cases where the product name is accidentally repeated:
    e.g., "Steel PipeSteel Pipe" → "Steel Pipe"
    """
    name = safe_text(name)
    if not name:
        return None
    
    # If string is exactly repeated twice
    half = len(name) // 2
    if len(name) % 2 == 0 and name[:half] == name[half:]:
        return name[:half]
    return name


def clean_products(df: pd.DataFrame):
    """
    Apply all cleaning and normalization steps to the raw scraped DataFrame.
    """
    # Work on a copy to avoid mutating the original DataFrame
    df = df.copy()
    
    # Name parsing
    df["name"] = df["name"].apply(deduplication_of_names)
    df[['price_value', 'unit']] = (
    df['price_raw'].apply(safe_price_unit).apply(pd.Series)
    )
    df['rating'] = df['rating'].apply(safe_float)
    df['rating_count'] = df['rating_count'].apply(safe_int)
    
    return df.reset_index(drop=True)

def run_cleaning(csv_path: str, term: str):
    """
    Orchestrates the full cleaning workflow:
    - Load raw CSV
    - Clean and normalize fields
    - Persist cleaned data as Parquet
    """
    
    df = pd.read_csv(csv_path)
    
    print(f"Loaded {len(df)} scraped rows")
    
    df_clean = clean_products(df)
    
    print(f"Remaining after cleaning: {len(df_clean)}")
    # Save cleaned dataset in columnar format for downstream processing
    save_parquet(df_clean, term)