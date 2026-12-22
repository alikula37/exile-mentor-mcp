<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="ExileMentor MCP simgesi">
</p>

<p align="center">
  <a href="README.md"><img alt="English README" src="https://img.shields.io/badge/English-README-2ea44f?style=for-the-badge"></a>
  <a href="README.tr.md"><img alt="Türkçe README" src="https://img.shields.io/badge/T%C3%BCrk%C3%A7e-README-cd3038?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="https://alikula37.github.io/exile-mentor-mcp/"><img alt="Canlı demo" src="https://img.shields.io/badge/%F0%9F%8C%90%20Canl%C4%B1%20demo-Taray%C4%B1c%C4%B1da%20a%C3%A7-e0aa4a?style=for-the-badge"></a>
  <a href="https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp"><img alt="Glama MCP sunucu kalite puanı" src="https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp/badges/card.svg" height="56"></a>
  <a href="https://alikula37.github.io/exile-mentor-mcp/"><b>İki dilli sayfa — tek tıkla English / Türkçe geçişi, tarayıcıda demo ve canlı skor çubukları</b></a>
</p>

<h1 align="center">ExileMentor MCP</h1>

<p align="center"><b>Path of Exile 2 için ölçülebilir, skorlu bir RAG sistemi — MCP sunucusu + CLI olarak.</b><br>
13 MCP aracı · iki dilli Türkçe / İngilizce · dondurulmuş holdout'lar + altın setler · her erişim ve model kararı için tekrarlanabilir değerlendirmeler.</p>

> Bu dosya `README.md` dosyasının Türkçe çevirisidir. Komutlar, dosya yolları, JSON örnekleri ve teknik terimler orijinal diliyle bırakılmıştır. Çelişki durumunda İngilizce sürüm ve depodaki kod esas alınır.

> Bağımsız bir topluluk projesidir. Grinding Gear Games ile ilişkili değildir ve onun tarafından onaylanmamıştır. Path of Exile 2, Grinding Gear Games'in ticari markasıdır.

## Tarayıcıda dene (kurulum yok)

