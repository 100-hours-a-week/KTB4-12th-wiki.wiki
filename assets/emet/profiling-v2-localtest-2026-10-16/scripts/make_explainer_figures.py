"""처음 저장 교착 설명서 그림 — 10-14 교착 설명서 그림과 같은 배치 · 색. SVG 를 만들고 Chrome 으로 PNG 를 찍는다.

    python3 make_explainer_figures.py
"""
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "explainer"
OUT.mkdir(parents=True, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT = "Apple SD Gothic Neo, Noto Sans KR, sans-serif"
RAMP = {  # fill · stroke · 제목 · 부제
    "gray": ("#F1EFE8", "#5F5E5A", "#2C2C2A", "#5F5E5A"),
    "teal": ("#E1F5EE", "#0F6E56", "#085041", "#0F6E56"),
    "coral": ("#FAECE7", "#993C1D", "#712B13", "#993C1D"),
    "blue": ("#E6F1FB", "#185FA5", "#0C447C", "#185FA5"),
    "amber": ("#FAEEDA", "#854F0B", "#633806", "#854F0B"),
}
INK, MUTED, LINE = "#2C2C2A", "#5F5E5A", "#73726C"
HEAD = (f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" '
        f'orient="auto-start-reverse"><path d="M2 1L8 5L2 9" fill="none" stroke="{LINE}" stroke-width="1.5" '
        f'stroke-linecap="round" stroke-linejoin="round"/></marker></defs>')


def svg(h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="{h}" viewBox="0 0 680 {h}" '
            f'font-family="{FONT}">{HEAD}<rect width="680" height="{h}" fill="#FFFFFF"/>{body}</svg>')


def box(x, y, w, h, ramp, title, sub=None, rx=8):
    f, s, t, st = RAMP[ramp]
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" stroke="{s}" stroke-width="0.8"/>'
    cx = x + w / 2
    if sub:
        out += (f'<text x="{cx}" y="{y + 20}" text-anchor="middle" dominant-baseline="central" font-size="14" '
                f'font-weight="600" fill="{t}">{title}</text>'
                f'<text x="{cx}" y="{y + 40}" text-anchor="middle" dominant-baseline="central" font-size="12" '
                f'fill="{st}">{sub}</text>')
    else:
        out += (f'<text x="{cx}" y="{y + h / 2}" text-anchor="middle" dominant-baseline="central" font-size="14" '
                f'font-weight="600" fill="{t}">{title}</text>')
    return out


def text(x, y, s, size=12, color=MUTED, anchor="start", weight="400"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}">{s}</text>')


def arrow(x1, y1, x2, y2):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.5" '
            f'marker-end="url(#arrow)"/>')


def dashed(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="{LINE}" stroke-width="1" '
            f'stroke-dasharray="5 4"/>')


def save(name, content, h):
    (OUT / f"{name}.svg").write_text(content, encoding="utf-8")
    html = OUT / f"_{name}.html"
    html.write_text(f'<!doctype html><meta charset="utf-8"><body style="margin:0">{content}</body>', encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    f"--window-size=680,{h}", f"--screenshot={OUT / (name + '.png')}", f"file://{html}"],
                   check=True, capture_output=True)
    html.unlink()


def shelf(y=60, last_gap_label="틈 — 30 보다 큰 번호(새 가입자 자리)"):
    """책장: 10 · 20 · 30 · 맨 끝 틈(점선) · 끝."""
    b = box(40, y, 70, 44, "gray", "10", rx=4) + box(170, y, 70, 44, "gray", "20", rx=4)
    b += box(300, y, 70, 44, "gray", "30", rx=4) + box(570, y, 70, 44, "gray", "끝", rx=4)
    b += text(140, y - 12, "틈", anchor="middle") + text(270, y - 12, "틈", anchor="middle")
    b += text(470, y - 12, last_gap_label, anchor="middle")
    b += dashed(384, y - 4, 172, 52)
    return b


