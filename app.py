import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
import time
import io
import warnings
from bs4 import BeautifulSoup

# REQUESTS YERİNE CLOUDSCRAPER KULLANIYORUZ
import cloudscraper

warnings.filterwarnings('ignore')


# ---------------------------------------------
# 1️⃣ GIDA VERİLERİNİ ÇEKME (CLOUDSCRAPER İLE)
# ---------------------------------------------
def fetch_gida_data_cloud(progress_bar, status_text):
    status_text.text("📦 Gıda verileri sunucudan isteniyor...")

    # Cloudscraper nesnesi oluştur (Browser gibi davranır)
    scraper = cloudscraper.create_scraper(
        browser={
            'browser': 'chrome',
            'platform': 'windows',
            'desktop': True
        }
    )

    gida = {
        "Taze Sebzeler": {
            "Carliston Biber": "https://www.onurmarket.com/biber-carliston-kg--8101",
            "Soğan": "https://www.onurmarket.com/sogan-kuru-dokme-kg--8102",
        },
        "Meyveler": {
            "Domates": "https://www.onurmarket.com/domates-kg--8126",
            # Diğer ürünleri buraya ekle...
        }
    }

    data_gida = []
    bugun_tarih = datetime.today().strftime('%Y-%m-%d')

    for kategori, urunler in gida.items():
        for urun_adi, url in urunler.items():
            try:
                status_text.text(f"🌐 Bağlanılıyor: {urun_adi}...")

                # Scraper ile istek atıyoruz (Requests yerine)
                response = scraper.get(url)

                # Debug için: Eğer hata varsa ekrana yazdıralım
                if response.status_code != 200:
                    print(f"HATA: {urun_adi} - Kod: {response.status_code}")
                    # Streamlit arayüzüne de hata kodu basılabilir (geçici debug)
                    # st.error(f"{urun_adi} çekilemedi. Hata Kodu: {response.status_code}")

                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, "html.parser")

                    # Ürün İsmi
                    urun_isim_tag = soup.select_one("div.ProductName h1")
                    urun_isim = urun_isim_tag.get_text(strip=True) if urun_isim_tag else urun_adi

                    # Fiyat
                    fiyat_tag = soup.select_one("span.spanFiyat")
                    if fiyat_tag:
                        fiyat_str = fiyat_tag.get_text(strip=True)
                        # Fiyat temizleme
                        fiyat_val = float(fiyat_str.replace('₺', '').replace('.', '').replace(',', '.').strip())
                    else:
                        fiyat_val = np.nan
                else:
                    # Site engellediyse veya sayfa yoksa
                    urun_isim = urun_adi
                    fiyat_val = np.nan

                data_gida.append({
                    "Kategori": kategori,
                    "Ürün İsmi": urun_isim,
                    f'Fiyat ({bugun_tarih})': fiyat_val
                })

                # Çok hızlı istek atarsan yine banlanırsın, minik bir bekleme koy
                time.sleep(1)

            except Exception as e:
                st.error(f"Sistem Hatası: {e}")
                data_gida.append({
                    "Kategori": kategori,
                    "Ürün İsmi": urun_adi,
                    f'Fiyat ({bugun_tarih})': np.nan
                })

    return pd.DataFrame(data_gida)


# ... Kodun geri kalanı aynı kalabilir (fetch_all_data_cloud vs.) ...


# --------------------------
# 2️⃣ TÜM KATEGORİLER (ORCHESTRATOR)
# --------------------------
def fetch_all_data_cloud():
    """Tüm verileri toplar"""

    progress_bar = st.progress(0)
    status_text = st.empty()
    all_dataframes = []
    bugun_tarih = datetime.today().strftime('%Y-%m-%d')

    # 1. GIDA (Canlı)
    df_gida = fetch_gida_data_cloud(progress_bar, status_text)
    all_dataframes.append(df_gida)
    progress_bar.progress(0.20)

    # 2. ALKOL & SİGARA (Statik)
    status_text.text("🍺 Alkol ve sigara verileri işleniyor...")
    data_sigara = {
        'Kategori': 'Sigara', 'Ürün İsmi': ['Marlboro Touch Blue', 'Parliament Aqua Blue Slims'],
        f'Fiyat ({bugun_tarih})': [100.00, 105.00]
    }
    df_alkol = pd.DataFrame(data_sigara)
    all_dataframes.append(df_alkol)
    progress_bar.progress(0.40)

    # 3. DİĞER KATEGORİLER (Örnek - Statik)
    status_text.text("🏠 Diğer veriler işleniyor...")
    # Demo amaçlı kısa tutulmuştur
    data_diger = [
        {"Kategori": "Ulaşım", "Ürün İsmi": "Metro Bileti", f'Fiyat ({bugun_tarih})': 20.00},
        {"Kategori": "Eğitim", "Ürün İsmi": "Defter", f'Fiyat ({bugun_tarih})': 45.00},
    ]
    all_dataframes.append(pd.DataFrame(data_diger))
    progress_bar.progress(1.0)

    status_text.text("✅ İşlem tamamlandı!")
    time.sleep(1)
    status_text.empty()

    return pd.concat(all_dataframes, ignore_index=True)


# --------------------------
# 3️⃣ ANA UYGULAMA
# --------------------------
st.title("📈 Enflasyon Sepeti (Bulut Versiyonu)")

with st.sidebar:
    st.info("Bu versiyon Streamlit Cloud üzerinde çalışacak şekilde optimize edilmiştir.")

if st.button("Verileri Güncelle", type="primary"):
    df_tufe = fetch_all_data_cloud()
    st.session_state.df_tufe = df_tufe

    if not df_tufe.empty:
        st.success("Veriler başarıyla çekildi.")
        st.dataframe(df_tufe, use_container_width=True)
    else:
        st.error("Veri alınamadı.")

# İndirme Butonu
if 'df_tufe' in st.session_state and not st.session_state.df_tufe.empty:
    def convert_df_to_excel(df):
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='TUFE')
        return output.getvalue()


    excel_data = convert_df_to_excel(st.session_state.df_tufe)
    st.download_button("📥 Excel İndir", data=excel_data, file_name="tufe_data.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")