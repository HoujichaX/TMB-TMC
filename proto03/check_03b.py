# -*- coding: utf-8 -*-
"""03-B 報告の未着。A の帳簿を変えずに B の側だけを差し替える。"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys; sys.path.insert(0,HERE + "/../lang")
import program as G
rd=lambda f: open(HERE + "/../proto03/"+f,encoding='utf-8').read()
A=rd('03b.tmb'); B={k:rd(f'03b_{k}.tmb') for k in ("B1","B2","B3","B4")}; LATE=rd('03b_late.tmb')
SEKAI={"B1":{("受領記録なし","再送要求_{A→B}"),("受領記録なし","report_{B→A}")},
       "B2":{("発行記録なし","report_{B→A}")},
       "B3":{("受領記録なし","再送要求_{A→B}"),("受領記録なし","辞退_{B→A}"),("発行記録なし","report_{B→A}")},
       "B4":{("照合不能",x) for x in ("受諾_{B→A}","委託_{A→B}","再送要求_{A→B}","report_{B→A}")}}
def add(x,s=A): return s+"\n(A, R1, τA7):\n  "+x+"\n"
W="《◫report_{B→A}》_A"
IJOU=[
 ("未着から拒否","R2",add(W+" → ○拒否_{B→A}")),
 ("作業窓が過ぎたから拒否","R2",add(W+" + ▷作業窓の終わり ⇒ ○拒否_{B→A}")),
 ("作業窓が過ぎたから拘束の終了","R2",add(W+" + ▷作業窓の終わり → ○〒_{A,B}")),
 ("未着から途絶を終了とする","R2",add(W+" ⇒ ○対話終了")),
 ("未着だから原因は無い","R2",add(W+" → ⊘原因")),
 ("未着の報告を 0 とする","R2",add(W+" = 0")),
 ("受諾したから報告もあるはず","R4",add("『●受諾_{B→A}(原因分析)』_A ⇒ ●report_{B→A}")),
 ("揃っていないのに差を出す","R9",add("▽^{(A,R1,τA7)}(○report_{B→A}, ○report_{C→A}) → 『●差』_A")),
 ("届いていない報告を使う","R9",add("『●report_{B→A}(●軸受摩耗)』_A ⇒ ●判断_A(復旧実行 ∣ ◫, τA7)")),
 ("届いた後で当時の判断の条件を書き換える","R10",A+LATE+"  ○判断_A(中断 ∣ ●軸受摩耗, ◫安全性, τA5)\n"),
]
ok=ng=0
def t(nm,c,info=""):
    global ok,ng
    if c: ok+=1
    else: ng+=1; print("NG",nm,info)
def e(s,off=()): return [(x[0],x[2]) for x in G.check(G.load(s),off)]
for k,b in B.items():
    t(f"{k} 違反なし",not e(A+b),e(A+b))
    x={(a,n) for a,n,_ in G.totsugou(G.load(A+b))}; t(f"{k} 突合",x==SEKAI[k],x)
t("四つの世界は第三者には別に見える",len({frozenset(v) for v in SEKAI.values()})==4)
t("遅れて届いた場合",not e(A+B["B1"]+LATE),e(A+B["B1"]+LATE))
x={(a,n) for a,n,_ in G.totsugou(G.load(A+B["B1"]+LATE))}; t("届けば報告の食い違いは消える",x=={("受領記録なし","再送要求_{A→B}")},x)
for nm,r,s in IJOU:
    t("検出: "+nm,r in {x for x,_ in e(s)},e(s))
# 同じ主張は、どの世界でも同じ結果になる。B3 では実際に辞退しているが、A に根拠が無い以上は違反
DAN=add("○辞退_{B→A}(原因分析)")
r={k:tuple(e(DAN+b)) for k,b in B.items()}
t("事実として正しくても根拠が無ければ違反",all(x and x[0][0]=="R9" for x in r.values()),r)
t("A の検査結果は B の帳簿に依らない",len(set(r.values()))==1,r)
# 同じ断面の二つの判断は書き換えではない(目的論 §7.13)
t("選択の違う判断の並存は許す",not e(add("●判断_A(中断 ∣ ◫, τA7) ; ●判断_A(再送要求 ∣ ◫, τA7)")))
print(f"03-B: OK {ok} / NG {ng}"); sys.exit(bool(ng))
