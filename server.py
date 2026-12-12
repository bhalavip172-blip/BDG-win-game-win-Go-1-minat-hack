from collections import Counter
from flask import Flask, render_template_string, request, jsonify
import hashlib
import json
import os
import time

app = Flask(__name__)

STORE_FILE = "analyzer_store.json"

MODE_SPANS = {
    "30s": 30,
    "1m": 60,
    "3m": 180,
    "5m": 300,
}

DEFAULT_STORE = {
    "modes": {
        "30s": {"period": "20261212100020551", "last10_raw": "", "history": []},
        "1m": {"period": "20261212100010551", "last10_raw": "", "history": []},
        "3m": {"period": "20261212100030551", "last10_raw": "", "history": []},
        "5m": {"period": "20261212100050551", "last10_raw": "", "history": []},
    }
}


def number_to_color_size(num: int):
    if num in (0, 5):
        color = "violet"
    elif num % 2 == 1:
        color = "green"
    else:
        color = "red"
    size = "BIG" if num >= 5 else "SMALL"
    return color, size


def parse_last_10(raw_text: str):
    if not raw_text:
        return []
    cleaned = raw_text.replace(",", " ").replace("\n", " ")
    nums = []
    for token in cleaned.split():
        if token.isdigit():
            val = int(token)
            if 0 <= val <= 9:
                nums.append(val)
    return nums[-10:]


def analyze_collection(period: str, nums: list[int]):
    """
    पिछले 10 नंबरों के कलेक्शन (frequency, BIG/SMALL संतुलन, odd/even और period)
    के आधार पर अगला नंबर, कलर और साइज़ निकालता है (कोई random नहीं)।
    """
    if not nums:
        digest = int(hashlib.sha256(period.encode("utf-8")).hexdigest(), 16)
        num = digest % 10
        color, size = number_to_color_size(num)
        return {
            "number": num,
            "color": color,
            "size": size,
            "reason": "केवल पीरियड नंबर के आधार पर अनुमान",
        }

    counts = Counter(nums)
    big_count = sum(1 for n in nums if n >= 5)
    small_count = len(nums) - big_count
    odd_count = sum(1 for n in nums if n % 2 == 1)
    even_count = len(nums) - odd_count

    # कम आए हुए नंबरों को प्राथमिकता + पीरियड नंबर का वेटेज
    period_seed = sum(int(ch) * (idx + 1) for idx, ch in enumerate(period))
    best_num = 0
    best_score = None

    for candidate in range(10):
        freq = counts.get(candidate, 0)
        cand_big = candidate >= 5
        cand_odd = candidate % 2 == 1

        # कम बार आए नंबर (due number) को ज़्यादा वेट
        due_score = (len(nums) - freq) * 10
        # BIG/SMALL संतुलन
        balance_score = 6 if (big_count > small_count and not cand_big) or (small_count > big_count and cand_big) else 0
        # ODD/EVEN संतुलन
        parity_score = 4 if (odd_count > even_count and not cand_odd) or (even_count > odd_count and cand_odd) else 0
        # हाल ही में आया नंबर तुरंत रिपीट न हो इसके लिए हल्का पेनल्टी
        recent_penalty = -5 if nums[-1] == candidate else 0
        # पीरियड नंबर से जुड़ा डिटरमिनिस्टिक टाई-ब्रेकर
        tie_breaker = (period_seed + candidate * 7) % 11

        total_score = due_score + balance_score + parity_score + recent_penalty + tie_breaker
        if best_score is None or total_score > best_score:
            best_score = total_score
            best_num = candidate

    color, size = number_to_color_size(best_num)
    reason = f"10-Res: BIG {big_count}/SMALL {small_count}, ODD {odd_count}/EVEN {even_count}"
    return {
        "number": best_num,
        "color": color,
        "size": size,
        "reason": reason,
    }


