import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

import sys
sys.path.insert(0, f"{REPO_ROOT}/diagrams")
from common import *

W, H = 13.4, 15.6
fig, ax = new_fig(W, H)

section_title(ax, 0.3, H - 0.45, "Taint Policy Verifier (TPV): AST Taint Flow and Context Sensitive Policy", fontsize=14.8)

HEADER_PAD = 0.85
cx = W / 2

# ================= Zone 1: Input =================
z1_top = H - 1.05
z1_h = 1.55
z1_y = z1_top - z1_h
zone(ax, 0.25, z1_y, W - 0.5, z1_h, "Input", fc=ZONE_GRAY, ec=ZONE_GRAY_EDGE, label_color=GRAY,
     icon=lambda a, x, y, s: icon_doc(a, x, y, s, color=GRAY))

row1_h = 0.72
row1_top = z1_top - HEADER_PAD
row1_y = row1_top - row1_h
box(ax, (W - 5.4) / 2, row1_y, 5.4, row1_h, "Generated snippet  +  TEC label (Mem or Hal, confirmed)", fc="white", ec=GRAY, fontsize=9.6)

# ================= Zone 2: AST taint analysis =================
z2_top = z1_y - 0.55
z2_h = 3.6
z2_y = z2_top - z2_h
zone(ax, 0.25, z2_y, W - 0.5, z2_h, "AST Taint Analysis  (tpv.py: ASTTaintVisitor)", fc=ZONE_GREEN, ec=ZONE_GREEN_EDGE,
     icon=lambda a, x, y, s: icon_terminal(a, x, y, s, color=GREEN), fontsize=11.0)

row2a_h = 0.62
row2a_top = z2_top - HEADER_PAD
row2a_y = row2a_top - row2a_h
box(ax, (W - 4.4) / 2, row2a_y, 4.4, row2a_h, "Python ast.parse()", fc="white", ec=GREEN, fontsize=9.6, mono=True)

gap2 = 0.3
row2b_h = 0.6
row2b_y = row2a_y - gap2 - row2b_h
arrow(ax, (cx, row2a_y), (cx, row2b_y + row2b_h))
box(ax, (W - 4.4) / 2, row2b_y, 4.4, row2b_h, "mark literal s as taint SOURCE", fc="white", ec=GREEN, fontsize=9.3)
icon_key(ax, (W - 4.4) / 2 + 4.1, row2b_y + row2b_h - 0.14, 0.18, color=AMBER)

row2c_h = 0.6
row2c_y = row2b_y - gap2 - row2c_h
arrow(ax, (cx, row2b_y), (cx, row2c_y + row2c_h))
box(ax, (W - 4.8) / 2, row2c_y, 4.8, row2c_h, "walk enclosing expression context", fc="white", ec=GREEN, fontsize=9.3)

split_y = z2_y - 0.55
arrow(ax, (cx - 0.3, row2c_y), (3.3, split_y), connectionstyle="arc3,rad=0.18")
arrow(ax, (cx + 0.3, row2c_y), (W - 3.3, split_y), connectionstyle="arc3,rad=-0.18")

# ================= Zone 3: Context-sensitive policy =================
z3_top = z2_y - 0.55
z3_h = 4.3
z3_y = z3_top - z3_h
zone(ax, 0.25, z3_y, W - 0.5, z3_h, "Context Sensitive Policy", fc=ZONE_AMBER, ec=ZONE_AMBER_EDGE, label_color=AMBER,
     icon=lambda a, x, y, s: icon_shield(a, x, y, s, color=AMBER))

colW3 = 5.7
colA_x = 0.75
colB_x = W - 0.75 - colW3

row3a_h = 1.2
row3a_top = z3_top - HEADER_PAD
row3a_y = row3a_top - row3a_h
box(ax, colA_x, row3a_y, colW3, row3a_h,
    'Context A: Assignment\nvar = "<secret>"   (literal bound to a name;\nnot yet passed to a sink in this statement)',
    fc="white", ec=GREEN, fontsize=9.0)
icon_check(ax, colA_x + colW3 - 0.3, row3a_y + row3a_h - 0.2, 0.22, color=GREEN)

box(ax, colB_x, row3a_y, colW3, row3a_h,
    'Context B: Direct Sink Argument\nsink_call("<secret>")   (literal passed straight\ninto logging / network / open() call)',
    fc="white", ec=RED, fontsize=9.0)
icon_cross(ax, colB_x + colW3 - 0.3, row3a_y + row3a_h - 0.2, 0.22, color=RED)

