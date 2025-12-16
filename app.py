import streamlit as st
import requests
import json
import subprocess
import os
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import time

# ==================================================
# LOAD ENV
# ==================================================

load_dotenv()

API_KEY = os.getenv("OPENWEATHER_API_KEY_SIGMA")
CITY = os.getenv("CITY", "Banjarmasin")

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME"),
}

PROMO_JSON_PATH = "data/promo_food_cuponation.json"
MASTER_WARUNG_CSV = "data/master_warung.csv"

# ==================================================
# VALIDASI ENV
# ==================================================

if not API_KEY:
    st.error("❌ API Key OpenWeatherMap tidak ditemukan (.env)")
    st.stop()

# ==================================================
# WEATHER API (REAL-TIME)
# ==================================================


@st.cache_data(ttl=600)
def get_weather_real_time():
    url = (
        "https://api.openweathermap.org/data/2.5/weather"
        f"?q={CITY}&units=metric&appid={API_KEY}"
    )
    r = requests.get(url, timeout=10)
    d = r.json()

    return {
        "kota": CITY,
        "kondisi": d["weather"][0]["main"],
        "deskripsi": d["weather"][0]["description"],
        "suhu": d["main"]["temp"],
        "kelembapan": d["main"]["humidity"],
        "waktu": datetime.now().strftime("%H:%M:%S"),
    }


# ==================================================
# WAIT PROMO FILE READY (ANTI RACE CONDITION)
# ==================================================


def wait_for_promo_file(path, timeout=20):
    start = time.time()
    while time.time() - start < timeout:
        if os.path.exists(path) and os.path.getsize(path) > 50:
            return True
        time.sleep(1)
    return False


# ==================================================
# DATA LOADERS
# ==================================================


def load_promo():
    try:
        with open(PROMO_JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"data": []}


@st.cache_data
def load_master_warung():
    return pd.read_csv(MASTER_WARUNG_CSV)


def load_riwayat_makan():
    engine = create_engine(
        f"mysql+mysqlconnector://"
        f"{DB_CONFIG['user']}:{DB_CONFIG['password']}@"
        f"{DB_CONFIG['host']}/{DB_CONFIG['database']}"
    )
    query = """
        SELECT tanggal, waktu, nama_warung, menu, kategori, harga, metode, kepuasan
        FROM riwayat_makan
        ORDER BY tanggal DESC, waktu DESC
        LIMIT 10
    """
    return pd.read_sql(query, engine)


# ==================================================
# STREAMLIT CONFIG
# ==================================================

st.set_page_config(page_title="SIGMA", layout="wide")

# ==================================================
# SIDEBAR MENU
# ==================================================

menu = st.sidebar.radio("📂 Menu", ["Rekomendasi Makan", "Input Riwayat Makan"])

# ==================================================
# START SCHEDULER (BACKGROUND)
# ==================================================