# 그림 1 — 프로필 표 인덱스 = 책장
b = text(40, 22, "프로필 표의 받는 사람 번호 인덱스 — 번호순 책장", 14, INK, "start", "600")
b += shelf(70)
b += box(402, 78, 62, 28, "teal", "41 ?", rx=4) + box(478, 78, 62, 28, "coral", "42 ?", rx=4)
b += text(40, 150, "10 · 20 · 30 = 이미 무언가를 저장해서 프로필 행이 있는 사람")
b += text(40, 172, "41 · 42 = 방금 가입해 아직 프로필 행이 없는 사람 — 둘 다 맨 끝 틈 하나에 들어갈 참")
save("01_bookshelf", svg(196, b), 196)

# 그림 2 — 처음 저장 한 번 = 트랜잭션 하나, 세 단계
b = text(40, 22, "처음 저장 한 번 = 트랜잭션 하나", 14, INK, "start", "600")
b += box(40, 44, 190, 56, "gray", "① 사용자 행 잠금", "users … for update")
b += box(245, 44, 190, 56, "coral", "② 프로필 잠그며 읽기", "없음 → 틈에 gap 잠금")
b += box(450, 44, 190, 56, "teal", "③ 프로필 행 넣기", "넣기 잠금 → insert")
b += arrow(232, 72, 243, 72) + arrow(437, 72, 448, 72)
b += text(340, 124, "원인 = ② · 오류가 드러나는 곳 = ③", 12, MUTED, "middle")
save("02_three_steps", svg(140, b), 140)

# 그림 3 — 단계 0~5
STEPS = [
    ("0. 책장 — 41(A) · 42(B) 는 아직 없다", []),
    ("1. A 잠그며 읽기(41 없음) → 맨 끝 틈에 gap 잠금", ["la"]),
    ("2. B 잠그며 읽기(42 없음) → 같은 틈에 gap 잠금(함께 가능)", ["la", "lb"]),
    ("3. A 넣기(41) → B 의 표시 때문에 대기", ["la", "lb", "k41", "wa"]),
    ("4. B 넣기(42) → A 의 표시 때문에 대기 = 순환", ["la", "lb", "k41", "k42", "wa", "wb"]),
    ("5. MySQL 이 B 를 되돌림 → A 만 저장", ["la", "k41", "dl"]),
]
for n, (title, on) in enumerate(STEPS):
    b = text(40, 22, title, 14, INK, "start", "600")
    b += shelf(60, "틈 — 30 보다 큰 번호")
    if "k41" in on:
        b += box(402, 68, 62, 28, "teal", "41 ?", rx=4)
    if "k42" in on:
        b += box(478, 68, 62, 28, "coral", "42 ?", rx=4)
    if "la" in on:
        b += box(384, 130, 172, 30, "teal", "A: 이 틈 꽂지 마", rx=4)
    if "lb" in on:
        b += box(384, 170, 172, 30, "coral", "B: 이 틈 꽂지 마", rx=4)
    if "wa" in on:
        b += text(40, 150, "A 넣기(41) → B 의 표시 때문에 대기")
    if "wb" in on:
        b += text(40, 190, "B 넣기(42) → A 의 표시 때문에 대기")
    if "dl" in on:
        b += text(40, 230, "A = 저장(200) · B = 되돌림(500), 저장이 사라짐", 14, INK, "start", "600")
    save(f"03_step_{n}", svg(250, b), 250)

# 그림 4 — 같은 사람의 두 요청은 사용자 행 잠금에서 줄을 선다
b = text(40, 22, "같은 사람(41)의 두 요청 — ① 에서 줄을 선다", 14, INK, "start", "600")
b += text(365, 50, "요청 1", 12, MUTED, "middle") + text(555, 50, "요청 2", 12, MUTED, "middle")
ROWS = [(60, ("① 사용자 41 잠금", "잡음"), ("① 사용자 41 잠금", "요청 1 을 기다림")),
        (140, ("② ③ 프로필 41 만들기", "커밋 → 잠금 풀림"), ("(계속 기다림)", None)),
        (220, ("끝", "200"), ("② 프로필 41 있음", "그 행만 잠금 → 고치기"))]
for y, (at, asub), (bt, bsub) in ROWS:
    b += box(280, y, 170, 56, "teal", at, asub) + box(470, y, 170, 56, "blue", bt, bsub)
for y in (116, 196):
    b += arrow(365, y, 365, y + 22) + arrow(555, y, 555, y + 22)
