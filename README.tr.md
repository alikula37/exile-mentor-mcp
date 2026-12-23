<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="ExileMentor MCP simgesi">
</p>

<p align="center">
  <a href="README.md"><img alt="English README" src="https://img.shields.io/badge/English-README-2ea44f?style=for-the-badge"></a>
  <a href="README.tr.md"><img alt="Türkçe README" src="https://img.shields.io/badge/T%C3%BCrk%C3%A7e-README-cd3038?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="https://alikula37.github.io/exile-mentor-mcp/"><img alt="Etkileşimli demo" src="https://img.shields.io/badge/%F0%9F%8C%90%20Demo-Taray%C4%B1c%C4%B1da%20deneyin-e0aa4a?style=for-the-badge"></a>
  <a href="https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp"><img alt="Glama MCP sunucu kalite puanı" src="https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp/badges/card.svg" height="56"></a>
  <a href="https://alikula37.github.io/exile-mentor-mcp/"><b>İki dilli sayfa — tek tıkla English / Türkçe geçişi, tarayıcıda demo ve etkileşimli skor çubukları</b></a>
</p>

<h1 align="center">ExileMentor MCP</h1>

<p align="center"><b>Yapay zekâ uygulaman artık bir Path of Exile 2 mentoru.</b><br>
Eşya yapıştır. Boss sor. Kaynaklı yanıt al — Claude Desktop veya Cursor içinde (MCP), terminalde (CLI) ya da kendi yerel web sayfasında.<br>
Tek PyPI paketi · 13 MCP aracı · tek doğrulanmış çevrimdışı veri paketi · Türkçe + İngilizce · API anahtarı yok.</p>

> Bu dosya `README.md` dosyasının Türkçe çevirisidir. Teknik terimler ilk geçtiği yerde sade Türkçesiyle birlikte verilmiştir; komutlar, dosya yolları ve model adları orijinal diliyle bırakılmıştır. Çelişki durumunda İngilizce sürüm ve depodaki kod esas alınır.

> Bağımsız bir topluluk projesidir. Bu ürün Grinding Gear Games ile hiçbir şekilde ilişkili değildir ve onun tarafından onaylanmamıştır. Path of Exile ve Path of Exile 2, Grinding Gear Games Limited'in ticari markalarıdır.

## Tarayıcı demosunu deneyin (kurulum yok)

