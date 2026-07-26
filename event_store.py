"""
Penyimpanan jadwal event menggunakan SQLite — jembatan antara Event Simulator & Peta Event.
Struktur fungsi dipertahankan sama persis agar kompatibel tanpa mengubah file lain.
"""
import os
import sqlite3
import math
import uuid

# File Database SQLite disimpan di folder yang sama dengan modul ini
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "event_database.db")

# Koordinat pusat tiap wilayah
WILAYAH_CENTROID = {
    "Jakarta Pusat":   (-6.1862, 106.8342),
    "Jakarta Selatan": (-6.2615, 106.8106),
    "Jakarta Timur":   (-6.2250, 106.9004),
    "Jakarta Barat":   (-6.1683, 106.7588),
    "Jakarta Utara":   (-6.1388, 106.8630),
}

KG_PER_ORANG = 0.4     # rata-rata timbulan sampah per pengunjung (kg)
KAPASITAS_TRUK = 8.0   # ton per truk

def prediksi_dari_pengunjung(pengunjung, faktor_cuaca=1.0):
    """Estimasi volume (ton) & kebutuhan truk dari jumlah pengunjung."""
    volume = pengunjung * KG_PER_ORANG * faktor_cuaca / 1000.0
    truk = math.ceil(volume / KAPASITAS_TRUK)
    return round(volume, 1), truk

def _get_connection():
    """Membuat koneksi ke database SQLite dan memastikan tabel sudah ada."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Agar hasil query bisa diakses seperti dictionary
    return conn

def init_db():
    """Inisialisasi tabel event & daily_predictions, masukkan dummy jika kosong."""
    conn = _get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY,
            tanggal TEXT,
            jam TEXT,
            nama TEXT,
            lokasi TEXT,
            lat REAL,
            lng REAL,
            pengunjung INTEGER,
            wilayah TEXT,
            sumber TEXT,
            volume_ton REAL,
            truk INTEGER,
            status TEXT
        )
    """)

    # ── Tabel baru: riwayat prediksi harian dari simulator ──
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT NOT NULL,
            wilayah TEXT NOT NULL,
            volume_ton REAL NOT NULL,
            truk_dihasilkan INTEGER NOT NULL,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        )
    """)

    conn.commit()
    
    # Cek apakah tabel kosong, jika ya masukkan dummy data
    cursor.execute("SELECT COUNT(*) FROM events")
    count = cursor.fetchone()[0]
    if count == 0:
        dummy_events = [
            ("2026-07-14", "09:00", "Pekan Raya Jakarta", "JIExpo Kemayoran", -6.1490, 106.8450, 150000, "Jakarta Pusat", "dummy"),
            ("2026-07-14", "18:00", "Konser Musik GBK", "Stadion GBK", -6.2185, 106.8022, 80000, "Jakarta Pusat", "dummy"),
            ("2026-07-15", "10:00", "Jakarta Fair", "JIExpo Kemayoran", -6.1490, 106.8450, 120000, "Jakarta Pusat", "dummy"),
            ("2026-07-16", "06:00", "Car Free Day Sudirman", "Bundaran HI", -6.1950, 106.8230, 50000, "Jakarta Pusat", "dummy"),
            ("2026-07-20", "19:00", "Festival Kuliner Kota Tua", "Kota Tua", -6.1352, 106.8133, 40000, "Jakarta Barat", "dummy"),
            ("2026-07-20", "16:00", "Bazar Ramadan Blok M", "Blok M Square", -6.2444, 106.7991, 30000, "Jakarta Selatan", "dummy"),
        ]
        
        for ev in dummy_events:
            ev_id = str(uuid.uuid4())
            vol, truk = prediksi_dari_pengunjung(ev[6])
            cursor.execute("""
                INSERT INTO events (id, tanggal, jam, nama, lokasi, lat, lng, pengunjung, wilayah, sumber, volume_ton, truk, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (ev_id, ev[0], ev[1], ev[2], ev[3], ev[4], ev[5], ev[6], ev[7], ev[8], vol, truk, "scheduled"))
        conn.commit()
    
    conn.close()

