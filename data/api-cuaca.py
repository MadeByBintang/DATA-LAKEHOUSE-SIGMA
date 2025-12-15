import requests
import json
from datetime import datetime

API_KEY = "536737384f77fb46a2f872edab75225d"
CITY = "Banjarmasin"

url = f"https://api.openweathermap.org/data/2.5/weather?q=Banjarmasin&units=metric&appid=536737384f77fb46a2f872edab75225d"

response = requests.get(url)
data = response.json()

cuaca_data = {
    "kota": CITY,
    "kondisi": data["weather"][0]["main"],        # Rain, Clear, Clouds
    "deskripsi": data["weather"][0]["description"],
    "suhu": data["main"]["temp"],
    "kelembapan": data["main"]["humidity"],
    "timestamp": datetime.now().isoformat()
}

# simpan ke JSON (RAW LAYER)
with open("cuaca_hari_ini.json", "w", encoding="utf-8") as f:
    json.dump(cuaca_data, f, ensure_ascii=False, indent=2)

print("✅ Data cuaca berhasil diambil")
print(cuaca_data)
