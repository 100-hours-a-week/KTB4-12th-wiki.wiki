"""교착 해결 대안 문서 그림 — 설명서 그림과 같은 색 · 글꼴로 SVG + PNG.

    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib uv run --no-project --with cairosvg python make_alternative_figures.py
"""
from pathlib import Path

import cairosvg

OUT = Path(__file__).parent / "assets" / "대안"
OUT.mkdir(parents=True, exist_ok=True)
FONT = "Apple SD Gothic Neo, Noto Sans KR, sans-serif"
RAMP = {"gray": ("#F1EFE8", "#5F5E5A", "#2C2C2A", "#5F5E5A"), "teal": ("#E1F5EE", "#0F6E56", "#085041", "#0F6E56"),
        "coral": ("#FAECE7", "#993C1D", "#712B13", "#993C1D")}
INK, MUTED, LINE = "#2C2C2A", "#5F5E5A", "#73726C"
HEAD = (f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" '
        f'orient="auto-start-reverse"><path d="M2 1L8 5L2 9" fill="none" stroke="{LINE}" stroke-width="1.5" '
        f'stroke-linecap="round" stroke-linejoin="round"/></marker></defs>')


def svg(h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="{h * 2}" viewBox="0 0 680 {h}" '
            f'font-family="{FONT}">{HEAD}<rect width="680" height="{h}" fill="#FFFFFF"/>{body}</svg>')


def box(x, y, w, h, ramp, title, sub=None, rx=6):
    f, s, t, st = RAMP[ramp]
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{f}" stroke="{s}" stroke-width="0.8"/>'
    cx = x + w / 2
    if sub:
        out += (f'<text x="{cx}" y="{y + h / 2 - 9}" text-anchor="middle" dominant-baseline="central" font-size="13" '
                f'font-weight="600" fill="{t}">{title}</text>'
                f'<text x="{cx}" y="{y + h / 2 + 10}" text-anchor="middle" dominant-baseline="central" font-size="11.5" '
                f'fill="{st}">{sub}</text>')
    else:
        out += (f'<text x="{cx}" y="{y + h / 2}" text-anchor="middle" dominant-baseline="central" font-size="13" '
                f'font-weight="600" fill="{t}">{title}</text>')
    return out


def text(x, y, s, size=12, color=MUTED, anchor="start", weight="400"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}">{s}</text>')


def title(y, s):
    return text(40, y, s, 14, INK, "start", "600")


def arrow(x1, y1, x2, y2, dash=False):
    d = ' stroke-dasharray="5 4"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.4"{d} '
            f'marker-end="url(#arrow)"/>')


def line(x1, y1, x2, y2, dash=True):
    d = ' stroke-dasharray="5 4"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1"{d}/>'


def dashed(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="none" stroke="{LINE}" stroke-width="1" '
            f'stroke-dasharray="5 4"/>')


def chain(y, items, x0=40, x1=640, h=48, gap=26):
    n = len(items)
    w = (x1 - x0 - gap * (n - 1)) / n
    out = ""
    for i, (ramp, t, s) in enumerate(items):
        x = x0 + i * (w + gap)
        out += box(x, y, w, h, ramp, t, s)
        if i < n - 1:
            out += arrow(x + w + 3, y + h / 2, x + w + gap - 3, y + h / 2)
    return out


def shelf(y, gap_label="틈 — 30 보다 큰 값"):
    b = box(40, y, 60, 40, "gray", "10") + box(120, y, 60, 40, "gray", "20") + box(200, y, 60, 40, "gray", "30")
    b += box(570, y, 70, 40, "gray", "끝")
    b += dashed(280, y - 4, 270, 48) + text(415, y - 10, gap_label, anchor="middle")
    return b


def save(name, content):
    (OUT / f"{name}.svg").write_text(content)
    cairosvg.svg2png(bytestring=content.encode(), write_to=str(OUT / f"{name}.png"))


# 대안 0 — 지금처럼(AI 재전송)
b = title(28, "보통 — 두 번째에 저장된다(이번 11건 모두)")
b += chain(44, [("teal", "AI 1차 보냄", None), ("coral", "BE 저장 중 교착", "500"),
                ("teal", "0.5초 뒤 AI 2차", None), ("teal", "BE 저장", "200")])
b += title(138, "드물게 — 세 번 모두 교착이면")
b += chain(154, [("coral", "1차", "500"), ("coral", "2차", "500"), ("coral", "3차", "500"),
                 ("gray", "'분석 중'으로 남음", None), ("gray", "복구 전송 때", "BE · 지금 6시간 뒤")])
b += text(40, 236, "교착 자체는 그대로 계속 난다 — BE 오류 로그 · 500 이 쌓인다")
save("a0_그대로", svg(250, b))

