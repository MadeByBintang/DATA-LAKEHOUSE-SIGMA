import requests
from bs4 import BeautifulSoup
from datetime import date, datetime
import json
import os
import re

# ==================================================
# KONFIGURASI
# ==================================================

ROUTES = [
    {
        "platform": "GoJek",
        "url": "https://www.cuponation.co.id/gojek-voucher"
    },
    {
        "platform": "Grab",
        "url": "https://www.cuponation.co.id/grabfood"
    },
    {
        "platform": "Shopee",
        "url": "https://www.cuponation.co.id/shopee-kode-promo"
    }
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

PROMO_KEYWORDS = [
    "diskon",
    "voucher",
    "cashback",
    "gratis",
    "ongkir",
    "promo",
    "off"
]

# ==================================================
# CLEANING TEKS (BUANG NOISE UI, TIDAK POTONG ISI)
# ==================================================

def clean_text(text: str) -> str:
    noise_patterns = [
        r"lihat penawaran",
        r"lihat kode promo",
        r"lihat detail",
        r"gunakan voucher",
        r"syarat",
        r"ketentuan",
        r"arrow[- ]?forwardios",
        r"arrow[- ]?forward",
        r"diverifikasi",
        r"offer verified",
        r"los"
    ]

    cleaned = text

    for pattern in noise_patterns:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

    cleaned = re.sub(r"[^\w\s%]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    return cleaned

# ==================================================
# SCRAPING FUNCTION
# ==================================================

def scrape_food_vouchers(platform: str, url: str) -> list:
    print(f"Scraping {platform} from {url}")

    response = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(response.text, "html.parser")

    results = []
    current_time = datetime.now()

    elements = soup.find_all(["article", "div", "a"])

    for el in elements:
        raw_text = el.get_text(separator=" ", strip=True)
        if not raw_text:
            continue

        cleaned_text = clean_text(raw_text)
        text_lower = cleaned_text.lower()

        # FILTER WAJIB
        if "food" not in text_lower:
            continue

        if not any(k in text_lower for k in PROMO_KEYWORDS):
            continue

        if len(cleaned_text) > 600:
            continue

        results.append({
            "platform": platform,
            "judul_promo": cleaned_text,
            "deskripsi": cleaned_text,
            "tanggal_scrape": current_time.date().isoformat(),
            "waktu_scrape": current_time.strftime("%H:%M:%S"),
            "sumber": "Cuponation"
        })

    return results

# ==================================================
# MAIN PROGRAM
# ==================================================

def main():
    all_food_vouchers = []

    for route in ROUTES:
        vouchers = scrape_food_vouchers(
            route["platform"],
            route["url"]
        )
        all_food_vouchers.extend(vouchers)

    # DEDUPLIKASI
    unique_vouchers = {
        (v["platform"], v["deskripsi"]): v
        for v in all_food_vouchers
    }.values()

    # ===== PATH OUTPUT (PASTI KE FOLDER data/) =====
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_file = os.path.join(base_dir, "promo_food_cuponation.json")

    output_data = {
        "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_voucher": len(unique_vouchers),
        "data": list(unique_vouchers)
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print("\n===================================")
    print("✅ SCRAPING SELESAI")
    print(f"📄 Output file : {output_file}")
    print(f"📊 Total voucher bersih : {len(unique_vouchers)}")
    print(f"🕒 Last update : {output_data['last_update']}")
    print("===================================\n")

if __name__ == "__main__":
    main()
