# -*- coding: utf-8 -*-
"""接続試験03。03-C〜H を動かし、帳簿を TMB の検査器と記録票の照合に掛ける。"""
import sys,os,re,tempfile,shutil,subprocess,itertools
D=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D,D+'/../lang']; sys.dont_write_bytecode=True
import program as G
from keiro import hashiru
W=tempfile.mkdtemp(); ok=ng=0; n=0
def t(nm,c,i=""):
    global ok,ng
    if c: ok+=1
    else: ng+=1; print("NG",nm,i)
def kei(f):
    s=open(f"{D}/../proto03/{f}.tmb",encoding="utf-8").read(); i=s.index("契約:")
    return s[i:s.index("\n(",i)]+"\n"
FURI={"C":"ABC","D":"AC","E":"A","F":"A","G":"A B A′","H":"A B X"}
r=subprocess.run(["g++","-std=c++20","-Wall","-Wextra","-Werror","-O1",D+"/ba.cpp","-o",W+"/cpp"],capture_output=True,text=True); t("C++ ビルド",r.returncode==0,r.stderr[:2000])
r=subprocess.run(["rustc","--edition","2021","-A","dead_code","-D","warnings","-O",D+"/ba.rs","-o",W+"/rs"],capture_output=True,text=True); t("Rust ビルド",r.returncode==0,r.stderr[:3000])
CMD={"py":[sys.executable,D+"/ba.py"],"cpp":[W+"/cpp"],"rs":[W+"/rs"]}
def yakuwari(ba): return FURI[ba].split() if " " in FURI[ba] else list(FURI[ba])
def ugokasu(ba,wari,k):
    """役ごとの言語を wari で決めて一度動かし、(役の帳簿と記録票)を返す。"""
    global n; n+=1; d=f"{W}/{n}"; os.mkdir(d)
    y=yakuwari(ba)
    hashiru({x:(CMD[g]+[ba,x],[]) for x,g in zip(y,wari)},d,**k)
    return {x+s:open(f"{d}/{x}.tmb{s}",encoding="utf-8").read() for x in y for s in ("",".l1")}
SEKAI=[]                                     # 動かした世界。あとで割り当てを入れ替えて同じ世界を回す
def yaru(ba,**k):
    global n; n+=1; d=f"{W}/{n}"; os.mkdir(d)
    y=yakuwari(ba); SEKAI.append((ba,k))
    L=hashiru({x:(CMD["py"]+[ba,x],[]) for x in y},d,**k)
    R={x:open(f"{d}/{x}.tmb",encoding="utf-8").read() for x in y}
    R["記録票"]=[(x,l) for x in y for l in open(f"{d}/{x}.tmb.l1",encoding="utf-8").read().split("\n") if l]
    pr=G.load(kei("03"+ba.lower())+"".join(R[x] for x in y))
    e=G.check(pr); sh=G.shoukai(pr,R["記録票"])
    R["突合"]={(a,b) for a,b,_ in G.totsugou(pr)}
    return R,e,sh
def hashiru_all(nm,ba,**k):
    R,e,sh=yaru(ba,**k); t(f"{ba} {nm}: 違反なし",not e,e); t(f"{ba} {nm}: 記録票と帳簿が合う",not sh,sh); return R