# 대안 1 — RC 에서는 틈 표시가 없다
b = title(26, "지금(REPEATABLE-READ) — 지우기가 틈에 '꽂지 마' 표시")
b += shelf(56)
b += box(296, 60, 60, 32, "coral", "41 ?") + box(372, 60, 60, 32, "teal", "43 ?")
b += box(290, 112, 120, 28, "coral", "B: 꽂지 마") + box(420, 112, 120, 28, "teal", "A: 꽂지 마")
b += text(40, 130, "넣기 → 서로의 표시를 기다림 → 교착", 12, "#993C1D")
b += line(40, 162, 640, 162, dash=False)
b += title(190, "대안 1(READ COMMITTED) — 표시를 붙이지 않는다")
b += shelf(220)
b += box(296, 224, 60, 32, "coral", "41") + box(372, 224, 60, 32, "teal", "43")
b += text(40, 296, "지울 행이 없는 지우기는 아무것도 잠그지 않음 → 41 · 43 이 기다리지 않고 바로 들어감", 12, "#0F6E56")
save("a1_RC_틈표시없음", svg(312, b))

# 대안 1 — 왜 유령 행 걱정이 없나
b = title(26, "① 같은 사람(41)의 저장 두 개 — 프로필 잠금이 한 줄로 세운다")
b += text(60, 72, "A", 13, INK, "middle", "600") + text(60, 128, "B", 13, INK, "middle", "600")
b += box(90, 50, 120, 36, "teal", "41 프로필 잠금") + box(220, 50, 80, 36, "teal", "지우기 41")
b += box(310, 50, 100, 36, "teal", "넣기 41 ×30") + box(420, 50, 60, 36, "teal", "커밋")
b += box(90, 106, 120, 36, "coral", "41 프로필 잠금 시도")
b += line(214, 124, 476, 124) + text(345, 116, "A 커밋까지 기다림", anchor="middle")
b += arrow(450, 88, 490, 104) + box(492, 106, 148, 36, "coral", "지우기 · 넣기 · 커밋")
b += text(40, 170, "A 가 끝나기 전엔 누구도 41 의 행을 넣을 수 없다 → 유령 행이 끼어들 틈이 없다")
b += line(40, 188, 640, 188, dash=False)
b += title(214, "② 다른 사람(41 · 43)의 저장 — 서로의 행은 상대 조건 밖")
b += text(60, 258, "A", 13, INK, "middle", "600") + text(60, 314, "B", 13, INK, "middle", "600")
for y, ramp, n in ((240, "teal", "41"), (296, "coral", "43")):
    b += box(90, y, 100, 36, ramp, f"{n} 잠금") + box(200, y, 80, 36, ramp, f"지우기 {n}")
    b += box(290, y, 90, 36, ramp, f"넣기 {n}") + box(390, y, 60, 36, ramp, "커밋")
b += box(470, 240, 170, 92, "gray", "A 가 보는 조건", "번호 = 41 인 행만")
b += text(555, 322, "43 의 행은 조건 밖", 11.5, MUTED, "middle")
b += text(40, 356, "틈을 잠그지 않아 기다림 없이 동시에 진행 · 다른 사람의 행은 유령 행이 되지 않는다")
save("a1_유령행_없음", svg(372, b))

# 대안 2 — 지울 행이 있을 때만 지우기
b = box(250, 20, 180, 40, "gray", "결과 저장 시작")
b += arrow(340, 62, 340, 86)
b += box(220, 88, 240, 44, "gray", "그 사람 추천 행이 있나?", "그냥 SELECT · 잠금 없음")
b += arrow(260, 134, 175, 176) + text(150, 160, "없음 — 처음 추천", 12, "#0F6E56", "middle", "600")
b += arrow(420, 134, 505, 176) + text(540, 160, "있음 — 다시 저장", 12, MUTED, "middle", "600")
b += box(60, 178, 230, 48, "teal", "지우기 건너뜀", "틈 잠금이 생기지 않음")
b += box(390, 178, 230, 48, "gray", "지우기", "자기 행 · 앞뒤 틈 잠금")
b += arrow(175, 228, 300, 262) + arrow(505, 228, 380, 262)
b += box(250, 264, 180, 40, "gray", "넣기 30개")
b += text(40, 336, "이번 교착은 '처음 추천'끼리 → 왼쪽 길로 가므로 사라진다. 오른쪽 길(다시 저장)의 이웃 틈은 드물게 남을 수 있다")
save("a2_있을때만_지우기", svg(352, b))

