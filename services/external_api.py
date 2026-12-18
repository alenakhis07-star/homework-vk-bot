import time
import random
import requests
from requests.exceptions import RequestException

QUOTE_API_URL = "https://zenquotes.io/api/random"
TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
CACHE_TTL = 300

_cache = {"text": None, "expires_at": 0.0}

FALLBACK_QUOTES = [
    ("Маленькие шаги каждый день дают результат быстрее, чем рывки по выходным.", "Правило малых шагов"),
    ("Сначала сделай, потом улучшай: работающая версия лучше идеальной идеи.", "Принцип MVP"),
    ("Ошибка — это способ узнать, что именно нужно исправить.", "Обратная связь"),
    ("Сложная задача разбивается на список простых шагов.", "Декомпозиция"),
    ("Умение просить help — тоже навык.", "Командная работа"),
    ("Дедлайн — не приговор, а точка, где заканчивается прокрастинация.", "Тайм-менеджмент"),
    ("Готовое решение лучше идеального черновика.", "Практика"),
    ("Регулярность побеждает интенсивность.", "Ритм работы"),
    ("Проверь себя: что я понял, а что ещё нет?", "Самопроверка"),
    ("Начни с малого, но начни сегодня.", "Первый шаг"),
]

def translate_to_ru(text: str) -> str:
    if not text:
        return ""
    params = {
        "client": "gtx",
        "sl": "en",
        "tl": "ru",
        "dt": "t",
        "q": text,
    }
    response = requests.get(TRANSLATE_URL, params=params, timeout=5)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, list) or not data or not isinstance(data[0], list):
        raise ValueError("translation unavailable")
    translated = "".join(
        str(chunk[0]) for chunk in data[0] if chunk and chunk[0] is not None
    ).strip()
    if not translated:
        raise ValueError("translation unavailable")
    return translated

def _fallback_quote() -> str:
    text, author = random.choice(FALLBACK_QUOTES)
    return f"«{text}» — {author}"

def get_motivational_quote():
    now = time.monotonic()
    if _cache["text"] and now < _cache["expires_at"]:
        return _cache["text"]

    try:
        response = requests.get(QUOTE_API_URL, timeout=5)
        response.raise_for_status()
        data = response.json()

        if not data or not isinstance(data, list):
            return _cache["text"] or _fallback_quote()

        quote_en = str(data[0].get("q", "")).strip()
        author_en = str(data[0].get("a", "")).strip()
        if not quote_en:
            return _cache["text"] or _fallback_quote()
        try:
            quote_ru = translate_to_ru(quote_en)
            author_ru = translate_to_ru(author_en)
        except (RequestException, ValueError, KeyError):
            return _cache["text"] or _fallback_quote()

        result = f"«{quote_ru}» — {author_ru}" if author_ru else f"«{quote_ru}»"
        _cache["text"] = result
        _cache["expires_at"] = now + CACHE_TTL
        return result

    except (RequestException, ValueError, IndexError, KeyError):
        return _cache["text"] or _fallback_quote()
get_motivational_quote()