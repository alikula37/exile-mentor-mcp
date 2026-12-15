"""Tiny local web UI for non-technical ExileMentor users.

The UI is deliberately dependency-free (Python stdlib only): users run
``exile-mentor ui`` and get a local page where they can paste an item or ask
about a boss without configuring an MCP client. It uses the same deterministic
engine as the MCP server; no LLM/API key is involved.
"""

from __future__ import annotations

import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from exile_mentor.config import Paths, resolve_paths
from exile_mentor.data.queries import DataNotReadyError, connect, get_data_status
from exile_mentor.knowledge.bosses import boss_guide
from exile_mentor.knowledge.retrieval import (
    KnowledgeNotReadyError,
    connect_kb,
    get_knowledge_status,
)
from exile_mentor.refresh import freshness_for_status

INDEX_HTML = """<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ExileMentor · Path of Exile 2</title>
<style>
  :root { --bg:#0c111b; --panel:#151d2c; --panel2:#101725; --text:#e8edf6; --muted:#93a1b5;
          --gold:#e7b45b; --gold2:#f5d28a; --line:#2a3548; --good:#66d19e; --bad:#ff8585; }
  * { box-sizing:border-box; }
  body { margin:0; background:radial-gradient(1100px 600px at 20% -10%,#24344f 0%,transparent 55%),var(--bg);
         color:var(--text); font:15px/1.55 system-ui,Segoe UI,Arial,sans-serif; }
  header { padding:28px 22px 10px; max-width:1120px; margin:auto; }
  h1 { margin:0; font:700 30px Georgia,serif; color:var(--gold2); letter-spacing:.4px; }
  .sub { color:var(--muted); margin-top:4px; }
  .wrap { max-width:1120px; margin:auto; padding:0 22px 40px; }
  .tabs { display:flex; gap:8px; margin:22px 0; flex-wrap:wrap; }
  .tab { border:1px solid var(--line); background:var(--panel2); color:var(--text); padding:9px 18px;
         border-radius:10px; cursor:pointer; font-weight:600; }
  .tab.active { border-color:var(--gold); background:#2a2418; color:var(--gold2); }
  .card { background:linear-gradient(180deg,var(--panel),var(--panel2)); border:1px solid var(--line);
          border-radius:16px; padding:20px; box-shadow:0 18px 40px #0006; }
  .grid { display:grid; grid-template-columns:1.2fr 1fr; gap:18px; }
  @media (max-width:860px) { .grid { grid-template-columns:1fr; } }
  textarea, input, select { width:100%; background:#0a1020; color:var(--text); border:1px solid var(--line);
          border-radius:10px; padding:11px 12px; font:inherit; }
  textarea { min-height:270px; resize:vertical; font-family:ui-monospace,Consolas,monospace; font-size:13px; }
  label { display:block; color:var(--muted); font-size:13px; margin:12px 0 5px; }
  button.primary { background:linear-gradient(180deg,#f1c66b,#b67a24); color:#24160a; border:0;
          border-radius:10px; padding:11px 20px; font-weight:800; cursor:pointer; margin-top:14px; }
  button.primary:disabled { opacity:.55; cursor:wait; }
  .row { display:flex; gap:12px; flex-wrap:wrap; }
  .row > div { flex:1; min-width:120px; }
  .muted { color:var(--muted); }
  .status { display:flex; gap:12px; flex-wrap:wrap; margin-top:16px; }
  .pill { border:1px solid var(--line); background:#0a1020; border-radius:999px; padding:5px 11px;
          font-size:12px; color:var(--muted); }
  .pill b { color:var(--text); }
  pre { white-space:pre-wrap; overflow-wrap:anywhere; font:12px/1.55 ui-monospace,Consolas,monospace;
        color:#cdd8e8; background:#080d18; border:1px solid var(--line); border-radius:12px;
        padding:14px; max-height:62vh; overflow:auto; margin:12px 0 0; }
  .evidence { border-top:1px dashed var(--line); margin-top:14px; padding-top:10px; }
  .evidence h4 { margin:10px 0 4px; color:var(--gold2); font-size:13px; }
  .evidence p { margin:0 0 8px; color:#cdd8e8; font-size:13px; }
  .hidden { display:none; }
  .error { color:var(--bad); }
  a { color:var(--gold2); }
</style>
</head>
<body>
<header>
  <h1>ExileMentor <span style="color:var(--muted);font:400 15px system-ui">Path of Exile 2 · TR/EN</span></h1>
  <div class="sub">Kanıt odaklı item ve boss mentoru. Offline çalışır; API anahtarı gerekmez.</div>
</header>
<div class="wrap">
  <div class="status" id="status"><span class="pill">Durum yükleniyor…</span></div>
  <div class="tabs">
    <button class="tab active" data-tab="item">Eşya Açıkla</button>
    <button class="tab" data-tab="boss">Boss Rehberi</button>
  </div>

  <section id="tab-item" class="grid">
    <div class="card">
      <label for="item-text">Oyun içinden kopyaladığın item (Ctrl+C)</label>
      <textarea id="item-text" placeholder="Item Class: Rings&#10;Rarity: Rare&#10;..."></textarea>
      <div class="row">
        <div><label for="item-locale">Dil</label>
          <select id="item-locale"><option value="tr">Türkçe</option><option value="en">English</option></select></div>
        <div><label for="item-evidence">Kanıt pasajı</label>
          <select id="item-evidence"><option value="4">4</option><option value="2">2</option><option value="6">6</option></select></div>
      </div>
      <button class="primary" id="item-run">Açıkla</button>
      <div id="item-error" class="error"></div>
      <pre id="item-summary" class="muted">Sonuç burada görünecek.</pre>
      <div id="item-raw"></div>
    </div>
    <div class="card">
      <h3 style="margin-top:0;color:var(--gold2)">Bu sayfa ne yapar?</h3>
      <p class="muted">Eşyayı base, mod, tier ve roll aralıklarıyla açıklar. Eksik veriyi uydurmaz; bulamadığı satırın nedenini söyler.</p>
      <p class="muted">Bu yerel arayüzdür; verin cihazından çıkmaz. MCP istemcisi kurmak istemeyenler için tasarlandı.</p>
    </div>
  </section>

  <section id="tab-boss" class="grid hidden">
    <div class="card">
      <label for="boss-name">Boss / encounter adı</label>
      <input id="boss-name" placeholder="örn. Count Geonor, Jamanra, the Abomination, Xesht…">
      <div class="row">
        <div><label for="boss-locale">Dil</label>
          <select id="boss-locale"><option value="tr">Türkçe</option><option value="en">English</option></select></div>
        <div><label for="boss-evidence">Kanıt pasajı</label>
          <select id="boss-evidence"><option value="5">5</option><option value="3">3</option><option value="8">8</option></select></div>
      </div>
      <button class="primary" id="boss-run">Boss kartını getir</button>
      <div id="boss-error" class="error"></div>
      <pre id="boss-summary" class="muted">Sonuç burada görünecek.</pre>
      <div id="boss-evidence"></div>
    </div>
    <div class="card">
      <h3 style="margin-top:0;color:var(--gold2)">Veri dürüstlüğü</h3>
      <p class="muted">Yapılandırılmış alanlar wiki MonsterBox/bölümlerinden çıkarılır. Wiki’de olmayan hasar/direnç/hazırlık alanları boş bırakılır ve “yapılandırılmış veri yok” olarak gösterilir.</p>
      <p class="muted">Kanıt pasajları PoE2 Wiki’den kaynak dilinde (İngilizce) alıntıdır; lisans CC BY-NC-SA 3.0.</p>
      <p class="muted">Bu bir beta. Resmi değil; GGG ile bağlantılı değil.</p>
    </div>
  </section>
</div>
<script>
const $ = (id) => document.getElementById(id);
function showTab(name) {
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
  $('tab-item').classList.toggle('hidden', name !== 'item');
  $('tab-boss').classList.toggle('hidden', name !== 'boss');
}
document.querySelectorAll('.tab').forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));
function setError(id, msg) { $(id).textContent = msg || ''; }
function evidenceHtml(results) {
  if (!results || !results.length) return '<div class="evidence muted">Kanıt pasajı yok.</div>';
  return '<div class="evidence"><h3 style="margin:0;color:var(--gold2)">Kanıt pasajları</h3>' + results.map(r => {
    const head = `${r.title || ''} · ${r.section || ''} · ${r.chunk_id || ''}`;
    return `<h4>${escapeHtml(head)}</h4><p>${escapeHtml(r.text || '')}</p><p class="muted">${escapeHtml(r.license || '')} ${escapeHtml(r.url || '')}</p>`;
  }).join('') + '</div>';
}
function escapeHtml(s) { return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
async function loadStatus() {
  const box = $('status');
  try {
    const r = await fetch('/api/status'); const d = await r.json();
    const k = d.knowledge || {}, fresh = d.freshness || {};
    box.innerHTML = [
      `<span class="pill">Veri: <b>${escapeHtml(d.data_version || 'hazır değil')}</b></span>`,
      `<span class="pill">Bilgi: <b>${k.ready ? (k.mode || 'lexical_only') : 'yok'}</b> · ${k.documents || 0} doküman · ${k.bosses?.count ?? 0} boss</span>`,
      `<span class="pill">Güncellik: <b>${escapeHtml(fresh.overall || 'bilinmiyor')}</b></span>`,
      `<span class="pill">Eşya DB: <b>${d.ready ? 'hazır' : 'hazır değil'}</b></span>`
    ].join('');
  } catch (e) { box.innerHTML = '<span class="pill error">Durum alınamadı</span>'; }
}
function renderItem(d) {
  $('item-summary').textContent = d.summary_text || JSON.stringify(d, null, 2);
  $('item-raw').innerHTML = evidenceHtml((d.evidence || {}).results);
}
$('item-run').addEventListener('click', async () => {
  setError('item-error',''); $('item-summary').textContent = 'Çalışıyor…'; $('item-raw').innerHTML='';
  $('item-run').disabled = true;
  try {
    const r = await fetch('/api/item', {method:'POST', headers:{'content-type':'application/json'},
      body: JSON.stringify({item_text: $('item-text').value, locale: $('item-locale').value, evidence_k: Number($('item-evidence').value)})});
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || d.detail || 'İstek başarısız');
    renderItem(d);
  } catch (e) { $('item-summary').textContent=''; setError('item-error', e.message); }
  finally { $('item-run').disabled = false; }
});
function renderBoss(d) {
  $('boss-summary').textContent = d.summary_text || d.hint || JSON.stringify(d, null, 2);
  const ev = d.evidence || {};
  const advice = (d.derived_advice || []).map(a => `<li>${escapeHtml(a.text || '')}</li>`).join('');
  const cov = d.coverage;
  const fieldNames = {locations:'konum', damage_types:'hasar türleri', resistances:'direnç/zayıflık', abilities:'yetenekler', phases:'fazlar', recommended_preparation:'hazırlık', drops:'drop'};
  const missingText = (cov?.missing || []).map(x => fieldNames[x] || x).join(', ');
  const covText = cov ? `Yapılandırılmış alanlar: ${cov.present}/${cov.total} (%${cov.percent})${missingText ? ' · eksik: ' + missingText : ''}` : '';
  const head = (advice || covText) ? `<div class="evidence"><h3 style="margin:0;color:var(--gold2)">Türetilmiş öneriler</h3>${covText ? `<p class="muted">${escapeHtml(covText)}</p>` : ''}${advice ? `<ul>${advice}</ul>` : ''}<p class="muted">Türetilmiş öneriler wiki alıntısı değildir; aşağıdaki kanıt pasajlarıyla birlikte okuyun.</p></div>` : '';
  $('boss-evidence').innerHTML = head + evidenceHtml(ev.results);
}
$('boss-run').addEventListener('click', async () => {
  setError('boss-error',''); $('boss-summary').textContent = 'Çalışıyor…'; $('boss-evidence').innerHTML='';
  $('boss-run').disabled = true;
  try {
    const r = await fetch('/api/boss', {method:'POST', headers:{'content-type':'application/json'},
      body: JSON.stringify({boss: $('boss-name').value, locale: $('boss-locale').value, evidence_k: Number($('boss-evidence').value)})});
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || d.detail || 'İstek başarısız');
    renderBoss(d);
  } catch (e) { $('boss-summary').textContent=''; setError('boss-error', e.message); }
  finally { $('boss-run').disabled = false; }
});
loadStatus();
</script>
</body>
</html>
"""


