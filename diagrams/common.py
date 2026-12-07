import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle, Arc, Polygon, Wedge
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe

# ---- Palette: pastel zone fills (reference-image style) + saturated accents ----
NAVY = "#1F3864"
INK = "#1A1A2E"
BLUE = "#4472C4"
LBLUE = "#D9E2F3"
ZONE_BLUE = "#DCEAF7"
ZONE_BLUE_EDGE = "#8FB8E0"
GREEN = "#2E7D32"
LGREEN = "#DCEFDC"
ZONE_GREEN = "#E1F3E1"
ZONE_GREEN_EDGE = "#8FCB8F"
RED = "#B3261E"
LRED = "#F8D7D5"
ZONE_RED = "#FBE3E1"
ZONE_RED_EDGE = "#E2A39D"
GRAY = "#595959"
LGRAY = "#EDEDED"
ZONE_GRAY = "#EFEFEF"
ZONE_GRAY_EDGE = "#C7C7C7"
AMBER = "#C77700"
LAMBER = "#FCEBD4"
ZONE_AMBER = "#FDF1DD"
ZONE_AMBER_EDGE = "#E8C185"
PURPLE = "#6A4C93"
ZONE_PURPLE = "#EDE5F5"
ZONE_PURPLE_EDGE = "#C3A6DE"
WHITE = "#FFFFFF"


def new_fig(w=12, h=8):
    fig, ax = plt.subplots(figsize=(w, h), dpi=300)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    ax.set_aspect("equal")
    return fig, ax


def zone(ax, x, y, w, h, label, fc=ZONE_BLUE, ec=ZONE_BLUE_EDGE, label_fc=None, fontsize=11.5,
         rounding=0.18, lw=1.8, label_color=None, icon=None):
    """Large pastel background region grouping several boxes, with a bold
    pill-shaped label tab at the top-left corner (reference-image style)."""
    patch = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.0,rounding_size={rounding}",
                            linewidth=lw, edgecolor=ec, facecolor=fc, zorder=0)
    ax.add_patch(patch)
    if label:
        lw_text = max(1.15, 0.105 * len(label) + (0.55 if icon else 0))
        tab = FancyBboxPatch((x + 0.18, y + h - 0.47), lw_text, 0.5,
                              boxstyle="round,pad=0.0,rounding_size=0.09",
                              linewidth=1.3, edgecolor=ec, facecolor=label_fc or WHITE, zorder=1)
        ax.add_patch(tab)
        if icon:
            icon(ax, x + 0.42, y + h - 0.22, 0.16)
            tx = x + 0.18 + 0.4 + 0.105 * len(label) / 2 + 0.22
        else:
            tx = x + 0.18 + lw_text / 2
        ax.text(tx, y + h - 0.22, label, ha="center", va="center", fontsize=fontsize,
                fontweight="bold", color=label_color or ec, zorder=2)
    return patch


def box(ax, x, y, w, h, text, fc=WHITE, ec=NAVY, fontsize=9.6, bold=False,
        text_color="#1a1a1a", rounding=0.07, lw=1.5, mono=False, va="center", ha="center",
        shadow=True, zorder=2):
    if shadow:
        sh = FancyBboxPatch((x + 0.045, y - 0.045), w, h,
                             boxstyle=f"round,pad=0.0,rounding_size={rounding}",
                             linewidth=0, facecolor="#00000018", zorder=zorder - 0.1)
        ax.add_patch(sh)
    patch = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.0,rounding_size={rounding}",
                            linewidth=lw, edgecolor=ec, facecolor=fc, zorder=zorder)
    ax.add_patch(patch)
    if ha == "left":
        tx = x + 0.18
    elif ha == "right":
        tx = x + w - 0.18
    else:
        tx = x + w / 2
    ax.text(tx, y + h / 2, text, ha=ha, va=va, fontsize=fontsize,
            fontweight="bold" if bold else "normal", color=text_color,
            family="monospace" if mono else "sans-serif", zorder=zorder + 1, wrap=True)
    return patch


def arrow(ax, p1, p2, color=INK, lw=2.0, style="-|>", mutation_scale=18,
          connectionstyle="arc3,rad=0.0", ls="-", zorder=3):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, color=color, lw=lw,
                         mutation_scale=mutation_scale, connectionstyle=connectionstyle,
                         zorder=zorder, linestyle=ls, capstyle="round", joinstyle="round")
    ax.add_patch(a)
    return a


def label(ax, x, y, text, fontsize=10, color="#1a1a1a", bold=False, ha="center", va="center",
          style="normal", zorder=4):
    ax.text(x, y, text, ha=ha, va=va, fontsize=fontsize,
            fontweight="bold" if bold else "normal", color=color, fontstyle=style, zorder=zorder)


