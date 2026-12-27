import math
import os
from collections import defaultdict
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)


def size_of(n: int) -> str:
    return "BIG" if n >= 5 else "SMALL"


def color_of(n: int) -> str:
    if n in (0, 5):
        return "VIOLET"
    return "RED" if n % 2 == 0 else "GREEN"


def calc_streak(hist):
    if not hist:
        return "NONE", 0
    last_side = size_of(hist[-1])
    streak = 1
    for i in range(len(hist) - 2, -1, -1):
        if size_of(hist[i]) == last_side:
            streak += 1
        else:
            break
    return last_side, streak


def score_next_from_history(hist, orders=(4, 3, 2, 1)):
    """
    Zero-persistence pattern scorer operating strictly on the last 10 digits (0-9).
    Combines multi-order exact and BIG/SMALL window matching with recency weighting,
    soft mean-reversion, and streak guard.
    """
    clean_hist = [int(x) for x in hist if isinstance(x, (int, float)) and 0 <= int(x) <= 9][-10:]
    n = len(clean_hist)

    if n < 4:
        return {
            "ready": False,
            "verdict": "WAIT",
            "size_signal": "WAIT",
            "confidence": 0.0,
            "edge": 0.0,
            "big_prob": 50.0,
            "small_prob": 50.0,
            "color_bias": "-",
            "lucky_numbers": [],
            "streak_label": "NONE x0",
            "hits_summary": [],
            "reason": "कम से कम 4 (आदर्श रूप से 10) अंक डालें।",
        }

    digit_scores = defaultdict(float)
    size_scores = {"BIG": 0.0, "SMALL": 0.0}
    color_scores = {"RED": 0.0, "GREEN": 0.0, "VIOLET": 0.0}
    hits_summary = []

    # Mild Laplace smoothing
    for d in range(10):
        digit_scores[d] += 0.08
        size_scores[size_of(d)] += 0.08

    order_weights = {4: 4.5, 3: 2.8, 2: 1.6, 1: 0.6}

    for k in orders:
        if n <= k:
            continue
        target_exact = tuple(clean_hist[-k:])
        target_size = tuple(size_of(x) for x in clean_hist[-k:])
        base_w = order_weights.get(k, 1.0)
        exact_hits = 0
        size_hits = 0

        for i in range(n - k):
            nxt = clean_hist[i + k]
            distance = (n - 1) - (i + k)
            recency = math.exp(-distance / 6.0)

            window_exact = tuple(clean_hist[i : i + k])
            window_size = tuple(size_of(x) for x in clean_hist[i : i + k])

            if window_exact == target_exact:
                w = base_w * 1.8 * recency
                digit_scores[nxt] += w
                size_scores[size_of(nxt)] += w
                color_scores[color_of(nxt)] += w * 0.75
                exact_hits += 1
            elif window_size == target_size and k >= 2:
                w = base_w * 0.75 * recency
                digit_scores[nxt] += w
                size_scores[size_of(nxt)] += w
                color_scores[color_of(nxt)] += w * 0.35
                size_hits += 1

        if exact_hits or size_hits:
            hits_summary.append(f"L{k}(E:{exact_hits}/S:{size_hits})")

    # Soft mean-reversion across the 10-round window
    big_ratio = sum(1 for x in clean_hist if size_of(x) == "BIG") / n
    small_ratio = 1.0 - big_ratio
    size_scores["BIG"] += small_ratio * 0.45
    size_scores["SMALL"] += big_ratio * 0.45

    # Streak guard for runs >= 3
    last_side, streak = calc_streak(clean_hist)
    if streak >= 3:
        opp = "SMALL" if last_side == "BIG" else "BIG"
        size_scores[opp] += 0.65 * (streak - 2)

    total_size = size_scores["BIG"] + size_scores["SMALL"]
    big_prob = round((size_scores["BIG"] / total_size) * 100.0, 1) if total_size else 50.0
    small_prob = round(100.0 - big_prob, 1)

    size_signal = "BIG" if big_prob >= small_prob else "SMALL"
    edge = round(abs(big_prob - small_prob), 1)
    confidence = round(min(92.0, max(50.0, 50.0 + edge * 1.35)), 1)

    if edge < 4.0:
        verdict = "LOW EDGE / WAIT"
    elif edge < 10.0:
        verdict = "MODERATE BIAS"
    else:
        verdict = "STRONG BIAS"

    preferred_digits = [d for d in range(10) if size_of(d) == size_signal]
    anchor = 7.0 if size_signal == "BIG" else 2.0
    ranked_digits = sorted(
        preferred_digits,
        key=lambda d: (digit_scores[d], -abs(d - anchor)),
        reverse=True,
    )
    lucky_numbers = ranked_digits[:2]

    color_bias = max(color_scores.items(), key=lambda kv: kv[1])[0]

    return {
        "ready": True,
        "verdict": verdict,
        "size_signal": size_signal,
        "confidence": confidence,
        "edge": edge,
        "big_prob": big_prob,
        "small_prob": small_prob,
        "color_bias": color_bias,
        "lucky_numbers": lucky_numbers,
        "streak_label": f"{last_side} x{streak}",
        "hits_summary": hits_summary,
    }


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>10-Round Pattern Analyzer (Zero Save)</title>
  <style>
    :root {
      --bg: #090d12;
      --panel: #111822;
      --panel-2: #172130;
      --line: #263449;
      --text: #eef4fa;
      --muted: #93a6b8;
      --accent: #22d3ee;
      --good: #34d399;
      --warn: #fbbf24;
      --bad: #fb7185;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: system-ui, -apple-system, sans-serif;
      background: radial-gradient(circle at top, #132033, var(--bg) 58%);
      color: var(--text);
      padding: 16px;
      display: grid;
      place-items: center;
    }
    .shell {
      width: 100%;
      max-width: 520px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 18px;
    }
    .top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 14px;
    }
    .title { font-size: 18px; font-weight: 800; color: var(--accent); margin: 0; }
    .sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
    .clock {
      background: var(--panel-2);
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 8px 12px;
      text-align: right;
      font-family: monospace;
    }
    .clock .p { font-size: 12px; color: var(--accent); font-weight: 700; }
    .clock .t { font-size: 15px; color: var(--warn); font-weight: 800; }
    .hero {
      background: linear-gradient(135deg, #122436, #181c2e);
      border: 1px solid #2e4866;
      border-radius: 14px;
      padding: 14px;
      margin-bottom: 14px;
    }
    .hero-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
    .signal { font-size: 28px; font-weight: 900; color: var(--warn); }
    .signal.ready { color: var(--good); }
    .lucky-wrap { display: flex; gap: 8px; align-items: center; }
    .lucky-ball {
      width: 42px; height: 42px; border-radius: 50%;
      display: grid; place-items: center;
      font-weight: 900; font-size: 18px;
      background: rgba(52, 211, 153, 0.16);
      border: 1.5px solid var(--good);
      color: var(--good);
    }
    .bar {
      height: 10px; border-radius: 999px; overflow: hidden;
      background: #0b1017; border: 1px solid var(--line);
      display: flex; margin: 12px 0 8px;
    }
    .bar-big { background: var(--good); transition: width 0.25s; }
    .bar-small { background: var(--accent); transition: width 0.25s; }
    .meta-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 10px; }
    .mini {
      background: var(--panel-2); border: 1px solid var(--line);
      border-radius: 10px; padding: 8px 10px; font-size: 12px;
    }
    .mini span { display: block; color: var(--muted); font-size: 11px; }
    .box {
      background: var(--panel-2); border: 1px solid var(--line);
      border-radius: 12px; padding: 12px; margin-bottom: 12px;
    }
    .label { font-size: 12px; color: var(--muted); margin-bottom: 6px; display: block; }
    input {
      width: 100%; background: #0b1017; color: var(--text);
      border: 1px solid var(--line); border-radius: 9px;
      padding: 11px 12px; font-size: 16px; font-family: monospace; letter-spacing: 2px;
    }
    .row { display: flex; gap: 8px; margin-top: 10px; }
    button {
      flex: 1; border: 1px solid var(--line); background: #1f2d40;
      color: var(--text); padding: 10px 12px; border-radius: 9px;
      font-weight: 700; cursor: pointer; font-size: 14px;
    }
    button.primary { background: var(--good); color: #051610; border: none; }
    button.danger { background: #3b1c24; color: var(--bad); border-color: #6b2d3c; }
    .strip { display: flex; flex-wrap: wrap; gap: 6px; min-height: 36px; align-items: center; }
    .chip {
      font-family: monospace; font-size: 13px; font-weight: 700;
      padding: 4px 9px; border-radius: 7px;
      background: #0b1017; border: 1px solid var(--line);
    }
    .chip.red { color: var(--bad); }
    .chip.green { color: var(--good); }
    .chip.violet { color: #c084fc; }
    .foot { font-size: 11px; color: var(--muted); margin-top: 8px; line-height: 1.45; }
  </style>
</head>
<body>
  <div class="shell">
    <div class="top">
      <div>
        <h1 class="title">10-Round Pattern Analyzer</h1>
        <div class="sub">Zero Persistence • हर बार नए 10 रिजल्ट डालें</div>
      </div>
      <div class="clock">
        <div class="p" id="livePeriod">Loading...</div>
        <div class="t" id="secTime">60s</div>
      </div>
    </div>

    <div class="hero">
      <div class="hero-row">
        <div>
          <div style="font-size:11px; color:var(--muted);" id="verdictLabel">READY FOR 10 DIGITS</div>
          <div class="signal" id="predSize">WAIT</div>
        </div>
        <div class="lucky-wrap">
          <span style="font-size:12px; color:var(--muted);">2 Lucky:</span>
          <div id="luckyBoxes" style="display:flex; gap:6px;">-</div>
        </div>
      </div>
      <div class="bar">
        <div class="bar-big" id="barBig" style="width:50%;"></div>
        <div class="bar-small" id="barSmall" style="width:50%;"></div>
      </div>
      <div style="display:flex; justify-content:space-between; font-size:12px; color:var(--muted);">
        <span id="bigText">BIG: 50%</span>
        <span id="smallText">SMALL: 50%</span>
      </div>
      <div class="meta-grid">
        <div class="mini"><span>Color Bias</span><strong id="predColor">-</strong></div>
        <div class="mini"><span>Streak</span><strong id="predStreak">-</strong></div>
        <div class="mini"><span>Parsed / Edge</span><strong id="predEdge">0/10 • 0%</strong></div>
      </div>
      <div class="foot" id="matchDetails">पिछले 10 अंक डालकर Analyze दबाएँ। डेटा सेव नहीं होगा।</div>
    </div>

    <div class="box">
      <label class="label" for="tenInput">पिछले 10 रिजल्ट डालें (जैसे: 1445914485 या 1,4,4,5,9,1,4,4,8,5)</label>
      <input id="tenInput" type="text" inputmode="numeric" placeholder="10 digits (0-9)" oninput="previewDigits()" />
      <div class="row">
        <button class="primary" onclick="analyzeNow()">Analyze</button>
        <button class="danger" onclick="resetFresh()">Reset / Clear</button>
      </div>
    </div>

    <div class="box" style="margin-bottom:0;">
      <span class="label">Current Batch (अस्थायी — सेव नहीं होता)</span>
      <div class="strip" id="strip"></div>
      <div class="foot">डिस्क्लेमर: यह केवल सांख्यिकीय पैटर्न रुझान (Bias) है; किसी भी परिणाम या जीत की गारंटी नहीं है।</div>
    </div>
  </div>

  <script>
    function getIstPeriod() {
      const now = new Date();
      const ist = new Date(now.getTime() + (now.getTimezoneOffset() * 60000) + 19800000);
      const y = ist.getFullYear();
      const m = String(ist.getMonth() + 1).padStart(2, "0");
      const d = String(ist.getDate()).padStart(2, "0");
      const start = new Date(ist.getFullYear(), ist.getMonth(), ist.getDate());
      const mins = Math.floor((ist - start) / 60000);
      return `${y}${m}${d}1000${9671 + mins}`;
    }

    function tickClock() {
      const rem = 60 - new Date().getSeconds();
      document.getElementById("livePeriod").textContent = getIstPeriod();
      document.getElementById("secTime").textContent = `${rem === 60 ? 0 : rem}s`;
    }

    function parseTenDigits() {
      const raw = document.getElementById("tenInput").value || "";
      return (raw.match(/[0-9]/g) || []).map(Number).slice(-10);
    }

    function colorCls(n) {
      if (n === 0 || n === 5) return "violet";
      return n % 2 === 0 ? "red" : "green";
    }

    function previewDigits() {
      const digits = parseTenDigits();
      document.getElementById("predEdge").textContent = `${digits.length}/10 • -`;
      const strip = document.getElementById("strip");
      strip.innerHTML = digits.length
        ? digits.map(n => `<span class="chip ${colorCls(n)}">${n}</span>`).join("")
        : `<span style="color:var(--muted); font-size:12px;">कोई अंक नहीं</span>`;
    }

    async function analyzeNow() {
      const digits = parseTenDigits();
      previewDigits();
      if (digits.length < 4) {
        alert("कृपया कम से कम 4 (आदर्श रूप से 10) अंक डालें।");
        return;
      }

      try {
        const res = await fetch("/api/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ history: digits })
        });
        const data = await res.json();
        const p = data.prediction || {};

        document.getElementById("verdictLabel").textContent = `${p.verdict || "READY"} • ${p.confidence ?? 50}%`;
        const sigEl = document.getElementById("predSize");
        sigEl.textContent = p.size_signal || "WAIT";
        sigEl.className = p.ready ? "signal ready" : "signal";

        document.getElementById("luckyBoxes").innerHTML = (p.lucky_numbers || [])
          .map(n => `<div class="lucky-ball">${n}</div>`).join("") || "-";

        document.getElementById("barBig").style.width = `${p.big_prob ?? 50}%`;
        document.getElementById("barSmall").style.width = `${p.small_prob ?? 50}%`;
        document.getElementById("bigText").textContent = `BIG: ${p.big_prob ?? 50}%`;
        document.getElementById("smallText").textContent = `SMALL: ${p.small_prob ?? 50}%`;
        document.getElementById("predColor").textContent = p.color_bias || "-";
        document.getElementById("predStreak").textContent = p.streak_label || "-";
        document.getElementById("predEdge").textContent = `${data.count ?? digits.length}/10 • ${p.edge ?? 0}%`;
        document.getElementById("matchDetails").textContent =
          `Period: ${getIstPeriod()} | Hits: ${(p.hits_summary || []).join(" • ") || "Soft prior"}`;
      } catch {
        document.getElementById("matchDetails").textContent = "सर्वर से एनालिसिस नहीं हो पाया।";
      }
    }

    function resetFresh() {
      document.getElementById("tenInput").value = "";
      previewDigits();
      document.getElementById("verdictLabel").textContent = "READY FOR 10 DIGITS";
      const sigEl = document.getElementById("predSize");
      sigEl.textContent = "WAIT";
      sigEl.className = "signal";
      document.getElementById("luckyBoxes").textContent = "-";
      document.getElementById("barBig").style.width = "50%";
      document.getElementById("barSmall").style.width = "50%";
      document.getElementById("bigText").textContent = "BIG: 50%";
      document.getElementById("smallText").textContent = "SMALL: 50%";
      document.getElementById("predColor").textContent = "-";
      document.getElementById("predStreak").textContent = "-";
      document.getElementById("predEdge").textContent = "0/10 • -";
      document.getElementById("matchDetails").textContent = "डेटा मिट गया। नए 10 अंक डालकर Analyze दबाएँ।";
    }

    tickClock();
    setInterval(tickClock, 1000);
    previewDigits();
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    payload = request.get_json(silent=True) or {}
    incoming = payload.get("history", [])
    digits = [int(x) for x in incoming if isinstance(x, (int, float)) and 0 <= int(x) <= 9][-10:]
    return jsonify({
        "count": len(digits),
        "prediction": score_next_from_history(digits),
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
