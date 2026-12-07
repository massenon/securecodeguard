"""Okabe-Ito colorblind-safe palette, shared by all Fig 5-10 data plots
(Fig 1-4 architecture diagrams keep their own common.py palette)."""

BLACK = "#000000"
ORANGE = "#E69F00"
SKY = "#56B4E9"
GREEN = "#009E73"
YELLOW = "#F0E442"
BLUE = "#0072B2"
VERMILLION = "#D55E00"
PURPLE = "#CC79A7"
GRAY = "#7F7F7F"

SERIES = [BLUE, VERMILLION, GREEN, ORANGE, PURPLE, SKY, YELLOW, GRAY]

RC = {
    "font.size": 10.5,
    "font.family": "sans-serif",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 11,
    "axes.labelsize": 10.5,
    "legend.fontsize": 9,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
}
