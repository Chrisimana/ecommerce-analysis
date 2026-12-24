# E-Commerce Analytics: Analisis Data & Dashboard Interaktif

Proyek akhir kelas **Belajar Fundamental Analisis Data** dalam program **Coding Camp powered by DBS Foundation x Dicoding**.

Proyek ini menganalisis data transaksi marketplace e-commerce di Brasil (September 2016 – Oktober 2018) untuk menjawab: *produk apa yang paling menghasilkan, kapan pesanan paling ramai, dan seberapa besar keterlambatan pengiriman memengaruhi kepuasan pelanggan?* Hasilnya disajikan dalam notebook analisis dan dashboard interaktif.

**Dashboard:** https://chrisimana-ecommerce-analysis.streamlit.app/

---

## Ringkasan Temuan

| # | Pertanyaan bisnis | Temuan utama |
|---|---|---|
| 1 | Kategori produk apa yang menyumbang pendapatan terbesar dan terkecil? | **health_beauty tertinggi (R$ 1,23 juta; 9,3%)**, diikuti watches_gifts dan bed_bath_table. **10 kategori teratas = 62,4%** pendapatan dan **18 dari 74 kategori** sudah mencapai 80%. |
| 2 | Bagaimana tren pesanan dan pendapatan bulanan? | Puncak **November 2017 (7.288 pesanan)**; 24 November 2017 (Black Friday) menjadi hari tersibuk (1.147 pesanan). Pada Januari–Agustus, pesanan **+139,9%** dan pendapatan **+141,1%** (2017 → 2018) dengan nilai rata-rata pesanan stabil ≈R$ 136. |
| 3 | Apakah keterlambatan menurunkan skor ulasan, dan di mana pengiriman paling lama? | Skor rata-rata **4,29** (tepat waktu) vs **2,57** (terlambat). Pengiriman ke **SP ≈8,8 hari**, sedangkan **AL ≈24,5 hari** dan **PA ≈23,8 hari**. |
| + | Analisis lanjutan: segmentasi pelanggan (RFM) | Hanya **3,0%** dari 93.350 pelanggan yang membeli lebih dari sekali. Segmen *Baru - Bernilai Tinggi* dan *Hampir Hilang - Bernilai Tinggi* masing-masing menyumbang ≈29% pendapatan. |

**Rekomendasi:** siapkan stok dan logistik pada kategori teratas sebelum momen puncak, buat estimasi pengiriman yang realistis untuk wilayah utara dan timur laut, serta dorong pembelian ulang lewat promo untuk segmen pelanggan bernilai tinggi.

<p align="center">
  <img src="assets/01_kategori_produk.png" width="49%" alt="Pendapatan per kategori">
  <img src="assets/02_tren_bulanan.png" width="49%" alt="Tren bulanan">
</p>
<p align="center">
  <img src="assets/03_keterlambatan_review.png" width="49%" alt="Keterlambatan dan skor ulasan">
  <img src="assets/04_rfm_segmen.png" width="49%" alt="Segmentasi RFM">
</p>

 **Catatan kualitas data:** terdapat **547 pesanan dengan lebih dari satu ulasan**. Jika tabel digabung begitu saja, baris pesanan akan terduplikasi dan pendapatan terhitung ganda. Proyek ini mengambil satu ulasan terbaru per pesanan (dibuktikan di bagian *Assessing Data* pada notebook).

---

## Alur & Teknologi

- **Data wrangling:** gathering 6 tabel relasional, assessing (missing value, duplikat, ulasan ganda, kategori tanpa terjemahan, outlier IQR durasi pengiriman, `customer_id` vs `customer_unique_id`), cleaning (tipe data, filter pesanan *delivered*, terjemahan kategori, deduplikasi ulasan, fitur keterlambatan)
- **EDA:** agregasi per kategori, bulan, hari/jam, kelompok keterlambatan, dan negara bagian; kurva Pareto; analisis RFM
- **Visualisasi:** Matplotlib & Seaborn (notebook), Plotly (dashboard)
- **Dashboard:** Streamlit dengan filter rentang tanggal dan negara bagian, insight yang ikut berubah mengikuti filter
- **Bahasa & library:** Python, pandas, NumPy, Matplotlib, Seaborn, Plotly, Streamlit

## Fitur Dashboard

- Ringkasan KPI: total pendapatan, total pesanan, rata-rata nilai pesanan, persentase pesanan terlambat, dan skor ulasan rata-rata
- Pendapatan per kategori (Top-N, kurva Pareto, kategori terendah)
- Tren pesanan, pendapatan, dan nilai rata-rata per bulan
- Pengaruh keterlambatan terhadap skor ulasan dan waktu pengiriman per negara bagian
- Segmentasi pelanggan (RFM)
- Kesimpulan dan rekomendasi bisnis

## Struktur Repositori

```
├── dashboard.py                  # Aplikasi Streamlit
├── Proyek_Analisis_Data.ipynb    # Notebook analisis lengkap
├── data/
│   ├── orders_dataset.csv        # Tabel mentah yang dipakai notebook
│   ├── order_items_dataset.csv
│   ├── products_dataset.csv
│   ├── product_category_name_translation.csv
│   ├── customers_dataset.csv
│   ├── order_reviews_dataset.csv
│   ├── orders_main.csv           # Data bersih per pesanan (dipakai dashboard)
│   └── items_main.csv            # Data bersih per item (dipakai dashboard)
├── assets/                       # Gambar hasil visualisasi untuk README
├── .streamlit/config.toml        # Konfigurasi tema Streamlit
├── requirements.txt
├── url.txt                       # Tautan dashboard
└── README.md
```

> `orders_main.csv` dan `items_main.csv` dihasilkan oleh notebook (bagian *Cleaning Data*). Tabel `geolocation`, `sellers`, dan `order_payments` dari dataset asli tidak dipakai sehingga tidak disertakan.


## Sumber Data

Brazilian E-Commerce Public Dataset by Olist (E-Commerce Public Dataset), data pesanan marketplace di Brasil periode 2016–2018. Tersedia di Kaggle.

## Lisensi

Kode pada repositori ini berlisensi [MIT](LICENSE.md). Model dilatih sendiri dalam proyek ini, tetapi pemakaiannya tetap mengikuti ketentuan sumber data yang digunakan.
