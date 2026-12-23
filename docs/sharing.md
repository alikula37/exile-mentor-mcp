# Sharing kit

Everything needed to share ExileMentor MCP, plus the copy-paste posts and the
manual GitHub setting that cannot be done from the repository.

## Assets

| File | Size | Used for | How to regenerate |
| --- | --- | --- | --- |
| `site/assets/og-card.png` | 1200×630 | Open Graph / X (Twitter) card on the live page (`og:image`, `twitter:image`), served at `https://alikula37.github.io/exile-mentor-mcp/assets/og-card.png` | `python tools/build_social_card.py` |
| `assets/social-preview.png` | 1200×630 | GitHub repository **Settings → Social preview** (shown on GitHub, LinkedIn, Discord and Slack link previews) | same command |
| `tools/social_card.html` | — | Editable source of both cards (navy + gold identity, original atlas/compass, round-bottom proof flask and socket motifs, Holdout2 85.4% headline, 274 / 2,082 / 141 counts) | edit, then run the build script |
| `site/assets/motifs/*.svg` | 9 files, ~90 KB | Original vector artwork used by the live page and the social card: 8 motif files (`motif-atlas.svg`, `motif-sigil.svg`, `motif-flask.svg`, `motif-corner.svg`, `socket-amber/azure/jade.svg`, `texture-grain.svg`) plus the hand-authored RAG pipeline diagram `rag-pipeline.svg` (labels/CSS in `site/index.html`) | `python tools/build_motifs.py` (motifs; `rag-pipeline.svg` is hand-edited) |
| `site/assets/icons/*.svg` | 14 files, ~20 KB | Original 64×64 content icons for the Try hub panels and tool groups, score panels, quick-start header, RAG card, score-history/checks folds and FAQ kicker (`scroll-item`, `boss-skull`, `book-lens`, `trade-scales`, `build-rune`, `hourglass`, `try-chest`, `medal-gem`, `gem-cluster`, `quill-scroll`, `chart-scroll`, `shield-check`, `lantern`; `anvil` is an alternate kept in the kit) | hand-edited SVG |

All artwork in the cards and the motifs is original linework created for
ExileMentor (no Grinding Gear Games logos, game icons, screenshots, UI textures
or fonts). See the "Site artwork" section in [NOTICE.md](../NOTICE.md).

`tools/build_social_card.py` uses an installed Chrome or Edge in headless mode
(no extra Python package); set `CHROME_PATH` if the browser is not found.
After changing the card or release version, bump the `?v=` query on `og:image` /
`twitter:image` in `site/index.html` so social scrapers fetch the new file.

## One-time manual step (GitHub social preview)