def pill(ax, x, y, w, h, text, fc, ec, fontsize=8.6, text_color=WHITE, zorder=5):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=" + str(h / 2),
                        linewidth=0, facecolor=fc, edgecolor=ec, zorder=zorder)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize,
            fontweight="bold", color=text_color, zorder=zorder + 1)


def section_title(ax, x, y, text, fontsize=15):
    ax.text(x, y, text, ha="left", va="center", fontsize=fontsize, fontweight="bold", color=NAVY, zorder=10)


def fig_caption(ax, x, y, num, text, width_chars=118, fontsize=8.6):
    import textwrap
    wrapped = textwrap.fill(text, width_chars)
    ax.text(x, y, f"Fig. {num}.", ha="left", va="top", fontsize=fontsize, fontweight="bold", color=INK, zorder=10)
    # offset the body to start after the bold "Fig. N." tag on the same visual line block
    ax.text(x, y, " " * (len(f"Fig. {num}.") + 1) , ha="left", va="top", fontsize=fontsize, zorder=10)
    ax.text(x, y - 0.0, "", fontsize=1)
    lines = wrapped.split("\n")
    full = f"Fig. {num}.  " + text
    wrapped_full = textwrap.fill(full, width_chars)
    ax.text(x, y, wrapped_full, ha="left", va="top", fontsize=fontsize, color=INK, zorder=10,
            fontstyle="italic")


def save(fig, path):
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white", pad_inches=0.25)
    plt.close(fig)
    print("wrote", path)


# ---------------------------------------------------------------------------
# Simple vector icon kit (monochrome, size-parametrized), drawn with patches so
# rendering never depends on an emoji font being installed.
# ---------------------------------------------------------------------------

def icon_key(ax, x, y, s, color=AMBER, zorder=6):
    r = s * 0.42
    ax.add_patch(Circle((x - s * 0.35, y), r, facecolor="none", edgecolor=color, lw=s * 7, zorder=zorder))
    ax.add_patch(Rectangle((x - s * 0.05, y - s * 0.11), s * 0.95, s * 0.22, facecolor=color, edgecolor="none", zorder=zorder))
    ax.add_patch(Rectangle((x + s * 0.55, y - s * 0.32), s * 0.14, s * 0.22, facecolor=color, edgecolor="none", zorder=zorder))
    ax.add_patch(Rectangle((x + s * 0.80, y - s * 0.32), s * 0.14, s * 0.34, facecolor=color, edgecolor="none", zorder=zorder))


def icon_lock(ax, x, y, s, color=GRAY, zorder=6):
    ax.add_patch(FancyBboxPatch((x - s * 0.5, y - s * 0.55), s, s * 0.85,
                                 boxstyle="round,pad=0,rounding_size=0.08",
                                 facecolor=color, edgecolor="none", zorder=zorder))
    ax.add_patch(Arc((x, y + s * 0.18), s * 0.85, s * 0.95, theta1=0, theta2=180,
                      lw=s * 5.5, edgecolor=color, zorder=zorder))
    ax.add_patch(Circle((x, y - s * 0.12), s * 0.11, facecolor="white", edgecolor="none", zorder=zorder + 1))


def icon_doc(ax, x, y, s, color=BLUE, zorder=6):
    ax.add_patch(FancyBboxPatch((x - s * 0.42, y - s * 0.55), s * 0.84, s * 1.1,
                                 boxstyle="round,pad=0,rounding_size=0.05",
                                 facecolor="white", edgecolor=color, lw=s * 3.2, zorder=zorder))
    for i, dy in enumerate([0.28, 0.06, -0.16, -0.38]):
        wfrac = 0.62 if i != 3 else 0.4
        ax.add_patch(Rectangle((x - s * 0.26, y + s * dy), s * wfrac, s * 0.08,
                                facecolor=color, edgecolor="none", zorder=zorder))


def icon_cube(ax, x, y, s, color=PURPLE, zorder=6):
    top = Polygon([(x - s * 0.5, y + s * 0.15), (x, y + s * 0.5), (x + s * 0.5, y + s * 0.15), (x, y - s * 0.18)],
                  closed=True, facecolor=color, edgecolor="white", lw=s * 1.2, alpha=0.95, zorder=zorder)
    left = Polygon([(x - s * 0.5, y + s * 0.15), (x, y - s * 0.18), (x, y - s * 0.78), (x - s * 0.5, y - s * 0.45)],
                    closed=True, facecolor=color, edgecolor="white", lw=s * 1.2, alpha=0.7, zorder=zorder)
    right = Polygon([(x + s * 0.5, y + s * 0.15), (x, y - s * 0.18), (x, y - s * 0.78), (x + s * 0.5, y - s * 0.45)],
                     closed=True, facecolor=color, edgecolor="white", lw=s * 1.2, alpha=0.55, zorder=zorder)
    for p in (left, right, top):
        ax.add_patch(p)


