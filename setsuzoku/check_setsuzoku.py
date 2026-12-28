# -*- coding: utf-8 -*-
"""接続試験01。A=C++、B=Python、C=Rust を別々のプロセスで動かし、残った帳簿を TMB の検査器に掛ける。"""
import sys,os,re,subprocess,tempfile
D=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D,D+'/../lang']; sys.dont_write_bytecode=True
import program as G
from keiro import hashiru
W=tempfile.mkdtemp(); ok=ng=0
def t(nm,c,i=""):
    global ok,ng
    if c: ok+=1
    else: ng+=1; print("NG",nm,i)
def sh(*a): return subprocess.run(a,capture_output=True,text=True)
r=sh("g++","-std=c++20","-Wall","-Wextra","-Werror","-O1",D+"/a.cpp","-o",W+"/a"); t("C++ がビルドできる",r.returncode==0,r.stderr)
r=sh("rustc","--edition","2021","-A","dead_code","-O",D+"/c.rs","-o",W+"/c"); t("Rust がビルドできる",r.returncode==0,r.stderr)
TMB=open(D+'/../proto03/03b.tmb',encoding='utf-8').read()
KEIYAKU=TMB[TMB.index("契約:"):TMB.index("(A, R1, τA1)")]+"  ①【電源を切れ】 ↛ ●中断\n"
def siki(s,me):
    """見出し(主体が me)ごとの式の並び。空白の揺れと注釈は落とす。"""
    out=[]
    for l in s.split("\n"):
        l=l.split("#")[0].strip()
        m=re.match(r"\(([^,]+),.*\):$",l)
        if l=="契約:": cur=None
        elif m: cur=m[1]; (out.append(l) if cur==me else None)
        elif l and cur==me: out.append(l)
    return out
def yaru(nm,mode="通常",**k):
    d=f"{W}/{nm}"; os.mkdir(d)
    log=hashiru({"B":([sys.executable,D+"/b.py"],[mode]),"C":([W+"/c"],[]),"A":([W+"/a"],[])},d,**k)
    L={x:open(f"{d}/{x}.tmb",encoding="utf-8").read() for x in "ABC" if os.path.exists(f"{d}/{x}.tmb")}
    pr=G.load(KEIYAKU+"\n".join(L.values())); e=G.check(pr); z={(a,n) for a,n,_ in G.totsugou(pr)}
    t(nm+": 違反なし",not e,e)
    return L,z,log
RB=[("B","●report")]; SAI=[("A","●再送要求")]; J=("受領記録なし","再送要求_{A→B}")
K={}
K["B1"],z1,_=yaru("経路で失われた",ushinau=RB+SAI)
K["B2"],z2,_=yaru("まだ出していない","分析中")
K["B3"],z3,_=yaru("辞退した","辞退",ushinau=[("B","●辞退")]+SAI)
K["B4"],z4,_=yaru("Bが帳簿ごと落ちた","落ちる")
kaita=siki(TMB,"A")
for k in K: t(f"{k}: 動かして残った A の帳簿が、03-B に手で書いたものと一字ずつ同じ",siki(K[k]["A"],"A")==kaita,[x for x in zip(siki(K[k]["A"],"A"),kaita) if x[0]!=x[1]][:3])
t("C の帳簿も 03-B と同じ",siki(K["B1"]["C"],"C")==siki(TMB,"C"),siki(K["B1"]["C"],"C"))
t("B4 では B の帳簿が残っていない","B" not in K["B4"])
R="report_{B→A}"
t("突合 B1",z1=={J,("受領記録なし",R)},z1); t("突合 B2",z2=={("発行記録なし",R)},z2)
t("突合 B3",z3=={J,("受領記録なし","辞退_{B→A}"),("発行記録なし",R)},z3)
t("突合 B4",z4=={("照合不能",x) for x in (R,"受諾_{B→A}","委託_{A→B}","再送要求_{A→B}")},z4)

L,z,_=yaru("すべて届いた"); A=L["A"]
t("届けば待機も再送もしない",not re.search("再送要求|待機",A) and "『●受諾候補』_A" in A,A); t("届けば食い違いは無い",not z,z)
t("使わないものも受領は残る","③ 『[A,B]〒(" in L["B"],L["B"])
L,z,_=yaru("止めた後に届いた",okurasu=RB,ushinau=SAI); A=L["A"]
late=[l for l in siki(open(D+'/../proto03/03b_late.tmb',encoding='utf-8').read(),"A")]
t("遅れて届いても前の行は変わらない",siki(A,"A")[:len(kaita)]==kaita)
t("続きは 03b_late と同じ事後検証",siki(A,"A")[len(kaita):]==late,siki(A,"A")[len(kaita):])
L,z,_=yaru("二重に届いた",futae=RB); A=L["A"]
t("二重は根拠を増やさない",A.count("『●受諾候補』_A")==1 and A.count("③ 『●report_{B→A}")==1 and "●重複受領(B2)" in A,A)
L,z,_=yaru("経路が不調を知らせた",fucho=[("A","●委託_{A→B}")]); A=L["A"]
t("機構エラーは相手の拒否にならない","●環境判定(A1, 機構エラー)" in A and "拒否" not in A,A); t("相手には何も届いていない","委託" not in L["B"],L["B"])
L,z,_=yaru("命令しても止まらない",kikai=["●稼働","●中断"]); A=L["A"]
t("動いている間は止まったと書かない",A.index("●判断_A(電源を切る")<A.index("③ 『●中断』_A") and A.count("●稼働 → ○稼働")==1 and "●判断_A(中断 ∣ ◫安全性" in A,A)
L,z,_=yaru("最後まで止まらない",kikai=["●稼働","●稼働"]); t("止まらないまま終われる","●稼働 → ○稼働" not in L["A"] and "《◫停止しない理由》_A" in L["A"])
L,z,_=yaru("命令の後、自分の経路が切れた",kikai=[None]); t("見えなければ 《◫中断》 のまま","『●中断』" not in L["A"] and siki(L["A"],"A")[-1]=="《◫中断》_A",siki(L["A"],"A")[-3:])
L,z,_=yaru("Bの波形が来ない",mie={"R2":None}); t("材料が無ければ B は報告を作らない","●report" not in L["B"] and "●辞退_{B→A}" in L["B"])

