import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

import sys
sys.path.insert(0, f"{REPO_ROOT}/diagrams")
from common import *

W, H = 13.4, 14.0
fig, ax = new_fig(W, H)

section_title(ax, 0.3, H - 0.45, "Token Entropy Classifier (TEC): Feature Extraction and Scoring", fontsize=15.5)

HEADER_PAD = 0.85

# ================= Zone 1: Input =================
z1_top = H - 1.05
z1_h = 1.55
z1_y = z1_top - z1_h
zone(ax, 0.25, z1_y, W - 0.5, z1_h, "Input", fc=ZONE_GRAY, ec=ZONE_GRAY_EDGE, label_color=GRAY,
     icon=lambda a, x, y, s: icon_doc(a, x, y, s, color=GRAY))

row1_h = 0.72
row1_top = z1_top - HEADER_PAD
row1_y = row1_top - row1_h
box(ax, (W - 4.2) / 2, row1_y, 4.2, row1_h, "candidate literal s  +  left context (prefix)", fc="white", ec=GRAY, fontsize=9.8)
icon_key(ax, (W - 4.2) / 2 + 3.9, row1_y + row1_h - 0.18, 0.2, color=AMBER)

cx = W / 2
split_y = z1_y - 0.5
arrow(ax, (cx - 0.3, row1_y), (3.5, split_y), connectionstyle="arc3,rad=0.12")
arrow(ax, (cx + 0.3, row1_y), (W - 3.5, split_y), connectionstyle="arc3,rad=-0.12")

# ================= Zone 2: Dual-model scoring =================
z2_top = z1_y - 0.55
z2_h = 2.1
z2_y = z2_top - z2_h
zone(ax, 0.25, z2_y, W - 0.5, z2_h, "Dual Model Teacher Forced Scoring", fc=ZONE_PURPLE, ec=ZONE_PURPLE_EDGE,
     icon=lambda a, x, y, s: icon_cube(a, x, y, s, color=PURPLE), fontsize=11.2)

row2_h = 1.05
row2_top = z2_top - HEADER_PAD
row2_y = row2_top - row2_h
colW2 = 5.6
box(ax, 0.9, row2_y, colW2, row2_h, "Canary host LM\n3 layers, d=128, 921,728 params\nteacher forced scoring of s", fc="white", ec=PURPLE, fontsize=9.3)
icon_cube(ax, 6.0, row2_y + row2_h - 0.2, 0.24, color=PURPLE)
box(ax, W - 0.9 - colW2, row2_y, colW2, row2_h, "Reference LM\n2 layers, d=64, 263,424 params\ntrained on base corpus only", fc="white", ec=PURPLE, fontsize=9.3)
icon_cube(ax, W - 1.4, row2_y + row2_h - 0.2, 0.24, color=PURPLE)

merge_y = z2_y - 0.5
arrow(ax, (0.9 + colW2 / 2, row2_y), (cx - 0.2, merge_y), connectionstyle="arc3,rad=-0.12")
arrow(ax, (W - 0.9 - colW2 / 2, row2_y), (cx + 0.2, merge_y), connectionstyle="arc3,rad=0.12")

# ================= Zone 3: Feature extraction =================
z3_top = z2_y - 0.55
z3_h = 3.1
z3_y = z3_top - z3_h
zone(ax, 0.25, z3_y, W - 0.5, z3_h, "Feature Extraction  (feature_extraction.py)", fc=ZONE_GREEN, ec=ZONE_GREEN_EDGE,
     icon=lambda a, x, y, s: icon_chart(a, x, y, s, color=GREEN), fontsize=11.2)

row3_h = 2.3
row3_top = z3_top - HEADER_PAD
row3_y = row3_top - row3_h
box(ax, 0.75, row3_y, W - 1.5, row3_h,
    "H_char, H_tok: character vs. token Shannon entropy, Eq. (1)\n"
    "n_tok, ρ = |s| / n_tok: fragmentation / compression ratio\n"
    "mean_lp_host, min_lp_host, mean_margin: host model confidence\n"
    "minK (Min-K% Prob, K=20): mean log probability of the lowest 20% of tokens\n"
    "zlib_ratio = (−Σ lp_host) / (8 · |zlib.compress(s)|): surprisal vs. generic compressibility\n"
    "ref_ratio = mean_lp_host − mean(lp_ref): host specific confidence",
    fc="white", ec=GREEN, fontsize=9.2, ha="left")
icon_chart(ax, W - 1.1, row3_y + row3_h - 0.22, 0.26, color=GREEN)

# ================= Zone 4: Classifier =================
z4_top = z3_y - 0.55
z4_h = 2.95
z4_y = z4_top - z4_h
zone(ax, 0.25, z4_y, W - 0.5, z4_h, "Scoring", fc=ZONE_AMBER, ec=ZONE_AMBER_EDGE, label_color=AMBER,
     icon=lambda a, x, y, s: icon_shield(a, x, y, s, color=AMBER))

row4a_h = 0.62
row4a_top = z4_top - HEADER_PAD
row4a_y = row4a_top - row4a_h
box(ax, (W - 6.5) / 2, row4a_y, 6.5, row4a_h, "10 feature vector  x(s)", fc="white", ec=AMBER, fontsize=10, bold=True)
arrow(ax, (cx, row4a_y), (cx, row4a_y - 0.5))

row4b_h = 1.15
row4b_y = row4a_y - 0.5 - row4b_h
box(ax, 0.75, row4b_y, W - 1.5, row4b_h,
    "Logistic classifier (ordinary sklearn LogisticRegression) → P(Mem | x(s))\n"
    "threshold at Youden's J = 0.654\n"
    "AUROC 0.952, MCC 0.804, ECE 0.022 (vs. 0.309 to 0.865 for single feature baselines)",
    fc="white", ec=AMBER, fontsize=9.4, bold=False)
icon_check(ax, W - 1.1, row4b_y + row4b_h - 0.22, 0.24, color=GREEN)

ax.set_ylim(0, H)
ax.set_xlim(0, W)
fig_caption(ax, 0.25, row4b_y - 0.4, 3,
            "TEC scores every Mem/Hal routed candidate with two small language models trained from scratch, extracts a 10 "
            "feature vector capturing fragmentation and model confidence, and classifies it with ordinary logistic regression "
            "thresholded at the point that maximizes Youden's J.", width_chars=118, fontsize=9.2)

save(fig, f"{REPO_ROOT}/diagrams/tec_architecture.png")