MI=lambda **k: dict(mie=k)
# C 評価の相違。B は振動値、C は締結値を見る
R=hashiru_all("見ているものが違う","C",**MI(R1="●稼働",R2="●波形 ●振動値 ●閾値\t振動値=7.2 閾値=5",R3="●停止状態 ●締結値 ●下限\t締結値=45 下限=40"))
A=R["A"]
t("C 差は取るが、どちらが誤りとも書かない","『●評価差』_A" in A and "誤評価" not in A and "継続可" not in A.split("③")[-1])
t("C 理由は未確定のまま","《◫差の理由》_A" in A and "●判断_A(中断 ∣ ◫差の理由" in A)
t("C 理由の見立ては推定にとどまる","⟹ 《●経路の差[0.7] ●基準の差[0.3]》_A" in A)
t("C 二つの報告が帳簿に並ぶ",A.count("●report_{B→A}")>=1 and A.count("●report_{C→A}")>=2)
H={(m,c[1],c[2]):c[3] for m,l in R["記録票"] for c in [l.split("\t")] if c[0]=="値"}
HI=[(m,c[1],c[2]) for m,l in R["記録票"] for c in [l.split("\t")] if c[0]=="比"]
t("C 記録票から、別のものを見たことが分かる",[k[2] for k in H if k[0]=="B"]==["振動値","閾値"] and [k[2] for k in H if k[0]=="C"]==["締結値","下限"],sorted(H))
t("C 二人の計算が残る",HI==[("B","τB1","7.2>5"),("C","τC1","45>=40")],HI)
t("C A の記録票は空。自分では何も測っていない",not [x for x in R["記録票"] if x[0]=="A"])
R2=hashiru_all("評価が逆向きになる","C",**MI(R1="●稼働",R2="●波形 ●振動値 ●閾値\t振動値=4 閾値=5",R3="●停止状態 ●締結値 ●下限\t締結値=31 下限=40"))
t("C 値を変えて評価が入れ替わっても、差と書く","『●評価差』_A" in R2["A"] and "ゝ" not in R2["A"],R2["A"])
R2=hashiru_all("評価の字面が一致する","C",**MI(R1="●稼働",R2="●波形 ●振動値 ●閾値\t振動値=4 閾値=5",R3="●停止状態 ●締結値 ●下限\t締結値=45 下限=40"))
t("C 字面が同じなら一致と書き、意味の一致とは書かない","『●評価の一致』_A ⇒ ●判断_A(稼働維持" in R2["A"] and "評価差" not in R2["A"] and "ゝ" not in R2["A"],R2["A"])
R3=hashiru_all("Cの報告が届かない","C",ushinau=[("C","●report")],**MI(R1="●稼働",R2="●波形 ●振動値 ●閾値\t振動値=7.2 閾値=5",R3="●停止状態 ●締結値 ●下限\t締結値=45 下限=40"))
t("C 片方だけでは差も一致も書かない",not re.search("評価差|評価の一致",R3["A"]) and "《◫稼働継続の可否》_A" in R3["A"])
# D 目的の競合
R=hashiru_all("競合は残る","D",kikai=[{"R1":"●減速"}],**MI(R1="●稼働",R3="●締結値\t締結値=31"))
A=R["A"]
t("D 要求されても止めない","○稼働" not in A and "●判断_A(減速" in A)
t("D 競合も協働も続く","●〒_{A,C} ; 《●競合" in A)
t("D 二つの判断が並ぶ",re.search(r"●判断_A\(稼働維持 ∣ ◫安全性, (τA\d+)\) ; ●判断_A\(停止 ∣ ◫安全性, \1\)",A) is not None)
t("D C は同意しない","●判断_C(監視を続ける" in R["C"] and "《●競合(●目的_C, 稼働)[0.6]》_C" in R["C"])
t("D A は C の目的を、要求に添えられた形でだけ書く","●目的_C(安全維持))』_A" in A and "\n  ●目的_C" not in A)
R=hashiru_all("受諾が届かない","D",ushinau=[("C","●受諾")],kikai=[{"R1":"●減速"}],**MI(R1="●稼働",R3="●締結値\t締結値=31"))
t("D 受諾が無ければ 〒 を立てず、受諾候補も作らない",not re.search("〒_|受諾候補",R["A"]) and "《●競合" in R["A"])
# E 観測経路の変更
R=hashiru_all("Rs が切れて Rt へ","E",kikai=[{"R1":"●Rt","Rt":"●振動推定"}],**MI(R1="●Rs",Rs=None,Rt=None))
A=R["A"]
t("E 値が来なくても故障とは書かない","《◫Rs》_A" in A and not re.search("○Rs|⊘Rs|故障",A))
t("E 要求しただけでは経路は立たない",A.index("①【Rtを構成せよ】")<A.index("③ 『●Rt』_A") and "《◫Rt》_A" in A)
t("E 経路が変われば同じものかは未確認","《◫[振動値≡振動推定]》" in A and "●振動値′[0.6]" in A)
t("E 見出しの経路が替わる",[x for x in A.split("\n") if x.startswith("(A,")]==["(A, R1, τA1):","(A, Rs, τA2):","(A, Rs, τA3):","(A, R1, τA4):","(A, R1, τA5):","(A, Rt, τA6):"],[x for x in A.split("\n") if x.startswith("(A,")])
R,e,sh=yaru("E",kikai=[{}],**MI(R1="●Rs",Rs=None,Rt=None))
t("E 構成しても立たなければ使わない",not e and "(A, Rt," not in R["A"] and R["A"].rstrip().endswith("《◫Rt》_A"),(e,R["A"][-120:]))
# 成立を観測せずに見出しへ使うと R11。手で書いた帳簿で確かめる
e={x[0] for x in G.check(G.load("(A, R1, τA1):\n  ①【Rtを構成せよ】 → 《◫Rt》_A\n\n(A, Rt, τA2):\n  ③ 『●振動推定』_A"))}
t("E 成立を観測せずに使うと R11",e=={"R11"},e)
# F 停止を判断しても機械が動く
R=hashiru_all("二度目で止まる","F",kikai=[{"R1":"●稼働"},{"R1":"●停止"}],**MI(R1="●稼働 ●超過"))
A=R["A"]
t("F 命じても、見るまでは止まったと書かない",A.index("①【停止せよ】")<A.index("③ 『●稼働』_A")<A.index("③ 『●停止』_A"))
t("F 判断は取り消さず、次の判断を足す",A.count("●判断_A(停止 ∣ ◫原因")==1 and "●判断_A(電源を切る" in A)
t("F 予測と記録を照合する","《●停止[0.9]》 ≟ 〔●稼働 ∎〕" in A)
t("F 止まってからも理由は未確定","●稼働 → ○稼働 ; ●停止" in A and A.rstrip().endswith("M_A(○停止)"))
R=hashiru_all("最後まで止まらない","F",kikai=[{"R1":"●稼働"},{"R1":"●稼働"}],**MI(R1="●稼働 ●超過"))
t("F 止まらないまま終われる","○稼働" not in R["A"] and R["A"].count("《◫停止しない理由》_A")==2)
# G 主体の再生成
R=hashiru_all("記録は渡り、効力は渡らない","G",**MI(R1="●稼働"))
t("G A′ は記録を A のものとして読む","③ 『●記録_{A→A′}(○〒_{A,B}, ○判断_A, ○稼働)』_{A′}" in R["A′"])
t("G 拘束は継がず、立て直す","《◫稼働′ ◫〒_{A′,B}》_{A′}" in R["A′"] and "『●受諾_{B→A′}(原因分析)』_{A′} ⇒ ●〒_{A′,B}" in R["A′"])
t("G 同一性は未確認のまま","《◫[A≡A′]》" in R["A′"] and "●判断_B(受諾 ∣ ◫[A≡A′]" in R["B"])
t("G B は A との履歴を材料にできる","○先行履歴_B ↺" in R["B"])
t("G 旧主体の帳簿と新主体の帳簿が別に残る","(A, R1," in R["A"] and "(A′, R1," in R["A′"] and "判断_A" not in R["A′"].split("③")[0])
# H 拘束の終了と関係残響
R=hashiru_all("終わっても履歴は残る","H",**MI(R1="●稼働"))
A=R["A"]
t("H 終了受諾を受けてから ○ にする",A.index("① ●終了提案")<A.index("③ 『●終了受諾_{B→A}(〒_{A,B})』_A")<A.index("⇒ ○〒_{A,B}"))
t("H 同じ提案でも履歴で受け止めが変わる","『●提案_{B→A}(点検)』_A + ○〒_{A,B} ↺ ⇒ 『●受諾候補』_A" in A and "『●提案_{X→A}(点検)』_A ⇒ 『●単なる提案』_A" in A)
t("H 終わった拘束を ● に戻さない",A.count("●〒_{A,B}")==1 and A.index("●〒_{A,B}")<A.index("○〒_{A,B}"))
R=hashiru_all("終了受諾が届かない","H",ushinau=[("B","●終了受諾")])
t("H 届くまで拘束は続く","○〒_{A,B}" not in R["A"] and R["A"].count("●〒_{A,B}")==2)
t("H 当事者で位相が食い違う",("拘束の記載差","〒_{A,B}") in R["突合"],R["突合"])
R=hashiru_all("提案が二つとも届かない","H",ushinau=[("B","●提案"),("X","●提案")])
t("H 提案が無ければ、受け止めを書かない","○〒_{A,B}" in R["A"] and not re.search("●提案|受諾候補|単なる提案|辞退",R["A"]),R["A"])
# ── 割り当ての入れ替え ──────────────────────────────
# 上の世界に、通っていない枝と値の書き方を通す世界を足す。ここで見るのは、言語を替えても同じになることだけ
C3=dict(R1="●稼働",R2="●波形 ●振動値 ●閾値\t振動値=7.2 閾値=5",R3="●停止状態 ●締結値 ●下限\t締結値=45 下限=40")
D2=dict(R1="●稼働",R3="●締結値\t締結値=31")
def L(*x): return dict(ushinau=list(x))
TASU=[
 ("C",MI(**{**C3,"R1":None})), ("C",{**MI(**C3),**L(("A","●照会_{A→B}"))}), ("C",MI(**{**C3,"R2":None})),
 ("C",{**MI(**C3),**L(("C","●report_{C→A}(●締結値"))}),
 ("C",MI(**{**C3,"R2":"●波形 ●振動値 ●閾値\t振動値=12345.6:mm/s 閾値=0.00001:mm/s"})),
 ("C",MI(**{**C3,"R2":"●波形 ●振動値 ●閾値\t振動値=0.1 閾値=0.0001 a=1e15 b=-0 c=999999999999999.9 d=100 e=0 f=-2.5e-7 g=123456789012345678 h=100000000000000"})),
 ("C",{**MI(**C3),"futae":[("B","●report")]}), ("C",{**MI(**C3),"fucho":[("A","●照会_{A→B}")]}),
 ("D",MI(**{**D2,"R1":None})), ("D",MI(**{**D2,"R3":None})),
 ("D",{**MI(**D2),**L(("C","●停止要求"))}), ("D",{**MI(**D2),**L(("A","●回答"))}), ("D",dict(kikai=[{"R1":None}],**MI(**D2))),
 ("E",MI(R1=None)), ("E",MI(R1="●Rs",Rs="●振動値")),
 ("E",dict(kikai=[{"R1":"●Rt","Rt":None}],**MI(R1="●Rs",Rs=None,Rt=None))),
 ("F",MI(R1=None)), ("F",MI(R1="●稼働")), ("F",dict(kikai=[{"R1":None}],**MI(R1="●稼働 ●超過"))),
 ("G",MI(R1=None)), ("G",L(("B","●受諾_{B→A}("))), ("G",L(("B","●受諾_{B→A′}"))),
 ("G",L(("A","●記録"))), ("G",L(("A′","●委託"))),
 ("H",L(("B","●受諾_{B→A}"))), ("H",L(("A","●委託"))), ("H",L(("A","●終了提案"))),
 ("H",L(("X","●提案"))), ("H",L(("B","●提案"))),
]
chigai=0; kazu=0
for ba,k in SEKAI+TASU:
    y=yakuwari(ba); moto=ugokasu(ba,["py"]*len(y),k)
    for wari in itertools.product(("py","cpp","rs"),repeat=len(y)):
        if set(wari)=={"py"}: continue
        kazu+=1; a=ugokasu(ba,wari,k); d=[x for x in moto if a[x]!=moto[x]]
        if d:
            chigai+=1
            if chigai<=5: print("違い",ba,wari,d,[z for z in zip(a[d[0]].split("\n"),moto[d[0]].split("\n")) if z[0]!=z[1]][:2])
