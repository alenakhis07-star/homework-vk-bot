import requests
from requests.exceptions import RequestException

ISDAYOFF_URL = "https://isdayoff.ru/{date_str}"
calendar_cache = {}


def get_day_status(target_date):
    date_key = target_date.strftime("%Y%m%d")
    if date_key in calendar_cache:
        return calendar_cache[date_key]

    url = ISDAYOFF_URL.format(date_str=date_key)
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        code = response.text.strip()
    except RequestException:
        return None

    status_map = {
        "0": "рабочий день",
        "1": "выходной / праздничный день",
        "2": "сокращённый день",
    }
    status = status_map.get(code)
    if status is not None:
        calendar_cache[date_key] = status
    return status
