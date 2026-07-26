# Waste Management AI

Aplikasi manajemen logistik sampah berbasis Streamlit untuk memantau ketersediaan armada, menyimpan prediksi harian, dan memvisualisasikan tren volume sampah.

Proyek ini menggunakan database SQLite untuk menyimpan event dan prediksi harian, dan menyediakan beberapa halaman Streamlit untuk dashboard, manajemen armada, simulator event, peta rute, serta asisten AI.

---

## 🚀 Fitur Utama

- **Dashboard Operasional**: Ringkasan kesiapan armada per wilayah, bar chart prediksi harian yang tersimpan, dan line chart tren volume sampah 60 hari terakhir.
- **Persistensi SQLite**: `event_store.py` menyimpan data `events` dan `daily_predictions` ke `event_database.db`.
- **Manajemen Armada**: Halaman `armada.py` untuk melihat dan mengelola status armada truk.
- **Simulator Event**: Halaman `simulator.py` untuk mensimulasikan dampak acara terhadap timbulan sampah.
- **Rute Armada**: Halaman `map_route.py` menyediakan visualisasi rute armada dan alokasi pool.
- **Asisten AI**: `chatbot.py` untuk interaksi berbasis teks dengan model AI internal.
- **Explainable AI Panel**: setiap jawaban asisten menyertakan panel "🔍 Detail Explainability" yang menampilkan jenis reasoning, confidence, dasar pemilihan strategi, ringkasan langkah reasoning, dan cakupan evidence — dibangun dari `assistant/explainability_builder.py` dengan data yang sudah difilter aman untuk ditampilkan.

---

## 🗂️ Struktur Proyek

```
Waste Management/
├── App.py                 # Entry point Streamlit dengan navigasi halaman
├── dashboard.py           # Dashboard utama operasional
├── armada.py              # Halaman manajemen armada
├── simulator.py           # Halaman simulator event & prediksi
├── map_route.py           # Halaman peta rute armada
├── chatbot.py             # Halaman asisten AI percakapan
├── event_store.py         # Penyimpanan SQLite untuk event dan prediksi harian
├── event_database.db      # Database SQLite (diproduksi otomatis)
├── event_jadwal.json      # Contoh data event
├── requirements.txt       # Dependencies Python
├── README.md              # Dokumentasi proyek
├── Model/
│   ├── data/
│   │   └── Data waste DKI Jakarta - Sheet1.csv
│   ├── models_output/     # Output model terlatih
│   ├── src/
│   │   ├── preprocess.py
│   │   ├── evaluate.py
│   │   └── inference.py
│   ├── train_main.py
│   ├── train_xgboost.py
│   └── train_random_forest.py
├── assistant/             # Modul asisten AI internal
└── tests/                 # Unit test dan integrasi (jika ada)
```

---

## ⚙️ Instalasi

1. Pastikan Python 3.8+ terpasang.
2. Buka terminal di folder proyek `c:\DataScience\waste-managment-main`.
3. Buat virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```
4. Instal dependensi:
   ```powershell
   pip install -r requirements.txt
   ```

---

## ▶️ Menjalankan Aplikasi

Jalankan perintah berikut di terminal setelah environment aktif:

```powershell
streamlit run App.py
```

Aplikasi akan terbuka di browser dan menampilkan navigasi halaman utama.

---

## 🧠 Model dan Data

Folder `Model/` berisi skrip pelatihan dan preprocessing:

- `Model/train_main.py` – pelatihan model utama
- `Model/train_xgboost.py` – pelatihan model XGBoost
- `Model/train_random_forest.py` – pelatihan model Random Forest
- `Model/src/preprocess.py` – pemrosesan data
- `Model/src/evaluate.py` – evaluasi model
- `Model/src/inference.py` – prediksi model

Data sampah utama berada di `Model/data/Data waste DKI Jakarta - Sheet1.csv`.

---

## 📌 Catatan Penting

- `event_store.py` membuat `event_database.db` secara otomatis saat dijalankan.
- `dashboard.py` menggunakan data dari `ES.load_daily_predictions()` untuk menampilkan bar chart dan tren volume.
- `App.py` adalah titik masuk Streamlit yang memuat halaman: dashboard, armada, simulator, map route, dan chatbot.

---

## 📞 Kontak

Untuk pengembangan lebih lanjut, perbaikan bug, atau fitur tambahan, gunakan issue tracker di repository atau tambahkan catatan pada dokumentasi internal proyek.
