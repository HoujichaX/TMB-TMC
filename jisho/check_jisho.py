# -*- coding: utf-8 -*-
"""Layer2 の辞書。普遍コアはそのままで、辞書だけを差し替えられるか(07.txt:§5)。"""
import sys,os
D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D+'/../lang'); sys.dont_write_bytecode=True
import program as G
rd=lambda f: open(f"{D}/{f}.tmb",encoding="utf-8").read()
KIKAI, SEIKATSU, ICHI = rd("kikai"), rd("seikatsu"), rd("ichinichi")
A = open(f"{D}/../proto03/03a.tmb",encoding="utf-8").read()
ok=ng=0
def t(nm,c,i=""):
    global ok,ng
    if c: ok+=1
    else: ng+=1; print("NG",nm,i)
def e(s,off=()): return {(x[0],x[3][:28]) for x in G.check(G.load(s),off)}
t("機械辞書だけで違反なし",not e(KIKAI))
t("生活辞書だけで違反なし",not e(SEIKATSU))
t("二つの辞書を同時に載せても衝突しない",not e(KIKAI+SEIKATSU))
t("生活辞書＋一日で違反なし",not e(SEIKATSU+ICHI))
t("機械辞書に差し替えると、生活の流れは宣言が無い",{x for x,_ in e(KIKAI+ICHI)}=={"R15"},e(KIKAI+ICHI))
t("辞書を外すと同じく宣言が無い",{x for x,_ in e(ICHI)}=={"R15"},e(ICHI))
t("規則を外せば消える",not {x for x,_ in e(ICHI,("R15",))} & {"R15"})
# 同じ名前を別の作用列で宣言する。辞書を混ぜると起きる
FUTATSU=SEIKATSU+"辞書:\n  〘 ●材料 → 加工 → ●部品 〙 =: 料理流\n"
t("同じ名前を別の作用列で宣言すると分かる",{x for x,_ in e(FUTATSU)}=={"R14"},e(FUTATSU))
t("同じ宣言が二度あるのは構わない",not e(SEIKATSU+SEIKATSU))
# 辞書には 〘 〙 =: 以外を置けない
t("辞書に主張は置けない",{x for x,_ in e("辞書:\n  ●稼働\n")}=={"R8"})
t("辞書に契約は置けない",{x for x,_ in e("辞書:\n  ①【停止せよ】 ↛ ●中断\n")}=={"R8"})
t("契約に宣言は置けない",{x for x,_ in e("契約:\n  〘 ●材料 → 加工 〙 =: 加工流\n")}=={"R8"})
# 帳簿の中の宣言も辞書として効く(03-A は R1 を帳簿で宣言している)
t("帳簿の中の宣言でも展開できる",not e(A+"\n(A, R1, τA8):\n  R1 ￠(Layer3)\n"))
t("宣言していない流れは展開できない",{x for x,_ in e(A+"\n(A, R1, τA8):\n  加工流 ￠(Layer3)\n")}=={"R15"})
t("機械辞書を足せば展開できる",not e(KIKAI+A+"\n(A, R1, τA8):\n  加工流 ￠(Layer3)\n"))
t("帳簿の宣言と辞書が食い違えば分かる",{x for x,_ in e(KIKAI+A.replace("〘 ●機械 → 検出 → 変換 → 伝送 → 受領 〙 =: R1","〘 ●機械 → 検出 〙 =: 観測流"))}=={"R14"})
# 数値は辞書にも帳簿にも入れない
t("辞書に数値を書くと往復則",{x for x,_ in e("辞書:\n  〘 ●材料 → 加工 → 3.8 〙 =: 加工流\n")}=={"R13"})
print(f"Layer2 辞書: OK {ok} / NG {ng}"); sys.exit(bool(ng))