t(f"割り当ての入れ替え × 世界{len(SEKAI+TASU)} で帳簿と記録票が一字も変わらない",chigai==0,(chigai,kazu))
t("入れ替えは全通り",{b:3**len(yakuwari(b)) for b in FURI}=={"C":27,"D":9,"E":3,"F":3,"G":27,"H":27} and kazu==sum(3**len(yakuwari(b))-1 for b,_ in SEKAI+TASU),kazu)
# ── 使わずに終わった受領。主体の名前が A′ のときも、場には _{A′} で添える ──
def uke(R): return [l.strip() for x in ("A","B","A′") for l in R[x].split("\n") if "受領(" in l]
for nm,tomo,aru in (("記録が二重","A","●記録"),("受諾が二重","B","●受諾_{B→A′}")):
    moto=None
    for g in CMD:
        R=ugokasu("G",[g]*3,dict(futae=[(tomo,aru)])); e=G.check(G.load(kei("03g")+"".join(R[x] for x in ("A","B","A′"))))
        t(f"G {nm}({g}): 違反なし",not e,e)
        t(f"G {nm}({g}): 受領が A′ の場に残る",len(uke(R))==1 and uke(R)[0].endswith("』_{A′}"),uke(R))
        moto=moto or R; t(f"G {nm}({g}): 帳簿が Python と同じ",R==moto)
