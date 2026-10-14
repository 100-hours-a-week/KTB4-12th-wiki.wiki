import re, json, sys
from datetime import datetime
from collections import Counter
R=sys.argv[1].rstrip("/")+"/"  # 결과 폴더(be-real-20261014) — python3 extract_rps.py <결과 폴더>
A76=re.compile(r"^(\S+ \S+) INFO profiling\.intake: 7\.6 접수")
B77=re.compile(r"^(\S+) \w+ .*RequestLoggingFilter - HTTP request \w+\. method=POST, path=/api/internal/v1/recipients/\{recipientUserId\}/profile, status=(\d+), durationMs=(\d+)")
rows=json.load(open("교착_건별.json"))["rows"]
def ta(s): return datetime.strptime(s,"%Y-%m-%d %H:%M:%S,%f").timestamp()
def tb(s): return datetime.fromisoformat(s).timestamp()
res={}
for run in ["I-s8","I-s4"]:
    t76=sorted(ta(m.group(1)) for l in open(R+run+".app.log",errors="replace") if (m:=A76.match(l)))
    r77=[]
    for l in open(R+run+".be.log",errors="replace"):
        m=B77.match(l)
        if m: e=tb(m.group(1)); r77.append((e-int(m.group(3))/1000,e,int(m.group(2))))
    t77=sorted(s for s,_,_ in r77)
    t0=t76[0]; T=max(t77)-t0
    # ticks: gap > 20s in 7.6
    ticks=[[t76[0]]]
    for a,b in zip(t76,t76[1:]):
        (ticks.append([b]) if b-a>20 else ticks[-1].append(b))
    tk=[dict(n=len(x),dur=round(x[-1]-x[0],2),rps=round((len(x)-1)/(x[-1]-x[0]),1) if len(x)>1 else None,start=round((x[0]-t0)/60,2)) for x in ticks]
    def persec(ts): c=Counter(int(t) for t in ts); return c
    c76=persec(t76); c77=persec(t77)
    def win(ts,w): # max count in sliding window w sec
        j=0;best=0
        for i in range(len(ts)):
            while ts[i]-ts[j]>w: j+=1
            best=max(best,i-j+1)
        return best
    out=dict(run_min=round(T/60,2), n76=len(t76), n77=len(r77),
      avg76=round(len(t76)/T,2), avg77=round(len(r77)/T,2),
      peak1s_76=max(c76.values()), peak1s_77=max(c77.values()), peak10s_77=round(win(t77,10)/10,1), peak60s_77=win(t77,60),
      ticks=tk)
    dl=[]
    for r in rows:
        if r["run"]!=run: continue
        d=datetime.strptime("2026-10-14 "+r["dl_time"],"%Y-%m-%d %H:%M:%S.%f").timestamp()
        dl.append(dict(no=r["no"], t=r["dl_time"], min=r["min_from_start"],
          rps77_1s=sum(1 for t in t77 if d-1<t<=d), rps77_10s=round(sum(1 for t in t77 if d-10<t<=d)/10,1),
          rps76_10s=round(sum(1 for t in t76 if d-10<t<=d)/10,1), inflight=r["inflight"]))
    out["deadlocks"]=dl
    # rps distribution of 7.7 per second (non-zero seconds)
    nz=sorted(c77.values()); out["sec77_nonzero"]=len(nz); out["sec77_p50"]=nz[len(nz)//2]; out["sec77_p95"]=nz[int(.95*(len(nz)-1))]
    res[run]=out
print(json.dumps(res,ensure_ascii=False,indent=1))
json.dump(res,open("rps.json","w"),ensure_ascii=False,indent=1)
