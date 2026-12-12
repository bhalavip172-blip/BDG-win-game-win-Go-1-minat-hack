from flask import Flask, render_template_string, request, jsonify
from collections import Counter
import os
import re

app = Flask(__name__)

# आपके 10 स्क्रीनशॉट (Period 20261212100010349 से 20261212100010448 तक, पुराने से नए क्रम में)
DEFAULT_HISTORY = [
    7, 2, 4, 5, 2, 3, 7, 9, 5, 8,
    2, 8, 9, 1, 6, 9, 0, 2, 4, 0,
    0, 8, 6, 2, 5, 4, 0, 7, 3, 0,
    4, 1, 3, 3, 7, 5, 6, 1, 6, 1,
    3, 4, 2, 4, 2, 0, 5, 8, 2, 0,
    5, 3, 7, 8, 0, 2, 4, 2, 6, 7,
    9, 3, 5, 7, 7, 0, 3, 0, 1, 0,
    3, 1, 5, 6, 7, 7, 5, 7, 1, 7,
    9, 8, 5, 7, 3, 9, 3, 0, 2, 7,
    0, 4, 8, 6, 6, 5, 1, 3, 0, 7,
]

history_numbers = list(DEFAULT_HISTORY)


def parse_digits(raw_text):
    return [int(ch) for ch in re.findall(r"[0-9]", str(raw_text))]


def size_of_digit(n):
    return "BIG" if n >= 5 else "SMALL"


def filter_and_match_five_pattern(nums, pattern_len=5):
    n = len(nums)
    recent_pat = nums[-pattern_len:] if n >= pattern_len else nums

    if n < pattern_len + 1 or pattern_len < 2:
        return {
            "found": False,
            "recent_pattern": recent_pat,
            "next_number": None,
            "next_size": None,
            "match_mode": "NONE",
            "matched_positions": [],
            "pattern_big_pct": 0.0,
            "pattern_small_pct": 0.0,
            "match_total": 0,
            "reason": "पर्याप्त डेटा डालें।"
        }

    # 1. पहले सटीक 5-अंक (या चुने गए पैटर्न) का मिलान छांटें
    exact_next = []
    exact_positions = []
    for idx in range(n - pattern_len - 1, -1, -1):
        if nums[idx:idx + pattern_len] == recent_pat:
            exact_next.append(nums[idx + pattern_len])
            exact_positions.append(n - pattern_len - idx)

    if exact_next:
        m_total = len(exact_next)
        big_hits = sum(1 for x in exact_next if x >= 5)
        big_pct = round((big_hits / m_total) * 100, 1)
        small_pct = round(100.0 - big_pct, 1)
        best_next = exact_next[0]
        return {
            "found": True,
            "recent_pattern": recent_pat,
            "next_number": best_next,
            "next_size": size_of_digit(best_next),
            "match_mode": "EXACT_DIGITS",
            "matched_positions": exact_positions[:5],
            "pattern_big_pct": big_pct,
            "pattern_small_pct": small_pct,
            "match_total": m_total,
            "reason": (
                f"सटीक पैटर्न {m_total} जगह मिला (कदम पीछे: {exact_positions[:5]}) -> "
                f"नज़दीकी अगला: {best_next} ({size_of_digit(best_next)}) | BIG {big_pct}% / SMALL {small_pct}%"
            )
        }

    # 2. सटीक अंक न मिलें तो BIG/SMALL आकार पैटर्न में छांटें
    recent_sizes = [size_of_digit(x) for x in recent_pat]
    all_sizes = [size_of_digit(x) for x in nums]
    size_next = []
    size_positions = []

    for idx in range(n - pattern_len - 1, -1, -1):
        if all_sizes[idx:idx + pattern_len] == recent_sizes:
            size_next.append(nums[idx + pattern_len])
            size_positions.append(n - pattern_len - idx)

    if size_next:
        m_total = len(size_next)
        big_hits = sum(1 for x in size_next if x >= 5)
        big_pct = round((big_hits / m_total) * 100, 1)
        small_pct = round(100.0 - big_pct, 1)
        best_next = size_next[0]
        return {
            "found": True,
            "recent_pattern": recent_pat,
            "next_number": best_next,
            "next_size": size_of_digit(best_next),
            "match_mode": "BIG_SMALL_PATTERN",
            "matched_positions": size_positions[:5],
            "pattern_big_pct": big_pct,
            "pattern_small_pct": small_pct,
            "match_total": m_total,
            "reason": (
                f"BIG/SMALL पैटर्न {m_total} जगह मिला (कदम पीछे: {size_positions[:5]}) -> "
                f"नज़दीकी अगला: {best_next} ({size_of_digit(best_next)}) | BIG {big_pct}% / SMALL {small_pct}%"
            )
        }

    return {
        "found": False,
        "recent_pattern": recent_pat,
        "next_number": None,
        "next_size": None,
        "match_mode": "NONE",
        "matched_positions": [],
        "pattern_big_pct": 0.0,
        "pattern_small_pct": 0.0,
        "match_total": 0,
        "reason": "इस 5-अंक के पैटर्न का पिछला मिलान नहीं मिला।"
    }


