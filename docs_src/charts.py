import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
BLUE, ORANGE, GREYC = "#2F5BD8", "#D9822B", "#8A93A6"


def cov_vs_score():
    labels = ["Sample project\nweak tests", "Sample project\nimproved tests", "Tool scoring.py\nfirst tests", "Tool scoring.py\nstronger tests"]
    cov = [BEFORE["summary"]["coverage_percent"], AFTER["summary"]["coverage_percent"], SELF_B["summary"]["coverage_percent"], SELF_A["summary"]["coverage_percent"]]
    sc = [x["summary"]["overall"]["score"] for x in (BEFORE, AFTER, SELF_B, SELF_A)]
    fig, ax = plt.subplots(figsize=(8, 4))
    x = range(4); w = 0.36
    b1 = ax.bar([i - w / 2 for i in x], cov, w, label="Line + branch coverage", color=GREYC)
    b2 = ax.bar([i + w / 2 for i in x], sc, w, label="Mutation score", color=BLUE)
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"{b.get_height():.1f}", ha="center", fontsize=9)
    ax.set_xticks(list(x)); ax.set_xticklabels(labels); ax.set_ylim(0, 112); ax.set_ylabel("percent")
    ax.legend(frameon=False, loc="upper left", ncol=2)
    fig.tight_layout(); fig.savefig(SCR / "chart_cov_vs_score.png", dpi=200); plt.close(fig)


def by_operator():
    ops = ["AOR", "ROR", "LOR", "CNO", "RVR", "CRP"]
    b = [BEFORE["summary"]["by_operator"][o]["score"] for o in ops]
    a = [AFTER["summary"]["by_operator"][o]["score"] for o in ops]
    fig, ax = plt.subplots(figsize=(8, 3.8)); w = 0.36; x = range(len(ops))
    r1 = ax.bar([i - w / 2 for i in x], b, w, label="Weak tests (20 tests)", color=ORANGE)
    r2 = ax.bar([i + w / 2 for i in x], a, w, label="Improved tests (56 tests)", color=BLUE)
    for bars in (r1, r2):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 1.5, f"{r.get_height():.0f}", ha="center", fontsize=9)
    ax.set_xticks(list(x)); ax.set_xticklabels(ops); ax.set_ylim(0, 115); ax.set_ylabel("mutation score (%)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    fig.tight_layout(); fig.savefig(SCR / "chart_by_operator.png", dpi=200); plt.close(fig)


def defects_chart():
    sev = ["Critical", "High", "Medium", "Low"]
    cnt = [sum(1 for d in DEFECTS if d["sev"] == s and d["id"] != "DEF-07") for s in sev]
    fig, ax = plt.subplots(figsize=(5.2, 3))
    bars = ax.bar(sev, cnt, color=[ "#9B2C2C", "#C23B3B", "#D9822B", "#8A93A6"])
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.08, str(int(b.get_height())), ha="center")
    ax.set_ylabel("product defects"); ax.set_ylim(0, max(cnt) + 1)
    fig.tight_layout(); fig.savefig(SCR / "chart_defects.png", dpi=200); plt.close(fig)


cov_vs_score(); by_operator(); defects_chart()
