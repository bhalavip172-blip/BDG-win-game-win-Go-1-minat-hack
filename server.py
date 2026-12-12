from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

manual_last_results = []


def analyze_exact_past_pattern(results_list: list[int]):
    """
    केवल आपके द्वारा डाले गए पिछले असली रिजल्ट्स (0-9) की सीक्वेंस में पैटर्न पकड़ता है।
    बिना पिछले डेटा के कोई नंबर/साइज़ नहीं निकालता।
    """
    if not results_list:
        return None, None

    seq = results_list[-10:]
    sizes = ["BIG" if n >= 5 else "SMALL" for n in seq]

    # 1. साइज़ (BIG / SMALL) का पैटर्न:
    # - आखिरी 3 राउंड में बारी-बारी (S-B-S या B-S-B) चल रहा हो तो अल्टरनेट पैटर्न आगे बढ़ाएं
    # - लगातार एक ही साइज़ (streak >= 2) चल रहा हो तो पैटर्न बदलने का रुख लें
    # - वरना पिछले साइज़ के पैटर्न के हिसाब से तय करें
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
    # - आखिरी दो अंकों के अंतर (diff) के पैटर्न से अगला अंक देखें
    # - या सीक्वेंस में आखिरी अंक के बाद आने वाले अंक के पैटर्न से चुनें
    last_num = seq[-1]
    if len(seq) >= 2:
        diff = seq[-1] - seq[-2]
        candidate = (last_num + diff) % 10
        if candidate in pool:
            predicted_number = candidate
        else:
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
            font-