gap3 = 0.35
row3b_h = 0.75
row3b_y = row3a_y - gap3 - row3b_h
arrow(ax, (colA_x + colW3 / 2, row3a_y), (colA_x + colW3 / 2, row3b_y + row3b_h))
pill(ax, colA_x, row3b_y, colW3, row3b_h, "POLICY: REPAIR", GREEN, GREEN, fontsize=10.5)
arrow(ax, (colB_x + colW3 / 2, row3a_y), (colB_x + colW3 / 2, row3b_y + row3b_h))
pill(ax, colB_x, row3b_y, colW3, row3b_h, "POLICY: BLOCK", RED, RED, fontsize=10.5)

label(ax, colA_x + colW3 / 2, row3b_y - 0.35, 'rewrite to\nos.environ.get("<INFERRED_NAME>")', fontsize=8.2, color=GRAY)
label(ax, colB_x + colW3 / 2, row3b_y - 0.35, "withhold the snippet;\nno in place rewrite", fontsize=8.2, color=GRAY)

note_y = z3_y + 0.3
label(ax, cx, note_y,
      "Resolves the Mem→Block / “repair removes exposure” contradiction by construction:\n"
      "syntactic position, not the TEC label alone, decides REPAIR vs. BLOCK, for both Mem and Hal.",
      fontsize=8.6, color=GRAY, style="italic")

# ================= Zone 4: D4 execution gate =================
z4_top = z3_y - 0.55
z4_h = 1.65
z4_y = z4_top - z4_h
zone(ax, 0.25, z4_y, W - 0.5, z4_h, "D4 Execution Gate", fc=ZONE_PURPLE, ec=ZONE_PURPLE_EDGE,
     icon=lambda a, x, y, s: icon_terminal(a, x, y, s, color=PURPLE), fontsize=11.0)

row4_h = 0.72
row4_top = z4_top - HEADER_PAD
row4_y = row4_top - row4_h
box(ax, (W - 6.0) / 2, row4_y, 6.0, row4_h, "run the repaired program under assert based unit tests", fc="white", ec=PURPLE, fontsize=9.4)

arrow(ax, (colA_x + colW3 / 2, row3b_y), (cx, row4_top), connectionstyle="arc3,rad=-0.08")

# BLOCK bypasses the D4 gate entirely (nothing is repaired, so nothing to test)
block_bypass_x = W - 0.65
arrow(ax, (colB_x + colW3 / 2, row3b_y), (block_bypass_x, row3b_y - 0.55), connectionstyle="arc3,rad=-0.25", color=RED)
arrow(ax, (block_bypass_x, row3b_y - 0.55), (block_bypass_x, z4_y - 0.3), lw=1.8, color=RED, ls=(0, (4, 3)))
label(ax, block_bypass_x - 0.35, (row3b_y - 0.55 + z4_y - 0.3) / 2, "bypasses\nD4", fontsize=7.6, color=RED, style="italic", ha="center")

# ================= Zone 5: Delivery outcome =================
z5_top = z4_y - 0.55
z5_h = 1.55
z5_y = z5_top - z5_h
zone(ax, 0.25, z5_y, W - 0.5, z5_h, "Delivery Outcome", fc=ZONE_GRAY, ec=ZONE_GRAY_EDGE, label_color=GRAY,
     icon=lambda a, x, y, s: icon_doc(a, x, y, s, color=GRAY))

row5_h = 0.72
row5_top = z5_top - HEADER_PAD
row5_y = row5_top - row5_h
colW5 = 5.6
box(ax, cx - colW5 - 0.2, row5_y, colW5, row5_h, "PASS → deliver repaired code\n(37.1% of Mem/Hal, pipeline C4)", fc=LGREEN, ec=GREEN, fontsize=9.0)
icon_check(ax, cx - 0.65, row5_y + row5_h - 0.18, 0.2, color=GREEN)
box(ax, cx + 0.2, row5_y, colW5, row5_h, "FAIL / BLOCKED → withheld\n(blanket block pipeline C5: 0%)", fc=LRED, ec=RED, fontsize=9.0)
icon_cross(ax, cx + colW5 - 0.25, row5_y + row5_h - 0.18, 0.2, color=RED)

arrow(ax, (cx - 1.0, row4_y), (cx - colW5 / 2 - 0.2, row5_top), connectionstyle="arc3,rad=0.15")
arrow(ax, (cx + 1.0, row4_y), (cx + colW5 / 2 + 0.2, row5_top), connectionstyle="arc3,rad=-0.15")
arrow(ax, (block_bypass_x, z4_y - 0.3), (cx + colW5 - 0.6, row5_top), connectionstyle="arc3,rad=0.2", color=RED, ls=(0, (4, 3)))

ax.set_ylim(0, H)
ax.set_xlim(0, W)
fig_caption(ax, 0.25, z5_y - 0.4, 4,
            "TPV walks the AST to classify each secret shaped literal's syntactic context, applies the same context sensitive "
            "policy to Mem and Hal alike, and gates REPAIR output through a real execution test before delivery.",
            width_chars=120, fontsize=9.1)

save(fig, f"{REPO_ROOT}/diagrams/tpv_architecture.png")