# 経路の世界では作れない残り方(使わない報告・宛先違い・環境判定)は、A′ に直接渡す
TODOKU=["@\tZ1\t報告\t●提案_{X→A′}(点検)","@\tZ2\t報告\t●提案_{X→A}(点検)","@\tZ3\t環境判定\t●環境判定(Z3, 機構エラー)","▷\t作業窓の終わり"]
moto=None
for g in CMD:
    n+=1; p=f"{W}/{n}.tmb"
    subprocess.run(CMD[g]+["G","A′",p],input="".join(x+"\n" for x in TODOKU[-1:]+TODOKU),capture_output=True,text=True,encoding="utf-8",check=True)
    s=open(p,encoding="utf-8").read(); e=G.check(G.load(s)); L=[l.strip() for l in s.split("\n") if l.startswith("  ③")]
    t(f"G 残り方三つ({g}): 違反なし",not e,e)
    t(f"G 残り方三つ({g}): どれも _{{A′}}",len(L)==3 and all(l.endswith("』_{A′}") for l in L),L)
    t(f"G 残り方三つ({g}): 受領の名前は §4 の表の形",L==["③ 『"+x+"』_{A′}" for x in ("●提案_{X→A′}(点検)","●宛先違いの受領(Z2)","●環境判定(Z3, 機構エラー)")],L)
    moto=moto or s; t(f"G 残り方三つ({g}): 帳簿が Python と同じ",s==moto)
