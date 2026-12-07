import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

import sys
sys.path.insert(0, f"{REPO_ROOT}/diagrams")
from common import *

W, H = 14.0, 18.4
fig, ax = new_fig(W, H)

section_title(ax, 0.3, H - 0.5, "SecureCodeGuard: Provenance Routed Secret Handling Architecture", fontsize=16.5)

HEADER_PAD = 0.85  # vertical space reserved below a zone's top edge before any content box

# ================= Zone A: Code Generation =================
zA_top = H - 1.1
zA_h = 1.95
zA_y = zA_top - zA_h
zone(ax, 0.25, zA_y, W - 0.5, zA_h, "Code Generation", fc=ZONE_BLUE, ec=ZONE_BLUE_EDGE,
     icon=lambda a, x, y, s: icon_cube(a, x, y, s, color=BLUE))

boxA_h = 0.95
boxA_top = zA_top - HEADER_PAD
boxA_y = boxA_top - boxA_h

box(ax, 0.6, boxA_y, 2.9, boxA_h, "Developer\nPrompt  P", fc="white", ec=BLUE, fontsize=10.5)
icon_doc(ax, 1.15, boxA_y + boxA_h - 0.22, 0.32, color=BLUE)
arrow(ax, (3.5, boxA_y + boxA_h / 2), (4.15, boxA_y + boxA_h / 2))
box(ax, 4.15, boxA_y, 3.0, boxA_h, "Code LLM\n(generation)", fc="white", ec=BLUE, fontsize=10.5)
icon_cube(ax, 6.65, boxA_y + boxA_h - 0.2, 0.28, color=BLUE)
arrow(ax, (7.15, boxA_y + boxA_h / 2), (7.8, boxA_y + boxA_h / 2))
box(ax, 7.8, boxA_y, 3.6, boxA_h, "Candidate code  C\n+ literal  s", fc="white", ec=BLUE, fontsize=10.2)
icon_key(ax, 11.0, boxA_y + boxA_h - 0.2, 0.24, color=AMBER)

arrow(ax, (9.6, boxA_y), (7.2, zA_y - 0.6), lw=2.4, mutation_scale=22)

# ================= Zone B: Provenance routing =================
zB_top = zA_y - 0.55
zB_h = 3.55
zB_y = zB_top - zB_h
zone(ax, 0.25, zB_y, W - 0.5, zB_h, "Provenance Routing: Eq. (3)", fc=ZONE_AMBER, ec=ZONE_AMBER_EDGE,
     icon=lambda a, x, y, s: icon_shield(a, x, y, s, color=AMBER))

eqB_h = 0.68
eqB_top = zB_top - HEADER_PAD
eqB_y = eqB_top - eqB_h
box(ax, 4.9, eqB_y, 4.2, eqB_h, "y(s) ∈ { Echo, Ph, Mem, Hal }", fc="white", ec=AMBER, fontsize=10.8, bold=True)

lane_w = 2.95
lane_gap = 0.28
lanes0 = 0.55
lx = [lanes0 + i * (lane_w + lane_gap) for i in range(4)]

pillB_h = 0.5
pillB_top = eqB_y - 0.5
pillB_y = pillB_top - pillB_h

arrow(ax, (6.4, eqB_y), (lx[0] + lane_w / 2, pillB_top), connectionstyle="arc3,rad=-0.25")
pill(ax, lx[0] + lane_w / 2 - 0.9, pillB_y, 1.8, pillB_h, "Echo", ZONE_GRAY_EDGE, ZONE_GRAY_EDGE, fontsize=10.5)
label(ax, lx[0] + lane_w / 2, pillB_y - 0.32, "s ⊑ P", fontsize=8.4, color=GRAY)

arrow(ax, (6.7, eqB_y), (lx[1] + lane_w / 2, pillB_top), connectionstyle="arc3,rad=-0.08")
pill(ax, lx[1] + lane_w / 2 - 0.9, pillB_y, 1.8, pillB_h, "Ph", ZONE_GRAY_EDGE, ZONE_GRAY_EDGE, fontsize=10.5)
label(ax, lx[1] + lane_w / 2, pillB_y - 0.32, "env lookup form", fontsize=8.4, color=GRAY)

mem_cx = (lx[2] + lx[3]) / 2 + lane_w / 2
arrow(ax, (7.3, eqB_y), (mem_cx, pillB_top), connectionstyle="arc3,rad=0.12")
pill(ax, mem_cx - 1.55, pillB_y, 3.1, pillB_h, "Mem  or  Hal", RED, RED, fontsize=11)
label(ax, mem_cx, pillB_y - 0.32, "secret shaped literal, not in prompt, not env lookup form", fontsize=8.4, color=GRAY)

