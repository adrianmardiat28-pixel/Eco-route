import streamlit as st
import pandas as pd
import datetime
import random

import plotly.express as px

import event_store as ES

# ── Header ──────────────────────────────────────────────────────
st.header("📊 Dashboard Utama & Monitoring Operasional")
st.markdown(
    "Ringkasan statistik volume sampah, status armada per wilayah, "
    "dan histori tren operasional."
)
st.markdown("---")

# ===============================================================
# 1. JUMLAH ARMADA DI TIAP WILAYAH (TOTAL & READY)
# ===============================================================
st.subheader("🚛 Status & Kesiapan Armada per Wilayah")

# Konfigurasi default fallback jika session belum diset dari armada.py
DEFAULT_FLEET_CONFIG = {
    "Jakarta Selatan": {"total_trucks": 50, "trucks_ready": 45, "pool": "Pool Pesanggrahan"},
    "Jakarta Timur":   {"total_trucks": 75, "trucks_ready": 60, "pool": "Pool Pinang Ranti"},
    "Jakarta Utara":   {"total_trucks": 50, "trucks_ready": 40, "pool": "Pool Pluit"},
    "Jakarta Barat":   {"total_trucks": 62, "trucks_ready": 50, "pool": "Pool Bambu Larangan"},
    "Jakarta Pusat":   {"total_trucks": 40, "trucks_ready": 32, "pool": "Pool Rawasari"},
}

fleet_data = []
for wilayah, defaults in DEFAULT_FLEET_CONFIG.items():
    # Ambil dari session state jika ada (sinkron dengan armada.py)
    if "fleet_per_wilayah" in st.session_state and wilayah in st.session_state.fleet_per_wilayah:
        w_data = st.session_state.fleet_per_wilayah[wilayah]
        tot = int(w_data.get("total_trucks", defaults["total_trucks"]))
        red = int(w_data.get("trucks_ready", defaults["trucks_ready"]))
        pool = w_data.get("pool", defaults["pool"])
    else:
        tot = defaults["total_trucks"]
        red = defaults["trucks_ready"]
        pool = defaults["pool"]

    bengkel = tot - red
    siap_pct = (red / tot) * 100 if tot > 0 else 0

    fleet_data.append({
        "Wilayah": wilayah,
        "Pool Utama": pool,
        "Total Aset": tot,
        "Ready (Siap Jalan)": red,
        "Maintenance (Bengkel)": bengkel,
        "Kesiapan (%)": round(siap_pct, 1),
    })

# Tampilkan dalam card metrik
cols_wil = st.columns(len(DEFAULT_FLEET_CONFIG))
for col, row in zip(cols_wil, fleet_data):
    with col:
        st.metric(
            label=row["Wilayah"],
            value=f"{row['Ready (Siap Jalan)']} / {row['Total Aset']} Unit",
            delta=f"{row['Kesiapan (%)']}% Ready",
            help=(
                f"Pool: {row['Pool Utama']}\n"
                f"Di bengkel: {row['Maintenance (Bengkel)']} unit"
            ),
        )

st.markdown("<br>", unsafe_allow_html=True)

# ===============================================================
# 2. HASIL PREDIKSI HARIAN TERSIMPAN (BAR CHART + FILTER WILAYAH)
# ===============================================================
st.subheader("📈 Riwayat Prediksi Harian (Tersimpan dari Simulator)")

DAFTAR_WILAYAH = list(DEFAULT_FLEET_CONFIG.keys())

saved_preds = ES.load_daily_predictions()

