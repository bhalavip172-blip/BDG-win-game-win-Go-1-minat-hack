import json
import math
import os
from collections import Counter, defaultdict
from flask import Flask, jsonify, render_template_string, request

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


def size_of(n: int) -> str:
    return "BIG" if n >= 5 else "SMALL"


def color_of(n: int) -> str:
    if n in (0, 5):
        return "VIOLET"
    return "RED" if n % 2 == 0 else "GREEN"


def score_next_from_history(hist, orders=(4, 3, 2, 1)):
    """
    Historical pattern matcher:
    - Exact window matches (length k) + size-pattern matches (BIG/SMALL)
    - Recency weighting so newer matches carry higher weight
    - Returns scores for digits 0-9, BIG/SMALL probabilities, and matched pattern summary
    """
    n = len(hist)
    digit_scores = defaultdict(float)
    size_scores = {"BIG": 0.0, "SMALL": 0.0}
    color_scores = {"RED": 0.0, "GREEN": 0.0, "VIOLET": 0.0}
    hits_summary = []

    if n < 3:
        return {
            "ready": False,
            "size_signal": "WAIT",
            "confidence": 0.0,
            "big_prob": 50.0,
            "small_prob": 50.0,
            "color_bias": "-",
            "lucky_numbers": [],
            "hits_summary": [],
            "reason": "कम से कम 3 राउंड का इतिहास चाहिए।",
        }

    # Global slight prior (Laplace smoothing)
    for d in range(10):
        digit_scores[d] += 0.05
        size_scores[size_of(d)] += 0.05

    order_weights = {4: 4.0, 3: 2.6, 2: 1.5, 1: 0.6}

    for k in orders:
        if n <= k:
            continue
        target_exact = tuple(hist[-k:])
        target_size = tuple(size_of(x) for x in hist[-k:])
        base_w = order_weights.get(k, 1.0)
        k_matches = 0

        for i in range(n - k):
            nxt = hist[i + k]
            # Recency factor (closer to current index = higher weight)
            distance = (n - 1) - (i + k)
            recency = math.exp(-distance / 18.0)

            window_exact = tuple(hist[i : i + k])
            window_size = tuple(size_of(x) for x in hist[i : i + k])

            if window_exact == target_exact:
                w = base_w * 1.6 * recency
                digit_scores[nxt] += w
                size_scores[size_of(nxt)] += w
                color_scores[color_of(nxt)] += w * 0.7
                k_matches += 1
            elif window_size == target_size and k >= 2:
                w = base_w * 0.75 * recency
                digit_scores[nxt] += w
                size_scores[size_of(nxt)] += w
                color_scores[color_of(nxt)] += w * 0.35
                k_matches += 1

        if k_matches > 0:
            hits_summary.append(f"L{k}:{k_matches}")

    # Last-round streak / mean-reversion guard (soft)
    last_size = size_of(hist[-1])
    streak = 1
    for i in range(n - 2, -1, -1):
        if size_of(hist[i]) == last_size:
            streak += 1
        else:
            break
    if streak >= 4:
        opposite = "SMALL" if last_size == "BIG" else "BIG"
        size_scores[opposite] += 0.65 * (streak - 3)

    total_size = size_scores["BIG"] + size_scores["SMALL"]
    big_prob = (size_scores["BIG"] / total_size) * 100.0 if total_size else 50.0
    small_prob = (size_scores["SMALL"] / total_size) * 100.0 if total_size else 50.0

    size_signal = "BIG" if big_prob >= small_prob else "SMALL"
    dominant_prob = max(big_prob, small_prob)
    confidence = round(min(92.0, max(50.0, dominant_prob)), 1)

    # Pick 2 lucky numbers aligned with dominant size_signal (fallback to top overall if needed)
    preferred_digits = [d for d in range(10) if size_of(d) == size_signal]
    ranked_preferred = sorted(preferred_digits, key=lambda d: (digit_scores[d], -abs(d - 4.5)), reverse=True)
    lucky_two = ranked_preferred[:2]

    if len(lucky_two) < 2:
        ranked_all = sorted(range(10), key=lambda d: digit_scores[d], reverse=True)
        for d in ranked_all:
            if d not in lucky_two:
                lucky_two.append(d)
            if len(lucky_two) == 2:
                break

    color_bias = max(color_scores.items(), key=lambda kv: kv[1])[0] if color_scores else "-"

    return {
        "ready": True,
        "size_signal": size_signal,
        "confidence": confidence,
        "big_prob": round(big_prob, 1),
        "small_prob": round(small_prob, 1),
        "color_bias": color_bias,
        "lucky_numbers": lucky_two,
        "streak_size": f"{last_size} x{streak}",
        "hits_summary": hits_summary,
        "digit_scores": {str(k): round(v, 2) for k, v in sorted(digit_scores.items())},
    }


