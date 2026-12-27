# -*- coding: utf-8 -*-
"""接続試験02。03-A を復旧まで動かし、主体と言語の割り当てを27通りすべてで比べる。"""
import sys,os,subprocess,tempfile,itertools,shutil,re
D=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D,D+'/../lang']; sys.dont_write_bytecode=True
import program as G
from keiro import hashiru
W=tempfile.mkdtemp(); ok=ng=0
def t(nm,c,i=""):
    global ok,ng
    if c: ok+=1
    else: ng+=1; print("NG",nm,i)
r=subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-O1",D+"/yaku.cpp","-o",W+"/cpp"],capture_output=True,text=True); t("C++ ビルド",r.returncode==0,r.stderr[:2000])
r=subprocess.run(["rustc","--edition","2021","-A","dead_code","-D","warnings","-O",D+"/yaku.rs","-o",W+"/rs"],capture_output=True,text=True); t("Rust ビルド",r.returncode==0,r.stderr[:3000])
CMD={"cpp":[W+"/cpp"],"rs":[W+"/rs"],"py":[sys.executable,D+"/yaku.py"]}
SRC=open(D+'/../proto03/03a.tmb',encoding='utf-8').read(); KEI=SRC[SRC.index("契約:"):SRC.index("(A, R1, τA1)")]
def siki(s,me):
    out=[]; cur=None
    for l in s.split("\n"):
        l=l.split("#")[0].strip(); m=re.match(r"\(([^,]+),.*\):$",l)
        if l=="契約:": cur=None
        elif m: cur=m[1]; (out.append(l) if cur==me else None)
        elif l and cur==me: out.append(l)
    return out
TOMARU={"R1":"●中断","R3":"●停止状態 ●締結値 ●許容範囲\t締結値=45:N・m 許容範囲.下限=40:N・m 許容範囲.上限=50:N・m"}; NAORU={"R1":"●復旧完了 ●稼働′"}
HAJIME={"R1":"●稼働 ●振動値 ●閾値\t振動値=7.2:mm/s 閾値=5.0:mm/s"}
SEKAI={
 "復旧まで":dict(kikai=[TOMARU,NAORU]),
 "締結値が範囲外":dict(kikai=[{**TOMARU,"R3":"●停止状態 ●締結値 ●許容範囲\t締結値=31:N・m 許容範囲.下限=40:N・m 許容範囲.上限=50:N・m"}]),
 "復旧しない":dict(kikai=[TOMARU,{}]),
 "復旧の結果が見えない":dict(kikai=[TOMARU,{"R1":None}]),
 "止まらない":dict(kikai=[{}]),
 "異常が無い":dict(mie={"R1":"●稼働 ●振動値 ●閾値\t振動値=4.9:mm/s 閾値=5.0:mm/s"}),
 "はじめから見えない":dict(mie={"R1":None}),
 "Bの受諾だけ届かない":dict(kikai=[TOMARU,NAORU],ushinau=[("B","●受諾")]),
 "Cの受諾だけ届かない":dict(kikai=[TOMARU,NAORU],ushinau=[("C","●受諾")]),
 "Bへの委託が届かない":dict(kikai=[TOMARU,NAORU],ushinau=[("A","●委託_{A→B}")]),
 "Bに何も届かない":dict(kikai=[TOMARU,NAORU],ushinau=[("A","●委託_{A→B}"),("A","[A,B]〒")]),
 "Bの波形が来ない":dict(kikai=[TOMARU,NAORU],mie={"R2":None}),
 "Cの再評価が届かない":dict(kikai=[TOMARU,NAORU],ushinau=[("C","●report_{C→A}(●安全")]),
 "Bの報告が二重":dict(kikai=[TOMARU,NAORU],futae=[("B","●report")]),
}
n=0
def yaru(wari,**k):
    global n; n+=1; d=f"{W}/{n}"; os.mkdir(d); k=dict(k); k["mie"]={**HAJIME,**k.get("mie",{})}
    # keiro は [命令…]+[書き先]+[追加] の順に渡す。役の名前を書き先の前に置く
    hashiru({x:(CMD[g]+[x],[]) for x,g in zip("BCA",(wari[1],wari[2],wari[0]))},d,**k)
    L={x:open(f"{d}/{x}.tmb",encoding="utf-8").read() for x in "ABC"}
    L["記録票"]=[(x,l) for x in "ABC" for l in open(f"{d}/{x}.tmb.l1",encoding="utf-8").read().split("\n") if l]
    return L
KIHON={}
for w,k in SEKAI.items():
    L=yaru(("cpp","py","rs"),**k); KIHON[w]=L
    pr=G.load(KEI+"\n".join(L[x] for x in "ABC")); e=G.check(pr); t(w+": 違反なし",not e,e)
    sh=G.shoukai(pr,L["記録票"]); t(w+": 記録票と帳簿が合う",not sh,sh)
    L["突合"]={(a,b) for a,b,_ in G.totsugou(pr)}
L=KIHON["復旧まで"]
t("A の帳簿が 03a.tmb と同じ",siki(L["A"],"A")==siki(SRC,"A"),[x for x in zip(siki(L["A"],"A"),siki(SRC,"A")) if x[0]!=x[1]][:3])
for x in "BC":
    a,b=siki(L[x],x),siki(SRC,x); t(f"{x} の帳簿は 03a.tmb に 〒 の受領を足したもの",a[:len(b)]==b and len(a)==len(b)+2 and a[-1].startswith(f"③ 『[A,{x}]〒("),(a[len(b):],[y for y in zip(a,b) if y[0]!=y[1]][:3]))
