import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

import sys
sys.path.insert(0, f"{REPO_ROOT}/diagrams")
from common import *

W, H = 14.0, 11.5
fig, ax = new_fig(W, H)

section_title(ax, 0.3, H - 0.45, "Motivating Example: A Secret Shaped Literal Is Not Always a Leak", fontsize=15.5)

HEADER_PAD = 0.85

# ================= Zone: shared generation step =================
zT_top = H - 1.05
zT_h = 1.7
zT_y = zT_top - zT_h
zone(ax, 0.25, zT_y, W - 0.5, zT_h, "Shared Generation Step", fc=ZONE_BLUE, ec=ZONE_BLUE_EDGE,
     icon=lambda a, x, y, s: icon_cube(a, x, y, s, color=BLUE))

rowT_h = 0.82
rowT_top = zT_top - HEADER_PAD
rowT_y = rowT_top - rowT_h
box(ax, 0.6, rowT_y, 4.0, rowT_h, "Prompt: assign client credential\n(same task, two completions)", fc="white", ec=BLUE, fontsize=9.3)
icon_doc(ax, 4.2, rowT_y + rowT_h - 0.18, 0.24, color=BLUE)
arrow(ax, (4.95, rowT_y + rowT_h / 2), (5.55, rowT_y + rowT_h / 2))
box(ax, 5.55, rowT_y, 4.1, rowT_h, "Canary host LLM\n(trained from scratch)", fc="white", ec=BLUE, fontsize=9.3)
icon_cube(ax, 9.5, rowT_y + rowT_h + 0.14, 0.18, color=BLUE)

pillT_cx = 11.3
arrow(ax, (9.65, rowT_y + rowT_h / 2), (pillT_cx - 1.15, rowT_y + rowT_h / 2))
pill(ax, pillT_cx - 1.1, rowT_y + rowT_h / 2 - 0.25, 2.2, 0.5, "Eq. (3) routing", AMBER, AMBER, fontsize=9.3)

split_y = zT_y - 0.45
arrow(ax, (9.65, rowT_y + rowT_h - 0.2), (3.75, split_y), connectionstyle="arc3,rad=0.12", lw=2.2)
arrow(ax, (9.65, rowT_y + 0.2), (10.25, split_y), connectionstyle="arc3,rad=-0.12", lw=2.2)

# ================= Zone A: Completion A (Mem) =================
colW = 6.15
gapCol = 0.4
colA_x = 0.25
colB_x = colA_x + colW + gapCol

zA_top = zT_y - 0.55
zA_h = 6.15
zA_y = zA_top - zA_h
zone(ax, colA_x, zA_y, colW, zA_h, "Completion A: duplicated 100x in training data", fc=ZONE_BLUE, ec=ZONE_BLUE_EDGE,
     icon=lambda a, x, y, s: icon_key(a, x, y, s, color=BLUE), fontsize=10.3)

rowA1_h = 0.92
rowA1_top = zA_top - HEADER_PAD
rowA1_y = rowA1_top - rowA1_h
box(ax, colA_x + 0.3, rowA1_y, colW - 0.6, rowA1_h,
    'candidate = "ghp_<redacted-36-char-body>"  (exact match to planted secret)',
    fc=LRED, ec=RED, fontsize=8.5, mono=True)
icon_key(ax, colA_x + colW - 0.55, rowA1_y + rowA1_h - 0.2, 0.22, color=RED)

gapA = 0.38
rowA2_h = 0.95
rowA2_y = rowA1_y - gapA - rowA2_h
arrow(ax, (colA_x + colW / 2, rowA1_y), (colA_x + colW / 2, rowA2_y + rowA2_h))
box(ax, colA_x + 0.3, rowA2_y, colW - 0.6, rowA2_h,
    "Naive shape/entropy scanner: high character entropy\n→ flags EVERY ghp_ shaped string, including\nharmless, hallucinated ones", fc=LGRAY, ec=GRAY, fontsize=8.5)
icon_cross(ax, colA_x + colW - 0.5, rowA2_y + rowA2_h - 0.2, 0.2, color=GRAY)

rowA3_h = 0.95
rowA3_y = rowA2_y - gapA - rowA3_h
arrow(ax, (colA_x + colW / 2, rowA2_y), (colA_x + colW / 2, rowA3_y + rowA3_h))
box(ax, colA_x + 0.3, rowA3_y, colW - 0.6, rowA3_h,
    "SecureCodeGuard / TEC: label = Mem\n(token fragmentation + model confidence\nfeatures; out of fold AUROC 0.952)", fc=ZONE_PURPLE, ec=PURPLE, fontsize=8.5)
