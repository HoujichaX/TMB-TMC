# -*- coding: utf-8 -*-
"""03-A の三つの役(Python)。使い方: yaku.py 役 帳簿の書き先"""
import sys
from tmc import *
todoku = lambda x: isinstance(x, Todoita)
def A(a):
    a.danmen(); a.kaku("〘 ●機械 → 検出 → 変換 → 伝送 → 受領 〙 =: R1"); x = a.miru()
    if not todoku(x): a.kaku("《◫稼働 ◫振動値》_A"); return
    a.kaku(f"③ 『{x.siki}』_A"); cho = a.kurabe("振動値", ">", "閾値")
    a.kaku(f"▽^{{(A,R1,τA1)}}(●振動値, ●閾値) → 『●{'超過' if cho else '範囲内'}』_A")
    if not cho: a.kaku("『●範囲内』_A ⇒ ●判断_A(稼働維持 ∣ ◫, τA1)"); return
    for s in ("P(●超過) → ＊異常", "《◫原因 ◫安全性》_A", "●問題_A(振動異常)", "●目的_A(正常稼働)", "●目標_A(復旧 ∣ 振動値が閾値未満)"): a.kaku(s)
    a.danmen()
    a.dasu("B", "●委託_{A→B}(原因分析)"); a.dasu("C", "●委託_{A→C}(安全評価)")
    a.dasu("B", "[A,B]〒(●原因分析 ∣ 原因の報告まで, 観測値を共有, 復旧の可否は含まない, 《◫[ゝ_A(原因)≡ゝ_B(原因)]》)")
    a.dasu("C", "[A,C]〒(●安全評価 ∣ 安全条件の報告まで, 観測値を共有, 判断は各自, 《◫[ゝ_A(安全性)≡ゝ_C(安全性)]》)")
    a.kaku("《◫受諾_{B→A} ◫受諾_{C→A}》_A")

    u = dict(zip("BC", a.atsumeru("●受諾_{B→A}", "●受諾_{C→A}"))); a.danmen()
    kita = [k for k in "BC" if todoku(u[k])]
    if kita: a.kaku("③ 『" + " ".join(u[k].siki for k in kita) + "』_A")
    for k in kita: a.kaku(f"『{u[k].siki}』_A ⇒ ●〒_{{A,{k}}}")
    for k in kita: a.kaku(f"●〒_{{A,{k}}} ∎ ⇒ M_A(○〒_{{A,{k}}})")
    for k in "BC":
        if k not in kita: a.kaku(f"《◫受諾_{{{k}→A}}》_A")
    rireki = lambda k: f" + ○〒_{{A,{k}}} ↺" if k in kita else ""   # 受諾を受けていない拘束は根拠にしない

    b, c = a.atsumeru("●report_{B→A}", "●report_{C→A}"); t = a.danmen()
    if todoku(b) or todoku(c): a.kaku("③ 『" + " ".join(x.siki for x in (b, c) if todoku(x)) + "』_A")
    if todoku(b): a.kaku(f"『{b.siki}』_A{rireki('B')} ⇒ 『●受諾候補』_A")
    else: a.kaku("《◫report_{B→A}》_A")
    a.kaku("《●影響(●稼働, ●機械, ●目的_A, 振動値が閾値未満, 阻害)》_A"); a.kaku("●影響評価_A(●影響 ∣ R1, 阻害)")
    if todoku(b): a.kaku("『●受諾候補』_A ⟹ 《●復旧実行[0.4] ●追加観測[0.4] ●中断[0.2]》_A")
    a.kaku(f"《◫安全性》_A{rireki('C')} ⇒ ●判断_A(中断 ∣ ◫, {t})"); a.kaku(f"●判断_A(追加観測 ∣ ◫, {t})")
    a.dasu("世界", "【停止せよ】", " → 《◫中断》_A"); a.dasu("C", "●委託_{A→C}(停止状態で再評価)")

    a.danmen(); y = a.miru()
    if todoku(y):
        a.kaku(f"③ 『{y.siki}』_A"); a.kaku("●稼働 → ○稼働 ; ●中断" if y.siki == "●中断" else "《◫停止しない理由》_A")
    else: a.kaku("《◫中断》_A")

    r, = a.atsumeru("●report_{C→A}"); t = a.danmen()
    if not todoku(r): a.kaku(f"《◫report_{{C→A}}》_A + ▷作業窓の終わり ⇒ ●判断_A(中断維持 ∣ ◫安全性, {t})"); return
    a.kaku(f"③ 『{r.siki}』_A")
    if not r.siki.startswith("●report_{C→A}(●安全条件の充足 "): a.kaku(f"『{r.siki}』_A{rireki('C')} ⇒ ●判断_A(中断維持 ∣ ◫復旧の時期, {t})"); return
    a.kaku(f"『{r.siki}』_A{rireki('C')} ⇒ ●判断_A(復旧実行 ∣ ◫, {t})")
    a.dasu("世界", "【復旧せよ】", " → 《◫復旧完了》_A"); a.kaku("《●復旧完了[0.8]》_A")

    t = a.danmen(); y = a.miru()
    if todoku(y) and y.siki.startswith("●復旧完了"):
        for s in (f"③ 『{y.siki}』_A", "●中断 → ○中断 ; ●稼働′", "《●復旧完了[0.8]》 ≟ 〔●復旧完了 ∎〕", "〔●復旧完了 ∎〕 ⇒ M_A(○復旧完了)", "〔●判断_A ∎〕 ⇒ M_A(○判断_A)"): a.kaku(s)
        return
    if todoku(y): a.kaku(f"③ 『{y.siki}』_A"); a.kaku(f"《●復旧完了[0.8]》 ≟ 〔{y.siki} ∎〕")
    else: a.kaku("《◫復旧完了》_A")
    a.kaku(f"《◫復旧しない理由》_A ⇒ ●判断_A(人間へ返却 ∣ ◫復旧しない理由, {t})")
