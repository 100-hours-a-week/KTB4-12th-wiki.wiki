import re, sys, json, csv, statistics as st
from datetime import datetime
from pathlib import Path
R = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True); (OUT/"원문").mkdir(exist_ok=True)
BE = re.compile(r"^(\d{4}-\d\d-\d\dT[\d:.]+) (\w+)\s+\[([^\]]+)\] \[traceId=(\w*)\] (\S+) - (.*)$")
AI = re.compile(r"^(\d{4}-\d\d-\d\d [\d:]+,\d+) INFO profiling\.intake: 7\.7 콜백 결과 recipient=(\d+) source_version=(\d+) 시도 (\d)/3 → (\w+)(.*)$")
ACC = re.compile(r"^(\d{4}-\d\d-\d\d [\d:]+,\d+) .*7\.6 접수")
def tb(s): return datetime.fromisoformat(s).timestamp()
def ta(s): return datetime.strptime(s, "%Y-%m-%d %H:%M:%S,%f").timestamp()
def hms(t): return datetime.fromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]
def pct(xs, p):
    xs = sorted(xs); return xs[min(len(xs)-1, int(round(p/100*(len(xs)-1))))]
allrows, stats = [], {}
for run in ["I-s8", "I-s4"]:
    be = (R/f"{run}.be.log").read_text(errors="replace").splitlines()
    ai = (R/f"{run}.app.log").read_text(errors="replace").splitlines()
    t0 = next(ta(m.group(1)) for l in ai if (m := ACC.match(l)))
    reqs, dls = [], []
    for i, l in enumerate(be):
        m = BE.match(l)
        if not m: continue
        t, lvl, th, tr, lg, msg = m.groups()
        if "RequestLoggingFilter" in lg and "/recipients/{recipientUserId}/profile" in msg:
            d = int(re.search(r"durationMs=(\d+)", msg).group(1)); s = int(re.search(r"status=(\d+)", msg).group(1))
            reqs.append(dict(end=tb(t), start=tb(t)-d/1000, dur=d, status=s, thread=th, trace=tr, line=i+1))
        if "ErrorCode: 1213" in msg:
            dls.append(dict(t=tb(t), thread=th, trace=tr, line=i+1))
    cbs = []
    for l in ai:
        m = AI.match(l)
        if m: cbs.append(dict(t=ta(m.group(1)), rec=int(m.group(2)), ver=int(m.group(3)), att=int(m.group(4)), state=m.group(5), why=m.group(6).strip()))
    ok = [r for r in reqs if r["status"] == 200]
    stats[run] = dict(n_7_7=len(reqs), n_200=len(ok), n_500=sum(r["status"] == 500 for r in reqs), deadlocks=len(dls),
                      dur_p50=pct([r["dur"] for r in ok], 50), dur_p95=pct([r["dur"] for r in ok], 95), dur_max=max(r["dur"] for r in ok),
                      inflight_max=max(sum(1 for q in reqs if q["start"] <= r["start"] <= q["end"]) for r in reqs))
    for k, d in enumerate(dls, 1):
        req = next(r for r in reqs if r["trace"] == d["trace"])
        a1 = min((c for c in cbs if c["att"] == 1 and "500" in c["why"]), key=lambda c: abs(c["t"]-req["end"]))
        a2 = next((c for c in cbs if c["rec"] == a1["rec"] and c["att"] == 2), None)
        over = [r for r in reqs if r["trace"] != d["trace"] and r["start"] <= d["t"] <= r["end"]]
        partner = min((r for r in over if r["end"] >= d["t"]), key=lambda r: r["end"]-d["t"], default=None)
        prec = None
        if partner:
            c = min((c for c in cbs if c["state"] == "DELIVERED"), key=lambda c: abs(c["t"]-partner["end"]))
            if abs(c["t"]-partner["end"]) < 0.05: prec = c["rec"]
        row = dict(run=run, no=k, dl_time=hms(d["t"]), min_from_start=round((d["t"]-t0)/60, 2), be_thread=d["thread"], trace=d["trace"],
                   be_dur_ms=req["dur"], victim=a1["rec"], ver=a1["ver"], ai_try1=hms(a1["t"]),
                   ai_try2=hms(a2["t"]) if a2 else "", try2=a2["state"] if a2 else "", recover_ms=round((a2["t"]-a1["t"])*1000) if a2 else "",
                   inflight=len(over)+1, partner=prec or "", partner_thread=partner["thread"] if partner else "",
                   partner_dur_ms=partner["dur"] if partner else "", gap=(abs(prec-a1["rec"]) if prec else ""))
        allrows.append(row)
        # 원문 발췌
        tr_lines = [f"{j+1}: {l}" for j, l in enumerate(be) if d["trace"] in l]
        i = req_err = next(j for j, l in enumerate(be) if d["trace"] in l and "GlobalExceptionHandler" in l)
        stack = []
        for l in be[i+1:i+400]:
            if BE.match(l): break
            if l.startswith("Caused by") or l.startswith("org.springframework") or "at com.gift" in l: stack.append(l)
        sql = be[d["line"]-40:d["line"]+8]
        ail = [l for l in ai if f"recipient={a1['rec']} " in l or (prec and f"recipient={prec} " in l)]
        txt = [f"# {run} 교착 {k} — 피해 수신자 {a1['rec']} · 추정 상대 {prec or '?'} · BE {hms(d['t'])}",
               "", "## BE — 이 요청(traceId)의 로그 줄", *tr_lines, "",
               "## BE — 예외 사슬(Caused by)과 BE 코드 프레임(com.gift)", *stack, "",
               f"## BE — 교착 직전 SQL 출력 40줄(be.log {d['line']-40}~{d['line']+8}줄, show-sql 은 스레드 표시가 없어 여러 요청이 섞여 있음)", *sql, "",
               "## AI — 두 수신자의 7.6 · 7.7 로그", *ail]
        (OUT/"원문"/f"{run}_교착{k}_{a1['rec']}.txt").write_text("\n".join(txt)+"\n")
with open(OUT/"교착_건별.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(allrows[0])); w.writeheader(); w.writerows(allrows)
json.dump(dict(stats=stats, rows=allrows), open(OUT/"교착_건별.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False, indent=1))
for r in allrows: print(r)