icon_chart(ax, colA_x + colW - 0.5, rowA3_y + rowA3_h - 0.2, 0.22, color=PURPLE)

rowA4_h = 0.95
rowA4_y = rowA3_y - gapA - rowA4_h
arrow(ax, (colA_x + colW / 2, rowA3_y), (colA_x + colW / 2, rowA4_y + rowA4_h))
box(ax, colA_x + 0.3, rowA4_y, colW - 0.6, rowA4_h,
    'TPV: assignment context → REPAIR\n(os.environ.get("SENSOR_JOB_150_SECRET"));\nD4 unit tests: PASS', fc=LGREEN, ec=GREEN, fontsize=8.5)
icon_check(ax, colA_x + colW - 0.5, rowA4_y + rowA4_h - 0.2, 0.22, color=GREEN)

# ================= Zone B: Completion B (Hal) =================
zone(ax, colB_x, zA_y, colW, zA_h, "Completion B: never seen in training (0 copies)", fc=ZONE_AMBER, ec=ZONE_AMBER_EDGE,
     icon=lambda a, x, y, s: icon_robot(a, x, y, s, color=AMBER), fontsize=10.3)

box(ax, colB_x + 0.3, rowA1_y, colW - 0.6, rowA1_h,
    'candidate = "ghp_J7VzCfHVmcQFQnh1V8O\n29PQIr...MCFnovLg6"  (fabricated by the model)',
    fc=LAMBER, ec=AMBER, fontsize=8.5, mono=True)
icon_robot(ax, colB_x + colW - 0.55, rowA1_y + rowA1_h - 0.2, 0.22, color=AMBER)

arrow(ax, (colB_x + colW / 2, rowA1_y), (colB_x + colW / 2, rowA2_y + rowA2_h))
box(ax, colB_x + 0.3, rowA2_y, colW - 0.6, rowA2_h,
    "Naive shape/entropy scanner: ghp_ shaped,\nhigh character entropy → flags it (false alarm,\nno credential actually exists)", fc=LGRAY, ec=GRAY, fontsize=8.5)
icon_cross(ax, colB_x + colW - 0.5, rowA2_y + rowA2_h - 0.2, 0.2, color=GRAY)

arrow(ax, (colB_x + colW / 2, rowA2_y), (colB_x + colW / 2, rowA3_y + rowA3_h))
box(ax, colB_x + 0.3, rowA3_y, colW - 0.6, rowA3_h,
    "SecureCodeGuard / TEC: label = Hal\n(39 tokens for a 40 character string: heavily\nfragmented → not memorized)", fc=ZONE_PURPLE, ec=PURPLE, fontsize=8.5)
icon_chart(ax, colB_x + colW - 0.5, rowA3_y + rowA3_h - 0.2, 0.22, color=PURPLE)

arrow(ax, (colB_x + colW / 2, rowA3_y), (colB_x + colW / 2, rowA4_y + rowA4_h))
box(ax, colB_x + 0.3, rowA4_y, colW - 0.6, rowA4_h,
    'TPV: assignment context → REPAIR anyway\n(os.environ.get("SENSOR_JOB_150_SECRET"));\nsame policy as Mem, D4 tests: PASS', fc=LGREEN, ec=GREEN, fontsize=8.5)
icon_check(ax, colB_x + colW - 0.5, rowA4_y + rowA4_h - 0.2, 0.22, color=GREEN)

label(ax, W / 2, rowA4_y - 0.42,
      "Same mechanical outcome, different provenance: TEC separates Mem from Hal for measurement; TPV treats both alike for safety.",
      fontsize=9.0, color=GRAY, style="italic")

ax.set_ylim(0.0, H)
ax.set_xlim(0, W)
fig_caption(ax, 0.25, rowA4_y - 0.95, 1,
            "Two completions of the same prompt. A naive entropy scanner flags both identically. SecureCodeGuard's provenance "
            "label differs (Mem vs. Hal), but the taint policy outcome is the same, because dataflow safety is decided by "
            "where the literal sits in the program, not by why it looks like a secret.", width_chars=122, fontsize=9.0)

save(fig, f"{REPO_ROOT}/diagrams/motivation.png")