def icon_chart(ax, x, y, s, color=GREEN, zorder=6):
    heights = [0.35, 0.65, 0.45, 0.85]
    n = len(heights)
    bw = s * 0.9 / n
    for i, hfrac in enumerate(heights):
        bx = x - s * 0.45 + i * bw
        bh = s * hfrac
        ax.add_patch(Rectangle((bx, y - s * 0.45), bw * 0.72, bh, facecolor=color,
                                edgecolor="none", zorder=zorder, alpha=0.55 + 0.15 * i))
    ax.plot([x - s * 0.5, x + s * 0.5], [y - s * 0.45, y - s * 0.45], color=color, lw=s * 3, zorder=zorder + 1)


def icon_check(ax, x, y, s, color=GREEN, zorder=6):
    ax.add_patch(Circle((x, y), s * 0.55, facecolor=color, edgecolor="none", alpha=0.18, zorder=zorder))
    ax.plot([x - s * 0.25, x - s * 0.05, x + s * 0.32], [y - s * 0.02, y - s * 0.22, y + s * 0.28],
            color=color, lw=s * 7, solid_capstyle="round", zorder=zorder + 1)


def icon_cross(ax, x, y, s, color=RED, zorder=6):
    ax.add_patch(Circle((x, y), s * 0.55, facecolor=color, edgecolor="none", alpha=0.18, zorder=zorder))
    ax.plot([x - s * 0.28, x + s * 0.28], [y - s * 0.28, y + s * 0.28], color=color, lw=s * 7,
            solid_capstyle="round", zorder=zorder + 1)
    ax.plot([x - s * 0.28, x + s * 0.28], [y + s * 0.28, y - s * 0.28], color=color, lw=s * 7,
            solid_capstyle="round", zorder=zorder + 1)


def icon_shield(ax, x, y, s, color=NAVY, zorder=6):
    pts = [(x, y + s * 0.6), (x + s * 0.45, y + s * 0.38), (x + s * 0.45, y - s * 0.12),
           (x, y - s * 0.62), (x - s * 0.45, y - s * 0.12), (x - s * 0.45, y + s * 0.38)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="white", lw=s * 1.0, zorder=zorder))


def icon_robot(ax, x, y, s, color=GRAY, zorder=6):
    ax.add_patch(FancyBboxPatch((x - s * 0.42, y - s * 0.35), s * 0.84, s * 0.7,
                                 boxstyle="round,pad=0,rounding_size=0.12",
                                 facecolor=color, edgecolor="none", zorder=zorder))
    ax.add_patch(Circle((x - s * 0.16, y + s * 0.02), s * 0.09, facecolor="white", zorder=zorder + 1))
    ax.add_patch(Circle((x + s * 0.16, y + s * 0.02), s * 0.09, facecolor="white", zorder=zorder + 1))
    ax.plot([x, x], [y + s * 0.35, y + s * 0.52], color=color, lw=s * 2.4, zorder=zorder)
    ax.add_patch(Circle((x, y + s * 0.56), s * 0.07, facecolor=color, zorder=zorder))


def icon_cloud(ax, x, y, s, color=BLUE, zorder=6):
    for dx, dy, r in [(-0.28, -0.02, 0.28), (0.0, 0.12, 0.34), (0.3, -0.02, 0.26), (0.0, -0.12, 0.3)]:
        ax.add_patch(Circle((x + s * dx, y + s * dy), s * r, facecolor=color, edgecolor="none",
                             alpha=0.9, zorder=zorder))


def icon_terminal(ax, x, y, s, color=NAVY, zorder=6):
    ax.add_patch(FancyBboxPatch((x - s * 0.5, y - s * 0.38), s, s * 0.76,
                                 boxstyle="round,pad=0,rounding_size=0.06",
                                 facecolor=color, edgecolor="none", zorder=zorder))
    ax.plot([x - s * 0.3, x - s * 0.08], [y + s * 0.08, y - s * 0.02], color="white", lw=s * 2.2, zorder=zorder + 1)
    ax.plot([x - s * 0.3, x - s * 0.08], [y - s * 0.12, y - s * 0.02], color="white", lw=s * 2.2, zorder=zorder + 1)
