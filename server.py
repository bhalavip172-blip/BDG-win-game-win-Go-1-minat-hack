import os
import json
import math
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

MAX_HISTORY = 50
DATA_FILE = os.environ.get("HISTORY_STORE_PATH", "history_50_store.json")


def load_server_history():
    try:
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    clean = [int(x) for x in data if isinstance(x, int) and 0 <= x <= 9]
                    return clean[-MAX_HISTORY:]
    except Exception:
        pass
    return []


def save_server_history(hist):
    trimmed = [int(x) for x in hist if isinstance(x, int) and 0 <= x <= 9][-MAX_HISTORY:]
    parent = os.path.dirname(DATA_FILE)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(trimmed, f)
    return trimmed


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>50-Round Nearest Pattern Matcher (IST)</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0d1114; color: #e8eef0; margin: 0; padding: 14px; display: grid; place-items: center; min-height: 100vh; }
    .card { width: 100%; max-width: 480px; background: #161c20; border: 1px solid #2b383f; border-radius: 12px; padding: 16px; box-sizing: border-box; }
    h2 { margin: 0 0 4px; font-size: 18px; color: #5ce1a0; }
    .sub { color: #9fb0b8; font-size: 12px; margin-bottom: 12px; }
    .live-bar { display: flex; justify-content: space-between; align-items: center; background: #0e1317; border: 1px solid #25333a; padding: 10px 12px; border-radius: 8px; margin-bottom: 12px; font-family: monospace; }
    .section { background: #101518; border: 1px solid #25333a; border-radius: 10px; padding: 12px; margin-bottom: 12px; }
    .label { font-size: 12px; color: #9fb0b8; margin-bottom: 6px; display: block; }
    .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    input, textarea, button { padding: 10px; border-radius: 8px; border: 1px solid #32424a; font-size: 14px; box-sizing: border-box; }
    input, textarea { width: 100%; background: #0c1013; color: #fff; }
    textarea { resize: vertical; min-height: 48px; font-family: monospace; }
    button { background: #1fa668; color: #07130d; font-weight: 700; cursor: pointer; border: none; white-space: nowrap; }
    button.secondary { background: #263238; color: #dce6ea; }
    button.danger { background: #4a2328; color: #ffb3b8; }
    .kpi { display: flex; justify-content: space-between; font-size: 13px; margin: 5px 0; }
    .big-out { font-size: 20px; font-weight: 800; color: #f6c343; }
    .big-out.ready { color: #5ce1a0; }
    .history-strip { font-family: monospace; font-size: 12px; line-height: 1.7; background: #0c1013; padding: 8px; border-radius: 8px; max-height: 110px; overflow-y: auto; word-break: break-word; }
    .badge { display: inline-block; padding: 2px 6px; border-radius: 4px; font-size: 11px; margin: 2px; background: #1f2b32; }
    .badge.red { color: #ff7b8a; border: 1px solid rgba(255,123,138,0.35); }
    .badge.green { color: #5ce1a0; border: 1px solid rgba(92,225,160,0.35); }
    .badge.violet { color: #d89bff; border: 1px solid rgba(216,155,255,0.45); }
    .details { font-size: 12px; color: #a9bac2; margin-top: 8px; border-top: 1px dashed #28353c; padding-top: 6px; line-height: 1.45; }
  </style>
</head>
<body>
  <div class="card">
    <h2>50-Round Nearest Matcher</h2>
    <div class="sub">Nearest-First Pattern • Max 50 FIFO • बिना Analyze कोई सिग्नल नहीं</div>

    <div class="live-bar">
      <div>
        <div style="font-size:10px; color:#8ea0a8;">Current IST Period</div>
        <div id="livePeriod" style="font-size:14px; font-weight:bold; color:#38bdf8;">Loading...</div>
      </div>
      <div style="text-align:right;">
        <div style="font-size:10px; color:#8ea0a8;">Timer</div>
        <div id="secTime" style="font-size:16px; font-weight:bold; color:#f43f5e;">60s</div>
      </div>
    </div>

    <div class="section">
      <span class="label">1) शुरुआत में Bulk नंबर डालें (50 से ज़्यादा होने पर सबसे पुराना 1-by-1 हटेगा)</span>
      <textarea id="bulkInput" placeholder="जैसे: 1448549144... या 1,4,4,5"></textarea>
      <div class="row" style="margin-top:8px;">
        <button onclick="saveBulkOnly()" style="flex:1;">Save Bulk (Max 50)</button>
        <button class="danger" onclick="clearAll()">Reset / Clear All</button>
      </div>
    </div>

    <div class="section">
      <span class="label">2) करंट पीरियड का विनिंग नंबर डालें (0–9)</span>
      <div class="row">
        <input id="singleInput" type="number" min="0" max="9" placeholder="Current Winning (0-9)" />
        <button onclick="addAndAnalyze()">Add & Analyze</button>
        <button class="secondary" onclick="runAnalyzeOnly()">Analyze</button>
        <button class="secondary" onclick="undoLast()">Undo</button>
      </div>
    </div>

    <div class="section">
      <div class="kpi"><span>Period At Analyze:</span><strong id="analyzedPeriod">-</strong></div>
      <div class="kpi"><span>Status:</span><strong id="matchType" style="color:#f6c343;">LOCKED</strong></div>
      <div class="kpi"><span>Size Signal:</span><span class="big-out" id="predSize">WAIT</span></div>
      <div class="kpi"><span>Color Bias:</span><strong id="predColor">-</strong></div>
      <div class="kpi"><span>Number Candidate:</span><strong id="predNum">-</strong></div>
      <div class="kpi"><span>Backtest Hit-Rate:</span><strong id="backtestRate">-</strong></div>
      <div class="details" id="matchDetails">करंट विनिंग नंबर डालकर Add & Analyze दबाएँ।</div>
    </div>

    <div class="section" style="margin-bottom:0;">
      <span class="label">Saved History (<span id="count">0</span>/50 राउंड सेव):</span>
      <div class="history-strip" id="historyStrip">अभी कोई डेटा नहीं है।</div>
    </div>
  </div>

  <script>
    const MAX_LEN = 50;
    const HIST_KEY = "matcher_50_hist_v1";
    const ANALYSIS_KEY = "matcher_50_analysis_v1";
    let lastPeriod = "";

    function getWinGoLivePeriod() {
      const now = new Date();
      const utcTime = now.getTime() + (now.getTimezoneOffset() * 60000);
      const istTime = new Date(utcTime + (3600000 * 5.5));
      const year = istTime.getFullYear();
      const month = String(istTime.getMonth() + 1).padStart(2, "0");
      const day = String(istTime.getDate()).padStart(2, "0");
      const dateStr = `${year}${month}${day}`;
      const startOfDay = new Date(istTime.getFullYear(), istTime.getMonth(), istTime.getDate());
      const totalMinutesToday = Math.floor((istTime - startOfDay) / 60000);
      const exactPeriodNum = 9671 + totalMinutesToday;
      return `${dateStr}1000${exactPeriodNum}`;
    }

    function colorClass(n) {
      if (n === 0 || n === 5) return "violet";
      return n % 2 === 0 ? "red" : "green";
    }

    function loadLocalHistory() {
      try {
        const arr = JSON.parse(localStorage.getItem(HIST_KEY) || "[]");
        return Array.isArray(arr) ? arr.slice(-MAX_LEN) : [];
      } catch {
        return [];
      }
    }

    function saveLocalHistory(arr) {
      const trimmed = arr.slice(-MAX_LEN);
      localStorage.setItem(HIST_KEY, JSON.stringify(trimmed));
      return trimmed;
    }

    async function syncHistoryWithServer(hist, mode = "set") {
      try {
        const res = await fetch("/api/history", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mode, history: hist })
        });
        const data = await res.json();
        if (Array.isArray(data.history)) {
          const merged = saveLocalHistory(data.history);
          renderHistory(merged);
          return merged;
        }
      } catch {}
      return hist;
    }

    async function bootHistory() {
      let localHist = loadLocalHistory();
      try {
        const res = await fetch("/api/history");
        const data = await res.json();
        const srvHist = Array.isArray(data.history) ? data.history.slice(-MAX_LEN) : [];
        if (srvHist.length > 0) {
          localHist = saveLocalHistory(srvHist);
        } else if (localHist.length > 0) {
          await syncHistoryWithServer(localHist, "set");
        }
      } catch {}
      renderHistory(localHist);
    }

    async function saveBulkOnly() {
      const digits = document.getElementById("bulkInput").value.match(/[0-9]/g);
      if (!digits || !digits.length) return alert("0–9 के
