from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

manual_last_results = []


def analyze_exact_past_pattern(base_num: int, results_list: list[int]):
    """
    आपके द्वारा डाले गए पिछले असली रिजल्ट्स (0-9) की सीक्वेंस में पैटर्न पकड़ता है:
    1. क्या आखिरी में कोई खास BIG/SMALL पैटर्न (लगातार एक ही साइज़ या बारी-बारी BIG/SMALL) चल रहा है?
    2. क्या अंकों में कोई रिपीट (दोहराव) या अंतर/सीक्वेंस पैटर्न (जैसे +1, -1, +2 या पिछला नंबर दोहराना) बन रहा है?
    """
    if not results_list:
        num = sum(int(ch) for ch in str(base_num) if ch.isdigit()) % 10
        return num, ("BIG" if num >= 5 else "SMALL")

    seq = results_list[-10:]
    sizes = ["BIG" if n >= 5 else "SMALL" for n in seq]

    # 1. साइज़ (BIG / SMALL) का पैटर्न:
    # - यदि आखिरी 3 राउंड में बारी-बारी (S-B-S या B-S-B) चल रहा है, तो वही अल्टरनेट पैटर्न आगे बढ़ाएं
    # - यदि लगातार एक ही साइज़ (streak >= 2) आ रहा है, तो पैटर्न पलटने/बदलने का रुख लें
    # - वरना पिछले साइज़ का पैटर्न देखें
    if len(sizes) >= 3 and sizes[-1] != sizes[-2] and sizes[-2] != sizes[-3]:
        target_big = (sizes[-1] == "SMALL")
    else:
        streak = 1
        for i in range(len(sizes) - 1, 0, -1):
            if sizes[i] == sizes[i - 1]:
                streak += 1
            else:
                break
        if streak >= 2:
            target_big = (sizes[-1] == "SMALL")
        else:
            target_big = (sizes[-1] == "BIG")

    pool = [n for n in range(5, 10)] if target_big else [n for n in range(0, 5)]

    # 2. नंबर (0-9) का पैटर्न:
    # - यदि पिछला अंक पहले भी पैटर्न में आ चुका है, तो उससे जुड़ा अगला अंक या अंतर पैटर्न देखें
    # - यदि कम से कम 2 अंक हैं, तो आखिरी दो अंकों के बीच के पैटर्न (diff) से अगला अंक निकालें
    last_num = seq[-1]
    if len(seq) >= 2:
        diff = seq[-1] - seq[-2]
        candidate = (last_num + diff) % 10
        if candidate in pool:
            predicted_number = candidate
        else:
            # यदि सीक्वेंस में last_num पहले भी आया है, तो उसके बाद आने वाले अंक का पैटर्न देखें
            follow_ups = [seq[i + 1] for i in range(len(seq) - 1) if seq[i] == last_num and seq[i + 1] in pool]
            if follow_ups:
                predicted_number = follow_ups[-1]
            else:
                predicted_number = pool[abs(diff) % len(pool)]
    else:
        predicted_number = pool[last_num % len(pool)]

    predicted_size = "BIG" if predicted_number >= 5 else "SMALL"
    return predicted_number, predicted_size


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BDGWin Pro AI Analyzer</title>
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }

        body, html {
            width: 100%;
            height: 100%;
            overflow: hidden;
            background: #050811;
        }

        #gameFrame {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            border: none;
            z-index: 1;
        }

        #panel {
            position: absolute;
            top: 40px;
            left: 40px;
            width: 330px;
            background: rgba(10, 15, 30, 0.92);
            backdrop-filter: blur(16px);
            border: 1px solid rgba(56, 189, 248, 0.5);
            border-radius: 16px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.8), 0 0 25px rgba(56, 189, 248, 0.3);
            color: #ffffff;
            z-index: 999999;
            user-select: none;
        }

        .panel-header {
            padding: 10px 14px;
            background: linear-gradient(135deg, #0284c7, #1d4ed8);
            border-top-left-radius: 15px;
            border-top-right-radius: 15px;
            cursor: move;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-weight: bold;
            font-size: 12px;
            letter-spacing: 0.5px;
        }

        .controls button {
            background: none;
            border: none;
            color: white;
            cursor: pointer;
            font-size: 14px;
            margin-left: 6px;
        }

        .panel-body {
            padding: 12px;
        }

        .info-box {
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 8px;
            padding: 6px 10px;
            margin-bottom: 8px;
            font-size: 11px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .info-box span {
            color: #94a3b8;
        }

        .input-row {
            display: flex;
            gap: 6px;
            margin-bottom: 8px;
        }

        .input-row input {
            flex: 1;
            background: rgba(255, 255, 255, 0.07);
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 8px;
            padding: 6px 8px;
            color: #ffffff;
            font-size: 11px;
            outline: none;
        }

        .input-row button {
            background: linear-gradient(135deg, #0284c7, #2563eb);
            border: none;
            border-radius: 8px;
            padding: 6px 10px;
            color: #ffffff;
            font-size: 11px;
            font-weight: bold;
            cursor: pointer;
        }

        .result-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
            margin-bottom: 8px;
        }

        .result-card {
            background: rgba(56, 189, 248, 0.05);
            border: 1px solid rgba(56, 189, 248, 0.2);
            border-radius: 8px;
            padding: 8px;
            text-align: center;
        }

        .result-card .label {
            font-size: 9px;
            color: #94a3b8;
            margin-bottom: 2px;
        }

        .result-card .value {
            font-size: 15px;
            font-weight: bold;
            color: #f8fafc;
        }

        .footer-info {
            display: flex;
            justify-content: space-between;
            font-size: 10px;
            background: rgba(0, 0, 0, 0.4);
            padding: 6px 10px;
            border-radius: 8px;
            color: #cbd5e1;
        }

        .game-link-btn {
            display: block;
            width: 100%;
            text-align: center;
            background: linear-gradient(135deg, #10b981, #059669);
            color: white;
            text-decoration: none;
            padding: 6px;
            border-radius: 6px;
            font-size: 10px;
            font-weight: bold;
            margin-top: 8px;
        }
    </style>
</head>
<body>

    <iframe id="gameFrame" src="https://bdgwin37.com/#/register?invitationCode=8528414760979"></iframe>

    <div id="panel">
        <div class="panel-header" id="panelHeader">
            <span>⚡ BDGWin AI Overlay</span>
            <div class="controls">
                <button onclick="changeSize(0.1)" title="Zoom In">+</button>
                <button onclick="changeSize(-0.1)" title="Zoom Out">-</button>
                <button onclick="toggleHide()" title="Minimize">_</button>
            </div>
        </div>
        
        <div class="panel-body" id="panelBody">
            <div class="info-box">
                <span>Current Period:</span>
                <strong id="prdDisplay" style="color: #38bdf8; font-size: 10px;">Loading...</strong>
            </div>

            <div class="input-row">
                <input type="text" id="lastResultsInput" placeholder="Past results e.g. 5, 9, 8, 0, 4" />
                <button onclick="triggerScan()">Analyze</button>
            </div>

            <div class="result-grid">
                <div class="result-card">
                    <div class="label">PREDICTED SIZE</div>
                    <div class="value" id="predSize">--</div>
                </div>
                <div class="result-card">
                    <div class="label">LUCKY NUMBER</div>
                    <div class="value" id="predNumber" style="color: #38bdf8;">--</div>
                </div>
            </div>

            <div class="footer-info">
                <span>Timer: <b id="secTime" style="color: #f43f5e;">60s</b></span>
                <span>Mode: <b id="accuracy" style="color: #10b981;">PATTERN</b></span>
            </div>

            <a href="https://bdgwin37.com/#/register?invitationCode=8528414760979" target="_blank" class="game-link-btn">🔗 Open Official Game Page</a>
        </div>
    </div>

    <script>
        const panel = document.getElementById('panel');
        const header = document.getElementById('panelHeader');
        let isDragging = false, startX, startY;

        header.addEventListener('mousedown', dragStart);
        document.addEventListener('mousemove', drag);
        document.addEventListener('mouseup', dragEnd);

        header.addEventListener('touchstart', dragStart);
        document.addEventListener('touchmove', drag);
        document.addEventListener('touchend', dragEnd);

        function dragStart(e) {
            if (e.target.tagName === 'BUTTON' || e.target.tagName === 'A' || e.target.tagName === 'INPUT') return;
            isDragging = true;
            const clientX = e.type === 'touchstart' ? e.touches[0].clientX : e.clientX;
            const clientY = e.type === 'touchstart' ? e.touches[0].clientY : e.clientY;
            startX = clientX - panel.offsetLeft;
            startY = clientY - panel.offsetTop;
        }

        function drag(e) {
            if (!isDragging) return;
            const clientX = e.type === 'touchmove' ? e.touches[0].clientX : e.clientX;
            const clientY = e.type === 'touchmove' ? e.touches[0].clientY : e.clientY;
            panel.style.left = (clientX - startX) + 'px';
            panel.style.top = (clientY - startY) + 'px';
        }

        function dragEnd() { isDragging = false; }

        function toggleHide() {
            const body = document.getElementById('panelBody');
            body.style.display = body.style.display === 'none' ? 'block' : 'none';
        }

        let currentScale = 1.0;
        function changeSize(amount) {
            currentScale += amount;
            if (currentScale < 0.75) currentScale = 0.75;
            if (currentScale > 1.25) currentScale = 1.25;
            panel.style.transform = `scale(${currentScale})`;
        }

        function getWinGoLivePeriod() {
            const now = new Date();
            const utcTime = now.getTime() + (now.getTimezoneOffset() * 60000);
            const istTime = new Date(utcTime + (3600000 * 5.5));

            const year = istTime.getFullYear();
            const month = String(istTime.getMonth() + 1).padStart(2, '0');
            const day = String(istTime.getDate()).padStart(2, '0');
            const dateStr = `${year}${month}${day}`;

            const startOfDay = new Date(istTime.getFullYear(), istTime.getMonth(), istTime.getDate());
            const totalMinutesToday = Math.floor((istTime - startOfDay) / 60000);

            const exactPeriodNum = 9671 + totalMinutesToday;
            return `${dateStr}1000${exactPeriodNum}`;
        }

        function triggerScan() {
            const livePeriod = getWinGoLivePeriod();
            const rawResults = document.getElementById('lastResultsInput').value.trim();
            document.getElementById('prdDisplay').innerText = livePeriod;

            fetch('/get_prediction', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    period: livePeriod,
                    results: rawResults
                })
            })
            .then(response => response.json())
            .then(data => {
                document.getElementById('predSize').innerText = data.size;
                document.getElementById('predNumber').innerText = data.number;
                document.getElementById('accuracy').innerText = data.accuracy;
            })
            .catch(err => console.error("Error:", err));
        }

        setInterval(() => {
            let secNow = new Date().getSeconds();
            let timeLeft = 60 - secNow;
            if (timeLeft === 60) timeLeft = 0;

            document.getElementById('secTime').innerText = timeLeft + 's';

            if (secNow === 0) {
                triggerScan();
            }
        }, 1000);

        window.onload = triggerScan;
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route('/get_prediction', methods=['POST'])
def get_prediction():
    global manual_last_results
    req_data = request.get_json() or {}
    current_period_full = req_data.get('period', '20261118100010250')
    raw_results = str(req_data.get('results') or '')

    if raw_results.strip():
        parsed = []
        for token in raw_results.replace(',', ' ').split():
            if token.isdigit() and 0 <= int(token) <= 9:
                parsed.append(int(token))
        if parsed:
            manual_last_results = parsed[-10:]

    try:
        base_num = int(current_period_full)
    except Exception:
        base_num = 20261118100010250

    predicted_number, predicted_size = analyze_exact_past_pattern(base_num, manual_last_results)

    return jsonify({
        "number": predicted_number,
        "size": predicted_size,
        "accuracy": "PATTERN",
        "display_period": current_period_full
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