[**Canlı demoyu aç →**](https://alikula37.github.io/exile-mentor-mcp/) — tek tıkla English / Türkçe geçişi:

- **Eşya analizi** — gerçek bir nadir yüzüğü yapıştır; her modun RePoE eşleşmesini, tier'ını, roll aralığını ve sade açıklamasını gör.
- **Boss rehberi** — dirençler, fazlar, kaynaklı wiki pasajları ve açık "eksik veri" işaretleriyle yapılandırılmış boss kaydı.
- **Wiki araması** — gerçek Holdout2 sorgularını ve ilk 5 erişim sayfasını oynat.
- **Skor çubukları** — Hit@5 / MRR / nDCG arasında geçiş yap, tüm model yapılandırmalarını karşılaştır ve v0.4.1 → v0.5.0 skor gelişimini izle.
- **Glama** — listelemenin canlı kalite rozeti (araç tanımları A, 13 araç, bakım B) ve yayımlanan konteynerden geçici **Try in Browser** MCP Inspector alanı ([glama.ai listelemesi](https://glama.ai/mcp/servers/alikula37/exile-mentor-mcp)). Sohbet botu veya kalıcı barındırılan uç nokta değil, bir hata ayıklama arayüzüdür.

## Skor tablosu (v0.5.0)

| Katman | Son ölçülen skor | Veri seti / yöntem |
| --- | --- | --- |
| **Erişim — Holdout2** | **Hit@5 %85,4 · MRR 0,652 · nDCG 0,682** (en iyi: Arctic v2 + Jina v2) | 48 dondurulmuş sorgu, 1.923 chunk'lık çevrimdışı derleme, 2026-12-22 |
| **Erişim — Holdout2 varsayılan** | Hit@5 %79,2 · MRR 0,622 · nDCG 0,639 (E5-small + GTE) | aynı derleme |
| **Erişim — Gold** | **Hit@5 %95,0** (E5-small + GTE) · **nDCG 0,877** (Arctic v2 + Jina v2) | 201 sorgu: 99 özenli + 30 şablon + 72 eski açık uçlu |
| **Sunucu gerçekleri / güven** | **%100** eşya gerçekleri (26) · boss alan tam eşleşme + F1 1.000 (55 × 4) · kaçınma 15/15 · dayanak 1.328/1.328 · yerelleştirme 55 × 9 | belirlenimci `exile-mentor eval` |
| **Cevap düzeyi (LLM-as-judge)** | DeepSeek öğrenci **%95,7** · Qwen öğrenci **%87,7** | v0.4.1, gerçek MCP stdio üzerinden 301 vaka × 2 model; v0.5.0'da yeniden koşulmadı |
| **Bileşik sunucu puanı** | **%94,96** sözcüksel / **%95,18** hibrit | proje tanımlı ağırlıklar; bkz. [docs/evaluation.md](docs/evaluation.md) |

Reranker isteğe bağlıdır; model veya bağımlılık yoksa arama geri düşme notuyla RRF sıralamasını korur. **Jina Reranker v2, CC BY-NC 4.0 (yalnızca ticari olmayan kullanım) lisanslıdır ve asla varsayılan değildir.**

## Adım adım skor gelişimi

Her sürüm bir deneydir: temel ölçümü kaydet, tek bir şeyi değiştir, dev ayrımlarında ayarla, dondurulmuş holdout'u bir kez değerlendir, kanıtları yayımla. Aksi belirtilmedikçe skorlar **Holdout2 Hit@5** değeridir (48 açık uçlu sorgu, proje tarafından yazılmış geçici etiketler; insan hakemi yok).

| Adım | Değişiklik | Holdout2 sözcüksel | Holdout2 hibrit | Diğer ölçülen etki |
| --- | --- | --- | --- | --- |
| **v0.4.1 temel** | İlk dondurulmuş Holdout2 temeli (`c0d88d1`), 254 belge / 1.856 chunk | %66,7 · nDCG 0,448 | %58,3 · nDCG 0,393 | Bileşik sunucu puanı ~%92,9 |
| **v0.4.2 phase 2** | Modelsiz: katı sürüm konusu filtresi, ters sözlük kirliliği yok, yoğun sorgu genişletme (≤ 8 terim), 13 yeni konsept kartı (55→68), sözlük 430 terim | **%77,1** · nDCG 0,552 (**+10,4 pp**) | **%72,9** · nDCG 0,547 (**+14,6 pp**) | Bileşik %94,96 / %95,18; eski 72 sözcüksel %59,7→%77,8, hibrit %68,1→%79,2 |
| **v0.5.0 RRF** | Yeni 1.923 chunk'lık derleme: reranker'sız E5-small hibrit | %75,00 · nDCG 0,5665 | — | Gold 201: Hit@5 %92,04 · nDCG 0,8541 |
| **v0.5.0 + GTE reranker** | En iyi 25 RRF adayı üzerinde isteğe bağlı çevrimdışı ONNX cross-encoder | %79,17 · nDCG 0,6393 | — | Gold **Hit@5 %95,02** · nDCG 0,8690 |
| **v0.5.0 E5-small + Jina v2** | Aynı reranker yuvası, Jina Reranker v2 (CC BY-NC 4.0) | %77,08 · nDCG 0,6465 | — | Gold %94,03 · **MRR 0,8799** · nDCG 0,8760 |
| **v0.5.0 Arctic v2 + Jina v2** | İsteğe bağlı Snowflake Arctic Embed v2.0 (768 boyut) + Jina v2 | **%85,42** · MRR 0,6517 · **nDCG 0,6815** | — | Gold %94,53 · nDCG **0,8766** |

> **Dürüst okuma:** Holdout2 Hit@5 hâlâ %73–85, çözülmüş değil. Ayarlanan dev ayrımları %100'e ulaşır; bunlar üretim doğruluğu değil, aşırı uyum referansıdır. Holdout2 değişikliklerden önce donduruldu ve her değişiklik seti için bir kez değerlendirildi; v0.5.0 satırları yeni 1.923 chunk'lık korpusu kullanır, bu yüzden korpus sürümleri arasında değil kendi satır grubu içinde karşılaştırın. Tam geçmiş: [docs/experiments/2026-12-17-open-ended-phase2.md](docs/experiments/2026-12-17-open-ended-phase2.md) ve [docs/experiments/2026-12-22-jina-v2-reranker.md](docs/experiments/2026-12-22-jina-v2-reranker.md).

### Nasıl geliştirip skorluyoruz?

1. **Altın set ve ayrımları yaz** — 201 sorguluk altın set (99 özenli + 30 şablon + 72 eski açık uçlu), ayar için dev1 36 ve dev2 60, her değişiklikten önce dondurulan yeni Holdout2 48.
2. **Önce temel ölçüm** — dev ayrımlarında sözcüksel ve hibrit metrikleri, modelsiz değişiklikler için toplu Holdout2 temelini kaydet.
3. **Tek değişiklik, dev'de ayar** — takma adlar, konsept kartları, sorgu köprüsü, reranker veya gömme modeli; her seferinde tek değişken. Ayar Holdout2'yi asla görmez.
4. **Dondurulmuş holdout + regresyon** — dondurduktan sonra Holdout2'yi bir kez değerlendir; özenli/şablon metrikleri, alıntı bütünlüğü, eşya/boss gerçekleri, kaçınma ve dayanak gerilememeli.
5. **Kanıtıyla yayımla** — her koşu [`evals/results/`](evals/results) altına JSON ve [`docs/experiments/`](docs/experiments) altına tarihli rapor yazar; CI temel ölçümü Linux'ta yeniden üretir.

## Güncel erişim skorları (v0.5.0)

Geçici çevrimdışı derleme: **271 belge / 1.923 chunk / 138 boss kaydı** (202 wiki + 69 sözlük belgesi); aksi belirtilmedikçe gömme modeli `multilingual-e5-small`. Biçim: Hit@5 / MRR / nDCG.

**Holdout2 (48 sorgu)**

| Mod | Hit@5 | MRR | nDCG |
| --- | --- | --- | --- |
| Yalnızca sözcüksel | 0,7292 | 0,5215 | 0,5427 |
| E5-small hibrit (RRF, reranker'sız) | 0,7500 | 0,5340 | 0,5665 |
| E5-small + GTE reranker | 0,7917 | 0,6222 | 0,6393 |
| E5-small + Jina v2 (CC BY-NC 4.0) | 0,7708 | 0,6285 | 0,6465 |
| Snowflake Arctic v2 + Jina v2 | **0,8542** | **0,6517** | **0,6815** |

**Gold Retrieval (201 sorgu)**

| Mod | Hit@5 | MRR | nDCG |
| --- | --- | --- | --- |
| Yalnızca sözcüksel | 0,8955 | 0,8558 | 0,8429 |
| E5-small hibrit (RRF, reranker'sız) | 0,9204 | 0,8633 | 0,8541 |
| E5-small + GTE reranker | **0,9502** | 0,8727 | 0,8690 |
| E5-small + Jina v2 (CC BY-NC 4.0) | 0,9403 | **0,8799** | 0,8760 |
| Snowflake Arctic v2 + Jina v2 | 0,9453 | 0,8784 | **0,8766** |

Sonuç JSON'ları: `evals/results/v0.5.0-e5-jina-{holdout2,gold}.json` ve `v0.5.0-e5-rrf-{holdout2,gold}.json`. Cevap düzeyi değerlendirme v0.5.0 için yeniden koşulmadı; son ölçüm v0.4.1 301 vakalık stdio koşusudur (DeepSeek %95,7, Qwen %87,7, eşleştirilmiş fark +8,0 pp, p=0,000717).

## Neler yapar?

Kanıt öncelikli, iki dilli (Türkçe / İngilizce) Path of Exile 2 eşya, boss ve mekanik rehberi. Oyundan kopyaladığınız bir eşyayı (`Ctrl+C`) yapıştırın; ExileMentor onu satır satır açıklar: base türünü çözer, her modu oyun verisiyle tier, roll aralıkları ve **kaynak gösterilen kanıt pasajlarıyla** eşleştirir; bir boss veya karşılaşma hakkında sorun, yapılandırılmış wiki gerçeklerini kaynak revizyonu atıflarıyla döndürür. Path of Exile 2 **1.0** (*Conquerors of Wraeclast*) için geliştirilmiştir; yeni ligler için yenileme/bayatlamışlık sistemi içerir.

**Paketli veri:** 271 belge / 1.923 chunk / 138 boss kaydı · 4.451 Türkçe varlık adı · 1.626 RePoE moduna hizalanmış 1.701 Türkçe mod/stat şablonu · 430 terimli sözlük + 68 konsept kartı · RePoE `1.0.0.5.3`, poe2db `1.0.0C`, wiki anlık görüntüsü 2026-12-19 (207 ham sayfa → 202 wiki belgesi).

### Ne sorabilirim?

| Yapıştırdığın / sorduğun şey | Araç | Geri aldığın |
| --- | --- | --- |
| Oyunda kopyalanan eşya (`Ctrl+C`, TR veya EN) | `explain_item` | Tier, roll aralığı, konsept açıklaması ve kanıt pasajlarıyla satır satır modlar |
| "Count Geonor'u nasıl yenerim? Dirençleri ne?" | `get_boss_guide` | Yapılandırılmış boss gerçekleri + kaynaklı wiki pasajları; eksik alanlar tahmin edilmez, işaretlenir |
| "Kalkanım neden sadece hasar almayı bırakınca doluyor?" | `search_knowledge` | Sayfa, bölüm ve lisansla sıralanmış wiki/sözlük kanıtı |
| "Bu yüzük için trade'de hangi filtreleri aramalıyım?" | `generate_trade_query` | Stat kimliği, tier ve minimum değerle çevrimdışı filtreler (canlı fiyat yok) |
| "80 eşya seviyesinde Altın Yüzük'e hangi modlar gelebilir?" | `get_mod_pool` | O base için roll aralıkları ve gereken seviyelerle tier'lı mod havuzu |
| "Bu veri hangi yamadan?" | `get_data_status` | Veri seti sürümü, zaman damgaları, sayılar ve her katmanın tazeliği |

### MCP araçları (13)

| Araç | Neler yapar? |
| --- | --- |
| `explain_item` | İki dilli satır satır eşya açıklaması: base, base'e özel tier, roll aralıkları, konsept kartları, profil uyumu, eşleşmeyen nedenleri, kanıt pasajları. İngilizce ve Türkçe pano eşyaları. |
| `get_boss_guide` | Yapılandırılmış boss/karşılaşma/act kaydı (hasar türleri, dirençler/zayıflıklar, yetenekler, fazlar, konumlar, hazırlık, düşüşler, sürüm uyarıları) + kanıt pasajları. Eksik alanlar asla tahmin edilmez. |
| `generate_trade_query` | Eşya metninden çevrimdışı Trade/Merchant filtreleri: `exact`, `upgrade` veya `similar` modu; stat kimlikleri, tier'lar, minimum değerler ve çıkarılan modlar. |
| `evaluate_merchant_value` | Base tier'ları, sinerji kuralları ve açık eklerden çevrimdışı Merchant sekmesi değer puanı (0–100); karar + craft ipucu. Canlı fiyat yok. |
| `suggest_crafting_path` | Açık prefix/suffix yuvaları ve spawn havuzlarından çevrimdışı craft yolu; Türkçe veya İngilizce `target_stat` çözer; olasılıkları yalnızca ağırlık varsa bildirir. |
| `compare_items` | İki eşya karşılaştırması: ortak modlarda değer/tier farkı, tekil satırlar, özellik farkları, açık silah fiziksel DPS. |
| `parse_item` | Ham pano metni → yapılandırılmış eşya, çözülmüş base, tier/aile büyüklüğü/roll aralıklarıyla mod eşleşmeleri ve açık `unmatched_reason`. |
| `search_game_data` | Base eşyalar, unique'ler, gem'ler, anahtar kelimeler, eşya sınıfları ve modlar üzerinde FTS5 arama; Türkçe sorgular doğrudan eşleşir ve sözlük + ad haritalarıyla genişler. |
| `search_knowledge` | Wiki mekanikleri, boss'lar ve sözlük üzerinde hibrit BM25 + yoğun erişim (RRF): bölüm duyarlı sıralama, canonical sorgu köprüsü, bağlamsal chunk başlıkları, isteğe bağlı reranker; açık `lexical_only` geri düşüşü. |
| `get_entry` | Kimlik, İngilizce veya Türkçe adla tek kayıt (base eşya, unique, gem, anahtar kelime, sınıf, mod, boss). Tahmin etmez: aday döndürür. |
| `get_mod_pool` | Bir base eşyaya hangi modların gelebileceğini üretim türüne göre tier, gereken seviye, roll aralıkları ve statlarla listeler; eşya seviyesi, üretim türü, `contains`, en fazla tier filtreleri. |
| `manage_build_profile` | Türkçe veya İngilizce öncelikleri kabul eden yerel build profilleri (sınıf, yükseliş, seviye, ana beceri, öncelikler, etiketler); eşya notlarını besler. |
| `get_data_status` | Veri seti sürümü, zaman damgaları, satır sayıları, bilgi korpusu durumu ve tüm statik katmanların bayatlamışlık özeti. |

Ayrıca MCP kaynakları (`exile-mentor://data/status`, `exile-mentor://glossary/tr-en`, `exile-mentor://knowledge/sources`) ve istemleri (`item-coach`, `compare-two-items`, `mechanic-tutor`, `boss-coach`). Tüm veri araçları salt okunur olarak işaretlidir ve yapılandırılmış JSON döndürür.

## Hızlı başlangıç

**Python 3.11+** gerekir; ağ yalnızca ilk veri kurulumu için.

```powershell
pipx install exile-mentor-mcp    # ya da: pip install --user exile-mentor-mcp
exile-mentor setup               # sağlama toplamı doğrulanan veri paketi veya yerel RePoE/wiki derleme yedeği
exile-mentor mcp-config          # Claude Desktop, Cursor vb. için kopyala/yapıştır JSON
exile-mentor ui                  # http://127.0.0.1:8766/ adresinde yerel web arayüzü
exile-mentor doctor              # düzeltme ipuçlarıyla tek ekran sağlık kontrolü
```

`setup` önce sağlama toplamı doğrulanan GitHub Release veri paketini (oyun çekirdeği + sözcüksel korpus) dener; yoksa RePoE JSON'unu indirip paketli wiki anlık görüntüsünden yerel derleme yapar. Arayüz bağımlılıksızdır, localhost'a bağlanır ve eşya metnini asla bir modele veya ağa göndermez. Sunucu bir LLM içermez: belirlenimci gerçekler, boss kayıtları, alıntılar ve yerelleştirilmiş özetler ExileMentor'dan gelir; konuşma yanıtını MCP istemcisinin modeli yazar.

**Çekirdek kurulum ve hibrit erişim.** Çekirdek kurulum **tasarımdan sözcükseldir** (FTS5/BM25, model indirmesi yok, API anahtarı yok, `mode="lexical_only"`). Hibrit erişim ONNX yoğun gömmeler, LanceDB vektörleri, RRF birleştirmesi ve isteğe bağlı reranker'ı isteğe bağlı `[rag]` ek paketiyle ekler:

```powershell
pip install "exile-mentor-mcp[rag]"        # ya da: pipx install "exile-mentor-mcp[rag]"
exile-mentor setup --with-embeddings       # doğrulanan veri paketi + yoğun bilgi korpusu yeniden derleme
exile-mentor doctor                        # rag_extra: ok, knowledge: mode hybrid
exile-mentor eval --suite retrieval --retrieval-mode hybrid
```

`setup --with-embeddings` önce `[rag]` bağımlılıklarını kontrol eder (eksikse sıfır olmayan çıkış + kurulum ipucu), `exile_mentor.sqlite` dosyasını korur, uyumlu hibrit korpusu yeniden kullanır, aksi halde `knowledge.sqlite` + `vectors/` dizinini yeniden derler ve mevcut dizini değiştirmeden önce gömme modelini yükler. Manuel eşdeğeri: `exile-mentor build-knowledge --offline`; varsayılan kuantize `bge-reranker-v2-m3` modelini önbelleğe almak için `--with-reranker` ekleyin.

## Modeller ve lisanslar

| Model | Rol | Lisans |
| --- | --- | --- |
| `multilingual-e5-small` (derleme: `-base` / `-large`) | varsayılan gömme, 118 MB kuantize ONNX, 384 boyut | MIT / Apache-2.0 (ONNX dışa aktarımı) |
| `snowflake-arctic-embed-m-v2.0` | isteğe bağlı gömme, 768 boyut | Apache-2.0 |
| `bge-reranker-v2-m3` | **varsayılan** reranker | Apache-2.0 |
| `gte-multilingual-reranker-base` | isteğe bağlı reranker | Apache-2.0 |
| `jina-reranker-v2-base-multilingual` | isteğe bağlı reranker | **CC BY-NC 4.0 — yalnızca ticari olmayan kullanım** |

Seçim `EXILE_MENTOR_EMBEDDING_MODEL` / `EXILE_MENTOR_RERANKER_MODEL` (veya `--model`) ile isteğe bağlıdır; varsayılanlar `multilingual-e5-small` + `bge-reranker-v2-m3` olarak kalır. Jina Reranker v2, Jina AI atfı gerektirir, OSI açık kaynağı değildir ve ticari kullanım için ayrı lisans gerektirir — bunun yerine BGE veya GTE kullanın. Veri lisansları: RePoE oyun verisi (GGG); PoE2 Wiki ve poe2db `/tr/` veri setleri CC BY-NC-SA 3.0 (atıflı, ayrı dosyalar); kod MIT. Tam tablo: [NOTICE.md](NOTICE.md).

## Dürüst sınırlar

- **Etiketler proje tarafından yazılmış/geçicidir**; insan hakemi yok. Cevap düzeyi skorlar kalibreli LLM yargıçları kullanır (v0.4.1, v0.5.0'da yeniden koşulmadı).
- **Holdout2 hâlâ zor**: Hit@5 %73–85; başlıca kaçışlar Türkçe konuşma dili/senaryo sorguları ve niş endgame sayfaları. %100'e ulaşan ayarlı dev ayrımları aşırı uyum referansıdır.
- **Hibrit her zaman daha iyi değil**: yeni Holdout2'de sözcüksel, reranker'sız hibriti geçti (%77,1'e karşı %72,9); reranker bunu değiştirir, ancak sözcüksel güvenli varsayılan olarak kalır.
- **Boss verisi wiki doğası gereği kısmi**: 138 yapılandırılmış kayıt; alan bazında kapsam raporlanır ve eksik alanlar açıktır (ör. 2026-12-19 anlık görüntüsünde hazırlık 3/138, fazlar 14/138). Infobox gecikmesi sürüm geçmişi uyarısı olarak gösterilir.
- **Türkçe kapsam boşlukları**: 4.451 ad (base 2.339, para birimi 271, gem 1.332, unique 509); DNT/eski/görev girdileri atlanır; 18 poe2db unique yalnızca harici eşleşmedir. 1.701 mod şablonu 1.626 RePoE moduna hizalanır; belirsiz girdiler atlanır, eşleşmeyen satırlar `no_template_match` bildirir.
- **Fiyat, DPS/EHP simülasyonu veya düşüş oranı yok**: trade/merchant/craft araçları eşya metninden belirlenimci buluşsal yöntemlerdir; tam hesaplar için Path of Building kullanın.
- **İlk çalıştırma ağ gerektirir**: veri paketi için (wheel'ler ~182 MB çekirdeği içermez); hibrit bir kerelik Hugging Face model indirmesi ister. Glama konteyneri yalnızca sözcüksel gelir.

## Dokümanlar ve veri

- [docs/evaluation.md](docs/evaluation.md) — metodoloji, metrik tanımları, tam temel geçmişi ve sınırlar
- [docs/experiments/](docs/experiments) — tarihli deney raporları (tarihsel, asla yeniden yazılmaz)
- [evals/results/](evals/results) — her koşunun ham JSON'u; [evals/gold/](evals/gold) — altın setler
- [docs/architecture.md](docs/architecture.md) · [docs/roadmap.md](docs/roadmap.md) · [docs/release.md](docs/release.md) · [docs/glama.md](docs/glama.md) · [CHANGELOG.md](CHANGELOG.md)
- [NOTICE.md](NOTICE.md) — veri ve model lisansları
- CI: `.github/workflows/ci.yml` (Python 3.11–3.13, `[rag]` işi, paket/veri doğrulaması; 229 test) · Pages: `.github/workflows/pages.yml` (bu iki dilli sayfa) · Sürüm: `.github/workflows/release.yml` (`v*` etiketlerinde PyPI Trusted Publishing) · Veri tazeliği: `.github/workflows/data-refresh.yml` (günlük kontrol + otomatik birleştirme PR'ı)

**v0.5.0** 2026-12-22'de PyPI/GitHub'da `exile-mentor-data-0.5.0.zip` (+ `.sha256`, 18.553.995 bayt) ile yayımlandı; Glama v0.5.0 senkronizasyonu [docs/glama.md](docs/glama.md) içindeki manuel adımdır. Kod **MIT** lisanslıdır — bkz. [LICENSE](LICENSE).