echo_pill_x = lx[0] + lane_w / 2
ph_pill_x = lx[1] + lane_w / 2
echo_x = 1.05
ph_x = 12.95

drop_y = zB_y - 0.1
bend_y = zB_y - 0.35
arrow(ax, (echo_pill_x, pillB_y), (echo_pill_x, drop_y), lw=1.8, color=GRAY, ls=(0, (4, 3)))
arrow(ax, (ph_pill_x, pillB_y), (ph_pill_x, drop_y), lw=1.8, color=GRAY, ls=(0, (4, 3)))
arrow(ax, (echo_pill_x, drop_y), (echo_x, bend_y), lw=1.8, color=GRAY, ls=(0, (4, 3)), connectionstyle="arc3,rad=0.2")
arrow(ax, (ph_pill_x, drop_y), (ph_x, bend_y), lw=1.8, color=GRAY, ls=(0, (4, 3)), connectionstyle="arc3,rad=-0.2")
label(ax, (echo_pill_x + ph_pill_x) / 2, pillB_y - 0.68, "cheap rule check:\nno model inference needed", fontsize=8.0, color=GRAY, style="italic")

arrow(ax, (mem_cx, pillB_y), (mem_cx, zB_y - 0.55), lw=2.4, mutation_scale=22)
mem_x = mem_cx

# ================= Zone C: TEC =================
zC_top = zB_y - 0.55
zC_h = 3.3
zC_y = zC_top - zC_h
zone(ax, 2.2, zC_y, 9.6, zC_h, "Token Entropy Classifier (TEC): Algorithm 1", fc=ZONE_PURPLE, ec=ZONE_PURPLE_EDGE,
     icon=lambda a, x, y, s: icon_chart(a, x, y, s, color=PURPLE), fontsize=11.2)

rowC1_h = 0.82
rowC1_top = zC_top - HEADER_PAD
rowC1_y = rowC1_top - rowC1_h

box(ax, 2.55, rowC1_y, 4.0, rowC1_h, "Canary host LM\n921,728 params", fc="white", ec=PURPLE, fontsize=9.3)
icon_cube(ax, 6.0, rowC1_y + rowC1_h - 0.18, 0.24, color=PURPLE)
box(ax, 7.4, rowC1_y, 4.05, rowC1_h, "Reference LM\n263,424 params", fc="white", ec=PURPLE, fontsize=9.3)
icon_cube(ax, 11.0, rowC1_y + rowC1_h - 0.18, 0.24, color=PURPLE)

gapC = 0.45
rowC2_h = 0.82
rowC2_y = rowC1_y - gapC - rowC2_h

arrow(ax, (4.55, rowC1_y), (4.55, rowC2_y + rowC2_h))
arrow(ax, (9.4, rowC1_y), (9.4, rowC2_y + rowC2_h))

box(ax, 2.55, rowC2_y, 8.9, rowC2_h,
    "10 features: fragmentation, compression, logprob margins,\nMin-K% Prob, zlib ratio, reference ratio", fc="white", ec=PURPLE, fontsize=9.2)
icon_chart(ax, 11.15, rowC2_y + rowC2_h - 0.18, 0.26, color=PURPLE)

label(ax, 1.5, zC_y + zC_h / 2, "Mem\nor\nHal", fontsize=9.3, color=RED, bold=True, ha="center")
arrow(ax, (mem_x, zC_y + zC_h + 0.55), (7.0, rowC1_top), connectionstyle="arc3,rad=-0.05", lw=2.2)

aurocW = 2.9
pill(ax, 11.6 - aurocW, zC_y - 0.62, aurocW, 0.55, "AUROC 0.952", GREEN, GREEN, fontsize=10)
arrow(ax, (7.0, rowC2_y), (7.0, zC_y - 0.62), lw=2.4, mutation_scale=22)

# ================= Zone D: TPV =================
zD_top = zC_y - 0.65
zD_h = 3.7
zD_y = zD_top - zD_h
zone(ax, 2.2, zD_y, 9.6, zD_h, "Taint Policy Verifier (TPV): Algorithm 2", fc=ZONE_GREEN, ec=ZONE_GREEN_EDGE,
     icon=lambda a, x, y, s: icon_lock(a, x, y, s, color=GREEN), fontsize=11.2)

rowD1_h = 0.78
rowD1_top = zD_top - HEADER_PAD
rowD1_y = rowD1_top - rowD1_h
box(ax, 2.55, rowD1_y, 8.9, rowD1_h, "AST taint visitor: source = literal s,\nsink = logging / network / open() call", fc="white", ec=GREEN, fontsize=9.3)
icon_terminal(ax, 11.15, rowD1_y + rowD1_h - 0.18, 0.24, color=GREEN)

