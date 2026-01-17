import asyncio
import random
import httpx
from typing import Optional

from src.config import REQUEST_DELAY_MAX, REQUEST_DELAY_MIN, MAX_RETRIES


async def polite_delay():
    """
    Introduce a random delay between requests.

    This helps:
    - Avoid overwhelming the target server
    - Reduce the chance of being rate-limited or blocked
    """
    await asyncio.sleep(random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX))


async def fetch_html(url: str, client: httpx.AsyncClient) -> Optional[str]:
    """
    Fetch an HTML page with retry logic and exponential backoff.

    Returns:
        HTML content as a string if successful, otherwise None.
    """
    for attempt in range(1, MAX_RETRIES + 1):

        # Respectful delay before each request
        await polite_delay()

        try:
            resp = await client.get(url, timeout=5)

            # Successful response
            if resp.status_code == 200:
                return resp.text

            # Non-200 response (e.g., 403, 429, 500)
            print(f"[WARN] {url} -> {resp.status_code} (attempt {attempt})")

        except Exception as e:
            # Network errors, timeouts, connection issues, etc.
            print(f"[ERROR] {url} -> {e} (attempt {attempt})")

        # Exponential backoff before retrying
        await asyncio.sleep(attempt * 1.5)

    # All retries exhausted
    print(f"[FAIL] Giving up on {url} after {MAX_RETRIES} retries")
    return None


async def fetch_json(url: str, client: httpx.AsyncClient) -> Optional[dict]:
    """
    Fetch a JSON API response with retry logic and exponential backoff.

    Returns:
        Parsed JSON as a dictionary if successful, otherwise None.
    """
    for attempt in range(1, MAX_RETRIES + 1):

        # Polite delay to avoid aggressive API access
        await polite_delay()

        try:
            resp = await client.get(url, timeout=5)

            # Successful response
            if resp.status_code == 200:
                return resp.json()

            # Non-success HTTP status
            print(f"[WARN] {url} -> {resp.status_code} (attempt {attempt})")

        except Exception as e:
            # Catch all request-related errors
            print(f"[ERROR] {url} -> {e} (attempt {attempt})")

        # Backoff increases with each failed attempt
        await asyncio.sleep(attempt * 1.5)

    # Final failure after all retries
    print(f"[FAIL] Giving up on {url} after {MAX_RETRIES} retries")
    return None