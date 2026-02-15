#!/usr/bin/env python3
import json
import threading
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


HOST = "0.0.0.0"
PORT = 8080

SECTORS = ["PASTOR", "PORTARIA", "SOM", "MIDIA", "OBREIROS"]
URGENT_ALLOWED = {"PASTOR", "PORTARIA"}
COOLDOWN_NORMAL_SECONDS = 10
COOLDOWN_URGENT_SECONDS = 30


@dataclass
class Alert:
    id: int
    from_name: str
    from_sector: str
    to_sector: str
    urgent: bool
    created_at: str
    acknowledged: bool = False
    acknowledged_by: str = ""
    acknowledged_at: str = ""


alerts = []
next_alert_id = 1
last_send_by_key = {}
data_lock = threading.Lock()


INDEX_HTML = """<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Alerta Igreja</title>
  <style>
    :root {
      --bg: #eff3f8;
      --panel: #ffffff;
      --text: #152033;
      --muted: #64748b;
      --line: #cfd8e3;
      --brand: #145ca8;
      --brand-dark: #0d3d76;
      --brand-soft: #e8f2ff;
      --ok-bg: #e9fbf2;
      --ok-text: #0f6a4f;
      --err-bg: #fff0ef;
      --err-text: #b92a2a;
      --urgent: #e85c12;
      --urgent-dark: #c34300;
      --pending: #c62828;
      --shadow: 0 18px 46px rgba(10, 35, 67, 0.12);
      --radius: 18px;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      min-height: 100vh;
      padding: 18px 14px 26px;
      color: var(--text);
      font-family: "Trebuchet MS", "Lucida Sans Unicode", "Segoe UI", sans-serif;
      background:
        radial-gradient(circle at 10% -12%, #b9dcff 0%, transparent 42%),
        radial-gradient(circle at 110% 4%, #d2f8ef 0%, transparent 46%),
        linear-gradient(180deg, #f5f8fc 0%, #ebf0f6 100%);
    }

    .wrap {
      position: relative;
      max-width: 1060px;
      margin: 0 auto;
      animation: riseIn 0.35s ease-out;
    }

    .panel {
      background: linear-gradient(180deg, #ffffff 0%, #fbfdff 100%);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 18px;
      margin-bottom: 12px;
      box-shadow: var(--shadow);
    }

    .hero {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      background: linear-gradient(135deg, #0f3f73 0%, #1660ad 68%, #1b74c6 100%);
      color: #f7fbff;
      border: none;
    }

    .hero h1 {
      margin: 0;
      font-size: clamp(1.3rem, 3.1vw, 1.8rem);
      letter-spacing: 0.3px;
      text-transform: uppercase;
    }

    .hero p {
      margin: 4px 0 0;
      opacity: 0.88;
      font-size: 14px;
    }

    .badge-live {
      border: 1px solid rgba(255, 255, 255, 0.6);
      border-radius: 999px;
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.8px;
      background: rgba(255, 255, 255, 0.16);
      backdrop-filter: blur(2px);
      white-space: nowrap;
    }

    .login-panel h2,
    .panel h2,
    .panel h3 {
      margin: 0;
      line-height: 1.2;
    }

    .login-panel h2 {
      font-size: 1.28rem;
      margin-bottom: 6px;
    }

    .panel h3 {
      font-size: 1.16rem;
      margin-bottom: 4px;
      text-transform: uppercase;
      letter-spacing: 0.3px;
    }

    .muted {
      margin: 0;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.4;
    }

    .field-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 10px;
      margin-top: 14px;
    }

    label {
      display: block;
      margin-bottom: 6px;
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.2px;
      color: #314155;
      text-transform: uppercase;
    }

    input, select, button {
      width: 100%;
      font-size: 16px;
      border-radius: 14px;
      border: 1px solid var(--line);
      padding: 13px 14px;
      font-family: inherit;
    }

    input, select {
      background: #fff;
      color: var(--text);
    }

    input:focus, select:focus, button:focus {
      outline: 2px solid #8cbff1;
      outline-offset: 1px;
    }

    .btn {
      border: none;
      cursor: pointer;
      font-weight: 700;
      transition: transform 0.1s ease, box-shadow 0.2s ease, filter 0.2s ease;
    }

    .btn:active { transform: translateY(1px); }
    .btn:hover { filter: brightness(1.03); }

    .btn-primary {
      background: linear-gradient(135deg, #145ca8 0%, #1a6ec8 100%);
      color: #fff;
      box-shadow: 0 8px 20px rgba(20, 92, 168, 0.35);
    }

    .btn-secondary {
      background: #f2f6fb;
      color: #26415d;
      border: 1px solid #c3d1e3;
      font-weight: 600;
    }

    .btn-test {
      background: #ebf8ff;
      color: #155a9d;
      border: 1px solid #bcd8f4;
      font-weight: 700;
    }

    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }

    .topbar.has-pending {
      animation: pulseGlow 1.3s infinite;
      border-color: #e9a3a3;
    }

    .top-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }

    .btn-inline {
      width: auto;
      min-width: 92px;
      padding: 10px 13px;
      font-size: 14px;
      border-radius: 12px;
    }

    .conn-badge {
      border-radius: 999px;
      padding: 8px 11px;
      font-size: 12px;
      font-weight: 800;
      letter-spacing: 0.2px;
      border: 1px solid transparent;
      white-space: nowrap;
    }

    .conn-ok {
      color: #0f6a4f;
      background: #e9fbf2;
      border-color: #b7ead5;
    }

    .conn-off {
      color: #9f1e1e;
      background: #ffecea;
      border-color: #ffc5c0;
    }

    .count {
      color: var(--pending);
      font-weight: 800;
      font-size: 1.04rem;
    }

    .app-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 12px;
    }

    .targets-grid {
      margin-top: 12px;
      display: grid;
      grid-template-columns: 1fr;
      gap: 10px;
    }

    .target-card {
      border: 1px solid #d4deea;
      border-radius: 14px;
      background: #f9fbff;
      padding: 10px;
    }

    .btn-target {
      background: linear-gradient(140deg, #f4f8ff 0%, #dfebfa 100%);
      color: var(--brand-dark);
      border: 1px solid #afc9ea;
      box-shadow: inset 0 1px 0 #ffffff;
      text-transform: uppercase;
      letter-spacing: 0.4px;
    }

    .btn-urgent {
      margin-top: 7px;
      background: linear-gradient(130deg, var(--urgent) 0%, var(--urgent-dark) 100%);
      color: #fff;
      box-shadow: 0 7px 16px rgba(232, 92, 18, 0.32);
      text-transform: uppercase;
      letter-spacing: 0.4px;
    }

    .alerts-list {
      margin-top: 10px;
      display: grid;
      gap: 10px;
    }

    .alert-item {
      border: 1px solid #cfd9e6;
      border-left: 7px solid #1d67b4;
      border-radius: 14px;
      padding: 11px;
      background: #ffffff;
    }

    .alert-item strong {
      font-size: 0.98rem;
      letter-spacing: 0.2px;
    }

    .alert-item.urgent {
      border-left-color: var(--urgent);
      background: #fff5ef;
    }

    .pill {
      display: inline-block;
      border-radius: 999px;
      padding: 4px 9px;
      font-size: 11px;
      font-weight: 700;
      color: #fff;
      background: #177f5f;
      letter-spacing: 0.3px;
    }

    .pill.urgent { background: var(--urgent); }

    .btn-confirm {
      margin-top: 9px;
      background: linear-gradient(135deg, #145ca8 0%, #0f4c90 100%);
      color: #fff;
      box-shadow: 0 6px 15px rgba(20, 92, 168, 0.26);
    }

    .status {
      display: none;
      margin-top: 12px;
      padding: 9px 11px;
      border-radius: 11px;
      font-size: 14px;
      font-weight: 600;
    }

    .status.ok {
      display: block;
      background: var(--ok-bg);
      color: var(--ok-text);
      border: 1px solid #b8efd6;
    }

    .status.err {
      display: block;
      background: var(--err-bg);
      color: var(--err-text);
      border: 1px solid #ffd0cb;
    }

    .hidden { display: none !important; }

    @media (min-width: 720px) {
      .field-grid { grid-template-columns: 1fr 1fr; }
      .targets-grid { grid-template-columns: 1fr 1fr; }
    }

    @media (max-width: 580px) {
      .top-actions { width: 100%; justify-content: flex-start; }
      .btn-inline { flex: 1; min-width: 0; }
      .conn-badge { width: 100%; text-align: center; }
    }

    @media (min-width: 920px) {
      .app-grid { grid-template-columns: 1fr 1fr; }
    }

    @keyframes riseIn {
      from { opacity: 0; transform: translateY(8px); }
      to { opacity: 1; transform: translateY(0); }
    }

    @keyframes pulseGlow {
      0%, 100% { box-shadow: var(--shadow); }
      50% { box-shadow: 0 18px 50px rgba(198, 40, 40, 0.16); }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="panel hero">
      <div>
        <h1>Alerta Equipe</h1>
        <p>Sinal rapido entre setores durante o culto.</p>
      </div>
      <div class="badge-live">REDE LOCAL</div>
    </div>

    <div class="panel login-panel" id="loginCard">
      <h2>Entrar no painel</h2>
      <p class="muted">Use nome e setor. Depois deixe aberto durante o culto.</p>
      <p class="muted hidden" id="savedHint"></p>
      <div class="field-grid">
        <div>
          <label for="name">Nome</label>
          <input id="name" placeholder="Ex.: Carlos">
        </div>
        <div>
          <label for="sector">Setor</label>
          <select id="sector"></select>
        </div>
      </div>
      <div style="margin-top: 10px;">
        <button class="btn btn-primary" id="enterBtn">Entrar no culto</button>
      </div>
      <div class="status" id="loginStatus"></div>
    </div>

    <div id="app" class="hidden">
      <div class="panel topbar">
        <div>
          <h2 id="welcome">Equipe</h2>
          <p class="muted">Pendentes para seu setor: <span class="count" id="pendingCount">0</span></p>
        </div>
        <div class="top-actions">
          <span id="connBadge" class="conn-badge conn-ok">Conectado</span>
          <button class="btn btn-test btn-inline" id="testSoundBtn">Testar Som</button>
          <button class="btn btn-secondary btn-inline" id="logoutBtn">Sair</button>
        </div>
      </div>

      <div class="app-grid">
        <div class="panel">
          <h3>Enviar Chamada</h3>
          <p class="muted">Toque no setor de destino.</p>
          <div id="targetButtons" class="targets-grid"></div>
          <div class="status" id="sendStatus"></div>
        </div>

        <div class="panel">
          <h3>Chamados Recebidos</h3>
          <p class="muted">Confirme para remover da fila.</p>
          <div id="alertsBox" class="alerts-list"></div>
        </div>
      </div>
    </div>
  </div>

  <script>
    const state = {
      name: "",
      sector: "",
      sectors: [],
      pollTimer: null,
      knownIds: new Set(),
      audioCtx: null,
      isConnected: true,
      wasDisconnected: false
    };

    const STORAGE_NAME_KEY = "alerta_igreja_name";
    const STORAGE_SECTOR_KEY = "alerta_igreja_sector";

    async function api(url, opts = {}) {
      const response = await fetch(url, {
        headers: { "Content-Type": "application/json" },
        ...opts
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Erro no servidor");
      }
      return data;
    }

    function showStatus(elId, type, message) {
      const el = document.getElementById(elId);
      el.className = "status " + type;
      el.textContent = message;
    }

    function clearStatus(elId) {
      const el = document.getElementById(elId);
      el.className = "status";
      el.textContent = "";
    }

    function setConnectionStatus(isConnected) {
      const badge = document.getElementById("connBadge");
      if (!badge) return;

      badge.textContent = isConnected ? "Conectado" : "Desconectado";
      badge.className = "conn-badge " + (isConnected ? "conn-ok" : "conn-off");

      if (state.isConnected === isConnected) return;

      state.isConnected = isConnected;
      if (!isConnected) {
        state.wasDisconnected = true;
        showStatus("sendStatus", "err", "Sem conexao com o servidor. Verifique Wi-Fi/IP.");
        return;
      }

      if (state.wasDisconnected) {
        showStatus("sendStatus", "ok", "Conexao restabelecida.");
      }
      state.wasDisconnected = false;
    }

    function initSectors(sectors) {
      state.sectors = sectors;
      const sel = document.getElementById("sector");
      sel.innerHTML = "";
      sectors.forEach((sector) => {
        const opt = document.createElement("option");
        opt.value = sector;
        opt.textContent = sector;
        sel.appendChild(opt);
      });
    }

    function restoreIdentity() {
      const name = (localStorage.getItem(STORAGE_NAME_KEY) || "").trim();
      const sector = (localStorage.getItem(STORAGE_SECTOR_KEY) || "").trim().toUpperCase();
      if (!name) return;

      document.getElementById("name").value = name;
      if (sector && state.sectors.includes(sector)) {
        document.getElementById("sector").value = sector;
      }

      const hint = document.getElementById("savedHint");
      hint.textContent = `Dados salvos: ${name}${sector ? " (" + sector + ")" : ""}`;
      hint.classList.remove("hidden");
    }

    function persistIdentity() {
      localStorage.setItem(STORAGE_NAME_KEY, state.name);
      localStorage.setItem(STORAGE_SECTOR_KEY, state.sector);
    }

    function beep(urgent) {
      try {
        if (!state.audioCtx) {
          state.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }
        const duration = urgent ? 0.22 : 0.12;
        const freq = urgent ? 940 : 720;
        const now = state.audioCtx.currentTime;
        const osc = state.audioCtx.createOscillator();
        const gain = state.audioCtx.createGain();
        osc.type = "square";
        osc.frequency.value = freq;
        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.exponentialRampToValueAtTime(0.25, now + 0.01);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
        osc.connect(gain);
        gain.connect(state.audioCtx.destination);
        osc.start(now);
        osc.stop(now + duration + 0.02);

        if (urgent) {
          const osc2 = state.audioCtx.createOscillator();
          const gain2 = state.audioCtx.createGain();
          const start2 = now + 0.26;
          osc2.type = "square";
          osc2.frequency.value = 1020;
          gain2.gain.setValueAtTime(0.0001, start2);
          gain2.gain.exponentialRampToValueAtTime(0.25, start2 + 0.01);
          gain2.gain.exponentialRampToValueAtTime(0.0001, start2 + duration);
          osc2.connect(gain2);
          gain2.connect(state.audioCtx.destination);
          osc2.start(start2);
          osc2.stop(start2 + duration + 0.02);
        }
      } catch (e) {
        console.warn("Falha no beep:", e);
      }
    }

    function testSound() {
      try {
        if (!state.audioCtx) {
          state.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }
        if (state.audioCtx.state === "suspended") {
          state.audioCtx.resume();
        }
      } catch (e) {}

      beep(false);
      showStatus("sendStatus", "ok", "Som de teste reproduzido.");
    }

    function renderTargets() {
      const box = document.getElementById("targetButtons");
      box.innerHTML = "";

      state.sectors
        .filter((target) => target !== state.sector)
        .forEach((target) => {
          const wrapper = document.createElement("div");
          wrapper.className = "target-card";

          const normalBtn = document.createElement("button");
          normalBtn.className = "btn btn-target";
          normalBtn.textContent = "Chamar " + target;
          normalBtn.onclick = () => sendAlert(target, false);
          wrapper.appendChild(normalBtn);

          if (state.sector === "PASTOR" || state.sector === "PORTARIA") {
            const urgentBtn = document.createElement("button");
            urgentBtn.className = "btn btn-urgent";
            urgentBtn.textContent = "URGENTE " + target;
            urgentBtn.onclick = () => sendAlert(target, true);
            wrapper.appendChild(urgentBtn);
          }

          box.appendChild(wrapper);
        });
    }

    function formatTime(iso) {
      try {
        return new Date(iso).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
      } catch {
        return iso;
      }
    }

    function renderAlerts(alerts) {
      const box = document.getElementById("alertsBox");
      document.getElementById("pendingCount").textContent = String(alerts.length);
      const topbar = document.querySelector(".topbar");
      if (topbar) topbar.classList.toggle("has-pending", alerts.length > 0);

      if (!alerts.length) {
        box.innerHTML = '<p class="muted">Sem alertas pendentes.</p>';
        return;
      }

      box.innerHTML = "";
      alerts.forEach((a) => {
        const item = document.createElement("div");
        item.className = "alert-item" + (a.urgent ? " urgent" : "");
        item.innerHTML = `
          <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;">
            <strong>${a.from_sector} chamou ${a.to_sector}</strong>
            <span class="pill ${a.urgent ? "urgent" : ""}">${a.urgent ? "URGENTE" : "NORMAL"}</span>
          </div>
          <div class="muted" style="margin-top:4px;">De: ${a.from_name} | ${formatTime(a.created_at)}</div>
        `;
        const ackBtn = document.createElement("button");
        ackBtn.className = "btn btn-confirm";
        ackBtn.textContent = "Confirmar";
        ackBtn.onclick = () => ackAlert(a.id);
        item.appendChild(ackBtn);
        box.appendChild(item);
      });
    }

    async function sendAlert(toSector, urgent) {
      clearStatus("sendStatus");
      try {
        await api("/api/alert", {
          method: "POST",
          body: JSON.stringify({
            from_name: state.name,
            from_sector: state.sector,
            to_sector: toSector,
            urgent
          })
        });
        showStatus("sendStatus", "ok", `Enviado para ${toSector}.`);
      } catch (e) {
        showStatus("sendStatus", "err", e.message);
      }
    }

    async function ackAlert(alertId) {
      clearStatus("sendStatus");
      try {
        await api("/api/ack", {
          method: "POST",
          body: JSON.stringify({
            alert_id: alertId,
            ack_name: state.name,
            ack_sector: state.sector
          })
        });
        await pollAlerts();
      } catch (e) {
        showStatus("sendStatus", "err", e.message);
      }
    }

    async function pollAlerts() {
      if (!state.name || !state.sector) return;
      const data = await api("/api/alerts?sector=" + encodeURIComponent(state.sector));
      const alerts = data.alerts || [];

      alerts.forEach((a) => {
        if (!state.knownIds.has(a.id)) {
          beep(a.urgent);
          state.knownIds.add(a.id);
        }
      });

      const activeIds = new Set(alerts.map((a) => a.id));
      state.knownIds.forEach((id) => {
        if (!activeIds.has(id)) state.knownIds.delete(id);
      });

      renderAlerts(alerts);
    }

    function startPolling() {
      if (state.pollTimer) clearInterval(state.pollTimer);
      pollAlerts()
        .then(() => setConnectionStatus(true))
        .catch(() => setConnectionStatus(false));
      state.pollTimer = setInterval(() => {
        pollAlerts()
          .then(() => setConnectionStatus(true))
          .catch(() => setConnectionStatus(false));
      }, 1000);
    }

    function enterApp() {
      const name = document.getElementById("name").value.trim();
      const sector = document.getElementById("sector").value;
      if (!name) {
        showStatus("loginStatus", "err", "Informe seu nome.");
        return;
      }
      state.name = name;
      state.sector = sector;
      state.knownIds.clear();
      persistIdentity();

      document.getElementById("loginCard").classList.add("hidden");
      document.getElementById("app").classList.remove("hidden");
      document.getElementById("welcome").textContent = name + " (" + sector + ")";
      renderTargets();
      setConnectionStatus(true);

      try {
        if (!state.audioCtx) {
          state.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }
        if (state.audioCtx.state === "suspended") state.audioCtx.resume();
      } catch (e) {}

      startPolling();
    }

    function logout() {
      state.name = "";
      state.sector = "";
      state.knownIds.clear();
      if (state.pollTimer) clearInterval(state.pollTimer);
      state.pollTimer = null;

      document.getElementById("app").classList.add("hidden");
      document.getElementById("loginCard").classList.remove("hidden");
      clearStatus("sendStatus");
      clearStatus("loginStatus");
    }

    async function boot() {
      try {
        const cfg = await api("/api/config");
        initSectors(cfg.sectors || []);
        restoreIdentity();
      } catch (e) {
        showStatus("loginStatus", "err", "Erro ao carregar setores: " + e.message);
      }
      document.getElementById("enterBtn").onclick = enterApp;
      document.getElementById("logoutBtn").onclick = logout;
      document.getElementById("testSoundBtn").onclick = testSound;
    }

    boot();
  </script>
</body>
</html>
"""