# ── A′ の控えの番号は D1(断面のラベル τD1 と同じ D)。A′ の ① が受領の行に番号で載っても読める ──
for nm,k,basho,gyou in (("A′ の委託に経路が不調を知らせる",dict(fucho=[("A′","●委託")]),"A′","③ 『●環境判定(D1, 機構エラー)』_{A′}"),
                        ("A′ の委託が二重に届く",dict(futae=[("A′","●委託")]),"B","③ 『●重複受領(D1)』_B")):
    moto=None
    for g in CMD:
        R=ugokasu("G",[g]*3,k); moto=moto or R
        pr=G.load(kei("03g")+"".join(R[x] for x in ("A","B","A′"))); e=G.check(pr)
        sh=G.shoukai(pr,[(x,l) for x in ("A","B","A′") for l in R[x+".l1"].split("\n") if l])
        L=[l.strip() for l in R[basho].split("\n")]
        t(f"G {nm}({g}): 違反なし",not e,e)
        t(f"G {nm}({g}): 記録票と帳簿が合う",not sh,sh)
        t(f"G {nm}({g}): 番号は D1 で、表の名前で残る",L.count(gyou)==1,L)
        t(f"G {nm}({g}): 帳簿と記録票が Python と同じ",R==moto)
# ── 二文字の名前と、下付き数字の名前。場の添え方と断面のラベルが三言語で同じになること ──
# 場面の役にこういう名前は無いので、TMC を直接呼ぶ
for i_,(na,yobi) in enumerate((("AB","二文字の名前"),("A₁","下付き数字の名前"))):
    b=f"{W}/na{i_}"
    open(b+".cpp","w",encoding="utf-8").write('#include "'+D+'/tmc.hpp"\nint main(int,char**v){tmc::Shutai s("'+na+'","R1",v[1]); s.danmen(); s.yakusu("◫idea","h","時刻"); s.atsumeru({}); s.owaru();}')
    open(b+".rs","w",encoding="utf-8").write('#[path="'+D+'/tmc.rs"] mod tmc; fn main(){let v:Vec<String>=std::env::args().collect(); let mut s=tmc::Shutai::new("'+na+'","R1",&v[1]); s.danmen(); let _=s.yakusu("◫idea","h","時刻"); s.atsumeru([]); s.owaru();}')
    open(b+".py","w",encoding="utf-8").write('import sys; sys.path.insert(0,'+repr(D)+'); sys.dont_write_bytecode=True\nfrom tmc import *\ns=Shutai('+repr(na)+',"R1",sys.argv[1]); s.danmen(); s.yakusu("◫idea","h","時刻"); s.atsumeru(); s.owaru()')
    for c in (["g++","-std=c++20","-Wall","-Wextra","-Werror",b+".cpp","-o",b+"_cpp"],["rustc","--edition","2021","-A","warnings",b+".rs","-o",b+"_rs"]):
        r=subprocess.run(c,capture_output=True,text=True); t(f"{yobi}の試験がビルドできる",r.returncode==0,r.stderr[:2000])
    moto=None
    for g,c in (("py",[sys.executable,b+".py"]),("cpp",[b+"_cpp"]),("rs",[b+"_rs"])):
        p=f"{b}_{g}.tmb"
        subprocess.run(c+[p],input="@\tZ1\t報告\t●提案_{X→"+na+"}(点検)\n▷\t作業窓の終わり\n",capture_output=True,text=True,encoding="utf-8",check=True)
        s=open(p,encoding="utf-8").read(); e=G.check(G.load(s))
        t(f"{yobi}({g}): 違反なし",not e,e)
        t(f"{yobi}({g}): 場は括らず _{na}、ラベルは τ{na}",s.count("_"+na)==2 and "_{"+na+"}" not in s and f"τ{na}1" in s and f"τ{na}2" in s,s)
        moto=moto or s; t(f"{yobi}({g}): 帳簿が Python と同じ",s==moto,s)
shutil.rmtree(W); print(f"接続試験03: OK {ok} / NG {ng}(実行 {n} 回)"); sys.exit(bool(ng))
