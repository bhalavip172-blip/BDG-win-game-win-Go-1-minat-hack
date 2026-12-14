<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dhan Market Live Candlestick & Trend Guide</title>
    <script src="https://unpkg.com/lightweight-charts@4.1.1/dist/lightweight-charts.standalone.production.js"></script>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: 'Segoe UI', Roboto, Arial, sans-serif;
            background: #0b0f19;
            color: #f1f5f9;
            height: 100vh;
            width: 100vw;
            overflow: hidden;
            display: flex;
            flex-direction: column;
        }
        .topbar {
            height: 58px;
            background: #131a2a;
            border-bottom: 1px solid #243049;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 16px;
            gap: 10px;
            flex-wrap: wrap;
        }
        .controls {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
        }
        select, .btn {
            background: #1e293b;
            color: #f8fafc;
            border: 1px solid #334155;
            padding: 7px 11px;
            border-radius: 6px;
            font-size: 0.86rem;
            font-weight: 600;
            cursor: pointer;
        }
        select:hover, .btn:hover { background: #273549; }
        .btn-blue { background: #2563eb; border-color: #3b82f6; }
        .btn-blue:hover { background: #1d4ed8; }

        .main-area {
            flex: 1;
            display: flex;
            height: calc(100vh - 58px);
            width: 100%;
        }
        #chart-container {
            flex: 1;
            height: 100%;
            min-width: 0;
        }
        .side-panel {
            width: 380px;
            max-width: 100vw;
            background: #131a2a;
            border-left: 1px solid #243049;
            padding: 15px;
            display: flex;
            flex-direction: column;
            gap: 11px;
            overflow-y: auto;
        }
        .signal-box {
            padding: 14px;
            border-radius: 10px;
            text-align: center;
            border: 2px solid #334155;
            background: #1a2235;
        }
        .buy-mode { background: rgba(0, 230, 118, 0.14); border-color: #00e676; }
        .sell-mode { background: rgba(255, 23, 68, 0.14); border-color: #ff1744; }
        .wait-mode { background: rgba(250, 204, 21, 0.12); border-color: #facc15; }

        .signal-action { font-size: 1.55rem; font-weight: 800; margin: 5px 0; }
        .buy-text { color: #00e676; }
        .sell-text { color: #ff1744; }
        .wait-text { color: #facc15; }

        .card {
            background: #1a2235;
            border: 1px solid #28354f;
            border-radius: 8px;
            padding: 11px 12px;
        }
        .card-label { font-size: 0.76rem; color: #94a3b8; margin-bottom: 4px; }
        .trend-badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 5px;
            font-size: 0.84rem;
            font-weight: 700;
            background: #243049;
            color: #38bdf8;
        }
        .pattern-title { font-size: 1.08rem; font-weight: 700; color: #38bdf8; }
        .pattern-hindi { font-size: 0.86rem; color: #e2e8f0; margin-top: 5px; line-height: 1.45; }
        .forecast-box {
            margin-top: 8px;
            padding-top: 8px;
            border-top: 1px dashed #334155;
            font-size: 0.85rem;
            color: #fde047;
            line-height: 1.45;
        }
        .caution-box {
            margin-top: 8px;
            padding-top: 7px;
            border-top: 1px solid #26334d;
            font-size: 0.8rem;
            color: #cbd5e1;
            line-height: 1.4;
        }

        .history-box {
            flex: 1;
            min-height: 120px;
            background: #111726;
            border: 1px solid #243049;
            border-radius: 8px;
            padding: 10px;
            overflow-y: auto;
            font-size: 0.82rem;
        }
        .hist-row {
            padding: 6px 2px;
            border-bottom: 1px solid #1e293b;
            display: flex;
            justify-content: space-between;
            gap: 8px;
        }
        .disclaimer {
            font-size: 0.72rem;
            color: #94a3b8;
            text-align: center;
            line-height: 1.35;
            background: #0e1422;
            padding: 8px;
            border-radius: 6px;
            border: 1px solid #1e293b;
        }
    </style>
</head>
<body>

<div class="topbar">
    <div class="controls">
        <strong style="color:#38bdf8;">📈 DHAN LIVE CHART &amp; PATTERN GUIDE</strong>
        <select id="symbolSelect" onchange="loadMarketData()">
            <option value="NIFTY 50">NIFTY 50</option>
            <option value="BANK NIFTY">BANK NIFTY</option>
            <option value="RELIANCE">RELIANCE</option>
            <option value="TCS">TCS</option>
            <option value="HDFC BANK">HDFC BANK</option>
            <option value="SBIN">SBIN</option>
            <option value="INFOSYS">INFOSYS</option>
        </select>
        <select id="intervalSelect" onchange="loadMarketData()">
            <option value="1m">1 मिनट</option>
            <option value="5m" selected>5 मिनट</option>
            <option value="15m">15 मिनट</option>
            <option value="1h">1 घंटा</option>
            <option value="1d">1 दिन</option>
        </select>
        <button class="btn btn-blue" onclick="loadMarketData()">🔄 ताज़ा डेटा</button>
        <button class="btn" onclick="toggleFullScreen()">⛶ फुल-स्क्रीन</button>
    </div>
    <div class="controls">
        <button class="btn" onclick="zoomCandles(6)">➕ कैंडल बड़ी करें</button>
        <button class="btn" onclick="zoomCandles(-6)">➖ कैंडल छोटी करें</button>
    </div>
</div>

<div class="main-area">
    <div id="chart-container"></div>

    <div class="side-panel">
        <div id="signal-box" class="signal-box wait-mode">
            <div class="card-label">आख़िरी कैंडल + इतिहास गाइड</div>
            <div id="signal-action" class="signal-action wait-text">लोड हो रहा है...</div>
            <div id="status-msg" style="font-size:0.81rem; color:#cbd5e1;">मार्केट डेटा पढ़ा जा रहा है</div>
        </div>

        <div class="card">
            <div class="card-label">पिछला ऐतिहासिक ट्रेंड (History Trend)</div>
            <div id="trend-status" class="trend-badge">जाँच जारी...</div>
        </div>

        <div class="card">
            <div class="card-label">पहचाना गया कैंडल पैटर्न और कारण</div>
            <div id="pattern-title" class="pattern-title">-</div>
            <div id="pattern-hindi" class="pattern-hindi">आख़िरी कैंडल का विवरण यहाँ दिखेगा।</div>
            <div id="forecast-text" class="forecast-box">पिछले ट्रेंड के आधार पर आगे की संभावित दिशा यहाँ दिखेगी।</div>
            <div id="caution-text" class="caution-box">सावधानी: कैंडल बंद होने के बाद ही पैटर्न पक्का माना जाता है; अपनी समझ से निर्णय लें।</div>
        </div>

        <div class="history-box">
            <div class="card-label" style="margin-bottom:6px;">पिछले चार्ट में बने खास पैटर्न</div>
            <div id="history-list"></div>
        </div>

        <div class="disclaimer">
            <strong>नोट:</strong> यह टूल पिछले डेटा इतिहास और कैंडल पैटर्न के आधार पर केवल <strong>संभावित रुझान (Bias)</strong> दिखाता है — यह 100% मुनाफे या चाल की गारंटी नहीं है। अंतिम निर्णय अपनी समझ से लें।
        </div>
    </div>
</div>

<script>
    const container = document.getElementById('chart-container');
    let barSpacing = 26;

    const chart = LightweightCharts.createChart(container, {
        layout: {
            background: { color: '#0b0f19' },
            textColor: '#cbd5e1'
        },
        grid: {
            vertLines: { color: '#161e31' },
            horzLines: { color: '#161e31' }
        },
        rightPriceScale: {
            borderColor: '#243049',
            scaleMargins: { top: 0.12, bottom: 0.12 }
        },
        timeScale: {
            borderColor: '#243049',
            timeVisible: true,
            barSpacing: barSpacing,
            minBarSpacing: 12
        }
    });

    const candleSeries = chart.addCandlestickSeries({
        upColor: '#00e676',
        downColor: '#ff1744',
        borderUpColor: '#00e676',
        borderDownColor: '#ff1744',
        wickUpColor: '#00e676',
        wickDownColor: '#ff1744'
    });

    window.addEventListener('resize', () => {
        chart.applyOptions({
            width: container.clientWidth,
            height: container.clientHeight
        });
    });

    function zoomCandles(delta) {
        barSpacing = Math.max(12, Math.min(64, barSpacing + delta));
        chart.timeScale().applyOptions({ barSpacing: barSpacing });
    }

    function toggleFullScreen() {
        if (!document.fullscreenElement) {
            document.documentElement.requestFullscreen().catch(() => {});
        } else {
            document.exitFullscreen().catch(() => {});
        }
    }

    // पिछले डेटा इतिहास (पिछली 10-12 कैंडल्स) से ट्रेंड निकालना
    function analyzeTrend(candles, index) {
        if (index < 5) {
            return { type: "SIDEWAYS", label: "शुरुआती डेटा — ट्रेंड का मिलान जारी" };
        }
        const start = Math.max(0, index - 10);
        const slice = candles.slice(start, index);
        const firstClose = slice[0].close;
        const lastClose = slice[slice.length - 1].close;
        const pct = ((lastClose - firstClose) / firstClose) * 100;

        if (pct > 0.15) {
            return { type: "UPTREND", label: "📈 तेजी का ट्रेंड (पिछला इतिहास ऊपर की ओर)" };
        }
        if (pct < -0.15) {
            return { type: "DOWNTREND", label: "📉 गिरावट का ट्रेंड (पिछला इतिहास नीचे की ओर)" };
        }
        return { type: "SIDEWAYS", label: "↔ साइडवेज़ रुझान (कीमत एक दायरे में)" };
    }

    // कैंडल आकार + पिछले ट्रेंड को मिलाकर पैटर्न और गाइड तैयार करना
    function analyzeCandle(c, prev, trend) {
        const body = Math.abs(c.close - c.open);
        const range = c.high - c.low;
        const upperWick = c.high - Math.max(c.open, c.close);
        const lowerWick = Math.min(c.open, c.close) - c.low;
        const isGreen = c.close > c.open;
        const isRed = c.open > c.close;

        // 1. Doji
        if (range === 0 || body <= range * 0.12) {
            return {
                signal: "WAIT",
                shortName: "Doji",
                name: "Doji (डोजी कैंडल)",
                explain: "पहचान: बॉडी बहुत छोटी (+ या पतली लकीर जैसी) है। खरीदार और बेचने वाले बराबरी पर दिखे।",
                forecast: "संभावित दिशा: बाज़ार में अभी दुविधा (Indecision) है — अगली कैंडल के दिशा तय करने तक WAIT करना बेहतर माना जाता है।",
                caution: "सावधानी: डोजी के बाद अक्सर तेज़ चाल आती है, इसलिए बिना कन्फर्मेशन जल्दबाजी न करें।"
            };
        }

        // 2. Bullish Marubozu
        if (isGreen && body >= range * 0.80 && upperWick <= range * 0.12 && lowerWick <= range * 0.12) {
            return {
                signal: "BUY",
                shortName: "Bullish Marubozu",
                name: "Bullish Marubozu (बुलिश मारुबोज़ू)",
                explain: "पहचान: पूरी मोटी हरी कैंडल, ऊपर-नीचे लगभग कोई पूँछ नहीं। शुरू से अंत तक खरीदार हावी रहे।",
                forecast: trend.type === "DOWNTREND"
                    ? "संभावित दिशा: पिछली गिरावट के बाद खरीदारों की मजबूत वापसी दिख रही है — ऊपर (BUY) जाने की संभावना बन रही है।"
                    : "संभावित दिशा: खरीदारों का दबाव मजबूत है — ऊपर की चाल (BUY) जारी रहने की संभावना दिख रही है।",
                caution: "सावधानी: बहुत लंबी कैंडल के बाद हल्का पुलबैक भी आ सकता है; अपनी रिस्क लिमिट ध्यान रखें।"
            };
        }

        // 3. Bearish Marubozu
        if (isRed && body >= range * 0.80 && upperWick <= range * 0.12 && lowerWick <= range * 0.12) {
            return {
                signal: "SELL",
                shortName: "Bearish Marubozu",
                name: "Bearish Marubozu (बेयरिश मारुबोज़ू)",
                explain: "पहचान: पूरी मोटी लाल कैंडल, ऊपर-नीचे लगभग कोई पूँछ नहीं। शुरू से अंत तक विक्रेता हावी रहे।",
                forecast: trend.type === "UPTREND"
                    ? "संभावित दिशा: पिछली तेजी के बाद बिकवाली का ज़ोरदार दबाव आया है — नीचे गिरने (SELL) की संभावना बन रही है।"
                    : "संभावित दिशा: गिरावट के रुझान में बेचने वाले हावी हैं — नीचे की चाल (SELL) जारी रहने की संभावना है।",
                caution: "सावधानी: निचले सपोर्ट स्तर के पास अचानक बाउंस भी आ सकता है, इसलिए चार्ट का स्तर देखें।"
            };
        }

        // 4. Hammer
        if (lowerWick >= body * 1.8 && upperWick <= body * 0.45) {
            return {
                signal: "BUY",
                shortName: "Hammer",
                name: "Hammer (हथौड़ा कैंडल)",
                explain: "पहचान: ऊपर छोटी बॉडी और नीचे लंबी पूँछ। कीमत नीचे गई थी, पर खरीदारों ने ऊपर खींच लिया।",
                forecast: trend.type === "DOWNTREND"
                    ? "संभावित दिशा: गिरावट के बाद नीचे से खरीदारी आई है — यहाँ से ऊपर पलटने (BUY) की संभावना देखी जाती है।"
                    : "संभावित दिशा: निचले स्तर से खरीदारों का सहारा मिला है — ऊपर (BUY) के रुझान की संभावना है।",
                caution: "सावधानी: यदि अगली कैंडल भी ऊपर की ओर बने तो संकेत और मजबूत माना जाता है।"
            };
        }

        // 5. Shooting Star
        if (upperWick >= body * 1.8 && lowerWick <= body * 0.45) {
            return {
                signal: "SELL",
                shortName: "Shooting Star",
                name: "Shooting Star (शूटिंग स्टार)",
                explain: "पहचान: नीचे छोटी बॉडी और ऊपर लंबी पूँछ। ऊपर जाने की कोशिश के बाद विक्रेता हावी हुए।",
                forecast: trend.type === "UPTREND"
                    ? "संभावित दिशा: पिछली तेजी के बाद ऊपरी स्तर पर बिकवाली दिखी है — नीचे गिरने (SELL) की संभावना बनती है।"
                    : "संभावित दिशा: ऊपर की चाल में रुकावट दिखी है — कमजोरी / नीचे (SELL) की संभावना बनी है।",
                caution: "सावधानी: सिर्फ़ एक पूँछ देखकर बिना चार्ट के रेजिस्टेंस/ट्रेंड देखे बड़ा फैसला न लें।"
            };
        }

        // 6. Engulfing
        if (prev) {
            if (isGreen && prev.open > prev.close && c.close >= prev.open && c.open <= prev.close) {
                return {
                    signal: "BUY",
                    shortName: "Bullish Engulfing",
                    name: "Bullish Engulfing (बुलिश एंगल्फिंग)",
                    explain: "पहचान: बड़ी हरी कैंडल ने पिछली लाल कैंडल को पूरी तरह ढक लिया। खरीदारों ने पलटवार किया।",
                    forecast: "संभावित दिशा: पिछली लाल कैंडल की कमजोरी को खरीदारों ने ढक लिया है — ऊपर (BUY) जाने की संभावना है।",
                    caution: "सावधानी: कैंडल का आकार और वॉल्यूम/ट्रेंड देखकर अपनी समझ से पुष्टि करें।"
                };
            }
            if (isRed && prev.close > prev.open && c.open >= prev.close && c.close <= prev.open) {
                return {
                    signal: "SELL",
                    shortName: "Bearish Engulfing",
                    name: "Bearish Engulfing (बेयरिश एंगल्फिंग)",
                    explain: "पहचान: बड़ी लाल कैंडल ने पिछली हरी कैंडल को पूरी तरह ढक लिया। विक्रेताओं ने पलटवार किया।",
                    forecast: "संभावित दिशा: पिछली हरी कैंडल की तेजी को विक्रेताओं ने ढक लिया है — नीचे (SELL) जाने की संभावना है।",
                    caution: "सावधानी: नीचे के सपोर्ट ज़ोन के पास सावधानी रखें और रिस्क मैनेज करें।"
                };
            }
        }

        // सामान्य कैंडल (पिछले ट्रेंड के फ़िल्टर के साथ)
        if (isGreen) {
            const waitInDowntrend = trend.type === "DOWNTREND";
            return {
                signal: waitInDowntrend ? "WAIT" : "BUY",
                shortName: "Green",
                name: "सामान्य हरी कैंडल (Bullish Candle)",
                explain: "पहचान: कैंडल खुलने (Open) से ऊपर बंद (Close) हुई है, पर कोई खास रिवर्सल पैटर्न नहीं बना।",
                forecast: waitInDowntrend
                    ? "संभावित दिशा: पिछला ट्रेंड नीचे का था — सिर्फ़ सामान्य हरी कैंडल पर तुरंत BUY के बजाय WAIT करना सुरक्षित हो सकता है।"
                    : "संभावित दिशा: कीमत खुलने से ऊपर बंद हुई है — हल्का BUY रुझान दिख रहा है।",
                caution: "सावधानी: सामान्य कैंडल में संकेत की ताकत सीमित होती है; चार्ट पर पूरा ट्रेंड देखें।"
            };
        } else {
            const waitInUptrend = trend.type === "UPTREND";
            return {
                signal: waitInUptrend ? "WAIT" : "SELL",
                shortName: "Red",
                name: "सामान्य लाल कैंडल (Bearish Candle)",
                explain: "पहचान: कैंडल खुलने (Open) से नीचे बंद (Close) हुई है, पर कोई खास रिवर्सल पैटर्न नहीं बना।",
                forecast: waitInUptrend
                    ? "संभावित दिशा: पिछला ट्रेंड ऊपर का था — सामान्य लाल कैंडल पर जल्दबाजी में SELL के बजाय WAIT करना समझदारी हो सकती है।"
                    : "संभावित दिशा: कीमत खुलने से नीचे बंद हुई है — हल्का SELL रुझान दिख रहा है।",
                caution: "सावधानी: बाज़ार के उतार-चढ़ाव को देखते हुए अपनी समझ से अंतिम फैसला लें।"
            };
        }
    }

    async function loadMarketData() {
        const symbol = document.getElementById('symbolSelect').value;
        const interval = document.getElementById('intervalSelect').value;
        document.getElementById('status-msg').innerText = `${symbol} (${interval}) का डेटा लोड हो रहा है...`;

        try {
            // आपके server.py के /api/candles एंडपॉइंट से डेटा लाता है
            const res = await fetch(`/api/candles?symbol=${encodeURIComponent(symbol)}&interval=${encodeURIComponent(interval)}`);
            const data = await res.json();

            if (!res.ok || data.error || !Array.isArray(data.candles) || data.candles.length === 0) {
                document.getElementById('status-msg').innerText = data.error || "डेटा उपलब्ध नहीं है";
                document.getElementById('signal-action').innerText = "WAIT";
                return;
            }

            const candles = data.candles;
            candleSeries.setData(candles);

            const markers = [];
            const histList = document.getElementById('history-list');
            histList.innerHTML = '';

            candles.forEach((c, i) => {
                const prev = i > 0 ? candles[i - 1] : null;
                const trend = analyzeTrend(candles, i);
                const info = analyzeCandle(c, prev, trend);

                if (info.shortName !== "Green" && info.shortName !== "Red") {
                    markers.push({
                        time: c.time,
                        position: info.signal === 'BUY' ? 'belowBar' : 'aboveBar',
                        color: info.signal === 'BUY' ? '#00e676' : (info.signal === 'SELL' ? '#ff1744' : '#facc15'),
                        shape: info.signal === 'BUY' ? 'arrowUp' : (info.signal === 'SELL' ? 'arrowDown' : 'circle'),
                        text: info.shortName
                    });

                    const row = document.createElement('div');
                    row.className = 'hist-row';
                    const cls = info.signal === 'BUY' ? 'buy-text' : (info.signal === 'SELL' ? 'sell-text' : 'wait-text');
                    row.innerHTML = `<span>${info.name.split('(')[0]}</span><strong class="${cls}">${info.signal}</strong>`;
                    histList.prepend(row);
                }

                if (i === candles.length - 1) {
                    const box = document.getElementById('signal-box');
                    const act = document.getElementById('signal-action');

                    box.className = 'signal-box ' + (info.signal === 'BUY' ? 'buy-mode' : info.signal === 'SELL' ? 'sell-mode' : 'wait-mode');
                    act.className = 'signal-action ' + (info.signal === 'BUY' ? 'buy-text' : info.signal === 'SELL' ? 'sell-text' : 'wait-text');

                    act.innerText = info.signal === 'BUY'
                        ? '⬆ BUY संभावना (ऊपर)'
                        : (info.signal === 'SELL' ? '⬇ SELL संभावना (नीचे)' : '⏸ WAIT (इंतज़ार करें)');

                    document.getElementById('status-msg').innerText = `${symbol} (${interval}) — Close: ${c.close}`;
                    document.getElementById('trend-status').innerText = trend.label;
                    document.getElementById('pattern-title').innerText = info.name;
                    document.getElementById('pattern-hindi').innerText = info.explain;
                    document.getElementById('forecast-text').innerText = info.forecast;
                    document.getElementById('caution-text').innerText = info.caution;
                }
            });

            candleSeries.setMarkers(markers);
        } catch (err) {
            document.getElementById('status-msg').innerText = "server.py से कनेक्शन नहीं हो पाया।";
        }
    }

    loadMarketData();
    setInterval(loadMarketData, 30000);
</script>
</body>
</html>
