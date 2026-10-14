"""교착 설명서 그림 — 대화에서 쓴 그림(인덱스 틈 교착 · 단계 6장)을 같은 배치 · 색으로 SVG + PNG 로 만든다.

    uv run --no-project --with cairosvg python make_explainer_figures.py
"""
from pathlib import Path

import cairosvg

OUT = Path(__file__).parent / "assets" / "설명서"
OUT.mkdir(parents=True, exist_ok=True)
FONT = "Apple SD Gothic Neo, Noto Sans KR, sans-serif"
RAMP = {  # fill · stroke · 제목 · 부제
    "gray": ("#F1EFE8", "#5F5E5A", "#2C2C2A", "#5F5E5A"),
    "teal": ("#E1F5EE", "#0F6E56", "#085041", "#0F6E56"),
    "coral": ("#FAECE7", "#993C1D", "#712B13", "#993C1D"),
}
INK, MUTED, LINE = "#2C2C2A", "#5F5E5A", "#73726C"
HEAD = (f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" '
        f'orient="auto-start-reverse"><path d="M2 1L8 5L2 9" fill="none" stroke="{LINE}" stroke-width="1.5" '
        f'stroke-linecap="round" stroke-linejoin="round"/></marker></defs>')


def svg(h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="{h * 2}" viewBox="0 0 680 {h}" '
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


def save(name, content):
    (OUT / f"{name}.svg").write_text(content)
    cairosvg.svg2png(bytestring=content.encode(), write_to=str(OUT / f"{name}.png"))


# 그림 2 — 추천 테이블 인덱스 맨 끝 틈에서 난 교착(실제 기록 I-s4 4)
b = text(40, 36, "추천 테이블 유일 인덱스 — 수신자 번호 순으로 정렬 →")
b += box(40, 56, 130, 56, "gray", "9707001", "추천 30행", rx=4)
b += box(180, 56, 90, 56, "gray", "…", rx=4)
b += box(280, 56, 130, 56, "gray", "기존 마지막", "추천 30행", rx=4)
b += dashed(420, 56, 220, 56)
b += text(530, 80, "틈 (마지막 키 ~ 끝)", 14, INK, "middle", "600")
b += text(530, 100, "두 새 사용자가 들어갈 범위", 12, MUTED, "middle")
b += arrow(365, 198, 468, 116) + arrow(555, 198, 555, 116)
for y, a_t, a_s, b_t, b_s in [(200, "저장 9707979", "① 지우기 → 틈에 gap 잠금", "저장 9707977", "① 같은 틈에 gap 잠금"),
                              (280, "② 30개 넣기", "9707977 잠금 대기", "② 30개 넣기", "9707979 잠금 대기"),
                              (360, "③ 잠금 얻음", "저장 완료 (200)", "③ MySQL 이 취소", "500 → 0.5초 뒤 재전송")]:
    b += box(280, y, 170, 56, "teal", a_t, a_s) + box(470, y, 170, 56, "coral", b_t, b_s)
for y in (256, 336):
    b += arrow(365, y, 365, y + 22) + arrow(555, y, 555, y + 22)
b += box(40, 200, 200, 56, "gray", "gap 잠금끼리", "서로 안 막음 → 둘 다 성공")
b += box(40, 280, 200, 56, "gray", "넣기 vs gap 잠금", "충돌 → 서로 기다림")
b += box(40, 360, 200, 56, "gray", "교착 감지", "한쪽 트랜잭션 되돌림")
save("02_인덱스_틈_교착", svg(440, b))

# 그림 3 — 단계 0~5(대화의 단계 그림을 한 장씩)
STEPS = [
    ("0. 인덱스(책장)", []),
    ("1. A 지우기 → 틈에 gap 잠금", ["la"]),
    ("2. B 지우기 → 같은 틈에 gap 잠금(함께 가능)", ["la", "lb"]),
    ("3. A 넣기(43) → B 의 잠금 때문에 대기", ["la", "lb", "k43", "wa"]),
    ("4. B 넣기(41) → A 의 잠금 때문에 대기 = 순환", ["la", "lb", "k41", "k43", "wa", "wb"]),
    ("5. MySQL 이 B 를 되돌림 → A 가 넣고 끝남", ["la", "k43", "dl"]),
]
for n, (title, on) in enumerate(STEPS):
    b = text(40, 22, title, 14, INK, "start", "600")
    b += box(40, 60, 70, 44, "gray", "10", rx=4) + box(170, 60, 70, 44, "gray", "20", rx=4)
    b += box(300, 60, 70, 44, "gray", "30", rx=4) + box(570, 60, 70, 44, "gray", "끝", rx=4)
    b += text(140, 48, "틈", anchor="middle") + text(270, 48, "틈", anchor="middle")
    b += text(470, 48, "틈 — 30 보다 큰 값", anchor="middle")
    b += dashed(384, 56, 172, 52)
    if "k43" in on:
        b += box(478, 68, 62, 28, "teal", "43 ?", rx=4)
    if "k41" in on:
        b += box(402, 68, 62, 28, "coral", "41 ?", rx=4)
    if "la" in on:
        b += box(384, 130, 172, 30, "teal", "A: 이 틈 꽂지 마", rx=4)
    if "lb" in on:
        b += box(384, 170, 172, 30, "coral", "B: 이 틈 꽂지 마", rx=4)
    if "wa" in on:
        b += text(40, 150, "A 넣기(43) → B 의 표시 때문에 대기")
    if "wb" in on:
        b += text(40, 190, "B 넣기(41) → A 의 표시 때문에 대기")
    if "dl" in on:
        b += text(40, 230, "서로 기다림 = 교착 → MySQL 이 B 를 되돌림", 14, INK, "start", "600")
    save(f"03_단계_{n}", svg(250, b))
# 그림 4 — 틈 합치기: 20 이 지워지면 A 의 틈과 B 의 틈이 하나가 된다
b = text(40, 22, "20 이 지워지기 전", 14, INK, "start", "600")
b += box(40, 40, 70, 44, "gray", "10", rx=4) + box(310, 40, 70, 44, "gray", "20", rx=4) + box(570, 40, 70, 44, "gray", "30", rx=4)
b += dashed(124, 36, 172, 52) + dashed(394, 36, 162, 52)
b += box(124, 100, 172, 30, "teal", "A: 10~20 틈 gap 잠금", rx=4)
b += box(394, 100, 162, 30, "coral", "B: 20~30 틈 gap 잠금", rx=4)
b += arrow(340, 150, 340, 182)
b += text(40, 206, "20 이 지워지고 정리(purge)된 뒤", 14, INK, "start", "600")
b += box(40, 224, 70, 44, "gray", "10", rx=4) + box(570, 224, 70, 44, "gray", "30", rx=4)
b += dashed(124, 220, 432, 52)
b += text(340, 250, "틈 하나 — 10~30", 12, MUTED, "middle")
b += box(124, 284, 205, 30, "teal", "A: gap 잠금", rx=4)
b += box(351, 284, 205, 30, "coral", "B: gap 잠금", rx=4)
b += text(40, 344, "같은 틈에 두 잠금이 저절로 함께 놓인다 → gap 잠금끼리 충돌한다면 이 상태가 불가능", 12, MUTED)
save("04_틈_합치기", svg(364, b))
print(sorted(p.name for p in OUT.iterdir()))
