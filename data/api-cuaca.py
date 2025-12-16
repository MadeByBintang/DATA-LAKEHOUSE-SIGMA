import requests
import json
from datetime import datetime
import os
from dotenv import load_dotenv

# ==============================
# LOAD ENV
# ==============================
load_dotenv()

API_KEY = os.getenv("OPENWEATHER_API_KEY_SIGMA")
CITY = os.getenv("CITY", "Banjarmasin")

if not API_KEY:
    raise ValueError("API KEY tidak ditemukan di .env")

url = (
    "https://api.openweathermap.org/data/2.5/weather"
    f"?q={CITY}&units=metric&appid={API_KEY}"
)

response = requests.get(url, timeout=10)
data = response.json()

# ==============================
# VALIDASI RESPONSE
# ==============================
if response.status_code != 200 or "weather" not in data:
    error_data = {
        "kota": CITY,
        "error": True,
        "message": data.get("message", "Gagal mengambil data cuaca"),
        "timestamp": datetime.now().isoformat()
    }

    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "cuaca_hari_ini.json"
    )

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(error_data, f, ensure_ascii=False, indent=2)

    print("❌ Gagal mengambil cuaca")
    print(data)
    exit()

# ==============================
# DATA CUACA NORMAL
# ==============================
cuaca_data = {
    "kota": CITY,
    "kondisi": data["weather"][0]["main"],
    "deskripsi": data["weather"][0]["description"],
    "suhu": data["main"]["temp"],
    "kelembapan": data["main"]["humidity"],
    "timestamp": datetime.now().isoformat()
}

output_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "cuaca_hari_ini.json"
)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(cuaca_data, f, ensure_ascii=False, indent=2)

print("✅ Data cuaca berhasil diambil")
print(f"📁 File disimpan di: {output_path}")
