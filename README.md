# Chatbot Karar Ağacı: Dört Gezinmenin İteratif ve Özyinelemeli Analizi

**BLM203 – Veri Yapıları ve Algoritma Analizi · Bireysel Ödev BLM203-31**
Tamer Yılmaz · 241041097 · Bilgisayar Mühendisliği, 2. şube

Bir bankanın müşteri hizmetleri chatbot'u, evet/hayır sorularından oluşan ikili bir karar ağacı kullanır. Bu proje ağacı dört gezinmeyle yönetir ve her birini hem özyinelemeli hem iteratif yazar:

| İhtiyaç | Gezinme | Neden bu gezinme? |
|---|---|---|
| Ağacı dışa aktarma | **Preorder** | Ebeveyn her zaman çocuklarından önce yazılır, bu yüzden dosya tek geçişte geri yüklenebilir. |
| Sıralı raporlama | **Inorder** | Düğüm kodları "hayır dalı < soru < evet dalı" kuralıyla verilir. Inorder, ek bir sıralama yapmadan O(n) zamanda koda göre sıralı rapor üretir. |
| Güvenli silme | **Postorder** | Bir düğüm, iki çocuğu silinmeden silinmez; yetim (sahipsiz) alt ağaç kalmaz. |
| Menü seviyelerini listeleme | **Level order** | Kökten kaç adımda hangi sorulara ulaşıldığını seviye seviye verir. |

## Problem

Karar ağaçları zamanla büyür. Bazı dallar, uzun ve tek yönlü soru zincirlerine dönüşür ("Hayır" → yeni soru → "Hayır" → yeni soru …). Özyinelemeli bir gezinme, her seviye için bir çağrı çerçevesi açar. CPython'un varsayılan özyineleme sınırı 1000'dir. Bu yüzden 2000 düğümü aşan bir zincirde dışa aktarma, raporlama ve silme işlemleri **`RecursionError` ile çöker**. Proje bu riski ölçer ve iteratif (açık yığın/kuyruk kullanan) sürümlerin aynı sonucu çökmeden ürettiğini gösterir.

## Teknolojiler

- Python 3.10+ (geliştirme ve testler: Python 3.13)
- Flask: web arayüzü
- pytest: testler
- matplotlib: deney grafikleri
- Graphviz: mimari diyagramı (yalnızca `docs/mimari.dot` dosyasını yeniden çizmek için)

Yığın (`Stack`) ve kuyruk (`Queue`) yapıları kütüphane kullanılmadan sıfırdan yazılmıştır (`src/chatbot_tree/structures.py`).

## Proje yapısı

```
├── app.py                      # Flask web uygulaması
├── src/chatbot_tree/
│   ├── node.py                 # Düğüm: no = sol (Hayır), yes = sağ (Evet)
│   ├── structures.py           # Stack (dizi tabanlı), Queue (bağlı liste tabanlı)
│   ├── traversals.py           # 7 gezinme + ölçüm (ziyaret, maks. yığın/kuyruk, derinlik)
│   ├── tree.py                 # JSON yükleme/doğrulama, preorder içe aktarma, sentetik ağaçlar
│   └── operations.py           # Dışa aktar, sıralı rapor, güvenli silme, menü seviyeleri, sohbet
├── data/bank_chatbot.json      # Örnek banka chatbot ağacı (27 düğüm, sentetik)
├── tests/test_chatbot_tree.py  # 24 test (T-01 … T-19)
├── experiments/
│   ├── benchmark.py            # Süre / bellek / yardımcı yapı deneyleri
│   ├── plot.py                 # Grafik üretimi
│   └── results/                # summary.csv, raw_times.csv, environment.json, *.png
├── web/templates, web/static   # HTML şablonları ve CSS
└── docs/                       # Mimari diyagramı ve ekran görüntüleri
```

## Sistemin çalışma akışı

![Mimari](docs/mimari.png)

1. **Veri girişi:** Ağaç üç kaynaktan gelir. (a) Elle yazılmış iç içe JSON (`data/bank_chatbot.json`). (b) Web arayüzünden yüklenen preorder tablosu. (c) Deneyler için sentetik üretici (dengeli, sola çarpık, sağa çarpık, rastgele).
2. **Doğrulama (`tree.py`):** Yükleme tamamen iteratiftir, bu yüzden derin ağaçlar da güvenle okunur. Şu hatalar yakalanır:
   - tek dallı soru
   - boş metin
   - tekrarlanan kod
   - henüz tanımlanmamış ebeveyn
   - aynı dalın iki kez doldurulması
   - birden fazla kök
   - kod sırası bozukluğu
3. **Gezinmeler (`traversals.py`):** Yedi fonksiyon vardır. Her biri çıktı sırasını ve şu ölçümleri döndürür: ziyaret sayısı, yığının/kuyruğun ulaştığı en büyük boyut, özyineleme derinliği.
4. **İşlemler (`operations.py`):** Her gezinmenin uygulamadaki karşılığı bu dosyadadır. `run_safe` fonksiyonu, `RecursionError` hatasını yakalayıp kullanıcıya raporlar.
5. **Arayüz (`app.py`):** Dört sayfa vardır: Sohbet, Ağaç İşlemleri, Gezinme Laboratuvarı ve Deney Sonuçları.

## Algoritmaların görevi ve karmaşıklıkları

n = düğüm sayısı, h = yükseklik, w = en geniş seviyenin genişliği.

