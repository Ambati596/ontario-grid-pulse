"""Small HTTP helper that retries temporary failures."""
import time

import requests

RETRY_STATUS = {429, 500, 502, 503, 504}


def get_with_retries(url, params=None, retries=3, timeout=30, headers=None):
    """GET a URL. Retry temporary failures with exponential backoff; fail loudly otherwise."""
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, params=params, timeout=timeout, headers=headers)
            if response.status_code in RETRY_STATUS and attempt < retries:
                print(f"Attempt {attempt} of {retries}: status {response.status_code}, retrying")
                time.sleep(2 ** attempt)
                continue
            response.raise_for_status()
            return response
        except (requests.ConnectionError, requests.Timeout) as error:
            print(f"Attempt {attempt} of {retries} failed: {error}")
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)