def build_history_from_list(period: str, nums: list[int]):
    rows = []
    try:
        p_int = int(period)
    except Exception:
        p_int = 20261212100010551

    # nums में क्रम: पुराना -> नया (या जो डाला गया है), नवीनतम सबसे ऊपर दिखाएं
    ordered = list(reversed(nums))
    for idx, n in enumerate(ordered):
        p_val = str(p_int - 1 - idx) if p_int - 1 - idx > 0 else f"R-{idx + 1}"
        color, size = number_to_color_size(n)
        rows.append({
            "period": p_val,
            "number": n,
            "color": color,
            "size": size,
        })
    return rows


def load_store():
    if os.path.exists(STORE_FILE):
        try:
            with open(STORE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if "modes" in data:
                    for m, d in DEFAULT_STORE["modes"].items():
                        data["modes"].setdefault(m, json.loads(json.dumps(d)))
                    return data
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_STORE))


def save_store(data):
    tmp = STORE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STORE_FILE)


store = load_store()


def get_mode_payload(mode: str):
    mdata = store["modes"][mode]
    period = mdata.get("period", "20261212100010551")
    raw_text = mdata.get("last10_raw", "")
    nums = parse_last_10(raw_text)
    analysis = analyze_collection(period, nums)
    history = mdata.get("history") or build_history_from_list(period, nums)
    return {
        "mode": mode,
        "period": period,
        "last10_raw": raw_text,
        "parsed_count": len(nums),
        "analysis": analysis,
        "history": history,
    }


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>10-Result Collection Analyzer</title>
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Segoe UI', Roboto, Arial, sans-serif;
        }

        body {
            background: #eef1f6;
            color: #1e293b;
            display: flex;
            justify-content: center;
            padding: 14px 10px 84px;
        }

        .app-container {
            width: 100%;
            max-width: 440px;
            background: #f8fafc;
            border-radius: 18px;
            padding: 14px;
            box-shadow: 0 10px 30px rgba(15, 23, 42, 0.12);
            border: 1px solid #e2e8f0;
        }

        .top-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 12px;
            color: #64748b;
            margin-bottom: 10px;
            padding: 0 4px;
        }

        .card {
            background: #ffffff;
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 12px;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
            border: 1px solid #f1f5f9;
        }

        .vip-card {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 13px;
            font-weight: 700;
            color: #0f172a;
        }

        .vip-card span.exp {
            font-size: 12px;
            font-weight: 500;
            color: #64748b;
        }

        .status-strip {
            background: #ecfdf5;
            border: 1px solid #a7f3d0;
            color: #047857;
            font-size: 12px;
            font-weight: 700;
            border-radius: 12px;
            padding: 10px 14px;
            margin-bottom: 12px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .server-box {
            background: linear-gradient(135deg, #d1fae5, #e2e8f0);
            border-radius: 14px;
            padding: 12px 14px;
            margin-bottom: 12px;
            border: 1px solid #cbd5e1;
        }

        .server-title {
            font-size: 13px;
            font-weight: 800;
            color: #065f46;
            margin-bottom: 4px;
        }

        .server-sub {
            font-size: 11px;
            color: #475569;
            margin-bottom: 8px;
        }

        .connected-badge {
            display: inline-block;
            background: #a7f3d0;
            color: #065f46;
            font-size: 10px;
            font-weight: 800;
            padding: 3px 8px;
            border-radius: 999px;
            letter-spacing: 0.5px;
        }

        .mode-tabs {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 6px;
            background: #ffffff;
            padding: 6px;
            border-radius: 14px;
            margin-bottom: 12px;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
        }

        .mode-btn {
            border: none;
            background: transparent;
            color: #334155;
            font-weight: 700;
            font-size: 13px;
            padding: 9px 4px;
            border-radius: 10px;
            cursor: pointer;
            transition: 0.2s;
        }

        .mode-btn.active {
            background: #d99b16;
            color: #ffffff;
            box-shadow: 0 4px 10px rgba(217, 155, 22, 0.35);
        }

        .box-label {
            font-size: 11px;
            font-weight: 700;
            color: #475569;
            margin-bottom: 5px;
            display: block;
        }

        .input-box {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 12px;
            padding: 10px 12px;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .input-box input {
            width: 100%;
            border: none;
            outline: none;
            font-size: 14px;
            font-weight: 600;
            color: #0f172a;
            background: transparent;
        }

        .analyzer-btn {
            width: 100%;
            border: none;
            border-radius: 12px;
            padding: 13px;
            font-size: 14px;
            font-weight: 800;
            letter-spacing: 0.6px;
            color: #ffffff;
            background: linear-gradient(180deg, #e0a319, #c68808);
            box-shadow: 0 5px 14px rgba(198, 136, 8, 0.3);
            cursor: pointer;
            margin-bottom: 12px;
        }

        .analyzer-btn:active {
            transform: scale(0.99);
        }

        .center-card {
            text-align: center;
        }

        .small-label {
            font-size: 11px;
            font-weight: 700;
            color: #64748b;
            letter-spacing: 0.6px;
            margin-bottom: 6px;
        }

        .current-period-text {
            font-size: 20px;
            font-weight: 800;
            color: #0f172a;
            letter-spacing: 0.3px;
        }

        .current-number {
            font-size: 38px;
            font-weight: 900;
            margin: 6px 0 10px;
        }

        .tag-pill {
            display: inline-block;
            padding: 7px 18px;
            border-radius: 10px;
            font-size: 12px;
            font-weight: 800;
            letter-spacing: 0.8px;
        }

        .tag-green { background: #dcfce7; color: #15803d; }
        .tag-red { background: #fee2e2; color: #b91c1c; }
        .tag-violet { background: #f3e8ff; color: #7e22ce; }

        .reason-text {
            margin-top: 8px;
            font-size: 11px;
            color: #64748b;
            font-weight: 600;
        }

        .history-table-wrap {
            background: #ffffff;
            border-radius: 14px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
            border: 1px solid #e2e8f0;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 12px;
        }

        thead th {
            background: #24344d;
            color: #ffffff;
            padding: 10px 6px;
            font-weight: 700;
            text-align: center;
            letter-spacing: 0.4px;
        }

        tbody td {
            padding: 10px 6px;
            text-align: center;
            border-bottom: 1px solid #f1f5f9;
            font-weight: 600;
            color: #1e293b;
        }

        tbody tr:nth-child(even) {
            background: #f8fafc;
        }

        .dot {
            display: inline-block;
            width: 7px;
            height: 7px;
            border-radius: 50%;
            margin-right: 4px;
        }

        .dot-green { background: #16a34a; }
        .dot-red { background: #dc2626; }
        .dot-violet { background: #9333ea; }

        .c-green { color: #16a34a; font-weight: 700; }
        .c-red { color: #dc2626; font-weight: 700; }
        .c-violet { color: #9333ea; font-weight: 700; }

        .size-big { color: #d97706; font-weight: 800; }
        .size-small { color: #0284c7; font-weight: 800; }

        .bottom-nav {
            position: fixed;
            bottom: 0;
            left: 50%;
            transform: translateX(-50%);
            width: 100%;
            max-width: 440px;
            background: #141824;
            color: #94a3b8;
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            align-items: center;
            padding: 8px 6px 10px;
            font-size: 11px;
            z-index: 50;
        }

        .nav-item {
            text-align: center;
            cursor: pointer;
        }

        .nav-item.active-center {
            position: relative;
            top: -14px;
            background: #eab308;
            color: #111827;
            width: 52px;
            height: 52px;
            border-radius: 50%;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            margin: 0 auto;
            font-weight: 800;
            box-shadow: 0 4px 14px rgba(234, 179, 8, 0.45);
        }
    </style>
</head>
<body>
    <div class="app-container">
        <div class="top-bar">
            <span id="liveClock">--:--</span>
            <span>Mode: <strong id="activeModeLabel">1 Min</strong> • Timer: <strong id="modeCountdown">--s</strong></span>
        </div>

        <div class="card vip-card">
            <span>👑 VIP DIAMOND PASS</span>
            <span class="exp">Expires: 13 Jul 2029 &gt;</span>
        </div>

        <div class="status-strip">
            <span>🛡️ 10-RESULT COLLECTION ANALYZER</span>
            <span>●</span>
        </div>

        <div class="server-box">
            <div class="server-title">✓ PATTERN COLLECTION ENGINE READY</div>
            <div class="server-sub">Enter Period + Last 10 Results → Click ANALYZER</div>
            <span class="connected-badge">● CONNECTED</span>
        </div>

        <div class="mode-tabs">
            <button class="mode-btn" data-mode="30s" onclick="selectMode('30s')">30 Sec</button>
            <button class="mode-btn active" data-mode="1m" onclick="selectMode('1m')">1 Min</button>
            <button class="mode-btn" data-mode="3m" onclick="selectMode('3m')">3 Min</button>
            <button class="mode-btn" data-mode="5m" onclick="selectMode('5m')">5 Min</button>
        </div>

        <label class="box-label" for="periodBox">1. पीरियड नंबर (Period Number)</label>
        <div class="input-box">
            <span>🗓️</span>
            <input type="text" id="periodBox" placeholder="Enter Period Number (e.g. 20261212100010552)" />
        </div>

        <label class="box-label" for="last10Box">2. पिछले 10 रिजल्ट (Last 10 Results, 0-9)</label>
        <div class="input-box">
            <span>📊</span>
            <input type="text" id="last10Box" placeholder="e.g. 5, 9, 8, 8, 0, 1, 0, 6, 8, 4" />
        </div>

        <button class="analyzer-btn" onclick="runAnalyzer()">ANALYZER</button>

        <div class="card center-card">
            <div class="small-label">↻ CURRENT PERIOD</div>
            <div class="current-period-text" id="currentPeriodDisplay">#20261212100010551</div>
        </div>

        <div class="card center-card">
            <div class="small-label">◎ ANALYZED NEXT SUGGESTION</div>
            <div class="current-number c-green" id="currentNumberDisplay">5</div>
            <div class="tag-pill tag-green" id="currentTagDisplay">GREEN • BIG</div>
            <div class="reason-text" id="reasonDisplay">10-Res: --</div>
        </div>

        <div class="history-table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>PERIOD</th>
                        <th>NUMBER</th>
                        <th>COLOR</th>
                        <th>SIZE</th>
                    </tr>
                </thead>
                <tbody id="historyBody"></tbody>
            </table>
        </div>
    </div>

    <div class="bottom-nav">
        <div class="nav-item" onclick="scrollToTop()">🏠<br/>Home</div>
        <div class="nav-item" onclick="scrollToHistory()">🕒<br/>History</div>
        <div class="nav-item active-center" onclick="runAnalyzer()">✨<br/><span style="font-size:9px;">Analyzer</span></div>
        <div class="nav-item" onclick="scrollToTop()">👛<br/>Wallet</div>
        <div class="nav-item" onclick="scrollToTop()">👤<br/>Profile</div>
    </div>

    <script>
        let currentMode = "1m";
        const modeLabels = {
            "30s": "30 Sec",
            "1m": "1 Min",
            "3m": "3 Min",
            "5m": "5 Min"
        };
        const modeSeconds = {
            "30s": 30,
            "1m": 60,
            "3m": 180,
            "5m": 300
        };

        function getISTDate() {
            const now = new Date();
            const utc = now.getTime() + now.getTimezoneOffset() * 60000;
            return new Date(utc + 3600000 * 5.5);
        }

        function updateClockAndTimer() {
            const ist = getISTDate();
            const hh = String(ist.getHours()).padStart(2, "0");
            const mm = String(ist.getMinutes()).padStart(2, "0");
            document.getElementById("liveClock").innerText = `${hh}:${mm}`;

            const startOfDay = new Date(ist.getFullYear(), ist.getMonth(), ist.getDate());
            const elapsed = Math.floor((ist - startOfDay) / 1000);
            const span = modeSeconds[currentMode];
            const rem = span - (elapsed % span);
            document.getElementById("modeCountdown").innerText = `${rem}s`;
        }

        function renderPayload(data) {
            document.getElementById("periodBox").value = data.period || "";
            document.getElementById("last10Box").value = data.last10_raw || "";
            document.getElementById("currentPeriodDisplay").innerText = `#${data.period}`;

            const a = data.analysis;
            const numEl = document.getElementById("currentNumberDisplay");
            const tagEl = document.getElementById("currentTagDisplay");

            numEl.innerText = a.number;
            numEl.className = `current-number c-${a.color}`;

            tagEl.innerText = `${a.color.toUpperCase()} • ${a.size}`;
            tagEl.className = `tag-pill tag-${a.color}`;

            document.getElementById("reasonDisplay").innerText =
                `${a.reason} (Parsed: ${data.parsed_count}/10)`;

            const tbody = document.getElementById("historyBody");
            if (!data.history || data.history.length === 0) {
                tbody.innerHTML = `<tr><td colspan="4" style="color:#64748b;">पिछले 10 रिजल्ट डालकर ANALYZER दबाएं</td></tr>`;
                return;
            }

            tbody.innerHTML = data.history.map(row => `
                <tr>
                    <td>#${row.period}</td>
                    <td>${row.number}</td>
                    <td class="c-${row.color}"><span class="dot dot-${row.color}"></span>${row.color}</td>
                    <td class="${row.size === 'BIG' ? 'size-big' : 'size-small'}">${row.size}</td>
                </tr>
            `).join("");
        }

        async function loadMode(mode) {
            const res = await fetch(`/api/mode?mode=${encodeURIComponent(mode)}`);
            const data = await res.json();
            renderPayload(data);
        }

        async function runAnalyzer() {
            const period = document.getElementById("periodBox").value.trim();
            const last10Raw = document.getElementById("last10Box").value.trim();

            const res = await fetch("/api/analyze", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    mode: currentMode,
                    period: period,
                    last10_raw: last10Raw
                })
            });
            const data = await res.json();
            renderPayload(data);
        }

        function selectMode(mode) {
            currentMode = mode;
            document.getElementById("activeModeLabel").innerText = modeLabels[mode];
            document.querySelectorAll(".mode-btn").forEach(btn => {
                btn.classList.toggle("active", btn.dataset.mode === mode);
            });
            updateClockAndTimer();
            loadMode(mode);
        }

        function scrollToTop() {
            window.scrollTo({ top: 0, behavior: "smooth" });
        }

        function scrollToHistory() {
            document.querySelector(".history-table-wrap").scrollIntoView({ behavior: "smooth" });
        }

        window.addEventListener("load", () => {
            selectMode("1m");
            setInterval(updateClockAndTimer, 1000);
        });
    </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/mode")
def api_mode():
    mode = request.args.get("mode", "1m")
    if mode not in MODE_SPANS:
        mode = "1m"
    return jsonify(get_mode_payload(mode))


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    payload = request.get_json(silent=True) or {}
    mode = payload.get("mode", "1m")
    if mode not in MODE_SPANS:
        mode = "1m"

    period = str(payload.get("period") or "").strip() or store["modes"][mode]["period"]
    last10_raw = str(payload.get("last10_raw") or "").strip()

    nums = parse_last_10(last10_raw)
    mdata = store["modes"][mode]
    mdata["period"] = period
    mdata["last10_raw"] = last10_raw
    mdata["history"] = build_history_from_list(period, nums)
    save_store(store)

    return jsonify(get_mode_payload(mode))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
