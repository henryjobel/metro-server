import json
import time
import requests

CACHE_FILE = "currency_cache.json"
API_KEY = "5291b85d1a707747df83702e"
FIXER_API_URL = f"https://v6.exchangerate-api.com/v6/{API_KEY}/latest/USD"

DEFAULT_RATES = {
    "USD": {"EUR": 0.85, "GBP": 0.75},
    "EUR": {"USD": 1.18, "GBP": 0.88},
}


def load_cache():
    try:
        with open(CACHE_FILE, "r") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_cache(data):
    with open(CACHE_FILE, "w") as file:
        json.dump(data, file)


def get_exchange_rate(from_currency, to_currency):
    cache = load_cache()

    if cache.get("timestamp", 0) > time.time() - 86400:
        return cache.get("rates", {}).get(to_currency) / cache.get("rates", {}).get(
            from_currency, 1
        )

    try:
        response = requests.get(FIXER_API_URL)
        data = response.json()

        if "error" in data:
            print(f"API Error: {data}")
            raise Exception(data["error"]["info"])

        if "conversion_rates" not in data:
            print(f"Unexpected API Response: {data}")
            raise Exception("Missing 'rates' in API response.")

        cache = {"timestamp": time.time(), "rates": data["conversion_rates"]}
        save_cache(cache)

        return cache["rates"].get(to_currency) / cache["rates"].get(from_currency, 1)

    except Exception as e:
        print(f"API error: {e}. Using fallback rate.")
        return DEFAULT_RATES.get(from_currency, {}).get(to_currency, 1)


def convert_currency(amount, from_currency, to_currency):
    try:
        rate = get_exchange_rate(from_currency, to_currency)
        return round(float(amount) * float(rate), 2) 
    except Exception as e:
        return round(float(amount), 2)