def build_panel_payload(nums, pattern_len=5):
    total = len(nums)
    lookup = filter_and_match_five_pattern(nums, pattern_len)

    if total == 0:
        return {
            "total": 0,
            "last_5": [],
            "lookup": lookup,
            "recent_20_big_pct": 0.0,
            "recent_20_small_pct": 0.0,
            "streak_label": "--",
            "top_digits": "--",
            "preview": [],
            "full_history": []
        }

    r20 = nums[-20:]
    r20_big = sum(1 for x in r20 if x >= 5)
    r20_big_pct = round((r20_big / len(r20)) * 100, 1)
    r20_small_pct = round(100.0 - r20_big_pct, 1)

    sizes = [size_of_digit(x) for x in nums]
    last_s = sizes[-1]
    streak = 0
    for s in reversed(sizes):
        if s == last_s:
            streak += 1
        else:
            break

    freq = Counter(nums)
    top_3 = sorted(range(10), key=lambda d: (-freq.get(d, 0), d))[:3]
    top_str = ", ".join(f"{d} ({freq.get(d, 0)}x)" for d in top_3)

    return {
        "total": total,
        "last_5": nums[-5:],
        "lookup": lookup,
        "recent_20_big_pct": r20_big_pct,
        "recent_20_small_pct": r20_small_pct,
        "streak_label": f"{last_s} ({streak}x)",
        "top_digits": top_str,
        "preview": nums[-25:],
        "full_history": nums
    }


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BDG Win 5-Pattern Panel</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body, html { width: 100%; height: 100%; overflow: hidden; background: #050811; }
        #gameFrame { position: absolute; top: 0; left: 0; width: 100%; height: 100%; border: none; z-index: 1; }
        #panel {
            position: absolute; top: 18px; left: 18px; width: 395px; max-height: 94vh;
            overflow-y: auto; background: rgba(10, 15, 30, 0.96); backdrop-filter: blur(16px);
            border: 1px solid rgba(56, 189, 248, 0.6); border-radius: 16px;
            box-shadow: 0 20px 45px rgba(0,0,0,0.85); color: #fff; z-index: 999999;
            user-select: none; transform-origin: top left;
        }
        .panel-header {
            padding: 10px 14px; background: linear-gradient(135deg, #0284c7, #1d4ed8);
            border-top-left-radius: 15px; border-top-right-radius: 15px; cursor: move;
            display: flex; justify-content: space-between; align-items: center; font-weight: bold; font-size: 12px;
        }
        .controls button { background: none; border: none; color: white; cursor: pointer; font-size: 14px; margin-left: 6px; }
        .panel-body { padding: 12px; }
        .info-box {
            background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08);
            border-radius: 8px; padding: 6px 10px; margin-bottom: 8px; font-size: 11px;
            display: flex; justify-content: space-between; align-items: center;
        }
        .info-box span { color: #94a3b8; }
        .result-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 8px; }
        .result-card {
            background: rgba(56,189,248,0.07); border: 1px solid rgba(56,189,248,0.25);
            border-radius: 8px; padding: 8px; text-align: center;
        }
        .result-card .label { font-size: 9px; color: #94a3b8; margin-bottom: 2px; }
        .result-card .value { font-size: 15px; font-weight: bold; color: #f8fafc; }
        .box {
            background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08);
            border-radius: 8px; padding: 8px; margin-bottom: 8px;
        }
        .box label { display: block; font-size: 10px; color: #cbd5e1; margin-bottom: 5px; }
        .quick-row { display: flex; gap: 6px; }
        .quick-row input {
            width: 85px; padding: 5px 8px; border-radius: 6px;
            border: 1px solid rgba(148,163,184,0.35); background: rgba(15,23,42,0.92); color: #fff; font-size: 11px;
        }
        .quick-row button {
            flex: 1; padding: 5px 8px; border-radius: 6px; border: none;
            background: #10b981; color: #fff; font-size: 10.5px; font-weight: bold; cursor: pointer;
        }
        .box textarea {
            width: 100%; height: 52px; padding: 6px 8px; border-radius: 6px;
            border: 1px solid rgba(148,163,184,0.35); background: rgba(15,23,42,0.92); color: #fff; font-size: 10.5px; resize: vertical;
        }
        .row-controls { display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-top: 6px; font-size: 10px; }
        .row-controls select {
            background: #0f172a; color: #fff; border: 1px solid rgba(148,163,184,0.35); border-radius: 6px; padding: 4px 6px; font-size: 10px;
        }
        .btn-row { display: flex; gap: 6px; margin-top: 6px; }
        .btn-row button { flex: 1; padding: 6px 8px; border-radius: 6px; border: none; font-size: 10px; font-weight: bold; cursor: pointer; color: #fff; }
        .btn-load { background: #0284c7; }
        .btn-default { background: #6366f1; }
        .btn-clear { background: #475569; }
        .stats-box { background: rgba(0,0,0,0.4); border-radius: 8px; padding: 8px; font-size: 10px; line-height: 1.55; color: #cbd5e1; margin-bottom: 8px; }
        .preview-strip { font-size: 9.5px; color: #94a3b8; background: rgba(0,0,0,0.25); padding: 6px 8px; border-radius: 8px; margin-bottom: 8px; word-break: break-word; }
        .footer-info { display: flex; justify-content: space-between; font-size: 10px; background: rgba(0,0,0,0.45); padding: 6px 10px; border-radius: 8px; color: #cbd5e1; }
        .game-link-btn {
            display: block; width: 100%; text-align: center; background: linear-gradient(135deg, #10b981, #059669);
            color: white; text-decoration: none; padding: 6px; border-radius: 6px; font-size: 10px; font-weight: bold; margin-top: 8px;
        }
    </style>
</head>
<body>
    <iframe id="gameFrame" src="https://bdgwin37.com/#/register?invitationCode=8528414760979"></iframe>

    <div id="panel">
        <div class="panel-header" id="panelHeader">
            <span>⚡ BDG Win 5-Pattern Panel</span>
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

            <div class="result-grid">
                <div class="result-card">
                    <div class="label">TARGET SIZE</div>
                    <div class="value" id="targetSize">--</div>
                </div>
                <div class="result-card">
                    <div class="label">TARGET NUMBER</div>
                    <div class="value" id="targetNum" style="color: #38bdf8;">--</div>
                </div>
            </div>

            <div class="box">
                <label for="quickDigitInput">नया आया 1 अंक (0–9) जोड़ें (Enter दबाएँ):</label>
                <div class="quick-row">
                    <input type="number" id="quickDigitInput" min="0" max="9" placeholder="0–9" onkeydown="if(event.key==='Enter') appendSingleDigit()">
                    <button onclick="appendSingleDigit()">+ जोड़ें</button>
                </div>
            </div>

            <div class="box">
                <label for="historyInput">पिछले 5 ताज़ा रिजल्ट डालें (या पूरी हिस्ट्री):</label>
                <textarea id="historyInput" placeholder="उदाहरण: 5, 1, 3, 0, 7"></textarea>
                <div class="row-controls">
                    <span>पैटर्न छंटाई आकार:</span>
                    <select id="patLenSelect" onchange="fetchState()">
                        <option value="5" selected>5 अंक (Last 5)</option>
                        <option value="4">4 अंक</option>
                        <option value="3">3 अंक</option>
                        <option value="2">2 अंक</option>
                    </select>
                </div>
                <div class="btn-row">
                    <button class="btn-load" onclick="loadLastFiveData()">5 पैटर्न छांटें</button>
                    <button class="btn-default" onclick="resetDefaultData()">100 हिस्ट्री</button>
                    <button class="btn-clear" onclick="clearHistoryData()">साफ़</button>
                </div>
            </div>

            <div class="stats-box" id="statsSummary">लोड हो रहा है...</div>
            <div class="preview-strip" id="previewStrip">ताज़ा 5 अंक: --</div>

            <div class="footer-info">
                <span>Timer: <b id="secTime" style="color: #f43f5e;">--s</b></span>
                <span>History: <b id="totalLogged" style="color: #10b981;">0 / 1000</b></span>
            </div>

            <a href="https://bdgwin37.com/#/register?invitationCode=8528414760979" target="_blank" class="game-link-btn">🔗 Open Official Game Page</a>
        </div>
    </div>

    <script>
        const panel = document.getElementById('panel');
        const header = document.getElementById('panelHeader');
        const STORAGE_KEY = 'bdg_win_5pattern_v1';
        let isDragging = false, startX, startY, currentScale = 1.0, activePeriod = null;

        header.addEventListener('mousedown', dragStart);
        document.addEventListener('mousemove', drag);
        document.addEventListener('mouseup', dragEnd);
        header.addEventListener('touchstart', dragStart, { passive: false });
        document.addEventListener('touchmove', drag, { passive: false });
        document.addEventListener('touchend', dragEnd);

        function dragStart(e) {
            if (['BUTTON', 'A', 'TEXTAREA', 'INPUT', 'SELECT'].includes(e.target.tagName)) return;
            isDragging = true;
            const cx = e.type === 'touchstart' ? e.touches[0].clientX : e.clientX;
            const cy = e.type === 'touchstart' ? e.touches[0].clientY : e.clientY;
            startX = cx - panel.offsetLeft;
            startY = cy - panel.offsetTop;
        }

        function drag(e) {
            if (!isDragging) return;
            if (e.type === 'touchmove') e.preventDefault();
            const cx = e.type === 'touchmove' ? e.touches[0].clientX : e.clientX;
            const cy = e.type === 'touchmove' ? e.touches[0].clientY : e.clientY;
            const maxX = Math.max(0, window.innerWidth - panel.offsetWidth * currentScale);
            const maxY = Math.max(0, window.innerHeight - panel.offsetHeight * currentScale);
            panel.style.left = Math.min(Math.max(0, cx - startX), maxX) + 'px';
            panel.style.top = Math.min(Math.max(0, cy - startY), maxY) + 'px';
        }

        function dragEnd() { isDragging = false; }
        function toggleHide() {
            const body = document.getElementById('panelBody');
            body.style.display = body.style.display === 'none' ? 'block' : 'none';
        }
        function changeSize(amount) {
            currentScale = Math.min(1.25, Math.max(0.75, Number((currentScale + amount).toFixed(2))));
            panel.style.transform = `scale(${currentScale})`;
        }

        function getWinGoLivePeriod() {
            const now = new Date();
            const utcTime = now.getTime() + (now.getTimezoneOffset() * 60000);
            const istTime = new Date(utcTime + (3600000 * 5.5));
            const dateStr = `${istTime.getFullYear()}${String(istTime.getMonth() + 1).padStart(2, '0')}${String(istTime.getDate()).padStart(2, '0')}`;
            const startOfDay = new Date(istTime.getFullYear(), istTime.getMonth(), istTime.getDate());
            const totalMinutesToday = Math.floor((istTime - startOfDay) / 60000);
            return `${dateStr}1000${9671 + totalMinutesToday}`;
        }

        function getPatternLen() {
            return parseInt(document.getElementById('patLenSelect').value || '5', 10);
        }

        function saveLocalDigits(list) {
            try { localStorage.setItem(STORAGE_KEY, JSON.stringify(list || [])); } catch (e) {}
        }

        function renderPanel(data) {
            document.getElementById('totalLogged').innerText = `${data.total} / 1000`;
            const lookup = data.lookup || {};
            const last5 = (data.last_5 && data.last_5.length) ? data.last_5.join(' - ') : '--';
            const patStr = (lookup.recent_pattern && lookup.recent_pattern.length) ? lookup.recent_pattern.join(' - ') : '--';
            const sizeEl = document.getElementById('targetSize');
            sizeEl.innerText = lookup.next_size || '--';
            sizeEl.style.color = lookup.next_size === 'BIG' ? '#10b981' : (lookup.next_size === 'SMALL' ? '#f43f5e' : '#f8fafc');
            document.getElementById('targetNum').innerText =
                (lookup.next_number !== null && lookup.next_number !== undefined) ? lookup.next_number : '--';

            document.getElementById('statsSummary').innerHTML = `
                <div><b>ताज़ा 5 रिजल्ट:</b> ${last5}</div>
                <div><b>5-अंक पैटर्न:</b> ${patStr}</div>
                <div><b>छांटकर मिलान:</b> ${lookup.reason || '--'}</div>
                <div><b>अंतिम 20:</b> BIG ${data.recent_20_big_pct}% | SMALL ${data.recent_20_small_pct}%</div>
                <div><b>स्ट्रीक:</b> ${data.streak_label} | <b>टॉप अंक:</b> ${data.top_digits}</div>
            `;
            const preview = data.preview || [];
            document.getElementById('previewStrip').innerText =
                preview.length ? `अंतिम ${preview.length} अंक: ${preview.join(', ')}` : 'ताज़ा 5 अंक: --';
            if (Array.isArray(data.full_history)) saveLocalDigits(data.full_history);
        }

        function fetchState() {
            fetch(`/api/state?pattern_len=${getPatternLen()}`).then(r => r.json()).then(renderPanel).catch(console.error);
        }

        function appendSingleDigit() {
            const input = document.getElementById('quickDigitInput');
            const num = parseInt(input.value, 10);
            if (isNaN(num) || num < 0 || num > 9) return;
            fetch('/api/append_digit', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ digit: num, pattern_len: getPatternLen() })
            }).then(r => r.json()).then(d => { input.value = ''; renderPanel(d); }).catch(console.error);
        }

        function loadLastFiveData() {
            fetch('/api/append_batch', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ raw_data: document.getElementById('historyInput').value, pattern_len: getPatternLen() })
            }).then(r => r.json()).then(renderPanel).catch(console.error);
        }

        function resetDefaultData() {
            fetch('/api/reset_default', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ pattern_len: getPatternLen() })
            }).then(r => r.json()).then(renderPanel).catch(console.error);
        }

        function clearHistoryData() {
            document.getElementById('historyInput').value = '';
            fetch('/api/clear_history', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ pattern_len: getPatternLen() })
            }).then(r => r.json()).then(renderPanel).catch(console.error);
        }

        function restoreSavedIfAny() {
            try {
                const raw = localStorage.getItem(STORAGE_KEY);
                if (raw) {
                    const savedList = JSON.parse(raw);
                    if (Array.isArray(savedList) && savedList.length > 0) {
                        fetch('/api/load_history', {
                            method: 'POST', headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ raw_data: savedList.join(','), pattern_len: getPatternLen() })
                        }).then(r => r.json()).then(renderPanel).catch(fetchState);
                        return;
                    }
                }
            } catch (e) {}
            fetchState();
        }

        function updateClockAndPeriod() {
            const nowSec = new Date().getSeconds();
            document.getElementById('secTime').innerText = (nowSec === 0 ? 0 : (60 - nowSec)) + 's';
            const currentPeriod = getWinGoLivePeriod();
            if (currentPeriod !== activePeriod) {
                activePeriod = currentPeriod;
                document.getElementById('prdDisplay').innerText = currentPeriod;
            }
        }

        window.addEventListener('load', () => {
            updateClockAndPeriod();
            restoreSavedIfAny();
            setInterval(updateClockAndPeriod, 1000);
        });
    </script>