# B も、使わない受領を §4 の表の名前で残す。二重・宛先違い・環境判定を b.py に直接渡す
p=W+"/b_uke.tmb"
r=subprocess.run([sys.executable,D+"/b.py",p,"通常"],capture_output=True,text=True,encoding="utf-8",
    input="".join(x+"\n" for x in ("@\tZ1\t報告\t●提案_{X→A}(点検)","@\tZ2\t環境判定\t●環境判定(Z2, 機構エラー)",
                                   "@\tZ3\t報告\t●提案_{X→B}(点検)","@\tZ3\t報告\t●提案_{X→B}(点検)","▷\t作業窓の終わり")))
s=open(p,encoding="utf-8").read(); gyou=[l.strip() for l in s.split("\n") if l.startswith("  ③")]
t("B の受領の名前は §4 の表の形",gyou==["③ 『●宛先違いの受領(Z1)』_B","③ 『●環境判定(Z2, 機構エラー)』_B","③ 『●提案_{X→B}(点検)』_B","③ 『●重複受領(Z3)』_B"],(gyou,r.stderr[-300:]))
e=G.check(G.load(s)); t("B の受領: 違反なし",not e,e)

# 型の側: 未着と控えを、成否として読めないこと。対照として、正しい形は通ること
def cpp(b):
    f=W+"/x.cpp"; open(f,"w").write('#include "'+D+'/tmc.hpp"\nusing namespace tmc; int main(){'+b+'}'); return sh("g++","-std=c++20","-fsyntax-only",f)
def rs(b):
    f=W+"/x.rs"; open(f,"w").write(f'#[path="{D}/tmc.rs"] mod tmc; use tmc::*; fn main(){{ let mut s=Shutai::new("A","R1","/dev/null"); {b} }}'); return sh("rustc","--edition","2021","-A","warnings","--emit=metadata","-o",W+"/x.rmeta",f)
t("C++ 対照",cpp('Shutai s("A","R1","x"); auto h=s.dasu("B","x"); (void)h; Matsu<int> m=Michaku{"x"}; return m.index();').returncode==0)
r=cpp('Michaku m{"x"}; if(m) return 1;'); t("C++ 未着を条件に書けない",r.returncode!=0 and "deleted" in r.stderr,r.stderr[:200])
r=cpp('Shutai s("A","R1","x"); if(s.dasu("B","x")) return 1;'); t("C++ 出したことを成功と読めない",r.returncode!=0 and "deleted" in r.stderr,r.stderr[:200])
r=rs('let _=s.dasu("B","x");'); t("Rust 対照",r.returncode==0,r.stderr[:300])
r=rs('if s.dasu("B","x") {}'); t("Rust 出したことを成功と読めない",r.returncode!=0 and "E0308" in r.stderr,r.stderr[:200])
r=rs('let Uke::Todoita(m)=s.matsu(); drop(m);'); t("Rust 未着の場合を書かないと通らない",r.returncode!=0 and "E0005" in r.stderr,r.stderr[:200])
import tmc
try: bool(tmc.Michaku("x")); v=False
except TypeError: v=True
t("Python 未着を真偽にすると止まる(実行時)",v)
s="●受諾_{B→A}(●委託_{X→Y})"; t("宛先は外側だけを見る",tmc.okuri(s)==("B","A"))
# 検査器が素通しでないことの確認: 沈黙を拒否に変えた A を作って掛ける
src=open(D+"/a.cpp",encoding="utf-8").read(); m='a.dasu("B", "●再送要求_{A→B}(原因分析)"); a.kaku("《◫report_{B→A}》_A");'; assert src.count(m)==1
os.mkdir(W+"/w"); open(W+"/w/a.cpp","w",encoding="utf-8").write(src.replace(m,'a.kaku("《◫report_{B→A}》_A → ○拒否_{B→A}");').replace('"tmc.hpp"',f'"{D}/tmc.hpp"'))
sh("g++","-std=c++20",W+"/w/a.cpp","-o",W+"/w/a"); os.mkdir(W+"/w/o")
hashiru({"B":([sys.executable,D+"/b.py"],["通常"]),"C":([W+"/c"],[]),"A":([W+"/w/a"],[])},W+"/w/o",ushinau=RB)
e={x[0] for x in G.check(G.load(KEIYAKU+"".join(open(f"{W}/w/o/{x}.tmb",encoding="utf-8").read() for x in "ABC")))}
t("タイムアウトを拒否と書く A は検出される","R2" in e,e)
import shutil; shutil.rmtree(W)
print(f"接続試験01: OK {ok} / NG {ng}"); sys.exit(bool(ng))