# 대안 3 — 미리 행 만들기
b = title(26, "지금 — 새 사용자는 행이 없어 모두 맨 끝 틈 하나에 몰린다")
b += shelf(56, "같은 틈 하나")
b += box(296, 60, 60, 32, "coral", "41 ?") + box(372, 60, 60, 32, "teal", "43 ?")
b += line(40, 124, 640, 124, dash=False)
b += title(152, "대안 3 — 가입 때 기본 추천 행을 넣어 둔다")
b += box(40, 180, 60, 40, "gray", "10") + box(120, 180, 60, 40, "gray", "20") + box(200, 180, 60, 40, "gray", "30")
b += box(280, 180, 120, 40, "coral", "41", "기본 30행") + box(430, 180, 120, 40, "teal", "43", "기본 30행")
b += box(570, 180, 70, 40, "gray", "끝")
b += line(415, 172, 415, 232) + text(415, 248, "이웃 틈 — 드물게 겹칠 수 있음", 11.5, MUTED, "middle")
b += text(40, 280, "지우기가 늘 자기 행을 찾는다 → 모두가 같은 틈에 몰리지 않는다. 대신 기본 추천 · 데이터 뜻 · 채우기를 바꿔야 한다")
save("a3_미리_행", svg(296, b))

# 대안 4 — BE 안 재시도
b = box(40, 70, 100, 48, "teal", "AI", "결과 보냄")
b += dashed(170, 40, 360, 108) + text(350, 32, "BE 안 — 다른 빈의 @Retryable", 12, MUTED, "middle")
b += box(185, 70, 100, 48, "coral", "시도 1", "교착 → 되돌림")
b += box(300, 70, 90, 48, "gray", "30ms 쉼", None)
b += box(405, 70, 110, 48, "teal", "시도 2", "처음부터 저장")
b += box(560, 70, 80, 48, "teal", "AI", "200 받음")
b += arrow(142, 94, 183, 94) + arrow(287, 94, 298, 94) + arrow(392, 94, 403, 94) + arrow(517, 94, 558, 94)
b += text(40, 180, "교착은 BE 안에서 흡수되고 AI 에는 200 만 간다. 교착 자체는 여전히 난다 — 원인 제거(대안 1 · 2)와 함께 쓴다")
save("a4_BE_재시도", svg(196, b))

# 대안 5 — AI 재전송 늘리기
b = title(26, "AI 가 결과를 다시 보내는 간격(0.5초부터 4배씩)")
xs = [40, 160, 280, 400, 520]
for i, x in enumerate(xs):
    b += box(x, 50, 70, 36, "coral" if i < 4 else "gray", f"{i + 1}차")
waits = ["0.5초", "2초", "8초", "32초"]
for i in range(4):
    b += arrow(xs[i] + 73, 68, xs[i + 1] - 3, 68) + text((xs[i] + 70 + xs[i + 1]) / 2, 62, waits[i], 11.5, MUTED, "middle")
b += f'<rect x="40" y="110" width="290" height="22" rx="4" fill="#E1F5EE" stroke="#0F6E56" stroke-width="0.8"/>'
b += text(46, 126, "지금(3번) — 슬롯이 최악 약 17.5초 묶임", 11.5, "#085041")
b += f'<rect x="40" y="142" width="560" height="22" rx="4" fill="#FAECE7" stroke="#993C1D" stroke-width="0.8"/>'
b += text(46, 158, "5번으로 늘리면 — 슬롯이 최악 약 67초 묶임(그동안 다른 사람 분석 못 함)", 11.5, "#712B13")
b += text(40, 196, "BE 는 그대로라 교착 · 500 도 그대로. '분석 중'에 남을 가능성만 줄고, AI 처리량은 준다")
save("a5_AI_재전송", svg(212, b))

# 대안 6 — 관측 켜기
b = box(40, 80, 130, 48, "coral", "교착 발생", None)
b += box(240, 30, 200, 48, "gray", "MySQL 오류 로그", "모든 교착을 자세히 기록")
b += box(240, 130, 200, 48, "gray", "lock_deadlocks 지표", "누적 교착 수")
b += box(500, 80, 140, 48, "teal", "대시보드 · 알림", "대안 효과를 숫자로")
b += arrow(172, 96, 238, 60) + arrow(172, 112, 238, 150) + arrow(442, 54, 498, 96) + arrow(442, 154, 498, 112)
b += text(40, 212, "고치는 방법이 아니라 '보이게' 하는 것 — 어느 대안을 고르든 함께 둔다(이번엔 꺼져 있어 11건 중 2건만 기록)")
save("a6_관측", svg(228, b))
print(sorted(p.name for p in OUT.glob("*.png")))


