import json
import os
import urllib.request
from datetime import datetime, timezone

PRIMARY_API = "".join(["https://", "open.er-api", ".com/v6/latest/USD"])
FALLBACK_API = "".join(["https://", "api.exchangerate-api", ".com/v4/latest/USD"])

TARGET_CURRENCIES = [
    "USD", "KES", "UGX", "TZS", "RWF", "NGN", "GHS", "ZAR", "EGP",
    "GBP", "EUR", "CHF", "CAD", "AUD", "NZD", "INR", "PKR", "BDT",
    "PHP", "IDR", "JPY", "CNY", "AED", "SAR", "BRL"
]

def fetch_rates():
    for url in (PRIMARY_API, FALLBACK_API):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "GlobalTrackEngine/1.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                rates = payload.get("rates", {})
                if rates and "KES" in rates:
                    return rates
        except Exception as exc:
            print(f"Warning: {url} failed ({exc}), trying fallback...")
    raise RuntimeError("All FX rate endpoints failed.")

def main():
    raw_rates = fetch_rates()

    with open("data/fx_rates.json", "r", encoding="utf-8") as f:
        fx_data = json.load(f)

    fx_data["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for code in TARGET_CURRENCIES:
        if code in raw_rates:
            fx_data["rates"][code] = round(float(raw_rates[code]), 4)

    with open("data/fx_rates.json", "w", encoding="utf-8") as f:
        json.dump(fx_data, f, indent=2)

    os.makedirs("public", exist_ok=True)

    with open("public/fx_rates.json", "w", encoding="utf-8") as f:
        json.dump(fx_data, f, indent=2)

    with open("data/engine_catalog.json", "r", encoding="utf-8") as src, \
         open("public/engine_catalog.json", "w", encoding="utf-8") as dst:
        dst.write(src.read())

    print("Successfully synced 25 live currencies and engine catalog to public/.")

if __name__ == "__main__":
    main()
