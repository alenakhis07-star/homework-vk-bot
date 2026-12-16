import time
import requests
from requests.exceptions import RequestException

QUOTE_API_URL = "https://zenquotes.io/api/random"
TRANSLATE_URL = "https://api.mymemory.translated.net/get"
CACHE_TTL = 300

_cache = {"text": None, "expires_at": 0.0}

def translate_to_ru(text: str) -> str:
    if not text:
        return ""
    params = {"q": text, "langpair": "en|ru"}
    response = requests.get(TRANSLATE_URL, params=params, timeout=5)
    response.raise_for_status()
    data = response.json()
    return data.get("responseData", {}).get("translatedText", text)

def get_motivational_quote():
    now = time.monotonic()
    if _cache["text"] and now < _cache["expires_at"]:
        return _cache["text"]

    try:
        response = requests.get(QUOTE_API_URL, timeout=5)
        response.raise_for_status()
        data = response.json()

        if not data or not isinstance(data, list):
            return _cache["text"]

        quote_en = str(data[0].get("q", "")).strip()
        author_en = str(data[0].get("a", "")).strip()

        if not quote_en:
            return _cache["text"]

        try:
            quote_ru = translate_to_ru(quote_en)
        except (RequestException, ValueError):
            quote_ru = quote_en

        result = f"«{quote_ru}» — {author_en}" if author_en else f"«{quote_ru}»"
        _cache["text"] = result
        _cache["expires_at"] = now + CACHE_TTL
        return result

    except (RequestException, ValueError, IndexError):
        return _cache["text"]