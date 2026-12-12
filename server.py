from collections import Counter
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

MODE_DATA = {
    "30s": {"period": "20261212100020551", "last10": "5, 9, 8, 8, 0, 1, 0, 6, 8, 4"},
    "1m": {"period": "20261212100010551", "last10": "5, 9, 8, 8, 0, 1, 0, 6, 8, 4"},
    "3m": {"period": "20261212100030551", "last10": "5, 9, 8, 8, 0, 1, 0, 6, 8, 4"},
    "5m": {"period": "20261212100050551", "last10": "5, 9, 8, 8, 0, 1, 0, 6, 8, 4"},
}


def get_color_size(num: int):
    if num in (0, 5):
        color = "violet"
    elif num % 2 == 1:
        color = "green"
    else:
        color = "red"
    size = "BIG" if num >= 5 else "SMALL"
    return color, size


def parse_numbers(raw_str: str):
    if not raw_str:
        return []
    tokens = raw_str.replace(",", " ").replace("\n", " ").split()
    nums = []
    for t in tokens:
        if t.isdigit():
            val = int(t)
            if 0 <= val <= 9:
                nums.append(val)
    return nums[-10:]


def smart_pattern_suggest(period: str, nums: list[int]):
    if not nums:
        num = sum(int(c) for c in period if c.isdigit()) % 10
        color, size = get_color_size(num)
        return {
            "number": num,
            "color": color,
            "size": size,
            "summary": "कोई पिछला नंबर नहीं मिला — पीरियड अंकों का योग लिया गया",
        }

    counts = Counter(nums)
    big_count = sum(1 for n in nums if n >= 5)
    small_count = len(nums) - big_count

    # जिस साइज़ (BIG या SMALL) के नंबर कम आए हैं, उस तरफ़ झुकाव
    want_big = small_count > big_count if small_count != big_count else (nums[-1] < 5)

    # चुने हुए साइज़ (BIG: 5-9 या SMALL: 0-4) में से सबसे कम बार आया नंबर चुनें
    candidates = [n for n in range(5, 10)] if want_big else [n for n in range(0, 5)]
    best_num = min(candidates, key=lambda x: (counts.get(x, 0), x))

    color, size = get_color_size(best_num)
    summary = f"पिछले {len(nums)} में BIG: {big_count}, SMALL: {small_count} → सुझाव: {size}"

    return {
        "number": best_num,
        "color": color,
        "size": size,
        "summary": summary,
    }


def build_rows(period: str, nums: list[int]):
    try:
        p_num = int(period)
    except Exception:
        p_num = 20261212100010551

    rows = []
    for idx, n in enumerate(nums):
        p_label = str(p_num - idx - 1) if (p_num - idx - 1) > 0 else f"#{idx + 1}"
        color, size = get_color_size(n)
        rows.append({
            "period": p_label,
            "number": n,
            "color": color,
            "size": size,
        })
    return rows