# Jalankan inisialisasi saat modul dipanggil
init_db()


# ─────────────────────────────────────────────────────────────────
# CRUD: Tabel events
# ─────────────────────────────────────────────────────────────────

def load_events():
    """Baca semua event dari database SQLite."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM events ORDER BY tanggal, jam")
    rows = cursor.fetchall()
    conn.close()
    
    # Ubah sqlite3.Row menjadi dictionary biasa agar kompatibel
    return [dict(row) for row in rows]

def save_event(ev):
    """Tambah 1 event ke database SQLite."""
    try:
        conn = _get_connection()
        cursor = conn.cursor()
        
        ev_id = ev.get("id", str(uuid.uuid4()))
        vol, truk = prediksi_dari_pengunjung(ev.get("pengunjung", 0))
        volume_ton = ev.get("volume_ton", vol)
        truk_butuh = ev.get("truk", truk)
        status = ev.get("status", "scheduled")
        
        cursor.execute("""
            INSERT OR REPLACE INTO events (id, tanggal, jam, nama, lokasi, lat, lng, pengunjung, wilayah, sumber, volume_ton, truk, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ev_id,
            ev.get("tanggal"),
            ev.get("jam"),
            ev.get("nama"),
            ev.get("lokasi"),
            ev.get("lat"),
            ev.get("lng"),
            ev.get("pengunjung"),
            ev.get("wilayah"),
            ev.get("sumber", "simulator"),
            volume_ton,
            truk_butuh,
            status
        ))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error save_event: {e}")
        return False

def update_event(ev_id, updates):
    """Update field event berdasarkan ID di database SQLite."""
    try:
        conn = _get_connection()
        cursor = conn.cursor()
        
        # Buat dynamic query berdasarkan dictionary updates
        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [ev_id]
        
        cursor.execute(f"UPDATE events SET {set_clause} WHERE id = ?", values)
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error update_event: {e}")
        return False

def delete_event(ev_id):
    """Hapus event dari database SQLite berdasarkan ID."""
    try:
        conn = _get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM events WHERE id = ?", (ev_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error delete_event: {e}")
        return False

def events_by_date(tanggal_str):
    """Ambil semua event pada tanggal tertentu (format 'YYYY-MM-DD')."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM events WHERE tanggal = ? ORDER BY jam", (tanggal_str,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def all_dates():
    """Daftar tanggal unik yang punya event."""
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT tanggal FROM events ORDER BY tanggal")
    rows = cursor.fetchall()
    conn.close()
    return [row["tanggal"] for row in rows]


# ─────────────────────────────────────────────────────────────────
# CRUD: Tabel daily_predictions (riwayat prediksi harian)
# ─────────────────────────────────────────────────────────────────

def save_daily_prediction(tanggal, wilayah, volume_ton, truk_dihasilkan):
    """Simpan satu baris hasil prediksi harian ke database.

    Parameters
    ----------
    tanggal : str
        Format 'YYYY-MM-DD'.
    wilayah : str
        Nama wilayah (misal 'Jakarta Selatan').
    volume_ton : float
        Volume sampah dalam ton.
    truk_dihasilkan : int
        Jumlah truk yang dibutuhkan/dihasilkan.

    Returns
    -------
    bool
        True jika berhasil, False jika gagal.
    """
    try:
        conn = _get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO daily_predictions (tanggal, wilayah, volume_ton, truk_dihasilkan)
            VALUES (?, ?, ?, ?)
            """,
            (str(tanggal), str(wilayah), float(volume_ton), int(truk_dihasilkan)),
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error save_daily_prediction: {e}")
        return False


def load_daily_predictions():
    """Ambil seluruh riwayat prediksi harian, diurutkan tanggal ASC.

    Returns
    -------
    list[dict]
        Daftar dictionary dengan key: id, tanggal, wilayah, volume_ton,
        truk_dihasilkan, created_at.
    """
    conn = _get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM daily_predictions ORDER BY tanggal ASC, wilayah ASC"
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]