def now_iso():
    return datetime.now().isoformat()


def json_response(handler, status_code, payload):
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status_code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def text_response(handler, status_code, payload, content_type="text/plain; charset=utf-8"):
    body = payload.encode("utf-8")
    handler.send_response(status_code)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            text_response(self, HTTPStatus.OK, INDEX_HTML, "text/html; charset=utf-8")
            return

        if path == "/api/config":
            json_response(self, HTTPStatus.OK, {"sectors": SECTORS})
            return

        if path == "/api/alerts":
            query = parse_qs(parsed.query)
            sector = (query.get("sector") or [""])[0].strip().upper()
            if sector not in SECTORS:
                json_response(self, HTTPStatus.BAD_REQUEST, {"error": "Setor invalido."})
                return

            with data_lock:
                pending = [asdict(a) for a in alerts if (not a.acknowledged and a.to_sector == sector)]
                pending.sort(key=lambda x: x["id"])

            json_response(self, HTTPStatus.OK, {"alerts": pending})
            return

        if path == "/health":
            json_response(self, HTTPStatus.OK, {"status": "ok", "time": now_iso()})
            return

        text_response(self, HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            data = json.loads(raw) if raw else {}
        except Exception:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "JSON invalido."})
            return

        if path == "/api/alert":
            self.handle_alert(data)
            return

        if path == "/api/ack":
            self.handle_ack(data)
            return

        text_response(self, HTTPStatus.NOT_FOUND, "Not found")

    def handle_alert(self, data):
        global next_alert_id

        from_name = str(data.get("from_name", "")).strip()
        from_sector = str(data.get("from_sector", "")).strip().upper()
        to_sector = str(data.get("to_sector", "")).strip().upper()
        urgent = bool(data.get("urgent", False))

        if not from_name:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "Nome obrigatorio."})
            return
        if from_sector not in SECTORS:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "Setor de origem invalido."})
            return
        if to_sector not in SECTORS:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "Setor de destino invalido."})
            return
        if from_sector == to_sector:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "Origem e destino nao podem ser iguais."})
            return
        if urgent and from_sector not in URGENT_ALLOWED:
            json_response(
                self,
                HTTPStatus.FORBIDDEN,
                {"error": "Somente PASTOR e PORTARIA podem enviar urgente."},
            )
            return

        now_ts = time.time()
        sender_key = f"{from_name.lower()}::{from_sector}::{urgent}"
        cooldown = COOLDOWN_URGENT_SECONDS if urgent else COOLDOWN_NORMAL_SECONDS

        with data_lock:
            last_ts = last_send_by_key.get(sender_key, 0)
            delta = now_ts - last_ts
            if delta < cooldown:
                wait = int(cooldown - delta) + 1
                json_response(
                    self,
                    HTTPStatus.TOO_MANY_REQUESTS,
                    {"error": f"Aguarde {wait}s para enviar outro alerta {'URGENTE' if urgent else 'NORMAL'}."},
                )
                return

            alert = Alert(
                id=next_alert_id,
                from_name=from_name,
                from_sector=from_sector,
                to_sector=to_sector,
                urgent=urgent,
                created_at=now_iso(),
            )
            alerts.append(alert)
            next_alert_id += 1
            last_send_by_key[sender_key] = now_ts

        json_response(self, HTTPStatus.OK, {"ok": True, "alert_id": alert.id})

    def handle_ack(self, data):
        try:
            alert_id = int(data.get("alert_id"))
        except Exception:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "alert_id invalido."})
            return

        ack_name = str(data.get("ack_name", "")).strip()
        ack_sector = str(data.get("ack_sector", "")).strip().upper()
        if not ack_name:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "Nome obrigatorio."})
            return
        if ack_sector not in SECTORS:
            json_response(self, HTTPStatus.BAD_REQUEST, {"error": "Setor invalido."})
            return

        with data_lock:
            target = None
            for a in alerts:
                if a.id == alert_id:
                    target = a
                    break

            if not target:
                json_response(self, HTTPStatus.NOT_FOUND, {"error": "Alerta nao encontrado."})
                return
            if target.acknowledged:
                json_response(self, HTTPStatus.CONFLICT, {"error": "Alerta ja confirmado."})
                return
            if target.to_sector != ack_sector:
                json_response(self, HTTPStatus.FORBIDDEN, {"error": "Somente o setor destino pode confirmar."})
                return

            target.acknowledged = True
            target.acknowledged_by = ack_name
            target.acknowledged_at = now_iso()

        json_response(self, HTTPStatus.OK, {"ok": True})


def main():
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    print(f"Servidor ativo em http://127.0.0.1:{PORT}")
    print(f"Na rede local: http://<IP-DO-PC>:{PORT}")
    print("Use Ctrl+C para encerrar.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