1. Open <https://github.com/alikula37/exile-mentor-mcp> → **Settings** → **Social preview**.
2. **Edit** → upload `assets/social-preview.png` → **Save**.
3. Optional check: paste the page URL into a card validator (for example
   <https://www.opengraph.xyz/>) — the live page already ships `og:*` and
   `twitter:*` tags, `summary_large_image`, image dimensions/alt text, canonical
   and `hreflang` alternates for English and `?lang=tr`.

## Links

- Live page (EN): <https://alikula37.github.io/exile-mentor-mcp/>
- Live page (TR): <https://alikula37.github.io/exile-mentor-mcp/?lang=tr>
- GitHub: <https://github.com/alikula37/exile-mentor-mcp>
- PyPI: <https://pypi.org/project/exile-mentor-mcp/>

Prefilled share links (English):

- X / Twitter: <https://twitter.com/intent/tweet?text=ExileMentor%20MCP%20%E2%80%94%20source-cited%20Path%20of%20Exile%202%20answers%20for%20your%20AI%20app.%20One%20install%2C%20one%20verified%20offline%20data%20pack%2C%2013%20MCP%20tools.&url=https%3A//alikula37.github.io/exile-mentor-mcp/>
- LinkedIn: <https://www.linkedin.com/sharing/share-offsite/?url=https%3A//alikula37.github.io/exile-mentor-mcp/>
- Reddit: <https://www.reddit.com/submit?url=https%3A//alikula37.github.io/exile-mentor-mcp/&title=ExileMentor%20MCP%20%E2%80%94%20Your%20AI%20app%2C%20now%20a%20Path%20of%20Exile%202%20mentor>

Prefilled share links (Türkçe, `?lang=tr`):

- X / Twitter: <https://twitter.com/intent/tweet?text=ExileMentor%20MCP%20%E2%80%94%20yapay%20zek%C3%A2%20uygulaman%20i%C3%A7in%20kaynakl%C4%B1%20Path%20of%20Exile%202%20yan%C4%B1tlar%C4%B1.%20Tek%20kurulum%2C%20tek%20do%C4%9Frulanm%C4%B1%C5%9F%20%C3%A7evrimd%C4%B1%C5%9F%C4%B1%20veri%20paketi%2C%2013%20MCP%20arac%C4%B1.&url=https%3A//alikula37.github.io/exile-mentor-mcp/%3Flang%3Dtr>
- LinkedIn: <https://www.linkedin.com/sharing/share-offsite/?url=https%3A//alikula37.github.io/exile-mentor-mcp/%3Flang%3Dtr>
- Reddit: <https://www.reddit.com/submit?url=https%3A//alikula37.github.io/exile-mentor-mcp/%3Flang%3Dtr&title=ExileMentor%20MCP%20%E2%80%94%20Yapay%20zek%C3%A2%20uygulaman%20art%C4%B1k%20bir%20Path%20of%20Exile%202%20mentoru>

## Copy-paste posts

### English — short (X / Twitter, Discord)

> I built ExileMentor MCP — a local MCP server that turns Claude Desktop / Cursor into a source-cited Path of Exile 2 mentor. Paste an item, ask about a boss, get wiki-backed answers from one verified offline data pack (274 docs, 2,082 passages, 141 bosses). TR + EN, MIT code.
> Try it in the browser, no install: https://alikula37.github.io/exile-mentor-mcp/
> GitHub: https://github.com/alikula37/exile-mentor-mcp

### Türkçe — kısa (X / Twitter, Discord)

> ExileMentor MCP'yi yaptım — Claude Desktop / Cursor'u kaynaklı bir Path of Exile 2 mentoruna çeviren yerel MCP sunucusu. Eşya yapıştır, boss sor, wiki'ye dayalı yanıt al. Tek doğrulanmış çevrimdışı veri paketi (274 belge, 2.082 pasaj, 141 boss). Türkçe + İngilizce, kod MIT.
> Tarayıcıda kurulum yapmadan deneyin: https://alikula37.github.io/exile-mentor-mcp/
> GitHub: https://github.com/alikula37/exile-mentor-mcp

### LinkedIn — English

> PoE2 came out 10 days ago and I'm still trying to learn it. The game is great but there's no mentor; so I wrote my own: ExileMentor MCP. A RAG + MCP project I've been measuring and improving step by step.
>
> Quick version: a local server that plugs into Claude Desktop/OpenCode or any MCP client. Paste an item, ask about a boss, search the wiki — let it mentor you.
>
> The real work was on the search side. It started with keyword search only (BM25). Then I treated it like an experiment: change one thing, measure, calibrate, try again. I added local Arctic v2 embeddings, merged both result lists with RRF and reranked the top 25 with Jina v2. Wiki tables are kept as Markdown for dense search but excluded from FTS, otherwise table rows were drowning out keyword results. The version/year filter and the rule that prefers the newer source when two pages disagree came out of those experiments too.
>
> In the end the numbers look like this: on the locked 48-question hard test the top-5 hit rate went from around 66.7% to 85.4%, nDCG from 0.448 to 0.682. On the 201-question set it's 94.5%. These are my own tests, not an independent review; raw results are public. Technical details, step-by-step experiments and all scores are on the github.io page.
>
> The data side is a project of its own too. I pull from several sources: RePoE for game data (items, mods, gems), poe2db's Turkish pages for item/mod names and templates, and the PoE2 Wiki for mechanics and boss pages. Each one is fetched separately; then `exile-mentor refresh` checks them, refreshes whatever is stale, and merges everything into one data pack — right now 274 documents, 2,082 passages and 141 bosses. GitHub Actions checks the sources every day: if something changed it re-fetches it, runs the tests, opens a PR and auto-merges it once checks pass. So when the game updates, the data layer refreshes itself and the next release ships a fresh data pack. I don't have to chase it.
>
> Honestly I also want to show this in job interviews, so I put real effort into it. It's on PyPI as `exile-mentor-mcp` 0.6.0, and Glama lists it with 13 tools and a TDQS of A (4.5/5).
>
> If you want to look: demo, all scores and experiment reports are here: https://alikula37.github.io/exile-mentor-mcp/
>
> #PathOfExile2 #MCP #RAG

### LinkedIn — Türkçe

> PoE2 10 gün önce çıktı, ben hâlâ öğrenmeye çalışıyorum. Oyun harika ama mentor yok; ben de kendi mentorumu yazdım: ExileMentor MCP. Ölçüp adım adım geliştirdiğim bir RAG + MCP projesi.
>
> Kısaca: Claude Desktop/OpenCode gibi uygulamalara bağlanan yerel bir sunucu. Eşya yapıştır, boss sor, wiki'de ara, sana mentorluk yapsın.
>
> İşin asıl olayı arama kısmı. Başta sadece kelime araması vardı (BM25). Sonra işi bir deney gibi ele aldım: her seferinde tek bir şeyi değiştirip ölçtüm, kalibre ettim, tekrar denedim. Yerel Arctic v2 embedding'lerini ekledim; iki sonuç listesini RRF ile birleştirip ilk 25 adayı Jina v2 ile yeniden sıraladım. Wiki tablolarını dense aramada Markdown olarak tuttum ama FTS'ye sokmadım, yoksa tablo satırları keyword aramasını boğuyordu. Versiyon/yıl filtresi ve kaynaklar çelişince yeni sürümü tercih etme kuralı da bu denemelerden çıktı.
>
> Böyle böyle en son skorlar şu hale geldi: kilitli 48 soruluk zor testte ilk 5 isabet %66,7 civarından %85,4'e çıktı, nDCG 0.448'den 0.682'ye. 201 soruluk geniş sette %94,5. Tabii bunlar benim kendi testlerim, bağımsız hakem değil; ham sonuçları da açtım. Teknik detaylar, adım adım deneyler ve tüm skorlar github.io sayfasında.
>
> Bir de veri tarafı var, orası da başlı başına bir iş. Birkaç farklı yerden veri çekiyorum: RePoE'dan oyunun item/mod/gem verisi, poe2db'nin Türkçe sayfalarından item ve mod isimleri/şablonları, PoE2 Wiki'den mekanik ve boss sayfaları. Hepsi ayrı ayrı çekiliyor; sonra `exile-mentor refresh` hepsini tek tek kontrol edip eskiyen katmanı yeniliyor ve tek veri paketinde birleştiriyor. Şu an 274 belge, 2.082 pasaj ve 141 boss'luk bir paket çıkıyor. GitHub Actions da her gün kaynakları kontrol ediyor; biri değişmişse yeniden çekiyor, testleri çalıştırıyor, PR'ı açıyor ve testler geçince otomatik merge ediyor. Yani oyuna güncelleme gelince veri katmanı kendini tazeliyor, sıradaki sürümde yeni veri paketi de geliyor. Elle uğraşmıyorum.
>
> Açıkçası bunu iş görüşmelerimde de göstermek istiyorum, o yüzden ciddi uğraştım. PyPI'da `exile-mentor-mcp` 0.6.0 var, Glama'da 13 araçla TDQS A (4.5/5) aldı.
>
> Bakmak isterseniz demo + tüm skorlar + deney raporları: https://alikula37.github.io/exile-mentor-mcp/
>
> #PathOfExile2 #MCP #RAG

### Reddit (r/PathOfExile2 and similar) — post body

> **ExileMentor MCP — a local, source-cited Path of Exile 2 helper for AI apps (free, MIT, no API key)**
>
> I built a small MCP server + CLI that plugs into Claude Desktop, Cursor or any MCP client (it also has its own local web UI). It keeps one verified offline data pack — RePoE game data, the PoE2 Wiki, Turkish names/mods — and returns evidence instead of guesses.
>
> - Paste an item: mods, tiers, roll ranges, offline value score (works with Turkish clipboard text too).
> - Boss guide: structured facts + cited wiki passages, and it says explicitly when a field is missing.
> - Wiki search: hybrid BM25 + meaning search (Arctic v2 + Jina v2 reranker); on our locked 48-question Holdout2 test Hit@5 is 85.4%.
> - No live prices/DPS/drop rates are invented; item text stays on your machine.
>
> Browser demo (no install): https://alikula37.github.io/exile-mentor-mcp/
> Code & raw eval results: https://github.com/alikula37/exile-mentor-mcp
>
> Not affiliated with GGG. Happy to answer questions about the retrieval/table-handling parts or the data pipeline.

### Rules of thumb

- Be explicit that the browser demo (Item bench + Boss picker) is a small JS
  copy on 4 sample items and 6 boss records — not the 13-tool MCP server; the
  real server needs the PyPI install and `exile-mentor setup`.
- Be transparent that the benchmark scores are the project's own evaluation and
  that the answer-level LLM-judge test is from v0.4.1 (not re-run for v0.6.0).
- State the licences clearly: code is MIT, PoE2 Wiki text is CC BY-NC-SA 3.0,
  and the default Jina v2 re-ranker is CC BY-NC 4.0 (non-commercial); commercial
  use should switch to GTE/BGE (Apache-2.0).
- Check each community's self-promotion rules before posting (some subreddits
  and Discord servers require moderator approval or a minimum account age).
- Prefer the live page link with `?lang=tr` when sharing with Turkish audiences.