| Gezinme | Zaman | Yardımcı bellek | Not |
|---|---|---|---|
| Pre/In/Post – özyinelemeli | O(n) | O(h) çağrı yığını | h > ~1000 olunca `RecursionError` |
| Preorder – iteratif | O(n) | O(h) | Önce sağ çocuk, sonra sol çocuk yığına itilir |
| Inorder – iteratif | O(n) | O(h) | Sola git, yığından çıkar, sağa geç |
| Postorder – iteratif | O(n) | O(h) | Tek yığın + "son ziyaret edilen" işaretçisi (iki yığınlı sürüm O(n) bellek kullanırdı) |
| Level order | O(n) | O(w) | Bağlı liste kuyruğu; dengeli ağaçta w ≈ n/2 |

## Kurulum ve çalıştırma

```bash
git clone https://github.com/tamery0/veri-yapilari-odev.git
cd veri-yapilari-odev
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python app.py                          # web arayüzü → http://127.0.0.1:5000
python -m pytest -v                    # testler (24 test)
python experiments/benchmark.py        # tam deney (~6-7 dk); --quick ile hızlı deneme
python experiments/plot.py             # grafikleri yeniden üret
```

## Kullanım

- **Sohbet (`/`):** Evet/Hayır düğmeleriyle ağaçta kökten yaprağa ilerlenir. Her soru ve yanıtın yanında düğüm kodu görünür.
- **Ağaç İşlemleri (`/agac`):**
  - ağaç görünümü
  - preorder JSON dışa aktarma (iteratif veya özyinelemeli)
  - JSON içe aktarma (hatalı dosya anlaşılır bir mesajla reddedilir)
  - postorder ile dal silme (silinen dalın yerine "temsilciye aktar" yanıtı konur)
  - level order menü seviyeleri
  - inorder sıralı rapor
- **Gezinme Laboratuvarı (`/gezinmeler`):** Banka ağacı ya da istenen boyutta sentetik bir ağaç üzerinde yedi gezinme çalıştırılır. Süre, ziyaret sayısı ve maksimum yığın/kuyruk boyutu gösterilir. Özyinelemeli ve iteratif çıktıların aynı olup olmadığı kontrol edilir. Çöken sürümler "Çöktü" olarak işaretlenir.
- **Deney Sonuçları (`/deney`):** `experiments/results/summary.csv` tablosunu ve grafikleri gösterir.

## Örnek girdi ve çıktı

Girdi: örnek banka ağacı (27 düğüm, yükseklik 4).

```
Preorder  : 16 8 4 2 1 3 6 5 7 12 10 9 11 14 13 15 24 20 18 17 19 22 21 23 26 25 27
Inorder   : 1 2 3 … 27                      (kodlara göre sıralı rapor)
Postorder : 1 3 2 5 7 6 4 9 11 10 13 15 14 12 8 17 19 18 21 23 22 20 25 27 26 24 16
Level     : [16] [8 24] [4 12 20 26] [2 6 10 14 18 22 25 27] [1 3 5 7 9 11 13 15 17 19 21 23]
```

Girdi: sola çarpık sentetik ağaç, n = 5001 (yükseklik 2500).

```
Preorder/Inorder/Postorder (özyinelemeli) : Çöktü – RecursionError: Python özyineleme sınırı (1000) aşıldı
Preorder/Inorder/Postorder (iteratif)     : Tamam – 5001 düğüm, maks. yığın 2501
Level order                               : Tamam – 5001 düğüm, maks. kuyruk 3
```

Dışa aktarılan JSON'dan bir kesit (`preorder-v1`):

```json
{"format": "chatbot-tree/preorder-v1",
 "nodes": [
  {"code": 16, "text": "Sorununuz bir banka kartı veya kredi kartıyla mı ilgili?", "parent": null, "side": null},
  {"code": 8,  "text": "Hesabınızla ilgili bir işlem mi yapmak istiyorsunuz?",   "parent": 16,   "side": "no"},
  ...]}
```

## Ekran görüntüleri

| Sohbet | Gezinme laboratuvarı (çökme) |
|---|---|
| ![](docs/screenshots/01_sohbet.png) | ![](docs/screenshots/04_lab_cokme.png) |

| Ağaç işlemleri | Postorder ile dal silme |
|---|---|
| ![](docs/screenshots/02_agac_islemleri.png) | ![](docs/screenshots/05_dal_silme.png) |

## Deney özeti

Her koşul 1 ısınma ve 7 ölçümle çalıştırılmıştır; medyan değerler raporlanır. Ölçüm ortamı `experiments/results/environment.json` dosyasındadır.

- **Süre:** Tüm gezinmeler O(n) büyür (n 10 kat → süre yaklaşık 10 kat). Dengeli ağaçta (n = 100.001) özyinelemeli sürümler iteratiflerden %18–46 daha kısa sürer, çünkü iteratif sürümler `Stack` sınıfının metot çağrılarının bedelini öder. Bu fark asimptotik değil, sabit çarpan düzeyindedir.
- **Bellek:** n = 100.001 düğümde yardımcı yapının en büyük boyutu ağacın şekline göre çok değişir:
  - Dengeli ağaç: yığın tabanlı gezinmeler 17 elemanda kalır, level order kuyruğu ise 50.001 elemana çıkar.
  - Sola çarpık ağaç: tüm yığınlar 50.001 elemana çıkar, kuyruk 3'te kalır.
  - Sağa çarpık ağaç: iteratif preorder ve inorder yığını yalnızca 2 eleman tutar.
- **Çökme:** Çarpık ağaçlarda n ≥ 10.001 olunca üç özyinelemeli sürüm de varsayılan sınırda `RecursionError` verir.

![Yardımcı bellek](experiments/results/sekil_yardimci_bellek.png)

## Veri ve kaynaklar

Bütün veriler sentetiktir ve kişisel veri içermez. Banka ağacındaki sorular ve yanıtlar örnek amaçlı uydurulmuştur. Kaynaklar, rapordaki kaynakça bölümündedir. Proje geliştirilirken üretken yapay zekâ desteği alınmıştır.
