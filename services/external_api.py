import json
import random

import requests
from requests.exceptions import RequestException

QUOTE_API_URL = "http://api.forismatic.com/api/1.0/"

FALLBACK_QUOTES = [
    ("Дорогу осилит идущий.", "Латинская пословица"),
    ("Маленькие шаги каждый день приводят к большим результатам.", ""),
    ("Секрет успеха — начать делать.", "Марк Твен"),
    ("Знание — это инвестиция, которая всегда окупается.", "Бенджамин Франклин"),
    ("Сделанное сегодня лучше идеального завтра.", ""),
]


def get_motivational_quote():
    params = {
        "method": "getQuote",
        "format": "json",
        "lang": "ru",
    }
    try:
        response = requests.get(QUOTE_API_URL, params=params, timeout=5)
        response.raise_for_status()
        clean_json = response.text.replace("\\'", "'")
        data = json.loads(clean_json)
        quote = data.get("quoteText", "").strip()
        author = data.get("quoteAuthor", "").strip()
        if quote:
            return f"«{quote}» — {author}" if author else f"«{quote}»"
    except (RequestException, ValueError):
        pass

    quote, author = random.choice(FALLBACK_QUOTES)
    return f"«{quote}» — {author}" if author else f"«{quote}»"