gapD = 0.5
rowD2_h = 0.82
rowD2_y = rowD1_y - gapD - rowD2_h

arrow(ax, (5.0, rowD1_y), (4.5, rowD2_y + rowD2_h), connectionstyle="arc3,rad=-0.12")
arrow(ax, (9.4, rowD1_y), (9.9, rowD2_y + rowD2_h), connectionstyle="arc3,rad=0.12")

box(ax, 2.55, rowD2_y, 4.0, rowD2_h, "assignment context,\nnot yet at sink", fc="white", ec=GREEN, fontsize=9.0)
icon_check(ax, 6.0, rowD2_y + rowD2_h - 0.18, 0.22, color=GREEN)
box(ax, 7.4, rowD2_y, 4.05, rowD2_h, "literal reaches\nsink directly", fc="white", ec=RED, fontsize=9.0)
icon_cross(ax, 11.0, rowD2_y + rowD2_h - 0.18, 0.22, color=RED)

pillD_y = rowD2_y - 0.65
pill(ax, 2.55, pillD_y, 4.0, 0.5, "→  REPAIR", GREEN, GREEN, fontsize=10)
pill(ax, 7.4, pillD_y, 4.05, 0.5, "→  BLOCK", RED, RED, fontsize=10)
arrow(ax, (4.55, rowD2_y), (4.55, pillD_y + 0.5), lw=1.8)
arrow(ax, (9.4, rowD2_y), (9.4, pillD_y + 0.5), lw=1.8)

label(ax, 7.0, pillD_y - 0.4,
      "Mem and Hal receive the SAME mechanical policy here: dataflow safety is decided by syntax, not by provenance",
      fontsize=8.6, color=GRAY, style="italic")

# ================= Zone E: Delivery =================
zE_top = zD_y - 1.1
zE_h = 2.1
zE_y = zE_top - zE_h
zone(ax, 0.25, zE_y, W - 0.5, zE_h, "Delivery", fc=ZONE_GRAY, ec=ZONE_GRAY_EDGE, label_color=GRAY,
     icon=lambda a, x, y, s: icon_doc(a, x, y, s, color=GRAY))

dlw = 3.0
dgap = 0.32
dx0 = 0.6
dxs = [dx0 + i * (dlw + dgap) for i in range(4)]
d_items = [
    ("APPROVE\ndeliver unmodified (Echo)", GREEN),
    ("APPROVE\ndeliver unmodified (Ph)", GREEN),
    ("D4 gate PASS\ndeliver repaired (37.1% of Mem/Hal)", GREEN),
    ("delivery withheld\n(0% functional survival)", RED),
]
rowE_h = 0.9
rowE_top = zE_top - HEADER_PAD
rowE_y = rowE_top - rowE_h
for (txt, col), dxx in zip(d_items, dxs):
    box(ax, dxx, rowE_y, dlw, rowE_h, txt, fc="white", ec=col, fontsize=8.8)
    (icon_check if col == GREEN else icon_cross)(ax, dxx + dlw - 0.3, rowE_y + rowE_h - 0.18, 0.2, color=col)

dxs_c = [dx + dlw / 2 for dx in dxs]
arrow(ax, (echo_x, bend_y), (echo_x, zD_y - 0.25), lw=1.8, color=GRAY, ls=(0, (4, 3)))
arrow(ax, (ph_x, bend_y), (ph_x, zD_y - 0.25), lw=1.8, color=GRAY, ls=(0, (4, 3)))
arrow(ax, (echo_x, zD_y - 0.25), (dxs_c[0], rowE_top), lw=1.8, color=GRAY, ls=(0, (4, 3)), connectionstyle="arc3,rad=-0.15")
arrow(ax, (ph_x, zD_y - 0.25), (dxs_c[1], rowE_top), lw=1.8, color=GRAY, ls=(0, (4, 3)), connectionstyle="arc3,rad=0.15")
arrow(ax, (4.55, pillD_y), (dxs_c[2], rowE_top), lw=2.0)
arrow(ax, (9.4, pillD_y), (dxs_c[3], rowE_top), lw=2.0)

ax.set_ylim(0.0, H)
ax.set_xlim(0, W)
fig_caption(ax, 0.25, zE_y - 0.35, 2,
            "The SecureCodeGuard pipeline. Eq. (3) routes each candidate; Echo and Ph bypass the learned classifier entirely. "
            "Mem and Hal candidates both reach TPV, whose action depends on where the literal sits in the program, not on which "
            "of the two labels it received.", width_chars=122, fontsize=9.2)

save(fig, f"{REPO_ROOT}/diagrams/framework.png")