if "scheduler_started" not in st.session_state:
    st.session_state.scheduler_started = True
    if os.path.exists("run_scheduler.bat"):
        subprocess.Popen(
            "run_scheduler.bat",
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

# ==================================================
# LOAD DATA
# ==================================================

cuaca = get_weather_real_time()

with st.spinner("⏳ Mengambil data promo terbaru..."):
    promo_ready = wait_for_promo_file(PROMO_JSON_PATH)

promo_json = load_promo() if promo_ready else {"data": []}
promo_list = promo_json.get("data", [])

master = load_master_warung()
riwayat = load_riwayat_makan()

# ==================================================
# ================= HALAMAN 1 ======================
# ==================================================

if menu == "Rekomendasi Makan":

    st.title("🍽️ SIGMA — Sistem Ilang Galau Makan Apa")
    st.caption("SPK Prescriptive berbasis Sheets, SQL, API Cuaca, dan Web Scraping")

    st.markdown("---")

    # ================= CUACA =================

    st.subheader("🌦️ Cuaca Real-Time")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🌤️ Kondisi", cuaca["kondisi"])
    c2.metric("📝 Deskripsi", cuaca["deskripsi"].title())
    c3.metric("🌡️ Suhu", f"{cuaca['suhu']} °C")
    c4.metric("💧 Kelembapan", f"{cuaca['kelembapan']} %")
    st.caption(f"Update terakhir: {cuaca['waktu']}")

    # ================= INPUT =================

    budget = st.number_input("💰 Budget makan (Rp)", 5000, 50000, 20000, 1000)

    metode = st.selectbox("🍴 Metode makan", ["Dine-in", "Takeaway"])

    if st.button("🔄 Perbarui Data"):
        st.rerun()

    st.markdown("---")

    # ================= RIWAYAT =================

    st.subheader("📊 Riwayat Makan")
    riwayat_view = riwayat[["tanggal", "nama_warung", "menu", "harga"]].copy()
    riwayat_view["harga"] = riwayat_view["harga"].apply(lambda x: f"Rp{x:,}")
    st.dataframe(riwayat_view, width="stretch", hide_index=True)

    # ================= MASTER =================

    st.subheader("🏪 Data Master Warung")
    master_view = master.copy()
    master_view["harga_rata2"] = master_view["harga_rata2"].apply(lambda x: f"Rp{x:,}")
    master_view["indoor"] = master_view["indoor"].apply(
        lambda x: "Indoor" if x else "Outdoor"
    )

    st.dataframe(
        master_view[
            [
                "nama_warung",
                "kategori",
                "harga_rata2",
                "jarak_menit",
                "indoor",
                "pedas",
                "jam_buka",
                "jam_tutup",
            ]
        ],
        width="stretch",
        hide_index=True,
    )

    # ==================================================
    # PRESCRIPTIVE LOGIC (TANPA RANDOM, DINAMIS)
    # ==================================================

    st.subheader("🧠 Analisis Prescriptive")

    alasan = []

    # ---------- ANALISIS CUACA (BERDASARKAN GROUP) ----------
    weather_main = cuaca["kondisi"]
    weather_desc = cuaca["deskripsi"].lower()

    # default skor cuaca
    master["score_cuaca"] = 1.0

    # CUACA BURUK → FILTER INDOOR
    if weather_main in ["Thunderstorm", "Rain", "Snow"] or any(
        x in weather_desc for x in ["heavy", "extreme", "squall", "tornado"]
    ):
        master = master[master["indoor"] == True]
        alasan.append("Cuaca buruk → hanya memilih warung indoor")

    # CUACA WASPADA → PRIORITAS INDOOR (BUKAN FILTER)
    elif weather_main in ["Drizzle", "Mist", "Fog", "Haze"]:
        master.loc[master["indoor"] == False, "score_cuaca"] = 0.6
        alasan.append("Cuaca kurang bersahabat → warung indoor diprioritaskan")

    # CUACA AMAN
    else:
        alasan.append("Cuaca relatif aman untuk makan di luar")

    # ---------- SOFT CONSTRAINT BUDGET ----------
    toleransi = 3000

    max_harga = master["harga_rata2"].max()

    if max_harga is not None and max_harga > budget:
        master = master[master["harga_rata2"] <= budget + toleransi]
        alasan.append(f"Harga mendekati budget (toleransi hingga Rp{toleransi:,})")
    else:
        master = master[master["harga_rata2"] <= budget]
        alasan.append("Harga sesuai dengan budget")

    # ---------- ANTI BOSAN ----------
    if not riwayat.empty:
        last_cat = riwayat.iloc[0]["kategori"]
        if (master["kategori"] == last_cat).any():
            master = master[master["kategori"] != last_cat]
            alasan.append(f"Menghindari kategori yang sama ({last_cat})")

    # ---------- JIKA HABIS TOTAL → FALLBACK ----------
    if master.empty:
        alasan.append("Pilihan sangat terbatas hari ini")
        alasan.append("Menampilkan alternatif terbaik yang tersedia")

        master = load_master_warung()

    # ---------- SCORING SYSTEM ----------
    frek = riwayat["nama_warung"].value_counts().to_dict()

    master["penalti_riwayat"] = master["nama_warung"].apply(
        lambda x: frek.get(x, 0)
    )

    master["score_jarak"] = 1 / (master["jarak_menit"] + 1)

    # budget sebagai SOFT SCORE
    master["score_budget"] = 1 - abs(master["harga_rata2"] - budget) / budget
    master["score_budget"] = master["score_budget"].clip(lower=0)

    master["score_riwayat"] = 1 / (master["penalti_riwayat"] + 1)

    # ---------- TOTAL SCORE ----------
    master["total_score"] = (
        0.35 * master["score_jarak"]
        + 0.30 * master["score_budget"]
        + 0.20 * master["score_riwayat"]
        + 0.15 * master["score_cuaca"]
    )

    # ---------- PILIH TERBAIK (DETERMINISTIK) ----------
    rekomendasi = master.sort_values(
        ["total_score", "jarak_menit"],
        ascending=[False, True]
    ).head(1)


    # ================= OUTPUT =================

    st.markdown("## ✅ Rekomendasi Makan Siang")

    if not rekomendasi.empty:
        r = rekomendasi.iloc[0]
        st.success(
            f"""
🍽️ **{r['nama_warung']}**  
📂 Kategori: {r['kategori']}  
💰 Harga: Rp{int(r['harga_rata2']):,}  
📍 Jarak: {r['jarak_menit']} menit  
🕒 Waktu ideal: 12.00 – 12.30
"""
        )

        st.markdown("### 📌 Alasan")
        for a in alasan:
            st.markdown(f"- {a}")

        if promo_list:
            st.markdown(
                f"### 🎟️ Promo **{promo_list[0]['platform']} Food** — {promo_list[0]['judul_promo']}"
            )

    else:
        st.warning("Tidak ada rekomendasi yang memenuhi kriteria hari ini.")

# ==================================================
# ================= HALAMAN 2 ======================
# ==================================================

if menu == "Input Riwayat Makan":

    st.title("📝 Input Riwayat Makan")
    st.caption("Data ini akan memengaruhi rekomendasi berikutnya")

    with st.form("form_riwayat"):
        tanggal = st.date_input("📅 Tanggal", datetime.now().date())
        waktu = st.time_input("⏰ Waktu", datetime.now().time())
        nama_warung = st.text_input("🏪 Nama Warung")
        menu_makanan = st.text_input("🍽️ Menu")
        kategori = st.selectbox("📂 Kategori", master["kategori"].unique())
        harga = st.number_input("💰 Harga", 0, 100000, 15000, 1000)
        metode = st.selectbox("🍴 Metode", ["Dine-in", "Takeaway"])
        kepuasan = st.slider("⭐ Kepuasan", 1, 5, 3)

        submit = st.form_submit_button("💾 Simpan")

    if submit:
        engine = create_engine(
            f"mysql+mysqlconnector://"
            f"{DB_CONFIG['user']}:{DB_CONFIG['password']}@"
            f"{DB_CONFIG['host']}/{DB_CONFIG['database']}"
        )

        query = text(
            """
            INSERT INTO riwayat_makan
            (tanggal, waktu, nama_warung, menu, kategori, harga, metode, kepuasan)
            VALUES
            (:tanggal, :waktu, :nama_warung, :menu, :kategori, :harga, :metode, :kepuasan)
        """
        )

        try:
            with engine.begin() as conn:
                conn.execute(
                    query,
                    {
                        "tanggal": tanggal,
                        "waktu": waktu,
                        "nama_warung": nama_warung,
                        "menu": menu_makanan,
                        "kategori": kategori,
                        "harga": harga,
                        "metode": metode,
                        "kepuasan": kepuasan,
                    },
                )

            st.success("✅ Riwayat makan berhasil disimpan")
            st.info("Kembali ke menu **Rekomendasi Makan**")

        except Exception as e:
            st.error("❌ Gagal menyimpan data")
            st.exception(e)
