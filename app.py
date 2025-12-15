import streamlit as st
import requests
import json
import pandas as pd
import mysql.connector
from datetime import datetime

# ==================================================
# KONFIGURASI
# ==================================================

API_KEY = "536737384f77fb46a2f872edab75225d"
CITY = "Banjarmasin"

PROMO_JSON_PATH = "data/promo_food_cuponation.json"
MASTER_WARUNG_CSV = "data/master_warung.csv"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "db_makan"
}

# ==================================================
# WEATHER API (REAL-TIME)
# ==================================================

@st.cache_data(ttl=600)
def get_weather_real_time():
    url = (
        "https://api.openweathermap.org/data/2.5/weather"
        f"?q=Banjarmasin&units=metric&appid=536737384f77fb46a2f872edab75225d"
    )
    r = requests.get(url, timeout=10)
    d = r.json()

    return {
        "kota": CITY,
        "kondisi": d["weather"][0]["main"],
        "deskripsi": d["weather"][0]["description"],
        "suhu": d["main"]["temp"],
        "waktu": datetime.now().strftime("%H:%M:%S")
    }

# ==================================================
# LOAD PROMO (SCRAPING RESULT)
# ==================================================

def load_promo():
    with open(PROMO_JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

# ==================================================
# LOAD GOOGLE SHEETS (CSV)
# ==================================================

@st.cache_data
def load_master_warung():
    return pd.read_csv(MASTER_WARUNG_CSV)

# ==================================================
# LOAD SQL (RIWAYAT MAKAN)
# ==================================================

def load_riwayat_makan():
    conn = mysql.connector.connect(**DB_CONFIG)
    query = """
        SELECT tanggal, nama_warung, kategori, harga
        FROM riwayat_makan
        ORDER BY tanggal DESC
        LIMIT 5
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df

# ==================================================
# STREAMLIT UI
# ==================================================

st.set_page_config(page_title="SIGMA", layout="centered")

st.title("🍽️ SIGMA — Sistem Ilang Galau Makan Apa")
st.caption("SPK Prescriptive berbasis Sheets, SQL, API, dan Web Scraping")

st.markdown("---")

# ==================================================
# INPUT USER
# ==================================================

budget = st.number_input(
    "💰 Budget makan (Rp)",
    min_value=5000,
    max_value=50000,
    value=20000,
    step=1000
)

metode = st.selectbox(
    "🍴 Metode makan",
    ["Dine-in", "Takeaway"]
)

if st.button("🔄 Perbarui Data"):
    st.rerun()

st.markdown("---")

# ==================================================
# LOAD SEMUA DATA
# ==================================================

cuaca = get_weather_real_time()
promo = load_promo()
master = load_master_warung()
riwayat = load_riwayat_makan()

# ==================================================
# TAMPILKAN DATA (BUKTI INTEGRASI)
# ==================================================

st.subheader("🌦️ Cuaca Real-Time")
st.write(f"{cuaca['kondisi']} | {cuaca['deskripsi']} | {cuaca['suhu']} °C")

st.subheader("📊 Riwayat Makan Terakhir (SQL)")
st.dataframe(riwayat)

st.subheader("🏪 Data Master Warung (Sheets)")
st.dataframe(master)

# ==================================================
# LOGIKA PRESCRIPTIVE
# ==================================================

st.subheader("🧠 Analisis Prescriptive")

alasan = []

# aturan cuaca
if cuaca["kondisi"] == "Rain":
    master = master[master["indoor"] == True]
    alasan.append("Cuaca hujan → hanya warung indoor")

# aturan budget
master = master[master["harga_rata2"] <= budget]
alasan.append("Harga sesuai budget")

# aturan histori (anti bosan)
if not riwayat.empty:
    kategori_terakhir = riwayat.iloc[0]["kategori"]
    master = master[master["kategori"] != kategori_terakhir]
    alasan.append(f"Hindari kategori yang sama ({kategori_terakhir})")

# pilih warung terdekat
rekomendasi = master.sort_values("jarak_menit").head(1)

# ==================================================
# OUTPUT KEPUTUSAN
# ==================================================

st.markdown("## ✅ Rekomendasi Makan Siang")

if not rekomendasi.empty:
    r = rekomendasi.iloc[0]

    st.success(f"""
🍽️ **{r['nama_warung']}**  
📂 Kategori: {r['kategori']}  
💰 Harga: Rp{int(r['harga_rata2']):,}  
📍 Jarak: {r['jarak_menit']} menit  
🕒 Waktu ideal: 12.00 – 12.30
""")

    st.markdown("### 📌 Alasan Keputusan")
    for a in alasan:
        st.markdown(f"- {a}")

    if promo:
        st.markdown("### 🎟️ Promo Tersedia")
        st.markdown(f"- {promo[0]['platform']} Food: {promo[0]['judul_promo']}")

else:
    st.warning("Tidak ada warung yang memenuhi kriteria hari ini.")

st.markdown("---")

st.caption(
    f"{datetime.now().strftime('%d %B %Y')} | "
    "UAS Kecerdasan Bisnis — Data Lakehouse & Prescriptive Analytics"
)
