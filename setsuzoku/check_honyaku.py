# -*- coding: utf-8 -*-
"""接続試験04。￠ で降りて ゝ を試みる。可否は記号ではなく、対応の有無が決める(06.txt:204)。"""
import sys,os,tempfile,shutil
D=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D,D+'/../lang']; sys.dont_write_bytecode=True
import program as G
from keiro import hashiru
W=tempfile.mkdtemp(); ok=ng=0; n=0
def t(nm,c,i=""):
    global ok,ng
    if c: ok+=1
    else: ng+=1; print("NG",nm,i)
JISHO=open(f"{D}/../jisho/kikai.tmb",encoding="utf-8").read()
import subprocess
def run(*a,**k): return subprocess.run(a,capture_output=True,text=True,**k)
r=run("g++","-std=c++20","-Wall","-Wextra","-Werror","-O1",D+"/senban.cpp","-o",W+"/cpp"); t("C++ ビルド",r.returncode==0,r.stderr[:1500])
r=run("rustc","--edition","2021","-A","dead_code","-D","warnings","-O",D+"/senban.rs","-o",W+"/rs"); t("Rust ビルド",r.returncode==0,r.stderr[:2000])
CMD={"py":[sys.executable,D+"/senban.py"],"cpp":[W+"/cpp"],"rs":[W+"/rs"]}
def yaru(jun,jisho=f"{D}/../jisho/kikai.tmb",go="py"):
    global n; n+=1; d=f"{W}/{n}"; os.mkdir(d)
    hashiru({"A":(CMD[go],[jisho] if jisho else [])},d,mie={"R1":None},jun={"R1":jun})
    L=open(f"{d}/A.tmb",encoding="utf-8").read()
    H=[("A",l) for l in open(f"{d}/A.tmb.l1",encoding="utf-8").read().split("\n") if l]
    pr=G.load(JISHO+L)
    return L,H,G.check(pr),G.shoukai(pr,H)
NASHI=["●素材 ●位置A ●稼働","○切粉 ●位置B","●停止"]
ARI=["●素材 ●位置A ●稼働","○切粉 ●位置B\t切粉.質量=12:g 切粉.体積=4.5:mm³","●停止"]
L,H,e,sh=yaru(NASHI)
t("切粉も停止も同じ書き方で試せる",L.count("￠(Layer1) ゝ h")==3,L)
t("対応が無ければ三つとも空復帰",L.count("⇒ 《◫h》_A")==3 and "→ 質量" not in L,L)
t("空復帰でも違反ではない",not e,e); t("空復帰は記録票に値を要求しない",not sh,sh)
L,H,e,sh=yaru(ARI)
t("対応があれば訳せる","○切粉 ￠(Layer1) ゝ h → 質量[g]" in L and "○切粉 ￠(Layer1) ゝ h → 体積[mm³]" in L,L)
t("一つの ○ が二つの量になる",len([x for x in H if x[1].startswith("値\t")])==2,H)
t("訳せた ○ と訳せない ○ が同じ帳簿に並ぶ","→ 質量[g]" in L and "○停止 ￠(Layer1) ゝ h ⇒ 《◫h》_A" in L)
t("記号では区別していない",L.count("○切粉 ￠")==2 and L.count("○停止 ￠")==1 and "○停止" in L)
t("数値は帳簿に持ち帰らない",not any(G.suji(x["木"]) for x in G.load(L)) and "12" not in L and "4.5" not in L,L)
t("違反なし・照合も合う",not e and not sh,(e,sh))
# 訳せたと書いたのに値が無い帳簿を作ると、照合が見つける
pr=G.load(JISHO+L.replace("○停止 ￠(Layer1) ゝ h ⇒ 《◫h》_A","○停止 ￠(Layer1) ゝ h → 時刻[s]"))
t("訳せていないのに訳したと書くと分かる",[x[0] for x in G.shoukai(pr,H)]==["訳せていない"],G.shoukai(pr,H))
# 丸括弧でまとめて書いても、同じ照合が掛かる(値があれば通り、無ければ「訳せていない」)
for s_ in ("○停止 ￠(Layer1) ゝ h → (時刻[s])","○停止 ￠(Layer1) ゝ h → (時刻)[s]",
           "(○停止 ￠(Layer1) ゝ h) → 時刻[s]","(○停止 ￠(Layer1)) ゝ h → 時刻[s]"):
    pr=G.load(JISHO+L.replace("○停止 ￠(Layer1) ゝ h ⇒ 《◫h》_A",s_)); assert s_ in [x["文"] for x in pr]
    x=G.shoukai(pr,H); t("括弧つきでも値が無ければ分かる: "+s_,[z[:2] for z in x]==[("訳せていない","時刻")],x)
    x=G.shoukai(pr,H+[("A",H[0][1].split("\t")[0]+"\t"+next(l for l in pr if l["文"]==s_)["枠"]["断面"]+"\t停止.時刻\t1\ts\tR1")])
    t("括弧つきでも値があれば訳せている: "+s_,"訳せていない" not in [z[0] for z in x],x)
