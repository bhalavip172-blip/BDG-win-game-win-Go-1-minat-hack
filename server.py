import os
import json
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
  <title>50-Round Persistent Pattern Matcher (IST)</title>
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
    <h2>50-Round Persistent Matcher</h2>
    <div class="sub">Max 50 FIFO Window • Restart/Reload Safe Sync • बिना Analyze कोई सिग्नल नहीं</div>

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
      if (!digits || !digits.length) return alert("0–9 के अंक डालें।");
      const incoming = digits.map(Number);
      const nextHist = saveLocalHistory(loadLocalHistory().concat(incoming));
      document.getElementById("bulkInput").value = "";
      renderHistory(nextHist);
      await syncHistoryWithServer(nextHist, "set");
    }

    async function addAndAnalyze() {
      const input = document.getElementById("singleInput");
      const raw = input.value.trim();
      const v = Number(raw);
      if (raw === "" || !Number.isInteger(v) || v < 0 || v > 9) {
        return alert("0–9 के बीच करंट विनिंग नंबर डालें।");
      }
      const nextHist = saveLocalHistory(loadLocalHistory().concat([v]));
      input.value = "";
      renderHistory(nextHist);
      await syncHistoryWithServer(nextHist, "set");
      await runAnalyzeOnly();
    }

    async function runAnalyzeOnly() {
      const hist = loadLocalHistory();
      const period = getWinGoLivePeriod();
      try {
        const res = await fetch("/api/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ history: hist, period })
        });
        const data = await res.json();
        localStorage.setItem(ANALYSIS_KEY, JSON.stringify(data));
        renderAnalysis(data);
      } catch {
        alert("सर्वर से एनालिसिस नहीं हो सका।");
      }
    }

    async function undoLast() {
      const hist = loadLocalHistory();
      if (!hist.length) return;
      hist.pop();
      const nextHist = saveLocalHistory(hist);
      renderHistory(nextHist);
      await syncHistoryWithServer(nextHist, "set");
    }

    async function clearAll() {
      if (!confirm("सिर्फ़ Reset दबाने पर ही पूरा डेटा मिटेगा। क्या आप सच में मिटाना चाहते हैं?")) return;
      localStorage.removeItem(HIST_KEY);
      localStorage.removeItem(ANALYSIS_KEY);
      await syncHistoryWithServer([], "clear");
      renderHistory([]);
      renderAnalysis(null);
    }

    function renderHistory(hist = loadLocalHistory()) {
      document.getElementById("count").textContent = hist.length;
      const strip = document.getElementById("historyStrip");
      strip.innerHTML = hist.length
        ? hist.map(n => `<span class="badge ${colorClass(n)}">${n}</span>`).join("")
        : "अभी कोई डेटा नहीं है।";
      strip.scrollTop = strip.scrollHeight;
    }

    function renderAnalysis(res) {
      const sizeEl = document.getElementById("predSize");
      if (!res) {
        document.getElementById("analyzedPeriod").textContent = "-";
        document.getElementById("matchType").textContent = "LOCKED";
        sizeEl.textContent = "WAIT";
        sizeEl.classList.remove("ready");
        document.getElementById("predColor").textContent = "-";
        document.getElementById("predNum").textContent = "-";
        document.getElementById("backtestRate").textContent = "-";
        document.getElementById("matchDetails").textContent = "करंट विनिंग नंबर डालकर Add & Analyze दबाएँ।";
        return;
      }
      document.getElementById("analyzedPeriod").textContent = res.period || "-";
      document.getElementById("matchType").textContent = res.status;
      sizeEl.textContent = res.size;
      sizeEl.classList.toggle("ready", Boolean(res.ready));
      document.getElementById("predColor").textContent = res.color || "-";
      document.getElementById("predNum").textContent = res.number || "-";
      document.getElementById("backtestRate").textContent = res.backtest || "-";
      document.getElementById("matchDetails").textContent = res.details;
    }

    function syncClock() {
      const secNow = new Date().getSeconds();
      let timeLeft = 60 - secNow;
      if (timeLeft === 60) timeLeft = 0;
      document.getElementById("secTime").innerText = timeLeft + "s";

      const currentPeriod = getWinGoLivePeriod();
      document.getElementById("livePeriod").innerText = currentPeriod;

      if (lastPeriod && currentPeriod !== lastPeriod) {
        localStorage.removeItem(ANALYSIS_KEY);
        renderAnalysis(null);
      }
      lastPeriod = currentPeriod;
    }

    try {
      renderAnalysis(JSON.parse(localStorage.getItem(ANALYSIS_KEY) || "null"));
    } catch {
      renderAnalysis(null);
    }
    bootHistory();
    syncClock();
    setInterval(syncClock, 1000);
  </script>
