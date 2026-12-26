import math

def ensemble_analyze(hist, period_str=""):
    size_scores = {"BIG": 0.0, "SMALL": 0.0}
    color_scores = {"RED": 0.0, "GREEN": 0.0}
    num_scores = {i: 0.1 for i in range(10)}
    notes = []

    n_len = len(hist)
    sizes = ["B" if x >= 5 else "S" for x in hist]

    # 1) Nearest / Recency-First Sequence Match (3D -> 2D -> 1D)
    # सबसे पास के मैच को सबसे ज़्यादा वज़न (exponential decay)
    nearest_hit_found = False
    for window, base_weight in [(3, 3.6), (2, 2.2), (1, 1.1)]:
        if n_len > window:
            pat = hist[-window:]
            hits = 0
            nearest_dist = None
            for i in range(n_len - window - 1, -1, -1):
                if hist[i:i + window] == pat:
                    dist = (n_len - window) - i  # 1 = बिल्कुल सबसे पास
                    if nearest_dist is None:
                        nearest_dist = dist
                    decay = math.exp(-dist / 6.0)
                    w = base_weight * (0.25 + 1.25 * decay)
                    nxt = hist[i + window]

                    num_scores[nxt] += w
                    size_scores["BIG" if nxt >= 5 else "SMALL"] += w
                    c = digit_color(nxt)
                    if "RED" in c:
                        color_scores["RED"] += 0.8 * w
                    if "GREEN" in c:
                        color_scores["GREEN"] += 0.8 * w
                    hits += 1
            if hits:
                notes.append(f"Near{window}D[{''.join(map(str, pat))}]@{nearest_dist}back(×{hits})")
                nearest_hit_found = True
                break

    # 2) Nearest Zero-Transition ('0' के सबसे पास के उदाहरण)
    zero_b = zero_s = 0.0
    zero_hits = 0
    for i in range(n_len - 2, -1, -1):
        if hist[i] == 0:
            dist = (n_len - 1) - i
            decay = math.exp(-dist / 5.0)
            w = 0.3 + 1.5 * decay
            if hist[i + 1] >= 5:
                zero_b += w
            else:
                zero_s += w
            zero_hits += 1
    if zero_hits > 0:
        tot_z = zero_b + zero_s
        size_scores["BIG"] += (zero_b / tot_z) * 1.5
        size_scores["SMALL"] += (zero_s / tot_z) * 1.5
        notes.append(f"Near0(×{zero_hits})")

    # 3) Immediate Candle / Color Momentum (सिर्फ़ आखिरी 5 राउंड)
    recent5 = hist[-5:]
    red_c = sum(1 for x in recent5 if "RED" in digit_color(x))
    green_c = sum(1 for x in recent5 if "GREEN" in digit_color(x))
    if (red_c + green_c) > 0:
        color_scores["RED"] += (red_c / (red_c + green_c)) * 1.4
        color_scores["GREEN"] += (green_c / (red_c + green_c)) * 1.4

    # 4) Latest Streak Rule (आखिरी लगातार B/S)
    if sizes:
        last_s = sizes[-1]
        streak = 1
        for i in range(len(sizes) - 2, -1, -1):
            if sizes[i] == last_s:
                streak += 1
            else:
                break
        if streak >= 2:
            flip = "SMALL" if last_s == "B" else "BIG"
            size_scores[flip] += 1.1 if streak >= 3 else 0.5
            notes.append(f"Streak{last_s}x{streak}")

    # 5) Period Tie-Breaker (बहुत छोटा वेट ताकि पास का पैटर्न हावी रहे)
    p_digits = [int(c) for c in period_str if c.isdigit()]
    if p_digits:
        p_mod = sum(p_digits[-2:]) % 10
        size_scores["BIG" if p_mod >= 5 else "SMALL"] += 0.25
        num_scores[p_mod] += 0.25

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
        pick_color = f"RED ({red_c}R/{green_c}G in last 5)"
    elif color_scores["GREEN"] > color_scores["RED"]:
        pick_color = f"GREEN ({green_c}G/{red_c}R in last 5)"
    else:
        pick_color = "BALANCED"

    candidates = range(5, 10) if pick_size.startswith("BIG") else range(0, 5)
    best_num = max(candidates, key=lambda k: (num_scores[k], -k))

    tag = "NEAREST-MATCH" if nearest_hit_found else "RECENT-BIAS"
    return pick_size, share, pick_color, best_num, f"{tag} | " + (" | ".join(notes) if notes else "Last5")
