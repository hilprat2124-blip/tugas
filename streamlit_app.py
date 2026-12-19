import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# ==========================================
# KONFIGURASI HALAMAN STREAMLIT
# ==========================================
st.set_page_config(
    page_title="Analisis Beban Kerja Fisik & Rest Allowance", layout="wide"
)
st.title("Sistem Analisis Beban Kerja Fisik & Rest Allowance")
st.caption(
    "Stasiun Pengemasan Manual — CV Logistik Mandiri (Metode %CVL & Murrel)"
)

# ==========================================
# DATA MENTAH AWAL (10 PEKERJA DARI PROPOSAL)
# ==========================================
DATA_MENTAH_AWAL = pd.DataFrame({
    "Nama Pekerja": [
        "Budi Santoso",
        "Agus Setiawan",
        "Dedi Kurniawan",
        "Rina Marlina",
        "Siti Aminah",
        "Hendra Wijaya",
        "Rudi Hartono",
        "Dewi Lestari",
        "Fajar Nugroho",
        "Yuni Kartika",
    ],
    "Usia": [34, 42, 28, 31, 38, 25, 45, 27, 30, 35],
    "JK": [
        "Pria",
        "Pria",
        "Pria",
        "Wanita",
        "Wanita",
        "Pria",
        "Pria",
        "Wanita",
        "Pria",
        "Wanita",
    ],
    "Aktivitas Kerja": [
        "Angkat Karton Besar",
        "Susun Palet Gudang",
        "Segel & Strapping Box",
        "Pengemasan Produk Kecil",
        "Pelabelan & Barcode",
        "Pemindahan Troli",
        "Pemuatan ke Truk",
        "Inspeksi Kualitas Akhir",
        "Pemotongan Kardus",
        "Administrasi & Cek Stok",
    ],
    "DN Istirahat": [72, 75, 70, 74, 76, 68, 78, 72, 71, 73],
    "DN Kerja": [148, 142, 126, 124, 112, 136, 150, 104, 115, 98],
})


# ==========================================
# 1. FUNGSI VALIDASI DATA (FLOWCHART: "Data valid?")
# ==========================================
def validasi_data(df: pd.DataFrame) -> list[str]:
  """Memeriksa kelengkapan dan kewajaran data mentah pekerja."""
  pesan_error = []

  kolom_wajib = [
      "Nama Pekerja",
      "Usia",
      "JK",
      "Aktivitas Kerja",
      "DN Istirahat",
      "DN Kerja",
  ]
  for kolom in kolom_wajib:
    if kolom not in df.columns:
      pesan_error.append(f"Kolom '{kolom}' tidak ditemukan pada data.")

  if pesan_error:
    return pesan_error

  for idx, row in df.iterrows():
    baris = idx + 1
    nama = str(row["Nama Pekerja"]).strip()
    aktivitas = str(row["Aktivitas Kerja"]).strip()
    usia = row["Usia"]
    jk = str(row["JK"]).strip()
    dn_ist = row["DN Istirahat"]
    dn_kerja = row["DN Kerja"]

    if not nama or nama.lower() == "nan":
      pesan_error.append(f"Baris {baris}: Nama pekerja tidak boleh kosong.")
    if not aktivitas or aktivitas.lower() == "nan":
      pesan_error.append(f"Baris {baris}: Aktivitas kerja tidak boleh kosong.")
    if pd.isna(usia) or not (18 <= float(usia) <= 65):
      pesan_error.append(
          f"Baris {baris} ({nama}): Usia harus berada di rentang 18–65 tahun."
      )
    if jk not in ["Pria", "Wanita"]:
      pesan_error.append(
          f"Baris {baris} ({nama}): Jenis kelamin harus 'Pria' atau 'Wanita'."
      )

    dn_maks = 220 - float(usia) if pd.notna(usia) else 0
    if pd.isna(dn_ist) or float(dn_ist) < 40:
      pesan_error.append(
          f"Baris {baris} ({nama}): DN Istirahat minimal 40 bpm."
      )
    if pd.isna(dn_kerja) or float(dn_kerja) <= float(dn_ist):
      pesan_error.append(
          f"Baris {baris} ({nama}): DN Kerja harus lebih besar dari DN"
          " Istirahat."
      )
    if pd.notna(usia) and pd.notna(dn_kerja) and float(dn_kerja) >= dn_maks:
      pesan_error.append(
          f"Baris {baris} ({nama}): DN Kerja ({dn_kerja} bpm) harus lebih kecil"
          f" dari DN Maks ({dn_maks:.0f} bpm)."
      )

  return pesan_error


