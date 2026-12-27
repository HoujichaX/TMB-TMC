# -*- coding: utf-8 -*-
"""経路と世界(機械・時計)。主体ではないので帳簿を持たず、TMB の関係子も掛からない。

失わせたことを差出人には知らせない。知らせるのは、経路自身が不調だと分かった場合の 環境判定 だけ。"""
import subprocess, collections, os
D=os.path.dirname(os.path.abspath(__file__))
def hashiru(cmd, dst, ushinau=(), okurasu=(), futae=(), fucho=(), kikai=("●中断",), mie=None, jun=None):
    """ushinau/okurasu/futae/fucho は (差出人, 式の先頭) の組。kikai は命令のたびに次に見える状態。

    jun は経路ごとに、見るたび順に返すもの。尽きたら mie に戻る。"""
    mie = {"R1":"●稼働 ●振動値","R2":"●波形","R3":"●稼働", **(mie or {})}
    jun = {k: list(v) for k, v in (jun or {}).items()}
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    P = {k: subprocess.Popen(c+[f"{dst}/{k}.tmb"]+o, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", env=env)
         for k,(c,o) in cmd.items()}
    Q = {k: collections.deque() for k in P}; matsu=set(); owari=set(); okure=[]; log=[]; kikai=list(kikai); teisi=False
    def ate(s,siki,L): return any(s==a and siki.startswith(h) for a,h in L)
    def kakeru(k):                              # k が待つか終わるまで進める
        nonlocal teisi
        while True:
            l=P[k].stdout.readline()
            if not l: owari.add(k); P[k].wait(); return
            c=l.rstrip("\n").split("\t"); log.append((k,c))
            if c[0]=="待つ": matsu.add(k); return
            if c[0]=="終": owari.add(k); P[k].wait(); return
            if c[0]=="見る":
                q=(jun or {}).get(c[1])
                v=q.pop(0) if q else mie.get(c[1])
                okuru(k, f"@\t-\t観測\t{v}" if v else f"◫\t{c[1]}")
            elif c[0]=="①":
                _,i,to,siki=c
                if to=="世界":
                    if kikai:
                        z=kikai.pop(0); mie.update(z if isinstance(z,dict) else {"R1":z})   # 機械の応じ方
                    teisi=True
                elif ate(k,siki,fucho): Q[k].append(f"@\tK{i}\t環境判定\t●環境判定({i}, 機構エラー)")
                elif ate(k,siki,ushinau): log.append(("経路",["失",i]))
                elif ate(k,siki,okurasu): okure.append((to,f"@\t{i}\t報告\t{siki}"))
                elif to in Q: Q[to] += [f"@\t{i}\t報告\t{siki}"]*(2 if ate(k,siki,futae) else 1)
    def okuru(k,s):
        P[k].stdin.write(s+"\n"); P[k].stdin.flush()
    try:
        for k in P: kakeru(k)
        for _ in range(200):
            if len(owari)==len(P): return log
            junban=[x for x in P if x not in ("A",)]+["A"]
            k=next((k for k in junban if k not in owari and Q[k]),None)
            if k: okuru(k,Q[k].popleft()); kakeru(k); continue
            if teisi and okure:
                for to,m in okure: Q[to].append(m)
                okure=[]; continue
            if "A" not in owari: okuru("A","▷\t作業窓の終わり"); kakeru("A"); continue
            for k in P:
                if k not in owari: okuru(k,"▷\t作業窓の終わり"); kakeru(k)
        raise RuntimeError("終わらない")
    finally:
        for p in P.values():
            if p.poll() is None: p.kill()
            p.stdin.close(); p.stdout.close()