b += box(40, 60, 200, 56, "gray", "사용자 행 X 잠금", "같은 행 → 한 명씩")
b += box(40, 220, 200, 56, "gray", "두 번째는 넣지 않음", "틈을 잠글 일이 없다")
save("04_same_user", svg(300, b), 300)

# 그림 5 — 사이에 다른 사람의 행이 있으면 틈이 나뉜다
b = text(40, 22, "사이에 이미 저장한 사람(30)이 있으면 — 틈이 둘로 나뉜다", 14, INK, "start", "600")
b += box(40, 60, 70, 44, "gray", "10", rx=4) + box(300, 60, 70, 44, "gray", "30", rx=4) + box(570, 60, 70, 44, "gray", "끝", rx=4)
b += dashed(124, 56, 162, 52) + dashed(384, 56, 172, 52)
b += text(205, 48, "틈 1", anchor="middle") + text(470, 48, "틈 2", anchor="middle")
b += box(174, 68, 62, 28, "teal", "25 ?", rx=4) + box(439, 68, 62, 28, "coral", "35 ?", rx=4)
b += box(124, 130, 162, 30, "teal", "A: 틈 1 꽂지 마", rx=4)
b += box(384, 130, 172, 30, "coral", "B: 틈 2 꽂지 마", rx=4)
b += text(40, 190, "A 는 틈 1 에, B 는 틈 2 에 넣는다 → 막는 표시가 없다 → 둘 다 저장", 14, INK, "start", "600")
save("05_split_gap", svg(210, b), 210)

# 그림 6 — 4명이 같은 틈에 몰리면 한 명만 남을 때까지 되돌린다
b = text(40, 22, "처음인 4명이 같은 순간에 — 한 명만 남을 때까지 되돌린다", 14, INK, "start", "600")
ROUNDS = [("모두 같은 틈에 표시 → 모두 넣기 대기", "ABCD", ""),
          ("순환 → MySQL 이 한 명 되돌림", "ABC", "D"),
          ("남은 3명도 서로 대기 → 또 한 명", "AB", "CD"),
          ("남은 2명도 서로 대기 → 또 한 명", "A", "BCD"),
          ("막는 표시 없음 → 넣기 성공", "A", "BCD")]
for i, (label, alive, gone) in enumerate(ROUNDS):
    y = 44 + i * 50
    b += text(40, y + 22, f"{i + 1}. {label}", 12, INK)
    for j, who in enumerate("ABCD"):
        x = 384 + j * 64
        if who in alive:
            ramp = "teal" if (i == 4) else "amber"
            b += box(x, y, 56, 32, ramp, who, rx=4)
        else:
            b += box(x, y, 56, 32, "coral", f"{who} 500", rx=4)
b += text(40, 310, "4명 중 3명 실패 = k명이면 k−1명 실패", 14, INK, "start", "600")
save("06_k_minus_1", svg(330, b), 330)

# 그림 7 — 10-14 와 10-16: 같은 원리, 다른 자리
b = text(40, 22, "같은 원리(맨 끝 틈 gap 잠금 + 넣기), 다른 자리", 14, INK, "start", "600")
b += box(40, 44, 290, 30, "gray", "10-14 결과 저장 교착", rx=4)
b += box(350, 44, 290, 30, "gray", "10-16 처음 저장 교착", rx=4)
b += box(40, 86, 290, 56, "blue", "추천 표", "AI 가 보낸 추천 30개 저장")
b += box(350, 86, 290, 56, "blue", "프로필 표", "사용자의 첫 저장")
b += box(40, 154, 290, 56, "coral", "지울 것 없는 delete", "→ 맨 끝 틈에 gap 잠금")
b += box(350, 154, 290, 56, "coral", "없는 행 select … for update", "→ 맨 끝 틈에 gap 잠금")
b += box(40, 222, 290, 56, "teal", "진 쪽: AI 가 다시 보냄", "→ 모두 저장 · 해결(#367)")
b += box(350, 222, 290, 56, "coral", "진 쪽: 재시도 없음", "→ 저장이 사라짐 · 미해결")
for x in (185, 495):
    b += arrow(x, 142, x, 152) + arrow(x, 210, x, 220)
save("07_compare_1014", svg(296, b), 296)

print(sorted(p.name for p in OUT.iterdir() if p.suffix == ".png"))
