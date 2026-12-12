from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# Konfigurasi
st.set_page_config(
    page_title="E-Commerce Analytics Dashboard",
    layout="wide",
)

DATA_DIR = Path(__file__).parent / "data"

DELAY_ORDER = ["Tepat waktu/lebih cepat", "Telat 0-3 hari", "Telat 3-7 hari", "Telat 7-14 hari", "Telat >14 hari"]
DELAY_COLORS = {
    "Tepat waktu/lebih cepat": "#54A24B",
    "Telat 0-3 hari": "#EECA3B",
    "Telat 3-7 hari": "#F58518",
    "Telat 7-14 hari": "#E45756",
    "Telat >14 hari": "#B22222",
}
SEGMENT_ORDER = [
    "Baru - Bernilai Tinggi", "Hampir Hilang - Bernilai Tinggi", "Biasa", "Hilang", "Baru",
    "Loyal", "Repeat - Hampir Hilang",
]
BLUE, ORANGE, GREEN = "#4C78A8", "#F58518", "#54A24B"


# Data
@st.cache_data
def load_data():
    orders = pd.read_csv(
        DATA_DIR / "orders_main.csv",
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"],
    )
    items = pd.read_csv(DATA_DIR / "items_main.csv", parse_dates=["order_purchase_timestamp"])
    orders["purchase_month"] = orders["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    orders["year"] = orders["order_purchase_timestamp"].dt.year
    orders["delay_bucket"] = pd.Categorical(orders["delay_bucket"], categories=DELAY_ORDER, ordered=True)
    return orders, items


def fmt(n) -> str:
    return f"{int(round(n)):,}".replace(",", ".")


def fmt_rp(n) -> str:
    """Format angka ke juta/ribu Real, mis. R$ 1,23 jt."""
    if abs(n) >= 1e6:
        return f"R$ {n / 1e6:,.2f} jt".replace(".", ",")
    return f"R$ {n / 1e3:,.1f} rb".replace(".", ",")


def dec(x, d=2) -> str:
    """Angka desimal dengan koma (gaya Indonesia)."""
    return f"{x:.{d}f}".replace(".", ",")


def pct(x, d=1) -> str:
    return f"{x:.{d}f}%".replace(".", ",")


def compute_rfm(df: pd.DataFrame, ref_date: pd.Timestamp) -> pd.DataFrame:
    rfm = df.groupby("customer_unique_id").agg(
        last_purchase=("order_purchase_timestamp", "max"),
        frequency=("order_id", "nunique"),
        monetary=("revenue", "sum"),
    ).reset_index()
    rfm["recency"] = (ref_date - rfm["last_purchase"]).dt.days
    rfm["R"] = pd.qcut(rfm["recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["M"] = pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["F"] = rfm["frequency"].clip(upper=3)

    def segment(row):
        if row["F"] >= 2 and row["R"] >= 3: return "Loyal"
        if row["F"] >= 2:                   return "Repeat - Hampir Hilang"
        if row["R"] >= 4 and row["M"] >= 4: return "Baru - Bernilai Tinggi"
        if row["R"] >= 4:                   return "Baru"
        if row["R"] <= 2 and row["M"] >= 4: return "Hampir Hilang - Bernilai Tinggi"
        if row["R"] <= 2:                   return "Hilang"
        return "Biasa"

    rfm["segmen"] = rfm.apply(segment, axis=1)
    return rfm


try:
    orders_all, items_all = load_data()
except FileNotFoundError:
    st.error("File data tidak ditemukan. Pastikan folder `data/` berisi `orders_main.csv` dan `items_main.csv` "
             "(dihasilkan oleh notebook `Proyek_Analisis_Data.ipynb`).")
    st.stop()

# Sidebar (filter)
st.sidebar.header("Filter Dashboard")

min_date = orders_all["order_purchase_timestamp"].min().date()
max_date = orders_all["order_purchase_timestamp"].max().date()
date_range = st.sidebar.date_input(
    "Rentang Waktu Pembelian",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Pilih **tanggal akhir** pada filter di sidebar untuk melanjutkan.")
    st.stop()
start_date, end_date = (pd.Timestamp(d) for d in date_range)
end_exclusive = end_date + pd.Timedelta(days=1)

all_states = sorted(orders_all["customer_state"].unique())
selected_states = st.sidebar.multiselect("Negara Bagian Pelanggan", options=all_states, default=all_states)
if not selected_states:
    st.warning("Pilih minimal satu negara bagian pada filter di sidebar.")
    st.stop()

st.sidebar.caption("Filter berlaku untuk seluruh grafik dan ringkasan angka di halaman ini, kecuali bagian Kesimpulan.")


def apply_filter(df):
    return df[(df["order_purchase_timestamp"] >= start_date)
              & (df["order_purchase_timestamp"] < end_exclusive)
              & (df["customer_state"].isin(selected_states))].copy()


orders_f = apply_filter(orders_all)
items_f = apply_filter(items_all)

if orders_f.empty:
    st.warning("Tidak ada data pada kombinasi filter ini. Coba perluas rentang waktu atau negara bagian.")
    st.stop()

# Header & KPI
st.title("E-Commerce Analytics Dashboard")
st.markdown(
    f"Analisis penjualan marketplace e-commerce Brasil · periode terpilih: "
    f"**{start_date:%d %b %Y}** – **{end_date:%d %b %Y}** · **{fmt(len(orders_f))} pesanan** · "
    f"**{len(selected_states)}** negara bagian"
)

reviewed = orders_f.dropna(subset=["review_score"])
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Pendapatan", fmt_rp(orders_f["revenue"].sum()), help="Total harga produk (tanpa ongkir) dari pesanan delivered.")
k2.metric("Total Pesanan", fmt(len(orders_f)))
k3.metric("Rata-rata Nilai Pesanan", f"R$ {orders_f['revenue'].mean():,.0f}".replace(",", "."))
k4.metric("Pesanan Terlambat", pct(orders_f["late"].mean() * 100), help="Tiba setelah tanggal estimasi pengiriman.")
k5.metric("Skor Ulasan Rata-rata", f"{reviewed['review_score'].mean():.2f}".replace(".", ",") if len(reviewed) else "–", help="Skala 1-5.")

st.divider()

# 1. Kategori produk
st.header("1. Pendapatan per Kategori Produk")
st.caption("Pertanyaan: kategori apa yang menyumbang pendapatan terbesar dan terkecil, dan seberapa terkonsentrasi pendapatannya?")

cat = items_f.groupby("category").agg(
    Pendapatan=("price", "sum"), Pesanan=("order_id", "nunique"), Harga_rata_rata=("price", "mean"),
).reset_index().rename(columns={"category": "Kategori"})
cat["Porsi"] = cat["Pendapatan"] / cat["Pendapatan"].sum() * 100

c_left, c_right = st.columns([1, 1])
metric_choice = c_left.radio("Urutkan berdasarkan", ["Pendapatan", "Pesanan"], horizontal=True)
if len(cat) > 5:
    max_n = min(20, len(cat))
    top_n = c_right.slider("Jumlah kategori teratas", min_value=5, max_value=max_n, value=min(10, max_n))
else:
    top_n = len(cat)

tab_a, tab_b, tab_c = st.tabs(["Kategori Teratas", "Kurva Pareto", "Kategori Terendah"])
with tab_a:
    top = cat.sort_values(metric_choice, ascending=False).head(top_n).iloc[::-1]
    fig = px.bar(
        top, x=metric_choice, y="Kategori", orientation="h", color_discrete_sequence=[BLUE],
        text=[f"{fmt_rp(v)} ({p:.1f}%)" if metric_choice == "Pendapatan" else fmt(v)
              for v, p in zip(top[metric_choice], top["Porsi"])],
        hover_data={"Pesanan": ":,", "Harga_rata_rata": ":.0f"},
        labels={"Pendapatan": "Pendapatan (R$)", "Pesanan": "Jumlah pesanan", "Harga_rata_rata": "Harga rata-rata (R$)"},
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(margin=dict(t=20, b=10, r=120), height=max(320, 34 * len(top) + 80))
    st.plotly_chart(fig)
with tab_b:
    par = cat.sort_values("Pendapatan", ascending=False).reset_index(drop=True)
    par["Kumulatif"] = par["Porsi"].cumsum()
    par["No"] = par.index + 1
    n80 = int((par["Kumulatif"] < 80).sum() + 1)
    fig = px.line(par, x="No", y="Kumulatif", markers=False, color_discrete_sequence=[ORANGE],
                  hover_data={"Kategori": True, "No": False},
                  labels={"No": "Jumlah kategori (urut dari pendapatan terbesar)", "Kumulatif": "Porsi kumulatif pendapatan (%)"})
    fig.add_hline(y=80, line_dash="dash", line_color="gray")
    fig.add_vline(x=n80, line_dash="dash", line_color="gray")
    fig.update_yaxes(range=[0, 105])
    fig.update_layout(margin=dict(t=20, b=10))
    st.plotly_chart(fig)
with tab_c:
    bottom = cat.sort_values("Pendapatan").head(10)
    st.dataframe(
        bottom.assign(Pendapatan=bottom["Pendapatan"].round(0), Harga_rata_rata=bottom["Harga_rata_rata"].round(0))
        [["Kategori", "Pendapatan", "Pesanan", "Harga_rata_rata"]]
        .rename(columns={"Harga_rata_rata": "Harga rata-rata"}),
        hide_index=True,
    )

ranked = cat.sort_values("Pendapatan", ascending=False).reset_index(drop=True)
ranked["Kumulatif"] = ranked["Porsi"].cumsum()
n80_all = int((ranked["Kumulatif"] < 80).sum() + 1)
most_orders = cat.loc[cat["Pesanan"].idxmax()]
st.info(
    f"**Insight:** **{ranked.loc[0, 'Kategori']}** menghasilkan pendapatan tertinggi ({fmt_rp(ranked.loc[0, 'Pendapatan'])}; "
    f"{pct(ranked.loc[0, 'Porsi'])}). Dalam periode ini, **{min(10, len(ranked))} kategori teratas** menyumbang "
    f"**{pct(ranked['Porsi'].head(10).sum())}** pendapatan dan **{n80_all} dari {len(ranked)} kategori** sudah mencapai 80%. "
    f"Kategori dengan pesanan terbanyak adalah **{most_orders['Kategori']}** ({fmt(most_orders['Pesanan'])} pesanan)."
)

st.divider()

# 2. Tren bulanan
st.header("2. Tren Pesanan dan Pendapatan Bulanan")
st.caption("Pertanyaan: bagaimana tren pesanan dan pendapatan bulanan, kapan puncaknya, dan berapa pertumbuhannya?")

monthly = orders_f.groupby("purchase_month").agg(Pesanan=("order_id", "nunique"), Pendapatan=("revenue", "sum")).reset_index()
monthly["Nilai rata-rata"] = monthly["Pendapatan"] / monthly["Pesanan"]
monthly = monthly.rename(columns={"purchase_month": "Bulan"})

t1, t2, t3 = st.tabs(["Jumlah Pesanan", "Pendapatan", "Nilai Rata-rata per Pesanan"])
with t1:
    fig = px.line(monthly, x="Bulan", y="Pesanan", markers=True, color_discrete_sequence=[BLUE])
    fig.update_layout(margin=dict(t=20, b=10))
    st.plotly_chart(fig)
with t2:
    fig = px.bar(monthly, x="Bulan", y="Pendapatan", color_discrete_sequence=[GREEN], labels={"Pendapatan": "Pendapatan (R$)"})
    fig.update_layout(margin=dict(t=20, b=10))
    st.plotly_chart(fig)
with t3:
    fig = px.line(monthly, x="Bulan", y="Nilai rata-rata", markers=True, color_discrete_sequence=[ORANGE],
                  labels={"Nilai rata-rata": "Rata-rata nilai pesanan (R$)"})
    fig.update_layout(margin=dict(t=20, b=10))
    st.plotly_chart(fig)

peak = monthly.loc[monthly["Pesanan"].idxmax()]
daily = orders_f.groupby(orders_f["order_purchase_timestamp"].dt.date).size()
peak_day = daily.idxmax()
extra = ""
if len(monthly) >= 2:
    prev = monthly[monthly["Bulan"] < peak["Bulan"]]
    if not prev.empty:
        g = peak["Pesanan"] / prev.iloc[-1]["Pesanan"] - 1
        extra = f" Naik **{g * 100:+.0f}%** dibanding bulan sebelumnya."
st.info(
    f"**Insight:** puncak pesanan pada **{peak['Bulan']:%B %Y}** dengan **{fmt(peak['Pesanan'])} pesanan** "
    f"({fmt_rp(peak['Pendapatan'])}).{extra} Hari tersibuk: **{peak_day:%d %b %Y}** ({fmt(daily.max())} pesanan). "
    f"Rata-rata nilai pesanan pada periode ini R$ {fmt(orders_f['revenue'].mean())}."
)
st.caption("Catatan: data 2016 sangat sedikit dan data berhenti pada Agustus 2018, sehingga bulan-bulan di tepi periode tidak lengkap.")

st.divider()

# 3. Keterlambatan & ulasan
st.header("3. Keterlambatan Pengiriman dan Skor Ulasan")
st.caption("Pertanyaan: apakah keterlambatan pengiriman menurunkan skor ulasan, dan di mana waktu pengiriman paling lama?")

col_a, col_b = st.columns(2)
with col_a:
    bucket = reviewed.groupby("delay_bucket", observed=True).agg(
        Skor=("review_score", "mean"), Pesanan=("review_score", "size"),
        Skor_rendah=("review_score", lambda s: (s <= 2).mean() * 100),
    ).reset_index().rename(columns={"delay_bucket": "Kelompok"})
    bucket["Kelompok"] = bucket["Kelompok"].astype(str)
    fig = px.bar(
        bucket, x="Kelompok", y="Skor", color="Kelompok", color_discrete_map=DELAY_COLORS,
        text=bucket["Skor"].round(2), category_orders={"Kelompok": DELAY_ORDER},
        hover_data={"Pesanan": ":,", "Skor_rendah": ":.1f"},
        labels={"Skor": "Skor ulasan rata-rata (1-5)", "Skor_rendah": "% skor 1-2"},
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(showlegend=False, margin=dict(t=30, b=10), yaxis_range=[0, 5.3], xaxis_title=None,
                      title="Skor ulasan berdasarkan keterlambatan")
    st.plotly_chart(fig)
with col_b:
    min_orders = st.slider("Minimal pesanan per negara bagian", 50, 1000, 300, step=50,
                           help="Negara bagian dengan pesanan sedikit disembunyikan agar rata-rata tidak menyesatkan.")
    state = orders_f.groupby("customer_state").agg(
        Pesanan=("order_id", "size"), Hari_kirim=("delivery_days", "mean"), Persen_terlambat=("late", lambda s: s.mean() * 100),
    ).reset_index().rename(columns={"customer_state": "Negara bagian"})
    state = state[state["Pesanan"] >= min_orders].sort_values("Hari_kirim")
    if state.empty:
        st.warning("Tidak ada negara bagian yang memenuhi batas minimal pesanan pada filter ini.")
    else:
        nat_mean = orders_f["delivery_days"].mean()
        state["Warna"] = np.where(state["Hari_kirim"] > nat_mean, "Di atas rata-rata", "Di bawah rata-rata")
        fig = px.bar(
            state, x="Hari_kirim", y="Negara bagian", orientation="h", color="Warna",
            color_discrete_map={"Di atas rata-rata": "#E45756", "Di bawah rata-rata": BLUE},
            hover_data={"Pesanan": ":,", "Persen_terlambat": ":.1f", "Warna": False},
            labels={"Hari_kirim": "Rata-rata waktu pengiriman (hari)", "Persen_terlambat": "% terlambat"},
            category_orders={"Negara bagian": state["Negara bagian"].tolist()},
        )
        fig.add_vline(x=nat_mean, line_dash="dash", line_color="gray")
        fig.update_layout(margin=dict(t=30, b=10), legend_title_text="", title="Waktu pengiriman per negara bagian",
                          height=max(360, 24 * len(state) + 120))
        st.plotly_chart(fig)

on_time = reviewed[reviewed["late"] == 0]["review_score"]
late = reviewed[reviewed["late"] == 1]["review_score"]
text = f"**Insight:** pesanan terlambat sebesar **{pct(orders_f['late'].mean() * 100)}**. "
if len(on_time) and len(late):
    text += (f"Skor rata-rata **{dec(on_time.mean())}** untuk pesanan tepat waktu vs **{dec(late.mean())}** untuk yang terlambat; "
             f"skor rendah (1–2) muncul pada **{pct((on_time <= 2).mean() * 100)}** vs **{pct((late <= 2).mean() * 100)}** ulasan. ")
if not state.empty:
    slow, fast = state.iloc[-1], state.iloc[0]
    text += (f"Pengiriman tercepat ke **{fast['Negara bagian']}** ({dec(fast['Hari_kirim'], 1)} hari) dan terlama ke "
             f"**{slow['Negara bagian']}** ({dec(slow['Hari_kirim'], 1)} hari).")
st.info(text)

st.divider()

# 4. RFM
st.header("4. Segmentasi Pelanggan (RFM)")
st.caption("Analisis lanjutan: pelanggan dikelompokkan berdasarkan Recency (kapan terakhir beli), Frequency (berapa kali beli), dan Monetary (total belanja).")

if orders_f["customer_unique_id"].nunique() < 50:
    st.warning("Pelanggan pada filter ini terlalu sedikit untuk segmentasi RFM. Perluas rentang waktu atau negara bagian.")
else:
    rfm = compute_rfm(orders_f, ref_date=orders_f["order_purchase_timestamp"].max().normalize() + pd.Timedelta(days=1))
    seg = rfm.groupby("segmen").agg(
        Pelanggan=("segmen", "size"), Recency=("recency", "mean"), Monetary=("monetary", "mean"), Total=("monetary", "sum"),
    ).reset_index().rename(columns={"segmen": "Segmen"})
    seg["Persen pelanggan"] = seg["Pelanggan"] / seg["Pelanggan"].sum() * 100
    seg["Persen pendapatan"] = seg["Total"] / seg["Total"].sum() * 100
    seg["Segmen"] = pd.Categorical(seg["Segmen"], categories=SEGMENT_ORDER, ordered=True)
    seg = seg.sort_values("Persen pendapatan", ascending=False)

    r1, r2 = st.columns([3, 2])
    with r1:
        melt = seg.melt(id_vars="Segmen", value_vars=["Persen pelanggan", "Persen pendapatan"], var_name="Ukuran", value_name="Persen")
        melt["Segmen"] = melt["Segmen"].astype(str)
        fig = px.bar(
            melt, x="Persen", y="Segmen", color="Ukuran", orientation="h", barmode="group",
            color_discrete_map={"Persen pelanggan": "#9ecae1", "Persen pendapatan": "#08519c"},
            text=melt["Persen"].round(1).astype(str) + "%",
            category_orders={"Segmen": seg["Segmen"].astype(str).tolist()[::-1]},
            labels={"Persen": "Persentase (%)"},
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(margin=dict(t=20, b=10, r=40), legend_title_text="", height=480,
                          legend=dict(orientation="h", y=1.08, x=0))
        st.plotly_chart(fig)
    with r2:
        st.markdown("**Karakteristik tiap segmen**")
        st.dataframe(
            seg.assign(Segmen=seg["Segmen"].astype(str), Recency=seg["Recency"].round(0), Monetary=seg["Monetary"].round(0),
                       **{"Persen pelanggan": seg["Persen pelanggan"].round(1), "Persen pendapatan": seg["Persen pendapatan"].round(1)})
            [["Segmen", "Pelanggan", "Recency", "Monetary", "Persen pelanggan", "Persen pendapatan"]]
            .rename(columns={"Recency": "Recency (hari)", "Monetary": "Rata-rata belanja (R$)"}),
            hide_index=True,
        )

    repeat = (rfm["frequency"] > 1).mean() * 100
    top_seg = seg.iloc[0]
    st.info(
        f"**Insight:** dari **{fmt(len(rfm))} pelanggan unik**, hanya **{pct(repeat)}** yang membeli lebih dari sekali. "
        f"Segmen **{top_seg['Segmen']}** menyumbang pendapatan terbesar ({pct(top_seg['Persen pendapatan'])} dari {pct(top_seg['Persen pelanggan'])} pelanggan). "
        "Recency dihitung relatif terhadap pembelian terakhir pada periode terpilih."
    )

st.divider()

# Kesimpulan (selalu memakai seluruh data agar konsisten dengan notebook)
st.header("Kesimpulan & Rekomendasi")
st.caption("Dihitung dari seluruh data (tidak terpengaruh filter).")

all_cat = items_all.groupby("category")["price"].sum().sort_values(ascending=False)
all_share = all_cat / all_cat.sum() * 100
n80_total = int((all_share.cumsum() < 80).sum() + 1)
all_month = orders_all.groupby("purchase_month")["order_id"].nunique()
jan_aug = orders_all[(orders_all["order_purchase_timestamp"].dt.month <= 8) & (orders_all["year"].isin([2017, 2018]))]
yoy = jan_aug.groupby("year").agg(pesanan=("order_id", "nunique"), pendapatan=("revenue", "sum"))
all_rev = orders_all.dropna(subset=["review_score"])
all_ontime, all_late = all_rev[all_rev["late"] == 0]["review_score"], all_rev[all_rev["late"] == 1]["review_score"]
all_state = orders_all.groupby("customer_state").agg(n=("order_id", "size"), d=("delivery_days", "mean"))
all_state = all_state[all_state["n"] >= 300].sort_values("d")
rfm_all = compute_rfm(orders_all, orders_all["order_purchase_timestamp"].max().normalize() + pd.Timedelta(days=1))

st.markdown(
    f"""
**Kesimpulan**
1. **Pendapatan terkonsentrasi:** **{all_cat.index[0]}** tertinggi ({fmt_rp(all_cat.iloc[0])}; {pct(all_share.iloc[0])}), diikuti
   {all_cat.index[1]} dan {all_cat.index[2]}. **10 kategori teratas = {pct(all_share.head(10).sum())}** pendapatan dan
   **{n80_total} dari {len(all_cat)} kategori** mencapai 80%.
2. **Pertumbuhan pesat:** pesanan memuncak pada **{all_month.idxmax():%B %Y}** ({fmt(all_month.max())} pesanan). Pada Januari–Agustus,
   pesanan tumbuh **{(yoy.loc[2018, 'pesanan'] / yoy.loc[2017, 'pesanan'] - 1) * 100:+.1f}%** dan pendapatan **{(yoy.loc[2018, 'pendapatan'] / yoy.loc[2017, 'pendapatan'] - 1) * 100:+.1f}%** (2017 → 2018)
   dengan nilai rata-rata pesanan stabil, sehingga pertumbuhan berasal dari volume pesanan.
3. **Keterlambatan menekan kepuasan:** skor rata-rata **{dec(all_ontime.mean())}** (tepat waktu) vs **{dec(all_late.mean())}** (terlambat).
   Pengiriman ke **{all_state.index[0]}** rata-rata {dec(all_state['d'].iloc[0], 1)} hari, sedangkan ke **{all_state.index[-1]}** {dec(all_state['d'].iloc[-1], 1)} hari.
4. **Retensi rendah:** hanya **{pct((rfm_all['frequency'] > 1).mean() * 100)}** pelanggan yang membeli lebih dari sekali.

**Rekomendasi**
- **Stok & promosi:** prioritaskan stok dan kampanye pada kategori teratas, dan siapkan kapasitas logistik sebelum momen puncak seperti Black Friday.
- **Logistik:** buat estimasi pengiriman yang realistis untuk wilayah utara dan timur laut; keterlambatan lebih dari 3 hari menurunkan skor ulasan drastis.
- **Retensi:** tawarkan promo pembelian lanjutan kepada segmen *Baru - Bernilai Tinggi* dan kampanye *win-back* untuk *Hampir Hilang - Bernilai Tinggi*.
- **Portofolio:** tinjau kategori berkontribusi sangat kecil (pertahankan, gabungkan, atau promosikan).
"""
)

st.caption(
    "Sumber data: Brazilian E-Commerce Public Dataset (Olist) · "
    "Proyek kelas Belajar Fundamental Analisis Data — Coding Camp powered by DBS Foundation x Dicoding · "
    "© 2026 Christian Imanuel Admojo"
)