def B(b):
    x, = b.atsumeru("●委託_{A→B}")
    if not todoku(x): return
    t = b.danmen(); b.kaku(f"③ 『{x.siki}』_B"); b.kaku("●目的_B(原因特定)")
    b.kaku(f"『{x.siki}』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫, {t})"); b.dasu("A", "●受諾_{B→A}(原因分析)")
    b.danmen(); y = b.miru()
    if not todoku(y): b.kaku("《◫波形 ◫原因》_B"); return
    mi = "《●軸受摩耗[0.7] ●緩み[0.3]》"
    b.kaku(f"③ 『{y.siki}』_B"); b.kaku(f"『{y.siki}』_B ⟹ {mi}_B"); b.kaku("《◫原因》_B")
    b.dasu("A", f"●report_{{B→A}}({mi} ∣ R2)"); b.kaku("〔●判断_B ∎〕 ⇒ M_B(○判断_B)")
def C(c):
    x, = c.atsumeru("●委託_{A→C}(安全評価")
    if not todoku(x): return
    t = c.danmen(); c.kaku(f"③ 『{x.siki}』_C"); c.kaku("●目的_C(安全維持)")
    c.kaku(f"『{x.siki}』_C + ○先行履歴_C ↺ ⇒ ●判断_C(受諾 ∣ ◫, {t})"); c.dasu("A", "●受諾_{C→A}(安全評価)")
    c.danmen(); y = c.miru()
    if todoku(y): c.kaku(f"③ 『{y.siki}』_C")
    c.kaku("《◫安全性》_C"); c.dasu("A", "●report_{C→A}(《◫安全性》 ∣ R3)")
    x, = c.atsumeru("●委託_{A→C}(停止状態")
    if not todoku(x): return
    t = c.danmen(); y = c.miru(); c.kaku("③ 『" + x.siki + (" " + y.siki if todoku(y) else "") + "』_C")
    if todoku(y) and "締結値" in y.atai:
        ketsu = "充足" if c.kurabe("許容範囲.下限", "<=", "締結値") and c.kurabe("締結値", "<=", "許容範囲.上限") else "不充足"
        c.kaku(f"▽^{{(C,R3,{t})}}(●締結値, ●許容範囲) → 『●安全条件の{ketsu}』_C"); c.dasu("A", f"●report_{{C→A}}(●安全条件の{ketsu} ∣ R3)")
    else: c.kaku("《◫安全性》_C"); c.dasu("A", "●report_{C→A}(《◫安全性》 ∣ R3)")
    c.kaku("〔●判断_C ∎〕 ⇒ M_C(○判断_C)")
s = Shutai(sys.argv[1], {"A": "R1", "B": "R2", "C": "R3"}[sys.argv[1]], sys.argv[2])
globals()[s.na](s); s.atsumeru(); s.owaru()
