import os
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Strict Pattern Matcher (IST Period)</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0d1114; color: #e8eef0; margin: 0; padding: 14px; display: grid; place-items: center; min-height: 100vh; }
    .card { width: 100%; max-width: 460px; background: #161c20; border: 1px solid #2b383f; border-radius: 12px; padding: 16px; box-sizing: border-box; }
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
    .history-strip { font-family: monospace; font-size: 13px; line-height: 1.7; background: #0c1013; padding: 8px; border-radius: 8px; max-height: 90px; overflow-y: auto; word-break: break-word; }
    .badge { display: inline-block; padding: 2px 6px; border-radius: 4px; font-size: 11px; margin: 2px; background: #1f2b32; }
    .badge.big { color: #f6c343; }
    .badge.small { color: #67d3ff; }
    .details { font-size: 12px; color: #a9bac2; margin-top: 8px; border-top: 1px dashed #28353c; padding-top: 6px; }
  </style>
</head>
<body>
  <div class="card">
    <h2>Strict Pattern Matcher (IST Period)</h2>
    <div class="sub">IST 1-मिनट पीरियड ऑटो सिंक • सिग्नल सिर्फ़ Analyze दबाने पर (कोई रैंडम अनुमान नहीं)</div>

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
      <span class="label">1) शुरुआत में 20+ नंबर एक साथ डालें (सिर्फ़ Save होगा, एनालाइज़ नहीं)</span>
      <textarea id="bulkInput" placeholder="जैसे: 1448549144... या 1,4,4,5"></textarea>
      <div class="row" style="margin-top:8px;">
        <button onclick="saveBulkOnly()" style="flex:1;">Save Bulk</button>
        <button class="danger" onclick="clearAll()">Clear All</button>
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
      <div class="kpi"><span>Match Status:</span><strong id="matchType" style="color:#f6c343;">LOCKED</strong></div>
      <div class="kpi"><span>Result Signal:</span><span class="big-out" id="predVal">WAIT</span></div>
      <div class="kpi"><span>BIG / SMALL:</span><strong id="predSize">-</strong></div>
      <div class="details" id="matchDetails">करंट विनिंग नंबर डालकर Add & Analyze दबाएँ।</div>
    </div>

    <div class="section" style="margin-bottom:0;">
      <span class="label">Saved History (<span id="count">0</span> राउंड):</span>
      <div class="history-strip" id="historyStrip">अभी कोई डेटा नहीं है।</div>
    </div>
  </div>

  <script>
    const HIST_KEY = "render_strict_hist_v1";
    const ANALYSIS_KEY = "render_strict_analysis_v1";
    let lastPeriod = "";

    // आपके प्रॉम्प्ट से लिया गया 1-मिनट IST पीरियड कैलकुलेटर (बेस 9671)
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

    function loadHistory() {
      try { return JSON.parse(localStorage.getItem(HIST_KEY) || "[]"); }
      catch { return []; }
    }

    function saveHistory(arr) {
      localStorage.setItem(HIST_KEY, JSON.stringify(arr.slice(-300)));
    }

    function saveBulkOnly() {
      const digits = document.getElementById("bulkInput").value.match(/[0-9]/g);
      if (!digits || !digits.length) return alert("0–9 के अंक डालें।");
      const hist = loadHistory();
      digits.forEach(d => hist.push(Number(d)));
      saveHistory(hist);
      document.getElementById("bulkInput").value = "";
      renderHistory();
    }

    function addAndAnalyze() {
      const input = document.getElementById("singleInput");
      const raw = input.value.trim();
      const v = Number(raw);
      if (raw === "" || !Number.isInteger(v) || v < 0 || v > 9) {
        return alert("0–9 के बीच करंट विनिंग नंबर डालें।");
      }
      const hist = loadHistory();
      hist.push(v);
      saveHistory(hist);
      input.value = "";
      renderHistory();
      runAnalyzeOnly();
    }

    async function runAnalyzeOnly() {
      const hist = loadHistory();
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
      } catch (e) {
        alert("सर्वर से एनालिसिस नहीं हो सका।");
      }
    }

    function undoLast() {
      const hist = loadHistory();
      if (!hist.length) return;
      hist.pop();
      saveHistory(hist);
      renderHistory();
    }

    function clearAll() {
      if (confirm("सारी हिस्ट्री और पिछला एनालिसिस मिटा दें?")) {
        localStorage.removeItem(HIST_KEY);
        localStorage.removeItem(ANALYSIS_KEY);
        renderHistory();
        renderAnalysis(null);
      }
    }

    function renderHistory() {
      const hist = loadHistory();
      document.getElementById("count").textContent = hist.length;
      const strip = document.getElementById("historyStrip");
      strip.innerHTML = hist.length
        ? hist.map(n => `<span class="badge ${n >= 5 ? 'big' : 'small'}">${n}</span>`).join("")
        : "अभी कोई डेटा नहीं है।";
      strip.scrollTop = strip.scrollHeight;
    }

    function renderAnalysis(res) {
      const outEl = document.getElementById("predVal");
      if (!res) {
        document.getElementById("analyzedPeriod").textContent = "-";
        document.getElementById("matchType").textContent = "LOCKED";
        outEl.textContent = "WAIT";
        outEl.classList.remove("ready");
        document.getElementById("predSize").textContent = "-";
        document.getElementById("matchDetails").textContent = "करंट विनिंग नंबर डालकर Add & Analyze दबाएँ।";
        return;
      }
      document.getElementById("analyzedPeriod").textContent = res.period || "-";
      document.getElementById("matchType").textContent = res.status;
      outEl.textContent = res.signal;
      outEl.classList.toggle("ready", Boolean(res.ready));
      document.getElementById("predSize").textContent = res.size;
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
        // नया मिनट शुरू होने पर पुराना सिग्नल लॉक (बिना Analyze किए कुछ न दिखे)
        localStorage.removeItem(ANALYSIS_KEY);
        renderAnalysis(null);
      }
      lastPeriod = currentPeriod;
    }

    function findMatches(hist, n) {
      return null;
    }

    renderHistory();
    try {
      renderAnalysis(JSON.parse(localStorage.getItem(ANALYSIS_KEY) || "null"));
    } catch {
      renderAnalysis(null);
    }
    syncClock();
    setInterval(syncClock, 1000);
  </script>
</body>
</html>
"""

def find_matches(hist, n):
    if len(hist) <= n:
        return None
    pattern = hist[-n:]
    next_values = []
    for i in range(len(hist) - n):
        if hist[i:i + n] == pattern:
            next_values.append(hist[i + n])
    return "".join(str(x) for x in pattern), next_values

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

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

    if len(hist) < 4:
        return jsonify({
            "period": period,
            "status": "INSUFFICIENT DATA",
            "signal": "-",
            "size": "-",
            "ready": False,
            "details": "कम से कम 4 नंबर होने चाहिए ताकि 3-डिजिट या 2-डिजिट पैटर्न जाँचा जा सके।"
        })

    for n, label in [(3, "3-Digit Match"), (2, "2-Digit Match"), (1, "1-Digit Match")]:
        matched = find_matches(hist, n)
        if matched and matched[1]:
            pattern_str, next_vals = matched
            freq = {}
            big = 0
            small = 0
            for v in next_vals:
                freq[v] = freq.get(v, 0) + 1
                if v >= 5:
                    big += 1
                else:
                    small += 1
            best_num = max(freq.keys(), key=lambda k: (freq[k], -k))
            if big > small:
                size = "BIG (5-9)"
            elif small > big:
                size = "SMALL (0-4)"
            else:
                size = "BIG (5-9)" if best_num >= 5 else "SMALL (0-4)"

            return jsonify({
                "period": period,
                "status": f"{label} [{pattern_str}]",
                "signal": str(best_num),
                "size": size,
                "ready": True,
                "details": f"पिछले डेटा में [{pattern_str}] के बाद आए: {next_vals} | BIG: {big}, SMALL: {small}"
            })

    return jsonify({
        "period": period,
        "status": "NO MATCH FOUND",
        "signal": "-",
        "size": "-",
        "ready": False,
        "details": "पिछले डेटा में 3, 2 या 1 डिजिट का कोई मैच नहीं मिला (कोई रैंडम अनुमान नहीं दिया गया)।"
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
