"""교착 보고서 그림 — `uv run --with matplotlib python make_figures.py <결과 폴더>` (결과 폴더 = AI 저장소 tools/loadtest/results/be-real-20261014)."""
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt

R = Path(sys.argv[1])
HERE = Path(__file__).parent
OUT = HERE / "assets"
OUT.mkdir(exist_ok=True)
INK, TEAL, RED, GRAY, LIGHT = "#111111", "#007D77", "#C0392B", "#8A8A8A", "#D5D5D5"
plt.rcParams.update({"font.family": "Apple SD Gothic Neo", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK, "text.color": INK, "legend.frameon": False, "legend.fontsize": 8.5, "axes.unicode_minus": False})

A76 = re.compile(r"^(\S+ \S+) INFO profiling\.intake: 7\.6 접수 recipient=(\d+)")
ACB = re.compile(r"^(\S+ \S+) INFO profiling\.intake: 7\.7 콜백 결과 recipient=(\d+) source_version=\d+ 시도 (\d)/3 → (\w+)")
B77 = re.compile(r"^(\S+) \w+ .*RequestLoggingFilter - HTTP request \w+\. method=POST, "
                 r"path=/api/internal/v1/recipients/\{recipientUserId\}/profile, status=(\d+), durationMs=(\d+)")
rows = json.load(open(HERE / "교착_건별.json"))["rows"]


def ta(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S,%f").timestamp()


def load(run):
    t76 = sorted(ta(m.group(1)) for line in open(R / f"{run}.app.log", errors="replace") if (m := A76.match(line)))
    cbs = [(ta(m.group(1)), int(m.group(2)), m.group(4)) for line in open(R / f"{run}.app.log", errors="replace")
           if (m := ACB.match(line))]
    reqs = []
    for line in open(R / f"{run}.be.log", errors="replace"):
        if m := B77.match(line):
            end = datetime.fromisoformat(m.group(1)).timestamp()
            dur = int(m.group(3)) / 1000
            rec = min(cbs, key=lambda c: abs(c[0] - end))
            reqs.append(dict(start=end - dur, end=end, status=int(m.group(2)), rec=rec[1] if abs(rec[0] - end) < 0.05 else None))
    meta = json.load(open(R / f"{run}.json"))
    t0w = datetime.fromisoformat(meta["meta"]["t0_wall"]).timestamp()
    probes = [(t0w + p["t"], p["running"], p["queued"]) for p in meta["samples"]["probes"]]
    dl = []
    for r in rows:
        if r["run"] == run:
            dl.append(dict(r, t=datetime.strptime("2026-10-14 " + r["dl_time"], "%Y-%m-%d %H:%M:%S.%f").timestamp()))
    return t76, reqs, probes, dl


def timeline(run, slots, fname):
    t76, reqs, probes, dl = load(run)
    t0 = t76[0]
    m = lambda t: (t - t0) / 60  # noqa: E731
    fig, ax = plt.subplots(4, 1, figsize=(10, 8.2), sharex=True, gridspec_kw={"hspace": 0.35})
    c76 = Counter(int(t - t0) for t in t76)
    ax[0].bar([s / 60 for s in c76], list(c76.values()), width=1 / 60, color=TEAL)
    ax[0].set_ylabel("건/초")
    ax[0].set_title("AI 가 받은 분석 요청(7.6) — 초당", loc="left", fontsize=10)
    ax[1].plot([m(t) for t, _, _ in probes], [q for _, _, q in probes], color=GRAY, lw=1, label="대기열")
    ax[1].plot([m(t) for t, _, _ in probes], [r for _, r, _ in probes], color=TEAL, lw=1.2, label=f"분석 중(AI 슬롯 수 {slots})")
    ax[1].set_ylabel("건")
    ax[1].legend(loc="lower right", bbox_to_anchor=(1, 1.0), ncol=2)
    ax[1].set_title("AI 대기열 · 분석 중", loc="left", fontsize=10)
    c77 = Counter(int(r["start"] - t0) for r in reqs)
    ax[2].bar([s / 60 for s in c77], list(c77.values()), width=1 / 60, color=TEAL)
    ax[2].set_ylabel("건/초")
    ax[2].set_title("BE 가 받은 결과 전달(7.7) — 초당", loc="left", fontsize=10)
    grid = [t0 + i * 0.01 for i in range(int((max(r["end"] for r in reqs) - t0) / 0.01) + 1)]
    starts = sorted(r["start"] for r in reqs)
    ends = sorted(r["end"] for r in reqs)
    inflight, i, j, cur = [], 0, 0, 0
    for g in grid:
        while i < len(starts) and starts[i] <= g:
            i += 1
        while j < len(ends) and ends[j] <= g:
            j += 1
        inflight.append(i - j)
    per_s = {}
    for g, v in zip(grid, inflight):
        k = int(g - t0)
        per_s[k] = max(per_s.get(k, 0), v)
    ax[3].bar([k / 60 for k in per_s], list(per_s.values()), width=1 / 60, color=GRAY)
    ax[3].set_ylabel("건")
    ax[3].set_yticks(range(0, max(per_s.values()) + 1))
    ax[3].set_title("BE 안에서 동시에 처리 중이던 결과 전달 · 저장 교착", loc="left", fontsize=10)
    prev, lift = None, 0
    for d in dl:
        for a in ax[2:]:
            a.axvline(m(d["t"]), color=RED, lw=1, ls="--")
        ax[3].plot(m(d["t"]), d["inflight"], "v", color=RED, ms=8)
        close = prev is not None and m(d["t"]) - prev < 0.3  # 가까운 표시는 번호를 위로 한 줄 올림
        lift = lift + 1 if close else 0
        ax[3].annotate(f"#{d['no']}", (m(d["t"]), d["inflight"]), xytext=(0, 9 + 11 * lift),
                       textcoords="offset points", ha="center", fontsize=8, color=RED,
                       bbox=dict(fc="white", ec="none", pad=0.6))
        prev = m(d["t"])
    ax[3].plot([], [], "v", color=RED, label=f"저장 교착 시각 — {len(dl)}건(#번호 = 교착 로그 분석 §3 표)")
    ax[3].set_ylim(0, max(per_s.values()) + 1.8)
    ax[3].legend(loc="lower right", bbox_to_anchor=(1, 1.0))
    ax[3].set_xlabel("첫 분석 요청(7.6) 뒤(분)")
    fig.suptitle(f"{run} · AI 슬롯 수 {slots}", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.savefig(OUT / fname, dpi=150, bbox_inches="tight")
    plt.close(fig)


def zoom(run, no, fname):
    t76, reqs, probes, dl = load(run)
    d = next(x for x in dl if x["no"] == no)
    w = 0.06
    near = sorted([r for r in reqs if r["end"] > d["t"] - w and r["start"] < d["t"] + w], key=lambda r: r["start"])
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(near) + 1.3))
    for k, r in enumerate(near):
        col = RED if r["rec"] == d["victim"] else TEAL if r["rec"] == d["partner"] else LIGHT
        ax.barh(k, (r["end"] - r["start"]) * 1000, left=(r["start"] - d["t"]) * 1000, color=col, height=0.6)
        tag = " 되돌려짐(500)" if col == RED else " 상대(200)" if col == TEAL else ""
        ax.text((r["end"] - d["t"]) * 1000 + 2, k, f"{r['rec']}{tag}", va="center", fontsize=8.5)
    ax.axvline(0, color=RED, lw=1, ls="--")
    ax.set_yticks([])
    ax.invert_yaxis()
    ax.set_xlim(-w * 1000, w * 1000 + 45)
    ax.set_xlabel("교착 시각 기준(ms)")
    ax.spines["left"].set_visible(False)
    ax.set_title(f"{run} 교착 {no} — BE 결과 저장(7.7) 처리 구간", loc="left", fontsize=11, fontweight="bold")
    fig.savefig(OUT / fname, dpi=150, bbox_inches="tight")
    plt.close(fig)