HTML_PAGE = """
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>BDG Analyzer</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Arial, sans-serif; }
        body { background: #eef1f6; color: #1e293b; display: flex; justify-content: center; padding: 14px 10px 80px; }
        .wrap { width: 100%; max-width: 440px; background: #f8fafc; border-radius: 18px; padding: 14px; box-shadow: 0 10px 28px rgba(15,23,42,0.12); border: 1px solid #e2e8f0; }
        .top { display: flex; justify-content: space-between; font-size: 12px; color: #64748b; margin-bottom: 10px; }
        .card { background: #fff; border-radius: 14px; padding: 12px 14px; margin-bottom: 12px; box-shadow: 0 2px 8px rgba(15,23,42,0.05); border: 1px solid #f1f5f9; }
        .vip { display: flex; justify-content: space-between; font-size: 13px; font-weight: 700; }
        .vip span.exp { color: #64748b; font-weight: 500; font-size: 12px; }
        .green-bar { background: #ecfdf5; border: 1px solid #a7f3d0; color: #047857; font-size: 12px; font-weight: 700; border-radius: 12px; padding: 10px 14px; margin-bottom: 12px; display: flex; justify-content: space-between; }
        .server-card { background: linear-gradient(135deg, #d1fae5, #e2e8f0); border-radius: 14px; padding: 12px 14px; margin-bottom: 12px; border: 1px solid #cbd5e1; }
        .server-card h4 { font-size: 13px; color: #065f46; margin-bottom: 4px; }
        .server-card p { font-size: 11px; color: #475569; margin-bottom: 8px; }
        .badge { display: inline-block; background: #a7f3d0; color: #065f46; font-size: 10px; font-weight: 800; padding: 3px 8px; border-radius: 999px; }
        .tabs { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; background: #fff; padding: 6px; border-radius: 14px; margin-bottom: 12px; }
        .tab-btn { border: none; background: transparent; padding: 9px 4px; border-radius: 10px; font-weight: 700; font-size: 13px; color: #334155; cursor: pointer; }
        .tab-btn.active { background: #d99b16; color: #fff; }
        .lbl { font-size: 11px; font-weight: 700; color: #475569; margin-bottom: 5px; display: block; }
        .box { background: #fff; border: 1px solid #cbd5e1; border-radius: 12px; padding: 10px 12px; margin-bottom: 10px; display: flex; align-items: center; gap: 8px; }
        .box input { width: 100%; border: none; outline: none; font-size: 14px; font-weight: 600; color: #0f172a; background: transparent; }
        .btn { width: 100%; border: none; border-radius: 12px; padding: 13px; font-size: 14px; font-weight: 800; color: #fff; background: linear-gradient(180deg, #e0a319, #c68808); cursor: pointer; margin-bottom: 12px; box-shadow: 0 5px 14px rgba(198,136,8,0.3); }
        .center { text-align: center; }
        .muted { font-size: 11px; font-weight: 700; color: #64748b; margin-bottom: 6px; }
        .period-big { font-size: 20px; font-weight: 800; color: #0f172a; }
        .num-big { font-size: 38px; font-weight: 900; margin: 6px 0 10px; }
        .pill { display: inline-block; padding: 7px 18px; border-radius: 10px; font-size: 12px; font-weight: 800; }
        .pill-green { background: #dcfce7; color: #15803d; }
        .pill-red { background: #fee2e2; color: #b91c1c; }
        .pill-violet { background: #f3e8ff; color: #7e22ce; }
        .c-green { color: #16a34a; }
        .c-red { color: #dc2626; }
        .c-violet { color: #9333ea; }
        .sub { margin-top: 8px; font-size: 11px; color: #475569; font-weight: 600; }
        .table-box { background: #fff; border-radius: 14px; overflow: hidden; border: 1px solid #e2e8f0; }
        table { width: 100%; border-collapse: collapse; font-size: 12px; }
        th { background: #24344d; color: #fff; padding: 10px 6px; text-align: center; }
        td { padding: 10px 6px; text-align: center; border-bottom: 1px solid #f1f5f9; font-weight: 600; }
        tr:nth-child(even) td { background: #f8fafc; }
        .dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 4px; }
        .dot-green { background: #16a34a; }
        .dot-red { background: #dc2626; }
        .dot-violet { background: #9333ea; }
        .s-big { color: #d97706; font-weight: 800; }
        .s-small { color: #0284c7; font-weight: 800; }
        .nav { position: fixed; bottom: 0; left: 50%; transform: translateX(-50%); width: 100%; max-width: 440px; background: #141824; color: #94a3b8; display: grid; grid-template-columns: repeat(5, 1fr); padding: 8px 6px 10px; font-size: 11px; text-align: center; }
        .nav .center-tab { position: relative; top: -14px; background: #eab308; color: #111827; width: 52px; height: 52px; border-radius: 50%; margin: 0 auto; display: flex; flex-direction: column; justify-content: center; align-items: center; font-weight: 800; }
    </style>
</head>
<body>
    <div class="wrap">
        <div class="top">
            <span id="clock">--:--</span>
            <span>Mode: <strong id="modeName">1 Min</strong> • Timer: <strong id="timer">60s</strong></span>
        </div>

        <div class="card vip">
            <span>👑 VIP DIAMOND PASS</span>
            <span class="exp">Expires: 13 Jul 2029 &gt;</span>
        </div>

        <div class="green-bar">
            <span>🛡️ LAST-10 RESULT ANALYZER</span>
            <span>●</span>
        </div>

        <div class="server-card">
            <h4>✓ ANALYZER ENGINE READY</h4>
            <p>Period नंबर और पिछले 10 रिजल्ट डालकर ANALYZER दबाएं</p>
            <span class="badge">● CONNECTED</span>
        </div>

        <div class="tabs">
            <button class="tab-btn" data-m="30s" onclick="setMode('30s')">30 Sec</button>
            <button class="tab-btn active" data-m="1m" onclick="setMode('1m')">1 Min</button>
            <button class="tab-btn" data-m="3m" onclick="setMode('3m')">3 Min</button>
            <button class="tab-btn" data-m="5m" onclick="setMode('5m')">5 Min</button>
        </div>

        <label class="lbl" for="periodInput">Period Number</label>
        <div class="box">
            <span>🗓️</span>
            <input type="text" id="periodInput" placeholder="Enter Period Number" />
        </div>

        <label class="lbl" for="last10Input">Last 10 Results (0-9)</label>
        <div class="box">
            <span>📊</span>
            <input type="text" id="last10Input" placeholder="e.g. 5, 9, 8, 8, 0, 1, 0, 6, 8, 4" />
        </div>

        <button class="btn" onclick="analyzeNow()">ANALYZER</button>

        <div class="card center">
            <div class="muted">↻ CURRENT PERIOD</div>
            <div class="period-big" id="curPeriod">#20261212100010551</div>
        </div>

        <div class="card center">
            <div class="muted">◎ SUGGESTED RESULT</div>
            <div class="num-big c-green" id="curNum">5</div>
            <div class="pill pill-green" id="curPill">GREEN • BIG</div>
            <div class="sub" id="summaryText">--</div>
        </div>

        <div class="table-box">
            <table>
                <thead>
                    <tr>
                        <th>PERIOD</th>
                        <th>NUMBER</th>
                        <th>COLOR</th>
                        <th>SIZE</th>
                    </tr>
                </thead>
                <tbody id="histBody"></tbody>
            </table>
        </div>
    </div>

    <div class="nav">
        <div onclick="window.scrollTo({top:0,behavior:'smooth'})">🏠<br/>Home</div>
        <div onclick="document.querySelector('.table-box').scrollIntoView({behavior:'smooth'})">🕒<br/>History</div>
        <div class="center-tab" onclick="analyzeNow()">✨<br/><span style="font-size:9px;">Analyzer</span></div>
        <div onclick="window.scrollTo({top:0,behavior:'smooth'})">👛<br/>Wallet</div>
        <div onclick="window.scrollTo({top:0,behavior:'smooth'})">👤<br/>Profile</div>
    </div>

    <script>
        let curMode = "1m";
        const labels = {"30s": "30 Sec", "1m": "1 Min", "3m": "3 Min", "5m": "5 Min"};
        const spans = {"30s": 30, "1m": 60, "3m": 180, "5m": 300};

        function updateTimer() {
            const now = new Date();
            const utc = now.getTime() + now.getTimezoneOffset() * 60000;
            const ist = new Date(utc + 3600000 * 5.5);
            document.getElementById("clock").innerText =
                String(ist.getHours()).padStart(2, "0") + ":" + String(ist.getMinutes()).padStart(2, "0");

            const secDay = ist.getHours() * 3600 + ist.getMinutes() * 60 + ist.getSeconds();
            const sp = spans[curMode];
            const rem = sp - (secDay % sp);
            document.getElementById("timer").innerText = rem + "s";
        }

        function renderAll(data) {
            document.getElementById("periodInput").value = data.period;
            document.getElementById("last10Input").value = data.last10;
            document.getElementById("curPeriod").innerText = "#" + data.period;

            const s = data.suggestion;
            const numEl = document.getElementById("curNum");
            const pillEl = document.getElementById("curPill");
            numEl.innerText = s.number;
            numEl.className = "num-big c-" + s.color;
            pillEl.innerText = s.color.toUpperCase() + " • " + s.size;
            pillEl.className = "pill pill-" + s.color;
            document.getElementById("summaryText").innerText = s.summary;

            document.getElementById("histBody").innerHTML = data.history.map(r => `
                <tr>
                    <td>#${r.period}</td>
                    <td>${r.number}</td>
                    <td class="c-${r.color}"><span class="dot dot-${r.color}"></span>${r.color}</td>
                    <td class="${r.size === 'BIG' ? 's-big' : 's-small'}">${r.size}</td>
                </tr>
            `).join("");
        }

        async function loadMode(m) {
            const res = await fetch("/api/get?mode=" + encodeURIComponent(m));
            const data = await res.json();
            renderAll(data);
        }

        async function analyzeNow() {
            const period = document.getElementById("periodInput").value.trim();
            const last10 = document.getElementById("last10Input").value.trim();
            const res = await fetch("/api/analyze", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({mode: curMode, period, last10})
            });
            const data = await res.json();
            renderAll(data);
        }

        function setMode(m) {
            curMode = m;
            document.getElementById("modeName").innerText = labels[m];
            document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.m === m));
            updateTimer();
            loadMode(m);
        }

        window.addEventListener("load", () => {
            setMode("1m");
            setInterval(updateTimer, 1000);
        });
    </script>
</body>
</html>
"""


def build_response(mode: str):
    item = MODE_DATA[mode]
    nums = parse_numbers(item["last10"])
    return {
        "mode": mode,
        "period": item["period"],
        "last10": item["last10"],
        "suggestion": smart_pattern_suggest(item["period"], nums),
        "history": build_rows(item["period"], nums),
    }


@app.route("/")
def home():
    return render_template_string(HTML_PAGE)


@app.route("/api/get")
def api_get():
    mode = request.args.get("mode", "1m")
    if mode not in MODE_DATA:
        mode = "1m"
    return jsonify(build_response(mode))


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data = request.get_json(silent=True) or {}
    mode = data.get("mode", "1m")
    if mode not in MODE_DATA:
        mode = "1m"

    period = str(data.get("period") or "").strip() or MODE_DATA[mode]["period"]
    last10 = str(data.get("last10") or "").strip()

    MODE_DATA[mode]["period"] = period
    MODE_DATA[mode]["last10"] = last10
    return jsonify(build_response(mode))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