[**Etkileşimli sayfayı açın →**](https://alikula37.github.io/exile-mentor-mcp/) — tek tıkla English / Türkçe geçişi. Eşya Tezgâhı ve Boss seçici bir tarayıcı demosudur, MCP sunucusu değildir; gerçek 13 araçlı MCP sunucusu aşağıdaki kurulumu ister.

- **Tek “Dene” kutusu (tarayıcı demosu):** eşya tezgâhı ve boss seçici, tarayıcınızda dört örnek eşya ve altı boss kaydı üzerinde çalışan küçük bir JavaScript kopyasıdır; 13 araç kataloğu yanlarında durur. Denemek istediğinizde açın; ilk ekran metin ağırlıklı kalır: başlık üstte tam genişlikte, 85.4% skor kartı yanında.
- **Eşya Tezgâhı — gerçekten etkileşimli:** dört gerçek pano eşyasından birini seçin, herhangi bir sayıyı değiştirin ya da **Düşük roll / Kusursuz roll** düğmesine basın. Eşleşen her mod, tier, roll aralığı ve çevrimdışı değer puanı anında yeniden hesaplanır (sayfa içinde küçük bir motorla `explain_item` + `evaluate_merchant_value` — sunucu yok, API anahtarı yok, yapay zekâ modeli yok). Varsayılan Altın Yüzük'te *Düşük roll* puanı 97'den 30'a düşürür ve T1 Can'ı T8'e çevirir.
- **Boss seçici:** altı gerçek boss kaydı arasında geçiş yapın; hasar türleri, dirençler, aşamalar, kaynaklı wiki pasajları ve açık "veride yok" alanlarını görün.
- **Tam skor tablosu:** hero'da tek manşet skor, aşağıda Hit@5 / MRR / nDCG@5 geçişli tüm test edilen kurulumlar — ve derin kanıt, gelişim ve yöntem katlanır bölümlerde.
- **Glama:** listeleme footer'da bağlantılı; Glama'nın kendi "tarayıcıda dene" sayfası sohbet botu değil, geçici bir geliştirici test sayfasıdır (ham araç çıktısı).

### İlk yanıtına üç komut

```powershell
pipx install exile-mentor-mcp   # 1 · PyPI paketini kur (Python 3.11+)
exile-mentor setup              # 2 · çevrimdışı veri paketini indir ve doğrula (~19 MB)
exile-mentor mcp-config         # 3 · yazdırılan bloğu Claude Desktop / Cursor'a yapıştır
# yapay zekâ uygulaması yok mu?  exile-mentor ui   → http://127.0.0.1:8766/
```

## Skor tablosu (v0.6.0)

| Ne ölçülüyor? | Son skor | Nasıl ölçülüyor? |
| --- | --- | --- |
| **Arama — Holdout2 (zor test)** | **Hit@5 %85,4 · MRR 0,656 · nDCG@5 0,682** — varsayılan kombinasyon: Arctic v2 + Jina v2 | Ayarlamadan önce kilitlenen 48 zor, açık uçlu soru; 274 belge / 2.082 parçalı veri seti; 2026-12-23 |
| **Arama — Holdout2, Apache-2.0 alternatifi** | Hit@5 %85,4 · MRR 0,638 · nDCG@5 0,663 (Arctic v2 + GTE yeniden sıralayıcı) | aynı veri seti; ticari kullanımda Jina yerine bunu seçin |
| **Arama — Gold (geniş set)** | **Hit@5 %94,5 · MRR 0,887 · nDCG@5 0,880** (Arctic v2 + GTE; Arctic v2 + Jina v2: MRR 0,885, nDCG 0,880) | 201 soru: elle yazılmış 99 + şablondan 30 + açık uçlu 72; çoğu daha kolay olduğu için Holdout2'den yüksek |
| **Otomatik kontroller** | **%100** eşya bilgileri (26 vaka) · boss alanları birebir, değer F1 1.000 (55 boss × 4 alan) · bilmediğinde "verimde yok" diyebilme (kaçınma) 15/15 · her iddianın kaynağa bağlı olması (dayanak) 1.328/1.328 kontrol · Türkçe çıktı 55 × 9 kontrol | tekrarlanabilir `exile-mentor eval` çalıştırması |
| **Yapay zekâ hakemli yanıtlar (LLM-as-judge)** | DeepSeek yanıtları **%95,7** · Qwen yanıtları **%87,7** | v0.4.1: 301 soru × 2 yapay zekâ modeli, gerçek yerel MCP bağlantısı (stdio) üzerinden yanıt verdi, ayrı yapay zekâ hakemler puanladı; **v0.6.0'da yeniden ölçülmedi** |
| **Toplam proje puanı (kendi formülümüz)** | **%94,96** yalnızca kelime araması / **%95,18** kelime + anlam araması | v0.4.2 girdileri, **v0.6.0 için yeniden hesaplanmadı**; proje ağırlıkları (%45 oyun bilgisi, %35 tüm 201 soruda arama kalitesi, %20 kaynak/güven kontrolleri) — standart bir kıyas değil; bkz. [docs/evaluation.md](docs/evaluation.md) |

**Sayıları nasıl seçiyoruz:** Her arama değeri aynı 274 belge / 2.082 parçalı veri setinde (v0.6.0, 2026-12-23) ölçülür. Varsayılan modeller **Snowflake Arctic Embed v2.0** (Apache-2.0, 768 sayılık vektörler) ve **Jina Reranker v2**'dir (CC BY-NC 4.0, yalnızca ticari olmayan kullanım; bu proje ticari değildir). Apache-2.0 alternatifi **Arctic v2 + GTE** Hit@5'te aynı, Gold nDCG'de neredeyse eşittir; ticari kullanımda `EXILE_MENTOR_RERANKER_MODEL=gte-multilingual-reranker-base` ile geçin. Tüm cevap anahtarlarını proje yazdı, dış bir panel değil.

## Adım adım skor gelişimi

Her sürüm bir deneydir: başlangıç puanını kaydet, tek şeyi değiştir, alıştırma sorularında ayarla, kilitli zor testi bir kez puanla, ham sonuçları yayımla. Aksi belirtilmedikçe skorlar **Holdout2 Hit@5** değeridir ve iki mod yalnızca kelime araması ile kelime + anlam aramasıdır (hibrit).

| Adım | Değişiklik | Holdout2 yalnızca kelime | Holdout2 kelime + anlam | Diğer ölçülen etki |
| --- | --- | --- | --- | --- |
| **v0.4.1 — başlangıç** | İlk kilitli Holdout2 ölçümü (`c0d88d1`), 254 belge / 1.856 metin parçası | %66,7 · nDCG 0,448 | %58,3 · nDCG 0,393 | Toplam proje puanı ~%92,9 |
| **v0.4.2 — 2. ayar turu** | Yeni yapay zekâ modeli yok: sürüme/konuya göre daha sıkı filtreleme, yanlış sözlük eşleşmelerini önleme, sorguya en fazla 8 ilgili ek terim, 13 yeni kısa açıklama kartı (55→68), 430 terimli İngilizce–Türkçe sözlük | **%77,1** · nDCG 0,552 (**+10,4 puan**) | **%72,9** · nDCG 0,547 (**+14,6 puan**) | Toplam %94,96 / %95,18; eski 72 açık uçlu soruda %59,7→%77,8 kelime, %68,1→%79,2 hibrit |
| **v0.5.0 — yalnızca kelime araması** | 1.923 parçalı veri seti; kelime araması (FTS5/BM25) | %72,92 · nDCG 0,5427 | — | Gold 201: Hit@5 %89,55 · nDCG 0,8429 |
| **v0.5.0 — E5-small kelime + anlam (RRF)** | Anlam araması eklendi, yeniden sıralayıcı yok | — | %75,00 · nDCG 0,5665 | Gold: %92,04 · nDCG 0,8541 |
| **v0.5.0 — E5-small + GTE yeniden sıralayıcı** | İlk 25 aday üzerinde çevrimdışı yeniden sıralayıcı | — | %79,17 · nDCG 0,6393 | Gold **Hit@5 %95,02** · nDCG 0,8690 |
| **v0.5.0 — E5-small + Jina v2 yeniden sıralayıcı** | Aynı yer, Jina Reranker v2 (CC BY-NC 4.0) | — | %77,08 · nDCG 0,6465 | Gold %94,03 · **MRR 0,8799** · nDCG 0,8760 |
| **v0.5.0 — Arctic v2 + Jina v2 yeniden sıralayıcı** | Snowflake Arctic v2 (768 sayılık vektörler) + Jina v2 | — | %85,42 · MRR 0,6517 · nDCG 0,6815 | Gold %94,53 · nDCG 0,8766 |
| **v0.6.0 — yalnızca kelime araması** | Yenilenen 2026-12-22 anlık görüntüsü (274 belge / 2.082 parça); wiki tabloları → Markdown (dense'de), tablo satırları FTS5 dışında; sürüm/yıl self-query filtresi; çelişki kuralı | %77,08 · nDCG 0,5607 | — | Gold 201: Hit@5 %89,05 · nDCG 0,8417 |
| **v0.6.0 — Arctic v2 kelime + anlam (RRF)** | Varsayılan anlam modeli Arctic v2 (Apache-2.0), yeniden sıralayıcı yok | — | %81,25 · nDCG 0,6257 | Gold: %93,53 · nDCG 0,8712 |
| **v0.6.0 — Arctic v2 + GTE yeniden sıralayıcı** | Apache-2.0 alternatifi | — | %85,42 · MRR 0,6378 · nDCG 0,6632 | Gold Hit@5 %94,53 · MRR 0,8871 · nDCG 0,8802 |
| **v0.6.0 — Arctic v2 + Jina v2 yeniden sıralayıcı** | **Varsayılan kombinasyon** (Jina CC BY-NC 4.0; proje ticari değil) | — | **%85,42** · MRR **0,6562** · **nDCG 0,6816** | Gold %94,53 · MRR 0,8847 · nDCG 0,8801 |

> **Sayıları okurken:** Holdout2: v0.6.0 kurulumlarında doğru sayfa soruların **%77,1–85,4**'ünde ilk 5'te (en iyisi %85,4). Alıştırma setleri %100'e kadar ayarlandı; bu skorlar ezberi gösterir. Holdout2 ayarlamadan önce kilitlendi ve her değişiklik seti için bir kez puanlandı; v0.6.0 daha büyük bir veri seti kullandığı için kendi sürümü içinde karşılaştırın. Hibrit arama her zaman daha iyi değil: v0.6.0'da Arctic RRF yalnızca kelime aramasını geçiyor (%81,25'e karşı %77,08). Cevap anahtarlarını proje ekibi yazdı, bağımsız hakemler değil. Tam geçmiş: [docs/experiments/2026-12-17-open-ended-phase2.md](docs/experiments/2026-12-17-open-ended-phase2.md), [docs/experiments/2026-12-22-jina-v2-reranker.md](docs/experiments/2026-12-22-jina-v2-reranker.md), [docs/experiments/2026-12-22-tables-selfquery-prompt-ablation.md](docs/experiments/2026-12-22-tables-selfquery-prompt-ablation.md) ve [docs/experiments/2026-12-23-v1c-model-matrix.md](docs/experiments/2026-12-23-v1c-model-matrix.md).

### Nasıl geliştirip skorluyoruz?

1. **Test setlerini yazın** — zor test: ayarlamadan önce kilitlenen 48 zor, açık uçlu soru; geniş set: 201 soru (99 elle yazılmış, 30 şablon, 72 açık uçlu); yalnızca ayar için kullanılan iki alıştırma seti (36 + 60).
2. **Değişiklikten önce ölçün** — alıştırma setlerinde yalnızca kelime ve hibrit skorlarını, modeller değişmiyorsa 48 soruluk zor testteki puanı kaydedin.
3. **Tek değişiklik, alıştırmada ayar** — eş anlamlılar, kısa mekanik açıklamaları, soru yeniden yazımı, yeniden sıralayıcı veya yeni anlam araması modeli; her seferinde tek değişken. Ayar yalnızca alıştırma setlerini görür, kilitli testi asla.
4. **Kilitli testi bir kez çalıştırın, gerileme var mı bakın** — değişiklikten sonra Holdout2'yi bir kez puanlayın; kolay soru puanları, alıntılar, eşya/boss bilgileri, "verimde yok" yanıtları ve kaynak kontrolleri düşmemeli.
5. **Her sonucu yayımlayın** — her ölçüm ham JSON'u [`evals/results/`](evals/results) altına, tarihli raporu [`docs/experiments/`](docs/experiments) altına kaydeder; otomatik test sistemi (CI) başlangıç ölçümünü Linux'ta yeniden çalıştırır.

## Skor sözlüğü (sade dille)

- **Hit@5 (ilk 5'te doğru sayfa)** — doğru wiki sayfasının ilk 5 sonuçta göründüğü soruların oranı. Holdout2'de %85,4 = 48 sorunun 41'i.
- **MRR (doğru sayfanın sıra puanı)** — ilk doğru sayfanın 1. sıraya ne kadar yakın olduğu: 1,0 = her zaman ilk sırada; 0,65 ≈ genellikle 2. sıralarda.
- **nDCG@5 (sıralama kalitesi)** — ilk 5'in tamamının ne kadar iyi sıralandığını gösteren 0–1 arası puan: doğru sayfalar üstteyse 1'e yaklaşır; Hit@5'ten daha katıdır.
- **Holdout2 (zor test) ve Gold seti (geniş test)** — Holdout2, ayarlamadan önce kilitlenen 48 sorudur ve her değişiklikte bir kez puanlanır; Gold, çoğu daha kolay 201 proje yazımı sorudur ve gerilemeleri yakalamak için kullanılır. "Gold" yalnızca setin adıdır — kusursuz, insan onaylı bir altın standart değildir.
- **Kelime araması, hibrit arama, gömmeler, yeniden sıralayıcı, RRF** — kelime araması yazdığınız kelimeleri eşleştirir ve yapay zekâ modeli gerektirmez. Hibrit arama anlam aramasını (gömmeler: metni anlamca eşleştirmek için sayı listelerine çeviren model) ekler ve isteğe bağlı bir yeniden sıralayıcı (ilk 25 adayı yeniden sıralayan ikinci model) kullanabilir. RRF, iki sonuç listesini tek listede birleştiren formüldür.
- **Kaçınma ve dayanak** — tahmin etmek yerine "bu veri yok" diyebilmek ve her ifadeyi kaynak gösterilen bir sayfaya bağlamak. İkisi de otomatik kontrol edilir.
- **Yapay zekâ hakemli yanıtlar (LLM-as-judge)** — iki yapay zekâ modeli (DeepSeek, Qwen) 301 tipik soruyu yanıtladı, ayrı yapay zekâ hakemler yanıtları puanladı; %95,7 DeepSeek'in v0.4.1'deki başarı oranıdır (v0.6.0'da yeniden ölçülmedi). Toplam proje puanı, oyun bilgisi, arama kalitesi ve güven kontrollerinin projeye ait bileşimidir — sektör standardı değildir.
- **MCP ve MCP istemcisi; CLI; RAG** — MCP, yapay zekâ uygulamalarının (Claude Desktop, Cursor vb.) dış araçları çağırmasını sağlayan standarttır; "MCP istemcisi" zaten kullandığınız yapay zekâ uygulamasıdır ve konuşma yanıtını o yazar. CLI = komut satırı aracı. RAG = modelin hafızasına güvenmek yerine yanıtlamadan önce kaynaklarda arama yapmak.

## Güncel arama skorları (v0.6.0)

Bu sürümün çevrimdışı veri seti: **274 kaynak belge / 2.082 metin parçası ("chunk") / 141 boss kaydı** (205 wiki + 69 sözlük belgesi; wiki tabloları dense için Markdown'a çevrildi, FTS5 dışında tutuldu). Varsayılan anlam modeli **`snowflake-arctic-embed-m-v2.0`** (Apache-2.0, 768 sayılık vektörler), varsayılan yeniden sıralayıcı **`jina-reranker-v2-base-multilingual`** (CC BY-NC 4.0, ticari olmayan kullanım; bu proje ticari değil). Sütunlar: Hit@5 (ilk 5'te doğru sayfa) / MRR (doğru sayfanın sıra puanı) / nDCG@5 (sıralama kalitesi).

**Holdout2 — kilitli 48 görülmemiş soru**

| Kurulum | Hit@5 | MRR | nDCG@5 |
| --- | --- | --- | --- |
| Yalnızca kelime araması | 0,7708 | 0,5323 | 0,5607 |
| Arctic v2 kelime + anlam araması (RRF, yeniden sıralayıcı yok) | 0,8125 | 0,5951 | 0,6257 |
| Arctic v2 + GTE yeniden sıralayıcı (Apache-2.0 alternatifi) | 0,8542 | 0,6378 | 0,6632 |
| **Arctic v2 + Jina v2 yeniden sıralayıcı (varsayılan; CC BY-NC 4.0)** | **0,8542** | **0,6562** | **0,6816** |

**Gold seti — 201 geniş kapsamlı soru**

| Kurulum | Hit@5 | MRR | nDCG@5 |
| --- | --- | --- | --- |
| Yalnızca kelime araması | 0,8905 | 0,8532 | 0,8417 |
| Arctic v2 kelime + anlam araması (RRF, yeniden sıralayıcı yok) | 0,9353 | 0,8798 | 0,8712 |
| Arctic v2 + GTE yeniden sıralayıcı (Apache-2.0 alternatifi) | **0,9453** | **0,8871** | **0,8802** |
| **Arctic v2 + Jina v2 yeniden sıralayıcı (varsayılan; CC BY-NC 4.0)** | **0,9453** | 0,8847 | 0,8801 |

Ham sonuçlar: `evals/results/v0.6.0-{lexical,arctic-rrf,arctic-gte,arctic-jina}-{holdout2,gold}.json` ve kısmi Holdout2 satırları `v0.6.0-e5-{gte,jina}-holdout2.json` (v0.5.0 E5-small + yeniden sıralayıcı Gold sayıları tarihli raporlarda korunur). Yapay zekâ hakemli yanıt testi v0.6.0 için yeniden koşulmadı; son ölçüm v0.4.1'dir — DeepSeek %95,7, Qwen %87,7; aradaki 8,0 puanlık fark istatistiksel olarak anlamlıdır (p = 0,0007) ve gerçek yerel MCP bağlantısı üzerinden alınmıştır.

## Neler yapar?

Kanıt öncelikli, iki dilli (Türkçe / İngilizce) Path of Exile 2 eşya, boss ve mekanik rehberi. Oyundan kopyaladığınız bir eşyayı (`Ctrl+C`) yapıştırın; ExileMentor onu satır satır açıklar: eşyanın temel türünü (base) tanır, her modu oyun verisiyle tier, roll aralıkları ve **kaynak gösterilen kanıt pasajlarıyla** eşleştirir; bir boss veya karşılaşma hakkında sorun, yapılandırılmış wiki gerçeklerini kaynağın sürümü belirtilerek döndürür. Path of Exile 2 **1.0** (*Conquerors of Wraeclast*) için geliştirilmiştir; yeni ligler için verinin güncelliğini izleyen bir sistem içerir.

**Paketli veri:** 274 kaynak belge / 2.082 metin parçası / 141 boss kaydı · 4.459 Türkçe ad (eşya, para birimi, gem, unique) · 1.626 RePoE moduna hizalanmış 1.701 Türkçe mod/stat şablonu · 430 terimli İngilizce–Türkçe sözlük + 68 kısa açıklama kartı · RePoE `1.0.0.5.3`, poe2db `1.0.0C`, wiki anlık görüntüsü 2026-12-22 (210 ham wiki sayfası → 205 wiki belgesi).

### Ne sorabilirim?

| Yapıştırdığınız / sorduğunuz şey | Araç | Geri aldığınız |
| --- | --- | --- |
| Oyunda kopyalanan eşya (`Ctrl+C`, TR veya EN) | `explain_item` | Tier, roll aralığı, açıklama ve kanıt pasajlarıyla satır satır modlar |
| "Count Geonor'u nasıl yenerim? Dirençleri ne?" | `get_boss_guide` | Boss bilgileri + kaynaklı wiki pasajları; eksik alanlar tahmin edilmez, işaretlenir |
| "Kalkanım neden sadece hasar almayı bırakınca doluyor?" | `search_knowledge` | Sayfa, bölüm ve lisansla sıralanmış wiki/sözlük kanıtı |
| "Bu yüzük için trade'de hangi filtreleri aramalıyım?" | `generate_trade_query` | Stat kimliği, tier ve minimum değerle çevrimdışı filtreler (canlı fiyat yok) |
| "80 eşya seviyesinde Altın Yüzük'e hangi modlar gelebilir?" | `get_mod_pool` | O base için roll aralıkları ve gereken seviyelerle tier'lı mod havuzu |
| "Bu veri hangi yamadan?" | `get_data_status` | Veri seti sürümü, zaman damgaları, sayılar ve her katmanın tazeliği |

### MCP araçları (13)

| Araç | Neler yapar? |
| --- | --- |
| `explain_item` | İki dilli satır satır eşya açıklaması: base, base'e özel tier, roll aralıkları, açıklama kartları, profille eşleşmeler, bir satırın neden eşleşmediği, kanıt pasajları. İngilizce ve Türkçe pano eşyaları. |
| `get_boss_guide` | Boss/karşılaşma/act kaydı (hasar türleri, dirençler/zayıflıklar, yetenekler, fazlar, konumlar, hazırlık, düşüşler, sürüm notları) + kaynaklı pasajlar. Eksik alanlar asla tahmin edilmez. |
| `generate_trade_query` | Eşya metninden çevrimdışı Trade/Merchant filtreleri: `exact`, `upgrade` veya `similar` modu; stat kimlikleri, tier'lar, minimum değerler ve çıkarılan modlar. |
| `evaluate_merchant_value` | Base tier'ları, sinerji kuralları ve açık eklerden çevrimdışı Merchant sekmesi değer puanı (0–100); karar + craft ipucu. Canlı fiyat yok. |
| `suggest_crafting_path` | Açık prefix/suffix yuvaları ve spawn havuzlarından çevrimdışı craft yolu; Türkçe veya İngilizce `target_stat` çözer; olasılıkları yalnızca ağırlık varsa bildirir. |
| `compare_items` | İki eşya karşılaştırması: ortak modlarda değer/tier farkı, tekil satırlar, özellik farkları, açık silah fiziksel DPS. |
| `parse_item` | Ham pano metni → yapılandırılmış eşya, çözülmüş base, tier/aile büyüklüğü/roll aralıklarıyla mod eşleşmeleri ve satır eşleşmediğinde açık neden. |
| `search_game_data` | Base eşyalar, unique'ler, gem'ler, anahtar kelimeler, eşya sınıfları ve modlar üzerinde tam metin araması (SQLite FTS5); Türkçe sorgular doğrudan eşleşir ve sözlük + ad haritalarıyla genişler. |
| `search_knowledge` | Wiki mekanikleri, boss'lar ve sözlük üzerinde kelime araması (BM25) + anlam araması (gömmeler, RRF ile birleşik): en iyi eşleşen bölümü öne alır, soruyu eşanlamlı köprüsüyle normalleştirir, her pasaja sayfa başlığıyla başlık ekler ve isteğe bağlı yeniden sıralayıcıyla adayları yeniden sıralar; isteğe bağlı parçalar yoksa açıkça `lexical_only` (yalnızca kelime) moduna düşer. |
| `get_entry` | Kimlik, İngilizce veya Türkçe adla tek kayıt (base eşya, unique, gem, anahtar kelime, sınıf, mod, boss). Tahmin etmez: aday döndürür. |
| `get_mod_pool` | Bir base eşyaya hangi modların gelebileceğini üretim türüne göre tier, gereken seviye, roll aralıkları ve statlarla listeler; eşya seviyesi, üretim türü, `contains`, en fazla tier filtreleri. |
| `manage_build_profile` | Kendi build profillerinizi yerelde kaydeder (sınıf, yükseliş, seviye, ana beceri, öncelikler, etiketler; Türkçe veya İngilizce); diske yazan tek araçtır ve o da yalnızca sizin bilgisayarınızda. |
| `get_data_status` | Veri seti sürümü, zaman damgaları, satır sayıları, arama koleksiyonu durumu ve tüm statik katmanların tazelik özeti. |

Ayrıca MCP kaynakları (`exile-mentor://data/status`, `exile-mentor://glossary/tr-en`, `exile-mentor://knowledge/sources`) ve yapay zekâ uygulamanızın kısayol olarak sunabileceği hazır komut şablonları (`item-coach`, `compare-two-items`, `mechanic-tutor`, `boss-coach`). 12 araç yalnızca bilgi verir; `manage_build_profile` tek yerel yazıcıdır.

## Hızlı başlangıç

**Python 3.11+** gerekir; internet yalnızca ilk veri kurulumu için gerekir.

```powershell
pipx install exile-mentor-mcp    # ya da: pip install --user exile-mentor-mcp
exile-mentor setup               # veri paketini indirir ve doğrular; olmazsa oyun verisini kendi bilgisayarında hazırlar
exile-mentor mcp-config          # Claude Desktop, Cursor vb. için kopyala-yapıştır hazır ayar metni verir
exile-mentor ui                  # http://127.0.0.1:8766/ adresinde yerel web sayfası
exile-mentor doctor              # her şey çalışıyor mu kontrol eder, düzeltme ipuçları verir
```

`setup` önce GitHub Releases üzerindeki doğrulanmış veri paketini (oyun verisi + kelime araması metni) arar; yoksa RePoE JSON'u ve paketli wiki anlık görüntüsünden yerel derleme yapar. Yerel sayfa yalnızca kendi bilgisayarınızda (localhost) dinlenir ve eşya metnini asla ağa göndermez. Sunucunun kendi yapay zekâ modeli yoktur: kesin bilgiler, boss kayıtları, alıntılar ve yerelleştirilmiş özetler ExileMentor'dan gelir; konuşma yanıtını bağlandığınız yapay zekâ uygulaması yazar.

**Temel kurulum ve hibrit arama.** Temel kurulum yalnızca kelime eşleşmesiyle arar (SQLite FTS5 / BM25): yapay zekâ modeli indirmez, API anahtarı istemez, `mode="lexical_only"`. Hibrit arama anlam aramasını (ONNX gömmeleri), yerel vektör deposunu (LanceDB), sıralama birleştirmeyi (RRF) ve isteğe bağlı yeniden sıralayıcıyı `[rag]` ek kurulumuyla ekler (canlı sayfa bunu Hızlı başlangıcın altında her zaman açık bir Hibrit arama bandı olarak gösterir: akış diyagramı, skorlar, komutlar ve lisanslar):

```powershell
pip install "exile-mentor-mcp[rag]"        # ya da: pipx install "exile-mentor-mcp[rag]"
exile-mentor setup --with-embeddings       # doğrulanmış veri paketi + arama koleksiyonunu anlam vektörleriyle yeniden kurar
exile-mentor doctor                        # rag_extra: ok, knowledge: mode hybrid
exile-mentor eval --suite retrieval --retrieval-mode hybrid
```

Sade anlatımla `setup --with-embeddings` önce `[rag]` parçalarını kontrol eder (eksikse sıfır olmayan çıkış + kurulum ipucu), `exile_mentor.sqlite` dosyasını korur, uyumlu hibrit koleksiyonu yeniden kullanır, aksi halde `knowledge.sqlite` + `vectors/` dizinini yeniden kurar ve mevcut dizini değiştirmeden önce anlam modelini yükler. Manuel eşdeğeri: `exile-mentor build-knowledge --offline`; varsayılan `jina-reranker-v2-base-multilingual` yeniden sıralayıcısını önbelleğe almak için `--with-reranker` ekleyin (Apache-2.0 için `EXILE_MENTOR_RERANKER_MODEL` ile `gte`/`bge` seçin).

**Oyun güncellenince ne olur?** Veri paketi bir oyun sürümüne bağlı anlık görüntüdür (v0.6.0: RePoE `1.0.0.5.3`, wiki anlık görüntüsü 2026-12-22). Projenin **günlük GitHub Actions** işi (`.github/workflows/data-refresh.yml`, 04:17 UTC) RePoE, poe2db ve wiki'yi kontrol eder; bir katman eskimişse yeniler, testleri çalıştırır ve kontroller geçince birleşen bir pull request açar — sonraki sürüm yeni bir veri paketi yayımlar. Kurulu kopyanız geride kaldığında sizi uyarır: `exile-mentor refresh --check` (çevrimiçi upstream kontrolü), `doctor` ve MCP aracı `get_data_status` (tazelik/eskime), daha yeni veri paketi varsa `exile-mentor setup` (kurmak için `exile-mentor setup --force`). Bu arada sorgular çevrimdışı çalışmaya devam eder.

## Modeller ve lisanslar

| Model | Rol | Lisans (sade dille) |
| --- | --- | --- |
| `snowflake-arctic-embed-m-v2.0` | **varsayılan** anlam araması modeli, 768 sayılık vektörler (Apache-2.0) | Apache-2.0 — kaynak belirterek ücretsiz kullanılabilir |
| `multilingual-e5-small` (ayrıca `-base` / `-large`) | isteğe bağlı anlam araması modeli, 118 MB kompakt ONNX, 384 sayılık vektörler | MIT model / Apache-2.0 ONNX — kaynak belirterek ücretsiz kullanılabilir |
| `jina-reranker-v2-base-multilingual` | **varsayılan** isteğe bağlı yeniden sıralayıcı | **CC BY-NC 4.0 — yalnızca ticari olmayan kullanım, Jina AI atfı zorunlu** |
| `gte-multilingual-reranker-base` | isteğe bağlı Apache-2.0 yeniden sıralayıcı (ticari kullanım için önerilir) | Apache-2.0 — kaynak belirterek ücretsiz kullanılabilir |
| `bge-reranker-v2-m3` | isteğe bağlı Apache-2.0 yeniden sıralayıcı | Apache-2.0 — kaynak belirterek ücretsiz kullanılabilir |

Kutu açılışında hibrit arama `snowflake-arctic-embed-m-v2.0` + `jina-reranker-v2-base-multilingual` kullanır; başka model için `EXILE_MENTOR_EMBEDDING_MODEL` / `EXILE_MENTOR_RERANKER_MODEL` (veya `--model`) ayarlayın. Jina Reranker v2 **CC BY-NC 4.0 (yalnızca ticari olmayan kullanım; Jina AI atfı zorunlu, OSI onaylı açık kaynak değil)** lisanslıdır ve bu proje ticari olmadığı için varsayılandır; **ticari kurulumlar `EXILE_MENTOR_RERANKER_MODEL=gte-multilingual-reranker-base` veya `bge-reranker-v2-m3` kullanmalıdır** (ikisi de Apache-2.0) ve Jina v2'yi ticari amaçla kullanmak için Jina AI'dan ayrı lisans almalıdır. Sade lisans özeti: kod MIT (kaynak belirterek ücretsiz kullanım); PoE2 Wiki ve poe2db `/tr/` verileri CC BY-NC-SA 3.0 (ticari olmayan, aynı lisansla paylaşım, atıf, ayrı dosyalar); RePoE verisi oyundan çıkarılmıştır (GGG). Tam tablo: [NOTICE.md](NOTICE.md).

## Sınırlar ve notlar

- **Cevap anahtarlarını proje ekibi yazdı**, bağımsız insan hakemler değil; insan hakemi yok. Yapay zekâ hakemli yanıtlar, önceden puanlanmış örneklerle test edilmiş yapay zekâ hakemleri kullanır (v0.4.1, v0.6.0'da yeniden ölçülmedi).
- **Holdout2 hâlâ zor**: v0.6.0 kurulumlarında doğru sayfa soruların %77,1–85,4'ünde ilk 5'te; başlıca kaçışlar Türkçe günlük dil/senaryo soruları ve niş endgame sayfaları. Alıştırma setlerinde %100 yalnızca aşırı uyumu (ezberi) gösterir.
- **Hibrit arama her zaman daha iyi değil**: yeniden sıralayıcı olmadan Holdout2'de yalnızca kelime araması hibriti geçti (%77,1'e karşı %72,9); yeniden sıralayıcılar bunu değiştirir, ancak yalnızca kelime araması güvenli varsayılan olarak kalır.
- **Boss verisi wiki doğası gereği kısmi**: 138 kayıt; alan bazında kapsam raporlanır ve eksik alanlar açıktır (ör. 2026-12-19 anlık görüntüsünde hazırlık 3/138, fazlar 14/138). Wiki'nin bilgi kutuları sayfa metninden geride kalabilir; bu sürüm notu olarak gösterilir.
- **Türkçe kapsam boşlukları**: 4.451 ad (base 2.339, para birimi 271, gem 1.332, unique 509); DNT/eski/görev girdileri atlanır; 18 poe2db unique yalnızca harici eşleşmedir. 1.701 mod şablonu 1.626 RePoE moduna hizalanır; belirsiz girdiler atlanır, eşleşmeyen satırlar `no_template_match` bildirir.
- **Fiyat, DPS/EHP simülasyonu veya düşüş oranı yok**: trade/satıcı/craft yardımcıları eşya metni ve oyun verisindeki mod havuzlarına dayanan sabit kurallardır; tam hesaplar için Path of Building kullanın.
- **İlk çalıştırma internet ister**: veri paketi için (Python paketleri ~182 MB'lık temel veriyi içermez); hibrit arama Hugging Face'ten bir kerelik model indirmesi ister. Glama konteyneri yalnızca kelime aramasıyla gelir.

## Paylaş

[**X / Twitter**](https://twitter.com/intent/tweet?text=ExileMentor%20MCP%20%E2%80%94%20yapay%20zek%C3%A2%20uygulaman%20i%C3%A7in%20kaynakl%C4%B1%20Path%20of%20Exile%202%20yan%C4%B1tlar%C4%B1.%20Tek%20kurulum%2C%20tek%20do%C4%9Frulanm%C4%B1%C5%9F%20%C3%A7evrimd%C4%B1%C5%9F%C4%B1%20veri%20paketi%2C%2013%20MCP%20arac%C4%B1.&url=https%3A//alikula37.github.io/exile-mentor-mcp/%3Flang%3Dtr) · [**LinkedIn**](https://www.linkedin.com/sharing/share-offsite/?url=https%3A//alikula37.github.io/exile-mentor-mcp/%3Flang%3Dtr) · [**Reddit**](https://www.reddit.com/submit?url=https%3A//alikula37.github.io/exile-mentor-mcp/%3Flang%3Dtr&title=ExileMentor%20MCP%20%E2%80%94%20Yapay%20zek%C3%A2%20uygulaman%20art%C4%B1k%20bir%20Path%20of%20Exile%202%20mentoru) · [**Kopyala-yapıştır paylaşım metinleri ve sosyal önizleme kiti**](docs/sharing.md)

<a href="https://alikula37.github.io/exile-mentor-mcp/?lang=tr"><img src="assets/social-preview.png" alt="ExileMentor MCP — Yapay zekâ uygulaman artık bir Path of Exile 2 mentoru. Holdout2 Hit@5 %85,4; 274 belge, 2.082 pasaj, 141 boss." width="720"></a>

## Dokümanlar ve veri

- [docs/evaluation.md](docs/evaluation.md) — metodoloji, ölçüt tanımları, tam başlangıç geçmişi ve sınırlar
- [docs/experiments/](docs/experiments) — tarihli deney raporları (tarihsel, asla yeniden yazılmaz)
- [evals/results/](evals/results) — her ölçümün ham sonuçları (JSON); [evals/gold/](evals/gold) — referans soru setleri
- [docs/sharing.md](docs/sharing.md) — paylaşım kiti: sosyal önizleme kartı, hazır bağlantılar, kopyala-yapıştır metinler (EN/TR) ve GitHub sosyal önizleme adımı
- [docs/architecture.md](docs/architecture.md) · [docs/roadmap.md](docs/roadmap.md) · [docs/release.md](docs/release.md) · [docs/glama.md](docs/glama.md) · [CHANGELOG.md](CHANGELOG.md)
- [NOTICE.md](NOTICE.md) — veri ve model lisansları
- CI: `.github/workflows/ci.yml` (Python 3.11–3.13, `[rag]` işi, paket/veri doğrulaması; 246 test) · Pages: `.github/workflows/pages.yml` (bu iki dilli sayfa) · Sürüm: `.github/workflows/release.yml` (`v*` etiketlerinde PyPI Trusted Publishing) · Veri tazeliği: `.github/workflows/data-refresh.yml` (günlük kontrol + otomatik birleştirme PR'ı)

**v0.5.0** 2026-12-22'de PyPI/GitHub'da `exile-mentor-data-0.5.0.zip` (+ `.sha256`, 18.553.995 bayt) ile yayımlandı. **v0.6.0** 2026-12-23'te PyPI/GitHub'da yayımlandı (Release çalıştırması `51178136228`, CI `51178126720`, Pages `51178126780`): `exile-mentor-data-0.6.0.zip` (+ `.sha256`, 18.632.758 bayt, sha256 `6d367fc5…7dd2`). En yüksek skorlu kombinasyonu (varsayılan Arctic v2 + Jina v2, v1c tablo-duyarlı korpus, sürüm self-query, çelişki kuralı) içerir; Glama senkronizasyonu [docs/glama.md](docs/glama.md) içindeki manuel adımdır. Kod **MIT** lisanslıdır — bkz. [LICENSE](LICENSE).