def overlap(fname):
    data = {"I-s8": (45, 7), "I-s4": (25, 4)}
    fig, ax = plt.subplots(figsize=(6, 3.4))
    xs = range(len(data))
    ax.bar([x - 0.18 for x in xs], [v[0] for v in data.values()], width=0.36, color=GRAY, label="BE 에서 동시에 처리된 결과 저장 쌍")
    ax.bar([x + 0.18 for x in xs], [v[1] for v in data.values()], width=0.36, color=RED, label="교착")
    for x, (p, dd) in zip(xs, data.values()):
        ax.text(x - 0.18, p + 0.8, str(p), ha="center")
        ax.text(x + 0.18, dd + 0.8, f"{dd} ({dd / p:.0%})", ha="center", color=RED)
    ax.set_xticks(list(xs), list(data))
    ax.set_ylabel("건")
    ax.legend(loc="upper right")
    ax.set_title("겹친 쌍과 교착", loc="left", fontsize=11, fontweight="bold")
    fig.savefig(OUT / fname, dpi=150, bbox_inches="tight")
    plt.close(fig)


def rps(fname):
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
    for ax, run in zip(axs, ["I-s8", "I-s4"]):
        t76, reqs, probes, dl = load(run)
        c = Counter(int(r["start"]) for r in reqs)
        h = Counter(c.values())
        ax.bar(list(h), list(h.values()), color=LIGHT, width=0.8, label="그만큼 받은 초의 수")
        for d in dl:
            v = sum(1 for r in reqs if d["t"] - 1 < r["start"] <= d["t"])
            ax.plot(v, h.get(v, 0) + 1.5, "v", color=RED, ms=8)
        ax.plot([], [], "v", color=RED, label="교착 직전 1초에 받은 수")
        ax.set_xlabel("BE 가 받은 결과 전달(7.7) — 1초 칸")
        ax.set_title(run, loc="left", fontsize=11, fontweight="bold")
        ax.legend(loc="upper right")
    axs[0].set_ylabel("초 수")
    fig.savefig(OUT / fname, dpi=150, bbox_inches="tight")
    plt.close(fig)


timeline("I-s8", 8, "01_시간축_I-s8.png")
timeline("I-s4", 4, "02_시간축_I-s4.png")
zoom("I-s4", 4, "03_교착_확대_I-s4_4.png")
zoom("I-s8", 7, "04_교착_확대_I-s8_7.png")
overlap("05_겹친_쌍과_교착.png")
rps("06_RPS_분포와_교착.png")
print("ok", sorted(p.name for p in OUT.iterdir()))