# ==========================================
# 2. FUNGSI %CVL & KLASIFIKASI KELELAHAN
# ==========================================
def hitung_cvl_dan_kategori(
    usia: float, dn_ist: float, dn_kerja: float
) -> tuple[float, float, str]:
  dn_maks = 220.0 - usia
  cvl = (100.0 * (dn_kerja - dn_ist)) / (dn_maks - dn_ist)

  if cvl < 30:
    kategori = "Tidak Lelah (Beban Ringan)"
  elif cvl < 60:
    kategori = "Perlu Perbaikan (Beban Sedang)"
  elif cvl < 80:
    kategori = "Kerja Waktu Singkat (Beban Berat)"
  elif cvl < 100:
    kategori = "Tindakan Segera (Beban Sangat Berat)"
  else:
    kategori = "Overload (Tidak Diperbolehkan)"

  return round(dn_maks, 1), round(cvl, 2), kategori


# ==========================================
# 3. FUNGSI KONSUMSI ENERGI (E)
# ==========================================
def hitung_konsumsi_energi(dn_ist: float, dn_kerja: float) -> tuple[float, float]:
  """Menghitung energi kerja (kkal/menit) dan energi bersih (Delta E)."""

  def rumus_energi(x: float) -> float:
    return 1.80411 - (0.0229038 * x) + (4.71733e-4 * (x**2))

  e_kerja = rumus_energi(dn_kerja)
  e_istirahat = rumus_energi(dn_ist)
  delta_e = e_kerja - e_istirahat
  return round(e_kerja, 2), round(delta_e, 2)


# ==========================================
# 4. FUNGSI REST ALLOWANCE MURREL
# ==========================================
def hitung_rest_allowance(
    jk: str, e_kerja: float, siklus_t: float = 60.0
) -> tuple[float, str]:
  """Menghitung rest allowance (menit) per siklus T menggunakan standar Murrel."""
  standar_s = 5.0 if jk == "Pria" else 4.0

  if e_kerja <= standar_s:
    allowance = 0.0
  else:
    allowance = (siklus_t * (e_kerja - standar_s)) / (e_kerja - 1.5)

  tingkat_kerja = "Melebihi Standar Normal" if e_kerja > standar_s else "Normal"
  return round(max(0.0, allowance), 2), tingkat_kerja


# ==========================================
# 5. FUNGSI REKOMENDASI PERBAIKAN
# ==========================================
def tentukan_rekomendasi(cvl: float, allowance: float) -> str:
  if cvl >= 80:
    return "Hentikan sementara & evaluasi medis/beban kerja segera."
  elif cvl >= 60 or allowance >= 25:
    return (
        "Terapkan rotasi kerja antarstasiun & tambah jeda istirahat berkala."
    )
  elif cvl >= 30 or allowance >= 10:
    return (
        "Berikan jeda mikro (micro-break) & perbaiki postur/alat bantu angkat."
    )
  else:
    return "Pertahankan pola kerja & jadwal istirahat standar."


# ==========================================
# PANEL INPUT DATA & PARAMETER (FLOWCHART: "Input data pekerja")
# ==========================================
st.sidebar.header("Input & Parameter Siklus")
siklus_t = st.sidebar.number_input(
    "Durasi Siklus Kerja T (menit)",
    min_value=15,
    max_value=240,
    value=60,
    step=5,
)

sumber_input = st.sidebar.radio(
    "Pilih Sumber Data Mentah:",
    ["Data Mentah Proposal (10 Pekerja)", "Input Form Manual"],
)

if sumber_input == "Input Form Manual":
  with st.sidebar.form("form_pekerja_baru"):
    st.subheader("Tambah Data Pekerja")
    nama_baru = st.text_input("Nama Pekerja")
    usia_baru = st.number_input("Usia (tahun)", min_value=10, max_value=80, value=30)
    jk_baru = st.selectbox("Jenis Kelamin", ["Pria", "Wanita"])
    aktivitas_baru = st.text_input("Aktivitas Kerja")
    dn_ist_baru = st.number_input(
        "DN Istirahat (bpm)", min_value=20, max_value=150, value=72
    )
    dn_kerja_baru = st.number_input(
        "DN Kerja (bpm)", min_value=30, max_value=220, value=120
    )
    submitted = st.form_submit_button("Tambahkan ke Tabel")

  if "df_manual" not in st.session_state:
    st.session_state.df_manual = DATA_MENTAH_AWAL.copy()

  if submitted:
    baris_baru = pd.DataFrame([{
        "Nama Pekerja": nama_baru,
        "Usia": usia_baru,
        "JK": jk_baru,
        "Aktivitas Kerja": aktivitas_baru,
        "DN Istirahat": dn_ist_baru,
        "DN Kerja": dn_kerja_baru,
    }])
    st.session_state.df_manual = pd.concat(
        [st.session_state.df_manual, baris_baru], ignore_index=True
    )

  df_input = st.session_state.df_manual.copy()

else:
  df_input = DATA_MENTAH_AWAL.copy()

st.subheader("Data Mentah Pekerja")
st.dataframe(df_input, use_container_width=True)