</body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)


def respond_state(p_len):
    p_len = max(2, min(6, p_len))
    return jsonify(build_panel_payload(history_numbers, p_len))


@app.route('/api/state', methods=['GET'])
def api_state():
    return respond_state(request.args.get('pattern_len', default=5, type=int))


@app.route('/api/append_digit', methods=['POST'])
def api_append_digit():
    global history_numbers
    req = request.get_json(silent=True) or {}
    digit = req.get('digit')
    if isinstance(digit, int) and 0 <= digit <= 9:
        history_numbers.append(digit)
        history_numbers = history_numbers[-1000:]
    return respond_state(int(req.get('pattern_len', 5) or 5))


@app.route('/api/append_batch', methods=['POST'])
def api_append_batch():
    global history_numbers
    req = request.get_json(silent=True) or {}
    digits = parse_digits(req.get('raw_data', ''))
    if digits:
        history_numbers.extend(digits)
        history_numbers = history_numbers[-1000:]
    return respond_state(int(req.get('pattern_len', 5) or 5))


@app.route('/api/load_history', methods=['POST'])
def api_load_history():
    global history_numbers
    req = request.get_json(silent=True) or {}
    history_numbers = parse_digits(req.get('raw_data', ''))[-1000:]
    return respond_state(int(req.get('pattern_len', 5) or 5))


@app.route('/api/reset_default', methods=['POST'])
def api_reset_default():
    global history_numbers
    req = request.get_json(silent=True) or {}
    history_numbers = list(DEFAULT_HISTORY)
    return respond_state(int(req.get('pattern_len', 5) or 5))


@app.route('/api/clear_history', methods=['POST'])
def api_clear_history():
    global history_numbers
    req = request.get_json(silent=True) or {}
    history_numbers = []
    return respond_state(int(req.get('pattern_len', 5) or 5))


if __name__ == '__main__':
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host='0.0.0.0', port=5000, debug=debug_mode)