def walk_forward_backtest(hist):
    """Evaluates BIG/SMALL hit-rate on the saved history using prior rounds only."""
    if len(hist) < 8:
        return {"evaluated": 0, "hits": 0, "hit_rate": None}

    hits = 0
    evaluated = 0
    for idx in range(5, len(hist)):
        prefix = hist[:idx]
        actual_size = size_of(hist[idx])
        res = score_next_from_history(prefix)
        if not res["ready"]:
            continue
        evaluated += 1
        if res["size_signal"] == actual_size:
            hits += 1

    rate = round((hits / evaluated) * 100.0, 1) if evaluated else None
    return {"evaluated": evaluated, "hits": hits, "hit_rate": rate}


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>50-Round Pattern Matcher (IST)</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0d1114; color: #e8eef0; margin: 0; padding: 14px; display: grid; place-items: center; min-height: 100vh; }
    .card { width: 100%; max-width: 500px; background: #161c20; border: 1px solid #2b383f; border-radius: 12px; padding: 16px; box-sizing: border-box; }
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
    .kpi { display: flex; justify-content: space-between; font-size: 13px; margin: 6px 0; gap: 8px; }
    .big-out { font-size: 20px; font-weight: 800; color: #f6c343; }
    .big-out.ready { color: #5ce1a0; }
    .lucky-pill { display: inline-block; background: #1b2f28; color: #5ce1a0; border: 1px solid #2f6f52; padding: 3px 10px; border-radius: 999px; font-weight: 800; margin-left: 6px; }
    .history-strip { font-family: monospace; font-size: 12px; line-height: 1.7; background: #0c1013; padding: 8px; border-radius: 8px; max-height: 115px; overflow-y: auto; word-break: break-word; }
    .badge { display: inline-block; padding: 2px 6px; border-radius: 4px; font-size: 11px; margin: 2px; background: #1f2b32; }
    .badge.red { color: #ff7b8a; border: 1px solid rgba(255,123,138,0.35); }
    .badge.green { color: #5ce1a0; border: 1px solid rgba(92,225,160,0.35); }
    .badge.violet { color: #d89bff; border: 1px solid rgba(216,155,255,0.45); }
    .details { font-size: 12px; color: #a9bac2; margin-top: 8px; border-top: 1px dashed #28353c; padding-top: 6px; line-height: 1.45; }
  </style>
</head>
<body>
  <div class="card">
    <h2>50-Round Historical Pattern Matcher</h2>
    <div class="sub">Multi-Order Pattern + BIG/SMALL + 2 Lucky Numbers • Max 50 FIFO</div>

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
      <span class="label">1) Bulk नंबर डालें (50 से ज़्यादा होने पर सबसे पुराना 1-by-1 हटेगा)</span>
      <textarea id="bulkInput" placeholder="जैसे: 1448549144... या 1,4,4,5"></textarea>
      <div class="row" style="margin-top:8px;">
        <button onclick="saveBulkOnly()" style="flex:1;">Save Bulk & Analyze</button>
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
      <div class="kpi"><span>Size Signal (BIG 5-9 / SMALL 0-4):</span><span class="big-out" id="predSize">WAIT</span></div>
      <div class="kpi"><span>Lucky Numbers (Top 2):</span><span id="predLucky">-</span></div>
      <div class="kpi"><span>Color Bias:</span><strong id="predColor">-</strong></div>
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
    let currentHist = [];

    function getWinGoLivePeriod() {
      const now = new Date();
      const utcTime = now.getTime() + (now.getTimezoneOffset() * 60000);
      const istTime = new Date(utcTime + (3600000 * 5.5));
      const y = istTime.getFullYear();
      const m = String(istTime.getMonth() + 1).padStart(2, "0");
      const d = String(istTime.getDate()).padStart(2, "0");
      const startOfDay = new Date(istTime.getFullYear(), istTime.getMonth(), istTime.getDate());
      const mins = Math.floor((istTime - startOfDay) / 60000);
      return `${y}${m}${d}1000${9671 + mins}`;
    }

    function tickClock() {
      const now = new Date();
      const sec = 60 - now.getSeconds();
      document.getElementById("livePeriod").textContent = getWinGoLivePeriod();
      document.getElementById("secTime").textContent = `${sec === 60 ? 0 : sec}s`;
    }

    function colorClass(n) {
      if (n === 0 || n === 5) return "violet";
      return n % 2 === 0 ? "red" : "green";
    }

    function renderHistory(hist) {
      currentHist = hist.slice(-MAX_LEN);
      localStorage.setItem(HIST_KEY, JSON.stringify(currentHist));
      document.getElementById("count").textContent = currentHist.length;
      const strip = document.getElementById("historyStrip");
      if (!currentHist.length) {
        strip.textContent = "अभी कोई डेटा नहीं है।";
        return;
      }
      strip.innerHTML = currentHist
        .map((n, idx) => `<span class="badge ${colorClass(n)}" title="#${idx + 1}">${n}</span>`)
        .join("");
    }

    async function syncHistory(hist, mode = "set") {
      try {
        const res = await fetch("/api/history", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mode, history: hist })
        });
        const data = await res.json();
        if (Array.isArray(data.history)) {
          renderHistory(data.history);
          return data.history;
        }
      } catch {}
      renderHistory(hist);
      return hist;
    }

    async function bootHistory() {
      let localHist = [];
      try {
        localHist = JSON.parse(localStorage.getItem(HIST_KEY) || "[]");
      } catch {}
      try {
        const res = await fetch("/api/history");
        const data = await res.json();
        if (Array.isArray(data.history) && data.history.length > 0) {
          renderHistory(data.history);
        } else if (localHist.length > 0) {
          await syncHistory(localHist, "set");
        } else {
          renderHistory([]);
        }
      } catch {
        renderHistory(localHist);
      }
      await runAnalyzeOnly();
    }

    async function saveBulkOnly() {
      const digits = (document.getElementById("bulkInput").value.match(/[0-9]/g) || []).map(Number);
      if (!digits.length) {
        alert("कृपया 0–9 के अंक डालें।");
        return;
      }
      const nextHist = currentHist.concat(digits).slice(-MAX_LEN);
      await syncHistory(nextHist, "set");
      await runAnalyzeOnly();
    }

    async function addAndAnalyze() {
      const inp = document.getElementById("singleInput");
      const val = Number(inp.value);
      if (!Number.isInteger(val) || val < 0 || val > 9) {
        alert("0 से 9 के बीच नंबर डालें।");
        return;
      }
      const nextHist = currentHist.concat([val]).slice(-MAX_LEN);
      inp.value = "";
      await syncHistory(nextHist, "set");
      await runAnalyzeOnly();
    }

    async function undoLast() {
      if (!currentHist.length) return;
      const nextHist = currentHist.slice(0, -1);
      await syncHistory(nextHist, "set");
      await runAnalyzeOnly();
    }

    async function clearAll() {
      await syncHistory([], "clear");
      document.getElementById("predSize").textContent = "WAIT";
      document.getElementById("predSize").className = "big-out";
      document.getElementById("predLucky").textContent = "-";
      document.getElementById("predColor").textContent = "-";
      document.getElementById("backtestRate").textContent = "-";
      document.getElementById("matchType").textContent = "LOCKED";
      document.getElementById("matchDetails").textContent = "इतिहास रीसेट हो गया।";
    }

    async function runAnalyzeOnly() {
      document.getElementById("analyzedPeriod").textContent = getWinGoLivePeriod();
      try {
        const res = await fetch("/api/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ history: currentHist })
        });
        const data = await res.json();
        const pred = data.prediction || {};
        const bt = data.backtest || {};

        const statusEl = document.getElementById("matchType");
        const sizeEl = document.getElementById("predSize");
        const luckyEl = document.getElementById("predLucky");

        if (!pred.ready) {
          statusEl.textContent = "NEED MORE DATA";
          sizeEl.textContent = "WAIT";
          sizeEl.className = "big-out";
          luckyEl.textContent = "-";
          document.getElementById("predColor").textContent = "-";
          document.getElementById("backtestRate").textContent = "-";
          document.getElementById("matchDetails").textContent = pred.reason || "कम से कम 3 राउंड डालें।";
          return;
        }

        statusEl.textContent = `ACTIVE (${pred.confidence}% bias)`;
        sizeEl.textContent = `${pred.size_signal} (${pred.size_signal === "BIG" ? pred.big_prob : pred.small_prob}%)`;
        sizeEl.className = "big-out ready";

        const lucky = Array.isArray(pred.lucky_numbers) ? pred.lucky_numbers : [];
        luckyEl.innerHTML = lucky.map(n => `<span class="lucky-pill">${n}</span>`).join("");

        document.getElementById("predColor").textContent = pred.color_bias || "-";
        document.getElementById("backtestRate").textContent =
          bt.hit_rate !== null && bt.hit_rate !== undefined
            ? `${bt.hit_rate}% (${bt.hits}/${bt.evaluated})`
            : "कम डेटा";

        const matches = (pred.hits_summary || []).join(", ") || "General history";
        document.getElementById("matchDetails").textContent =
          `BIG: ${pred.big_prob}% | SMALL: ${pred.small_prob}% | Streak: ${pred.streak_size} | Matches: ${matches}`;
      } catch {
        document.getElementById("matchDetails").textContent = "Analyze API से कनेक्ट नहीं हो पाया।";
      }
    }

    tickClock();
    setInterval(tickClock, 1000);
    bootHistory();
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/history", methods=["GET", "POST"])
def api_history():
    if request.method == "GET":
        return jsonify({"history": load_server_history()})

    payload = request.get_json(silent=True) or {}
    mode = payload.get("mode", "set")
    if mode == "clear":
        saved = save_server_history([])
        return jsonify({"history": saved})

    incoming = payload.get("history", [])
    clean = [int(x) for x in incoming if isinstance(x, (int, float)) and 0 <= int(x) <= 9]
    saved = save_server_history(clean)
    return jsonify({"history": saved})


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    payload = request.get_json(silent=True) or {}
    incoming = payload.get("history")
    if isinstance(incoming, list) and incoming:
        hist = [int(x) for x in incoming if isinstance(x, (int, float)) and 0 <= int(x) <= 9][-MAX_HISTORY:]
    else:
        hist = load_server_history()

    prediction = score_next_from_history(hist)
    backtest = walk_forward_backtest(hist)
    return jsonify({
        "count": len(hist),
        "prediction": prediction,
        "backtest": backtest,
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