# 대안 1 — 같은 때 도는 두 저장(41 · 43): 지금(RR) vs RC, 시간 순서대로 — 색 = 상태(회색 진행 · 빨강 기다림/교착 · 초록 완료)
def lanes(y0, head, rows, result, ok):
    b = title(y0, head)
    cols = [100, 215, 330, 445]
    for i, c in enumerate(cols):
        b += text(c + 52, y0 + 22, f"{i + 1}", 11.5, MUTED, "middle")
    for k, (lab, cells) in enumerate(rows):
        y = y0 + 34 + k * 58
        b += text(40, y + 28, lab, 13, INK, "start", "600")
        for c, cell in zip(cols, cells):
            if cell:
                b += box(c, y, 105, 48, cell[2], cell[0], cell[1])
    b += box(565, y0 + 34, 75, 106, "teal" if ok else "coral", result[0], result[1])
    return b


b = lanes(26, "지금(REPEATABLE-READ) — 같은 때 돌다가 서로 기다림",
          [("A 43", [("지우기 43", "틈 잠금", "gray"), None, ("넣기 43", "B 잠금 대기", "coral"), None]),
           ("B 41", [None, ("지우기 41", "같은 틈 잠금", "gray"), None, ("넣기 41", "A 잠금 대기", "coral")])],
          ("교착", "B 취소 · 500"), False)
b += line(40, 186, 640, 186, dash=False)
b += lanes(212, "대안 1(READ COMMITTED) — 같은 때 돌고, 기다릴 것이 없음",
           [("A 43", [("지우기 43", "잠금 없음", "gray"), None, ("넣기 43", "바로 들어감", "teal"), None]),
            ("B 41", [None, ("지우기 41", "잠금 없음", "gray"), None, ("넣기 41", "바로 들어감", "teal")])],
           ("둘 다", "커밋 · 200"), True)
b += text(40, 374, "줄을 세워 하나씩 하는 것이 아니다 — 두 저장은 지금처럼 동시에 돈다.")
b += text(40, 392, "다만 지우기가 틈에 '꽂지 마'를 붙이지 않아, 넣기가 기다릴 것이 없고 순환(교착)이 생기지 않는다.")
b += text(40, 416, "같은 사람(41 · 41)의 저장 두 개가 한 줄로 서는 것은 지금도 그렇다 — 프로필 FOR UPDATE 때문이고 RC 와 상관없다.", 11.5)
save("a1_같은때_RR_vs_RC", svg(430, b))


# 대안 1 — 같은 사람(41)의 결과 sourceVersion 1 · 2 가 거의 동시에 올 때
def same_user(y0, head, first, second, first_end, second_end, second_ramp):
    b = title(y0, head)
    y1, y2 = y0 + 22, y0 + 82
    for y, sv in ((y1, first), (y2, second)):
        b += text(40, y + 20, "sourceVersion", 11.5, INK, "start", "600") + text(40, y + 38, f"= {sv}", 13, INK, "start", "600")
    b += box(140, y1, 95, 48, "gray", "41 프로필 잠금", "FOR UPDATE") + box(245, y1, 80, 48, "gray", "번호 확인", "적용")
    b += box(335, y1, 105, 48, "gray", "지우기 · 넣기") + box(450, y1, 190, 48, "teal", first_end[0], first_end[1])
    b += box(140, y2, 95, 48, "gray", "41 프로필 잠금", "시도")
    b += line(239, y2 + 24, 446, y2 + 24) + text(342, y2 + 16, f"sourceVersion {first} 커밋까지 기다림", anchor="middle")
    b += arrow(545, y1 + 50, 545, y2 - 2)
    b += box(450, y2, 190, 48, second_ramp, second_end[0], second_end[1])
    return b


b = same_user(26, "① sourceVersion 1 의 결과가 먼저 잠금을 잡으면", 1, 2,
              ("커밋", "sourceVersion 2 가 남아 PENDING"), ("적용 · 저장 · 커밋", "COMPLETED · 최종 sourceVersion 2"), "teal")
b += line(40, 176, 640, 176, dash=False)
b += same_user(202, "② sourceVersion 2 의 결과가 먼저 잠금을 잡으면", 2, 1,
               ("커밋", "COMPLETED · 최종 sourceVersion 2"), ("번호 확인 → 409", "1 &lt; 저장된 2 · 아무것도 안 바꿈"), "coral")
b += text(40, 372, "같은 사람의 저장은 프로필 행 잠금(행 하나를 잡는 레코드 잠금)이 한 줄로 세운다 — RC 는 '틈' 잠금만 없애고 이 잠금은 그대로 둔다.")
b += text(40, 392, "어느 쪽이 먼저든 최종 추천은 sourceVersion 2. 늦게 온 sourceVersion 1 은 409 → AI 가 SUPERSEDED 로 정리한다(지금 코드 그대로).")
save("a1_같은사람_연달아", svg(408, b))