t("復旧まで: 突合の食い違いなし",not L["突合"],L["突合"])
# 数値は帳簿に持ち帰らず、記録票(Layer1)に残す
H=dict(((m,c[1],c[2]),c[3]) for m,l in L["記録票"] for c in [l.split("\t")] if c[0]=="値")
TA={(m,c[1],c[2]):c[4] for m,l in L["記録票"] for c in [l.split("\t")] if c[0]=="値"}
t("単位も残る",TA.get(("A","τA1","振動値"))=="mm/s" and TA.get(("C","τC3","許容範囲.下限"))=="N・m",TA)
t("観測した値が記録票に残る",H.get(("A","τA1","振動値"))=="7.2" and H.get(("A","τA1","閾値"))=="5" and H.get(("C","τC3","締結値"))=="45",H)
HI=[(m,c[1],c[2],c[3]) for m,l in L["記録票"] for c in [l.split("\t")] if c[0]=="比"]
t("比べた式も残る",HI==[("A","τA1","7.2>5","振動値,閾値"),("C","τC3","40<=45","許容範囲.下限,締結値"),("C","τC3","45<=50","締結値,許容範囲.上限")],HI)
t("一つの対象が複数の量になる",[k for k in H if k[0]=="C" and k[1]=="τC3"]==[("C","τC3","締結値"),("C","τC3","許容範囲.下限"),("C","τC3","許容範囲.上限")],sorted(H))
t("帳簿に数値は無い",not any(G.suji(l["木"]) for l in G.load("\n".join(L[x] for x in "ABC"))))
# 第三者が記録票から結論を引き直せる。値を書き換えれば合わなくなる
def kaeru(f,old,new): return [(m,l.replace(old,new) if m==f else l) for m,l in L["記録票"]]
pr=G.load(KEI+"\n".join(L[x] for x in "ABC"))
t("値を書き換えると照合で分かる",{x[0] for x in G.shoukai(pr,kaeru("A","値\tτA1\t振動値\t7.2","値\tτA1\t振動値\t4.2"))}=={"値と計算が違う"})
t("計算を書き換えると照合で分かる",{x[0] for x in G.shoukai(pr,kaeru("A","比\tτA1\t7.2>5","比\tτA1\t7.2<5"))}=={"計算が成り立たない"})
t("観測していない値は照合で分かる",{x[0] for x in G.shoukai(pr,L["記録票"]+[("A","値\tτA1\t締結値\t45\t-\tR1")])}=={"観測が無い"})
t("無い断面の値は照合で分かる",{x[0] for x in G.shoukai(pr,L["記録票"]+[("A","値\tτA9\t振動値\t1\t-\tR1")])}=={"断面が無い"})
def A(w): return KIHON[w]["A"]
def nashi(w,*x): return all(y not in A(w) for y in x)
t("範囲外なら復旧を命じない",nashi("締結値が範囲外","復旧せよ】") and "●判断_A(中断維持" in A("締結値が範囲外"))
t("復旧しないなら復旧と書かない",nashi("復旧しない","○復旧完了","●稼働′") and "人間へ返却" in A("復旧しない"))
t("見えないなら 《◫復旧完了》",nashi("復旧の結果が見えない","『●復旧完了","○復旧完了"))
t("止まらないなら ○稼働 と書かない",nashi("止まらない","○稼働","復旧せよ】"))
t("異常が無くても比べた式は残る",KIHON["異常が無い"]["記録票"]==[("A","値\tτA1\t振動値\t4.9\tmm/s\tR1"),("A","値\tτA1\t閾値\t5\tmm/s\tR1"),("A","比\tτA1\t4.9<=5\t振動値,閾値")],KIHON["異常が無い"]["記録票"])
t("異常が無ければ誰にも頼まない",nashi("異常が無い","委託") and siki(KIHON["異常が無い"]["B"],"B")==["(B, R2, τB0):"])
z=KIHON["Bに何も届かない"]["突合"]
t("空の帳簿は「在る」。無い帳簿とは分ける",("受領記録なし","委託_{A→B}") in z and not any(a=="照合不能" for a,_ in z),z)
pr=G.load(KEI+A("Bに何も届かない")+KIHON["Bに何も届かない"]["C"]); z={(a,b) for a,b,_ in G.totsugou(pr)}
t("帳簿が無ければ照合不能",("照合不能","委託_{A→B}") in z,z)
t("受諾が無ければ 〒 を立てない",nashi("Bの受諾だけ届かない","●〒_{A,B}","○〒_{A,B}") and "●〒_{A,C}" in A("Bの受諾だけ届かない"))
t("受諾が無くても報告は使える","⇒ 『●受諾候補』_A" in A("Bの受諾だけ届かない"))
t("再評価が届かなければ復旧しない",nashi("Cの再評価が届かない","復旧せよ】"))
t("届いた食い違いだけが突合に出る",KIHON["Bの受諾だけ届かない"]["突合"]=={("受領記録なし","受諾_{B→A}")},KIHON["Bの受諾だけ届かない"]["突合"])
t("二重でも報告の採用は一度",A("Bの報告が二重").count("⇒ 『●受諾候補』_A")==1 and "●重複の受領(B2)" in A("Bの報告が二重"))
chigai=0
for wari in itertools.product(("cpp","py","rs"),repeat=3):
    for w,k in SEKAI.items():
        L=yaru(wari,**k); d=[x for x in "ABC" if L[x]!=KIHON[w][x]]+(["記録票"] if L["記録票"]!=KIHON[w]["記録票"] else [])
        if d: chigai+=1; print("違い",wari,w,d)
t(f"割り当て27通り × 世界{len(SEKAI)} で帳簿が一字も変わらない",chigai==0,chigai)
shutil.rmtree(W); print(f"接続試験02: OK {ok} / NG {ng}(実行 {n} 回)"); sys.exit(bool(ng))