if saved_preds:
    df_preds = pd.DataFrame(saved_preds)

    # ── Filter wilayah ──
    opsi_filter = ["Semua Wilayah"] + DAFTAR_WILAYAH
    wilayah_dipilih = st.selectbox(
        "🔍 Tampilkan riwayat prediksi untuk:",
        opsi_filter,
        index=0,
        key="filter_wilayah_pred",
    )

    if wilayah_dipilih != "Semua Wilayah":
        df_filtered = df_preds[df_preds["wilayah"] == wilayah_dipilih]
    else:
        df_filtered = df_preds

    if not df_filtered.empty:
        # Agregasi: ambil prediksi terkini per wilayah (baris terakhir karena ASC)
        df_latest = (
            df_filtered
            .sort_values("tanggal")
            .groupby("wilayah", sort=False)
            .last()
            .reset_index()
        )

        # ── Dual-axis Bar Chart: X = Wilayah ──
        from plotly.subplots import make_subplots
        import plotly.graph_objects as go

        fig_pred = make_subplots(specs=[[{"secondary_y": True}]])

        fig_pred.add_trace(
            go.Bar(
                x=df_latest["wilayah"],
                y=df_latest["volume_ton"],
                name="Volume Sampah (Ton)",
                text=df_latest["volume_ton"].apply(lambda v: f"{v:.1f}t"),
                textposition="outside",
                marker_color="#6366F1",
                offsetgroup=0,
            ),
            secondary_y=False,
        )

        fig_pred.add_trace(
            go.Bar(
                x=df_latest["wilayah"],
                y=df_latest["truk_dihasilkan"],
                name="Jumlah Truk",
                text=df_latest["truk_dihasilkan"].apply(lambda t: f"{t} truk"),
                textposition="outside",
                marker_color="#F59E0B",
                offsetgroup=1,
            ),
            secondary_y=True,
        )

        fig_pred.update_layout(
            barmode="group",
            xaxis_title="Wilayah",
            margin=dict(t=30, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        )
        fig_pred.update_yaxes(title_text="Volume Sampah (Ton)", secondary_y=False)
        fig_pred.update_yaxes(title_text="Jumlah Truk", secondary_y=True)

        st.plotly_chart(fig_pred, use_container_width=True)
    else:
        st.warning(
            f"Belum ada data prediksi untuk **{wilayah_dipilih}**. "
            "Jalankan prediksi harian di halaman **Event Simulator** untuk wilayah ini."
        )

    # ── Ringkasan prediksi terkini per wilayah ──
    st.markdown("#### 📋 Prediksi Terkini per Wilayah")
    cols_pred = st.columns(len(DAFTAR_WILAYAH))
    for col_p, wil in zip(cols_pred, DAFTAR_WILAYAH):
        rows_wil = df_preds[df_preds["wilayah"] == wil]
        with col_p:
            if not rows_wil.empty:
                latest = rows_wil.iloc[-1]  # data sudah terurut ASC
                st.metric(
                    label=wil,
                    value=f"{latest['volume_ton']:.1f} ton",
                    delta=f"{latest['truk_dihasilkan']} truk",
                    help=f"Tanggal prediksi: {latest['tanggal']}",
                )
            else:
                st.metric(label=wil, value="—", delta="Belum ada prediksi")

else:
    st.info(
        "Belum ada riwayat prediksi harian yang tersimpan. "
        "Lakukan kalkulasi pada halaman **Event Simulator → Prediksi Harian Rutin** "
        "untuk menampilkan data di sini."
    )

    # Tampilkan card kosong agar user paham struktur datanya
    st.markdown("#### 📋 Prediksi Terkini per Wilayah")
    cols_empty = st.columns(len(DAFTAR_WILAYAH))
    for col_e, wil in zip(cols_empty, DAFTAR_WILAYAH):
        with col_e:
            st.metric(label=wil, value="—", delta="Belum ada prediksi")

st.markdown("<br>", unsafe_allow_html=True)

# ===============================================================
# 3. LINE CHART TREN 60 HARI TERAKHIR (VOLUME VS TANGGAL)
# ===============================================================
st.subheader("📉 Tren Volume Sampah 60 Hari Terakhir")
st.caption("Data historis akumulatif pengangkutan sampah perkotaan DKI Jakarta.")


@st.cache_data
def get_historical_60_days():
    """Bangkitkan data sintetis 60 hari terakhir untuk visualisasi tren."""
    end_date = datetime.date.today()
    date_list = [end_date - datetime.timedelta(days=x) for x in range(60)]
    date_list.reverse()

    # Fluktuasi realistis sekitar 70 – 95 ton per hari
    rng = random.Random(42)
    volumes = [
        round(75.0 + (i % 7 * 2.5) + rng.uniform(-8.0, 12.0), 2)
        for i in range(60)
    ]

    return pd.DataFrame({
        "Tanggal": date_list,
        "Volume Sampah (Ton)": volumes,
    })


df_trend = get_historical_60_days()

fig_line = px.line(
    df_trend,
    x="Tanggal",
    y="Volume Sampah (Ton)",
    markers=True,
    color_discrete_sequence=["#2ECC71"],
)
fig_line.update_traces(line=dict(width=3), marker=dict(size=6))
fig_line.update_layout(
    xaxis_title="Tanggal",
    yaxis_title="Volume Total (Ton)",
    margin=dict(t=20, b=20),
    hovermode="x unified",
)
st.plotly_chart(fig_line, use_container_width=True)