# ==========================================
# KEPUTUSAN VALIDASI (FLOWCHART: "Data valid?")
# ==========================================
daftar_error = validasi_data(df_input)

if daftar_error:
  # Cabang "Tidak" -> Tampilkan pesan peringatan
  st.error("Data tidak valid! Perbaiki hal berikut sebelum memproses:")
  for err in daftar_error:
    st.write(f"- {err}")
else:
  # Cabang "Ya" -> Proses seluruh pekerja
  hasil_rows = []

  for _, row in df_input.iterrows():
    usia = float(row["Usia"])
    jk = str(row["JK"]).strip()
    dn_ist = float(row["DN Istirahat"])
    dn_kerja = float(row["DN Kerja"])

    # Langkah 1: Hitung DN Maks, %CVL, dan klasifikasi kelelahan
    dn_maks, cvl, kategori_cvl = hitung_cvl_dan_kategori(usia, dn_ist, dn_kerja)

    # Langkah 2: Hitung konsumsi energi (E)
    e_kerja, delta_e = hitung_konsumsi_energi(dn_ist, dn_kerja)

    # Langkah 3: Hitung rest allowance (Murrel)
    allowance, status_energi = hitung_rest_allowance(jk, e_kerja, siklus_t)

    # Langkah 4: Tentukan rekomendasi perbaikan
    rekomendasi = tentukan_rekomendasi(cvl, allowance)

    hasil_rows.append({
        "Nama Pekerja": row["Nama Pekerja"],
        "Usia": int(usia),
        "JK": jk,
        "Aktivitas Kerja": row["Aktivitas Kerja"],
        "DN Istirahat": int(dn_ist),
        "DN Kerja": int(dn_kerja),
        "DN Maks": dn_maks,
        "%CVL": cvl,
        "Kategori %CVL": kategori_cvl,
        "Energi Kerja (kkal/mnt)": e_kerja,
        "Delta E (kkal/mnt)": delta_e,
        "Status Energi": status_energi,
        f"Allowance (mnt/{siklus_t}mnt)": allowance,
        "Rekomendasi Perbaikan": rekomendasi,
    })

  df_hasil = pd.DataFrame(hasil_rows)

  # ==========================================
  # TAMPILKAN HASIL KPI DAN GRAFIK
  # ==========================================
  st.subheader("Ringkasan KPI")
  rata_cvl = df_hasil["%CVL"].mean()
  jumlah_berat = (df_hasil["%CVL"] >= 60).sum()
  rata_allowance = df_hasil[f"Allowance (mnt/{siklus_t}mnt)"].mean()

  kpi1, kpi2, kpi3 = st.columns(3)
  kpi1.metric("Rata-rata %CVL", f"{rata_cvl:.2f}%")
  kpi2.metric(
      "Pekerja Beban Berat / Tinggi (%CVL >= 60%)", f"{jumlah_berat} orang"
  )
  kpi3.metric(
      f"Rata-rata Rest Allowance (per {siklus_t} mnt)",
      f"{rata_allowance:.2f} menit",
  )

  st.subheader("Tabel Hasil Analisis & Rekomendasi")
  st.dataframe(df_hasil, use_container_width=True)

  st.subheader("Grafik Evaluasi %CVL dan Rest Allowance")
  fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

  # Grafik 1: %CVL per pekerja + garis ambang batas
  ax1.barh(
      df_hasil["Nama Pekerja"], df_hasil["%CVL"], color="steelblue"
  )
  ax1.axvline(30, color="green", linestyle="--", label="Ambang 30%")
  ax1.axvline(60, color="orange", linestyle="--", label="Ambang 60%")
  ax1.axvline(80, color="red", linestyle="--", label="Ambang 80%")
  ax1.invert_yaxis()
  ax1.set_xlabel("%CVL (%)")
  ax1.set_title("Persentase Cardiovascular Load (%CVL) per Pekerja")
  ax1.legend()

  # Grafik 2: Rest allowance per pekerja
  ax2.barh(
      df_hasil["Nama Pekerja"],
      df_hasil[f"Allowance (mnt/{siklus_t}mnt)"],
      color="coral",
  )
  ax2.invert_yaxis()
  ax2.set_xlabel(f"Rest Allowance (menit per {siklus_t} menit)")
  ax2.set_title("Kebutuhan Rest Allowance (Murrel) per Pekerja")

  plt.tight_layout()
  st.pyplot(fig)

  # ==========================================
  # EKSPOR LAPORAN CSV
  # ==========================================
  st.subheader("Ekspor Laporan CSV")
  csv_output = df_hasil.to_csv(index=False).encode("utf-8")
  st.download_button(
      label="Unduh Laporan Hasil (.csv)",
      data=csv_output,
      file_name="laporan_beban_kerja_cv_logistik_mandiri.csv",
      mime="text/csv",
  )