</body>
</html>
"""

def digit_color(n):
    if n == 0:
        return "VIOLET+RED"
    if n == 5:
        return "VIOLET+GREEN"
    return "RED" if n % 2 == 0 else "GREEN"

def ensemble_analyze(hist, period_str=""):
    size_scores = {"BIG": 0.0, "SMALL": 0.0}
    color_scores = {"RED": 0.0, "GREEN": 0.0}
    num_scores = {i: 0.2 for i in range(10)}
    notes = []

    n_len = len(hist)
    sizes = ["B" if x >= 5 else "S" for x in hist]

    for window, weight in [(3, 3.0), (2, 1.8), (1, 0.9)]:
        if n_len > window:
            pat = hist[-window:]
            hits = 0
            for i in range(n_len - window):
                if hist[i:i + window] == pat:
                    nxt = hist[i + window]
                    recency = 0.7 + 0.6 * ((i + window) / n_len)
                    num_scores[nxt] += weight * recency
                    size_scores["BIG" if nxt >= 5 else "SMALL"] += weight * recency
                    c = digit_color(nxt)
                    if "RED" in c:
                        color_scores["RED"] += 0.7 * recency
                    if "GREEN" in c:
                        color_scores["GREEN"] += 0.7 * recency
                    hits += 1
            if hits:
                notes.append(f"{window}D[{''.join(map(str, pat))}]×{hits}")
                break

    zero_b = zero_s = 0
    for i in range(n_len - 1):
        if hist[i] == 0:
            if hist[i + 1] >= 5:
                zero_b += 1
            else:
                zero_s += 1
    if (zero_b + zero_s) > 0:
        tot_z = zero_b + zero_s
        size_scores["BIG"] += (zero_b / tot_z) * 1.6
        size_scores["SMALL"] += (zero_s / tot_z) * 1.6
        notes.append(f"After0(B:{zero_b}/S:{zero_s})")

    recent = hist[-12:]
    red_c = sum(1 for x in recent if "RED" in digit_color(x))
    green_c = sum(1 for x in recent if "GREEN" in digit_color(x))
    if (red_c + green_c) > 0:
        color_scores["RED"] += (red_c / (red_c + green_c)) * 1.2
        color_scores["GREEN"] += (green_c / (red_c + green_c)) * 1.2

    if sizes:
        last_s = sizes[-1]
        streak = 1
        for i in range(len(sizes) - 2, -1, -1):
            if sizes[i] == last_s:
                streak += 1
            else:
                break
        if streak >= 3:
            flip = "SMALL" if last_s == "B" else "BIG"
            size_scores[flip] += 1.3
            notes.append(f"Streak{last_s}x{streak}->Flip")

    p_digits = [int(c) for c in period_str if c.isdigit()]
    if p_digits:
        p_mod = sum(p_digits[-4:]) % 10
        size_scores["BIG" if p_mod >= 5 else "SMALL"] += 0.4
        num_scores[p_mod] += 0.4

    b_score, s_score = size_scores["BIG"], size_scores["SMALL"]
    total_s = b_score + s_score
    if b_score > s_score:
        pick_size = "BIG (5-9)"
        share = round((b_score / total_s) * 100, 1) if total_s else 50.0
    elif s_score > b_score:
        pick_size = "SMALL (0-4)"
        share = round((s_score / total_s) * 100, 1) if total_s else 50.0
    else:
        pick_size = "BIG (5-9)" if color_scores["GREEN"] >= color_scores["RED"] else "SMALL (0-4)"
        share = 50.0

    if color_scores["RED"] > color_scores["GREEN"]:
        pick_color = f"RED ({red_c}R/{green_c}G)"
    elif color_scores["GREEN"] > color_scores["RED"]:
        pick_color = f"GREEN ({green_c}G/{red_c}R)"
    else:
        pick_color = "BALANCED"

    candidates = range(5, 10) if pick_size.startswith("BIG") else range(0, 5)
    best_num = max(candidates, key=lambda k: (num_scores[k], -k))

    return pick_size, share, pick_color, best_num, " | ".join(notes) if notes else "Base Chart"

def backtest_rate(hist, window=20):
    if len(hist) < 8:
        return "Need 8+ rounds"
    start = max(5, len(hist) - window)
    hits = total = 0
    for i in range(start, len(hist)):
        sub = hist[:i]
        pick_size, _, _, _, _ = ensemble_analyze(sub)
        actual = "BIG (5-9)" if hist[i] >= 5 else "SMALL (0-4)"
        if pick_size == actual:
            hits += 1
        total += 1
    return f"{round((hits / total) * 100, 1)}% ({hits}/{total})"

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route("/api/history", methods=["GET", "POST"])
def api_history():
    if request.method == "GET":
        return jsonify({"history": load_server_history()})

    data = request.get_json(silent=True) or {}
    mode = data.get("mode", "set")
    if mode == "clear":
        saved = save_server_history([])
        return jsonify({"history": saved})

    raw = data.get("history", [])
    clean = []
    for item in raw:
        if isinstance(item, int) and 0 <= item <= 9:
            clean.append(item)
        elif isinstance(item, str) and item.isdigit() and len(item) == 1:
            clean.append(int(item))
    saved = save_server_history(clean)
    return jsonify({"history": saved})

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data = request.get_json(silent=True) or {}
    period = str(data.get("period", ""))
    raw_hist = data.get("history", [])

    hist = []
    for item in raw_hist:
        if isinstance(item, int) and 0 <= item <= 9:
            hist.append(item)
        elif isinstance(item, str) and item.isdigit() and len(item) == 1:
            hist.append(int(item))
    hist = hist[-MAX_HISTORY:]

    if len(hist) < 4:
        return jsonify({
            "period": period,
            "status": "INSUFFICIENT DATA",
            "size": "WAIT",
            "color": "-",
            "number": "-",
            "backtest": backtest_rate(hist),
            "ready": False,
            "details": "कम से कम 4 नंबर डालें ताकि चार्ट और पैटर्न एनालिसिस चल सके।"
        })

    pick_size, share, pick_color, best_num, notes = ensemble_analyze(hist, period)
    bt = backtest_rate(hist, window=20)

    return jsonify({
        "period": period,
        "status": f"ENSEMBLE ({share}%)",
        "size": pick_size,
        "color": pick_color,
        "number": f"{best_num} ({digit_color(best_num)})",
        "backtest": bt,
        "ready": True,
        "details": f"Signals: {notes}"
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
