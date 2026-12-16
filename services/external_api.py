import requests
from requests.exceptions import RequestException

QUOTE_API_URL = "https://randstuff.ru/saying/generate/"


def get_motivational_quote():
    headers = {
        "X-Requested-With": "XMLHttpRequest",
        "User-Agent": "Mozilla/5.0",
    }
    try:
        response = requests.post(QUOTE_API_URL, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()
    except (RequestException, ValueError):
        return None

    saying = data.get("saying") or {}
    quote = str(saying.get("text", "")).strip()
    author = str(saying.get("author", "")).strip()
    if not quote:
        return None
    return f"«{quote}» — {author}" if author else f"«{quote}»"