# 丸括弧の中を ; で並べた形は、量を一つずつ照合する
for s_ in ("○停止 ￠(Layer1) ゝ h → (時刻[s] ; 長さ[mm])","○停止 ￠(Layer1) ゝ h → (時刻 ; 長さ)[s]",
           "○停止 ￠(Layer1) ゝ h → ((時刻[s]) ; (長さ[mm]))"):
    pr=G.load(JISHO+L.replace("○停止 ￠(Layer1) ゝ h ⇒ 《◫h》_A",s_)); l=next(l for l in pr if l["文"]==s_)
    atai=lambda ry: ("A","値\t"+l["枠"]["断面"]+"\t停止."+ry+"\t1\ts\tR1")
    for motsu,nokori in (((),["時刻","長さ"]),(("時刻",),["長さ"]),(("長さ",),["時刻"]),(("時刻","長さ"),[])):
        x=G.shoukai(pr,H+[atai(r) for r in motsu])
        t(f"; で並べた量を一つずつ照合: {s_} 値={motsu}",[z[1] for z in x if z[0]=="訳せていない"]==nokori,x)
# 辞書の守り。帳簿へ書く前に、host 側で止まる
import subprocess
r=subprocess.run([sys.executable,D+"/senban.py",W+"/x.tmb",f"{D}/../jisho/seikatsu.tmb"],
                 input="@\t-\t観測\t●素材\n",capture_output=True,text=True)
t("辞書に無い流れは host 側で止まる","辞書に無い" in r.stderr and not os.path.exists(W+"/x.tmb"),r.stderr[-200:])
L2,_,e2,_=yaru(ARI,jisho=None)
t("辞書を渡さなければ host は止めない。検査器が見る","切削流AB ￠(Layer3)" in L2 and not e2)
t("辞書なしで検査器に掛けると宣言が無い",{x[0] for x in G.check(G.load(L2))}=={"R15"},[x[0] for x in G.check(G.load(L2))])
# 三つの言語で、帳簿も記録票も一字も変わらない
for go in ("cpp","rs"):
    for nm,j in (("対応なし",NASHI),("対応あり",ARI)):
        L2,H2,e2,s2=yaru(j,go=go)
        L1,H1,_,_=yaru(j)
        t(f"{go} {nm}: Python と同じ帳簿",L2==L1,[x for x in zip(L2.split(chr(10)),L1.split(chr(10))) if x[0]!=x[1]][:3])
        t(f"{go} {nm}: Python と同じ記録票",H2==H1,(H2,H1))
        t(f"{go} {nm}: 違反なし・照合も合う",not e2 and not s2,(e2,s2))
    r=run(*CMD[go],W+"/x.tmb",f"{D}/../jisho/seikatsu.tmb",input="@\t-\t観測\t●素材\n")
    t(f"{go} 辞書に無い流れは host 側で止まる",r.returncode!=0 and "辞書に無い" in r.stderr and not os.path.exists(W+"/x.tmb"),(r.returncode,r.stderr[-200:]))
shutil.rmtree(W); print(f"接続試験04: OK {ok} / NG {ng}(実行 {n} 回)"); sys.exit(bool(ng))