class _UIHandler(BaseHTTPRequestHandler):
    paths: Paths

    def log_message(self, fmt: str, *args: Any) -> None:  # quieter console
        return

    def _send(self, status: int, payload: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length > 512_000:
            raise ValueError("request_too_large")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid_json") from exc
        if not isinstance(payload, dict):
            raise ValueError("invalid_json")
        return payload

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(HTTPStatus.OK, INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return
        if path == "/health":
            self._json(HTTPStatus.OK, {"ok": True})
            return
        if path == "/api/status":
            self._json(HTTPStatus.OK, _status_payload(self.paths))
            return
        self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            payload = self._body()
        except ValueError as exc:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return
        try:
            if path == "/api/item":
                result = _item_payload(self.paths, payload)
            elif path == "/api/boss":
                result = _boss_payload(self.paths, payload)
            else:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return
        except DataNotReadyError as exc:
            self._json(HTTPStatus.CONFLICT, {"error": "data_not_ready", "detail": str(exc), "hint": "exile-mentor setup"})
            return
        except KnowledgeNotReadyError as exc:
            self._json(HTTPStatus.CONFLICT, {"error": "knowledge_not_ready", "detail": str(exc), "hint": "exile-mentor setup"})
            return
        except ValueError as exc:
            self._json(HTTPStatus.BAD_REQUEST, {"error": "invalid_request", "detail": str(exc)})
            return
        except Exception as exc:  # noqa: BLE001
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": type(exc).__name__, "detail": str(exc)[:400]})
            return
        self._json(HTTPStatus.OK, result)


def _status_payload(paths: Paths) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "ready": False,
        "data_version": None,
        "knowledge": get_knowledge_status(paths),
        "freshness": freshness_for_status(paths),
    }
    try:
        conn = connect(paths)
    except DataNotReadyError:
        return payload
    try:
        status = get_data_status(conn)
        payload.update(status)
        payload["ready"] = True
    finally:
        conn.close()
    return payload


def _item_payload(paths: Paths, payload: dict[str, Any]) -> dict[str, Any]:
    text = str(payload.get("item_text") or "")
    if not text.strip():
        raise ValueError("item_text is required")
    locale = str(payload.get("locale") or "tr").strip().lower()
    if locale not in ("tr", "en"):
        raise ValueError("locale must be tr or en")
    evidence_k = int(payload.get("evidence_k") or 4)
    if not (1 <= evidence_k <= 10):
        raise ValueError("evidence_k must be between 1 and 10")
    # Require built data for the UI: non-technical users should get one clear setup
    # instruction rather than a half-populated parse-only result.
    conn = connect(paths)
    try:
        from exile_mentor.explain import explain_item

        return explain_item(
            conn,
            paths,
            text,
            locale=locale,
            include_evidence=True,
            evidence_k=evidence_k,
        )
    finally:
        conn.close()


def _boss_payload(paths: Paths, payload: dict[str, Any]) -> dict[str, Any]:
    boss = str(payload.get("boss") or "").strip()
    if not boss:
        raise ValueError("boss is required")
    locale = str(payload.get("locale") or "tr").strip().lower()
    if locale not in ("tr", "en"):
        raise ValueError("locale must be tr or en")
    evidence_k = int(payload.get("evidence_k") or 5)
    if not (1 <= evidence_k <= 10):
        raise ValueError("evidence_k must be between 1 and 10")
    conn = connect_kb(paths)
    try:
        return boss_guide(conn, paths, boss, locale=locale, evidence_k=evidence_k)
    finally:
        conn.close()


def make_server(paths: Paths, *, host: str = "127.0.0.1", port: int = 8766) -> ThreadingHTTPServer:
    handler = type("BoundUIHandler", (_UIHandler,), {"paths": paths})
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server


def run_ui(
    paths: Paths | None = None,
    *,
    host: str = "127.0.0.1",
    port: int = 8766,
    open_browser: bool = True,
    progress: Any | None = None,
) -> None:
    data_paths = paths or resolve_paths()
    server = make_server(data_paths, host=host, port=port)
    url = f"http://{host}:{port}/"
    if progress:
        progress(f"ExileMentor UI: {url}  (durdurmak için Ctrl+C)")
    if open_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
