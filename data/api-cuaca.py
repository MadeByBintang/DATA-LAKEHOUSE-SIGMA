import requests
import json
from datetime import datetime
import os
from dotenv import load_dotenv

# ==============================
# LOAD ENV
# ==============================
load_dotenv()

API_KEY = os.getenv("OPENWEATHER_API_KEY")
CITY = os.getenv("CITY", "Banjarmasin")

url = (
    "https://api.openweathermap.org/data/2.5/weather"
    f"?q={CITY}&units=metric&appid={API_KEY}"
)

response = requests.get(url)
data = response.json()

cuaca_data = {
    "kota": CITY,
    "kondisi": data["weather"][0]["main"],
    "deskripsi": data["weather"][0]["description"],
    "suhu": data["main"]["temp"],
    "kelembapan": data["main"]["humidity"],
    "timestamp": datetime.now().isoformat()
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
output_path = os.path.join(BASE_DIR, "cuaca_hari_ini.json")

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(cuaca_data, f, ensure_ascii=False, indent=2)

print("✅ Data cuaca berhasil diambil")
print(f"📁 File disimpan di: {output_path}")
