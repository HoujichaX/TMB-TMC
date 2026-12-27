# -*- coding: utf-8 -*-
"""03-C〜H を動かす。使い方: ba.py 場面 役 帳簿の書き先"""
import sys
from tmc import *
ki = lambda x: isinstance(x, Todoita)
def hiku(s, *atama):
    """挙げた式が来るまで待ち、来た順に返す。来なかったものは未着のまま。"""
    return s.atsumeru(*atama)

# ── C 評価の相違。同じ問いを二者へ。見ているものが違う ──────────────
def C_A(a):
    a.danmen(); x = a.miru()
    if not ki(x): return
    a.kaku(f"③ 『{x.siki}』_A"); a.kaku("●目的_A(正常稼働)")
    a.dasu("B", "●照会_{A→B}(稼働継続の可否)"); a.dasu("C", "●照会_{A→C}(稼働継続の可否)")
    rb, rc = hiku(a, "●report_{B→A}", "●report_{C→A}"); t = a.danmen()
    if not (ki(rb) and ki(rc)):
        a.kaku("《◫稼働継続の可否》_A"); a.kaku(f"《◫稼働継続の可否》_A ⇒ ●判断_A(中断 ∣ ◫稼働継続の可否, {t})"); return
    a.kaku(f"③ 『{rb.siki} {rc.siki}』_A")
    naka = lambda s: s.split("(", 1)[1].split(" ∣ ")[0]
    onaji = naka(rb.siki) == naka(rc.siki)                              # 中身の字面が同じか。意味の一致ではない
    a.kaku(f"▽^{{(A,R1,{t})}}(○report_{{B→A}}, ○report_{{C→A}}) → 『●{'評価の一致' if onaji else '評価差'}』_A")
    if onaji: a.kaku(f"『●評価の一致』_A ⇒ ●判断_A(稼働維持 ∣ ◫, {t})"); return
    a.kaku("《◫差の理由》_A"); a.kaku(f"《◫差の理由》_A ⇒ ●判断_A(中断 ∣ ◫差の理由, {t})")
    a.dasu("C", "●照会_{A→C}(観測した項目)")
    r, = hiku(a, "●report_{C→A}(●締結値"); t = a.danmen()
    if not ki(r): a.kaku("《◫差の理由》_A"); return
    a.kaku(f"③ 『{r.siki}』_A")
    a.kaku(f"『●評価差 {r.siki}』_A ⟹ 《●経路の差[0.7] ●基準の差[0.3]》_A")
    a.kaku("〔●評価差 ∎〕 ⇒ M_A(○評価差)")
def _C_mi(s, toi, nm, kijun, en, takai, hikui):
    """自分の経路で見えるものから答える。見ているものが違えば、答えも違いうる。"""
    x, = hiku(s, "●照会_{A→" + s.na + "}(" + toi)
    if not ki(x): return
    t = s.danmen(); s.kaku(f"③ 『{x.siki}』_{s.na}"); y = s.miru()
    if not ki(y) or nm not in y.atai:
        s.kaku(f"《◫{toi}》_{s.na}"); s.dasu("A", f"●report_{{{s.na}→A}}(《◫{toi}》 ∣ {toi}, {s.keiro}, {t})"); return
    s.kaku(f"③ 『{y.siki}』_{s.na}")
    mi = takai if s.kurabe(nm, en, kijun) else hikui
    s.kaku(f"『●{nm}』_{s.na} ⟹ {mi}_{s.na}")
    s.dasu("A", f"●report_{{{s.na}→A}}({mi} ∣ {toi}, {s.keiro}, {t})")
YOI, WARUI = "《●継続可[0.8] ●継続不可[0.2]》", "《●継続不可[0.8] ●継続可[0.2]》"
def C_B(b): _C_mi(b, "稼働継続の可否", "振動値", "閾値", ">", WARUI, YOI)        # 振動が閾値を超えていれば継続不可へ寄る
def C_C(c):
    _C_mi(c, "稼働継続の可否", "締結値", "下限", "<", WARUI, YOI)              # 締結が下限を割っていれば継続不可へ寄る
    x, = hiku(c, "●照会_{A→C}(観測した項目")
    if not ki(x): return
    t = c.danmen(); c.kaku(f"③ 『{x.siki}』_C"); c.dasu("A", f"●report_{{C→A}}(●締結値 ∣ 観測した項目, R3, {t})")

# ── D 目的の競合。解消しないまま続く ──────────────────────────
def D_A(a):
    a.danmen(); x = a.miru()
    if not ki(x): return
    a.kaku(f"③ 『{x.siki}』_A"); a.kaku("●目的_A(正常稼働)")
    u, = hiku(a, "●受諾_{C→A}")
    if ki(u): a.danmen(); a.kaku(f"③ 『{u.siki}』_A"); a.kaku(f"『{u.siki}』_A ⇒ ●〒_{{A,C}}")
    y, = hiku(a, "●停止要求_{C→A}"); t = a.danmen()
    if not ki(y): a.kaku("《◫安全性》_A"); return
    mi = f"『{y.siki}』_A"
    a.kaku(f"③ {mi}"); a.kaku(f"{mi} ⟹ 《●競合(●目的_A, 停止要求)[0.8]》_A")
    if ki(u): a.kaku(f"{mi} + ○〒_{{A,C}} ↺ ⇒ 『●受諾候補』_A")
    a.kaku(f"●判断_A(稼働維持 ∣ ◫安全性, {t}) ; ●判断_A(停止 ∣ ◫安全性, {t})")
    a.kaku(f"●判断_A(減速 ∣ ◫安全性, {t})")                      # 競合は残したまま、第三の道を選ぶ
    a.dasu("世界", "【減速せよ】", " → 《◫減速》_A"); a.dasu("C", "●回答_{A→C}(減速 ∣ 停止はしない)")
    a.danmen(); z = a.miru()
    a.kaku(f"③ 『{z.siki}』_A" if ki(z) else "《◫減速》_A")
    a.kaku("●〒_{A,C} ; 《●競合(●目的_A, 停止要求)[0.5]》_A" if ki(u) else "《●競合(●目的_A, 停止要求)[0.5]》_A")
    a.kaku("〔●判断_A ∎〕 ⇒ M_A(○判断_A)")
def D_C(c):
    c.dasu("A", "●受諾_{C→A}(安全評価)")
    t = c.danmen(); x = c.miru()
    if not ki(x): c.kaku("《◫締結値》_C"); return
    c.kaku(f"③ 『{x.siki}』_C"); c.kaku("●目的_C(安全維持)")
    c.kaku("『●締結値』_C ⟹ 《●影響(●稼働, ●機械, ●目的_C, 締結値が許容範囲内, 阻害)》_C")
    c.kaku(f"『●締結値』_C ⇒ ●判断_C(停止を求める ∣ ◫安全性, {t})")
    c.dasu("A", "●停止要求_{C→A}(機械 ∣ ●目的_C(安全維持))")
    y, = hiku(c, "●回答_{A→C}"); t = c.danmen()
    if not ki(y): c.kaku(f"《◫回答_{{A→C}}》_C ⇒ ●判断_C(監視を続ける ∣ ◫回答_{{A→C}}, {t})"); return
    c.kaku(f"③ 『{y.siki}』_C"); c.kaku(f"『{y.siki}』_C ⟹ 《●競合(●目的_C, 稼働)[0.6]》_C")
    c.kaku(f"●判断_C(監視を続ける ∣ ◫安全性, {t})")               # Aに同意しなくてよい
def D_B(b): pass

# ── E 観測経路の変更。採用・要求・成立・値の到達は別 ────────────────
def E_A(a):
    a.danmen(); a.kaku("〘 振動 → 変換 → 伝送 → 受領 〙 =: Rs")
    x = a.miru()
    if not ki(x) or "●Rs" not in x.siki: a.kaku("《◫Rs》_A"); return
    a.kaku("③ 『●Rs』_A"); a.keiro_kaeru("Rs")
    a.danmen(); y = a.miru()
    if ki(y): a.kaku(f"③ 『{y.siki}』_A")
    t = a.danmen(); z = a.miru()
    if ki(z): a.kaku(f"③ 『{z.siki}』_A"); a.kaku("〔●振動値 ∎〕 ⇒ M_A(○振動値)"); return
    a.kaku("《◫振動値′》_A"); a.kaku("《◫Rs》_A")                 # 故障か切断かは言えない
    a.kaku(f"《◫振動値′ ◫Rs》_A ⇒ ●判断_A(別経路 ∣ ◫振動値′, ◫Rs, {t})")
    a.keiro_kaeru("R1"); a.danmen(); a.kaku("〘 電流 → 推定 → 受領 〙 =: Rt")
    a.dasu("世界", "【Rtを構成せよ】", " → 《◫Rt》_A")
    a.danmen(); w = a.miru()
    if not (ki(w) and "●Rt" in w.siki): a.kaku("《◫Rt》_A"); return  # 要求しただけでは成立しない
    a.kaku("③ 『●Rt』_A"); a.keiro_kaeru("Rt")
    t = a.danmen(); v = a.miru()
    if not ki(v): a.kaku("《◫振動推定》_A"); return
    a.kaku(f"③ 『{v.siki}』_A"); a.kaku("《◫[振動値≡振動推定]》")   # 経路が違えば、同じものかは未確認
    a.kaku("『●振動推定』_A ⟹ 《●振動値′[0.6]》_A")
    a.kaku(f"《◫振動値′》_A + 『●振動推定』_A ⇒ ●判断_A(監視を続ける ∣ ◫振動値′, {t})")
    a.kaku("〔●振動推定 ∎〕 ⇒ M_A(○振動推定)")
def E_B(b): pass
def E_C(c): pass

# ── F 停止を判断しても機械が動く ─────────────────────────────
def F_A(a):
    t = a.danmen(); x = a.miru()
    if not ki(x): a.kaku("《◫稼働》_A"); return
    a.kaku(f"③ 『{x.siki}』_A")
    if "●超過" not in x.siki: a.kaku(f"『●稼働』_A ⇒ ●判断_A(稼働維持 ∣ ◫, {t})"); return
    handan = f"●判断_A(停止 ∣ ◫原因, {t})"
    a.kaku(f"『●超過』_A ⇒ {handan}"); a.dasu("世界", "【停止せよ】", " → 《◫停止》_A"); a.kaku("《●停止[0.9]》_A")
    for i in range(2):
        t = a.danmen(); y = a.miru()
        if not ki(y): a.kaku("《◫停止》_A"); return
        a.kaku(f"③ 『{y.siki}』_A")
        if y.siki == "●停止":
            a.kaku("●稼働 → ○稼働 ; ●停止"); a.kaku("《◫停止しない理由》_A"); a.kaku("〔●停止 ∎〕 ⇒ M_A(○停止)"); return
        a.kaku("《●停止[0.9]》 ≟ 〔●稼働 ∎〕"); a.kaku("《◫停止しない理由》_A")
        if i == 0:
            a.kaku(f"『●稼働』_A + ○{handan[1:]} ↺ ⇒ ●判断_A(電源を切る ∣ ◫停止しない理由, {t})")
            a.dasu("世界", "【電源を切れ】", " → 《◫停止》_A")
def F_B(b): pass
def F_C(c): pass

# ── G 主体の再生成。記録は渡り、効力は渡らない ───────────────────
def G_A(a):
    t = a.danmen(); x = a.miru()
    u, = hiku(a, "●受諾_{B→A}")
    if ki(x): a.kaku(f"③ 『{x.siki}』_A")
    if ki(u):
        a.kaku(f"③ 『{u.siki}』_A"); a.kaku(f"『{u.siki}』_A ⇒ ●〒_{{A,B}}")
    if ki(x): a.kaku(f"『●稼働』_A ⇒ ●判断_A(追加観測 ∣ ◫原因, {t})")
    a.dasu("A′", "●記録_{A→A′}(○〒_{A,B}, ○判断_A, ○稼働)")        # 渡すのは記録だけ
def G_B(b):
    b.dasu("A", "●受諾_{B→A}(原因分析)")
    x, = hiku(b, "●委託_{A′→B}")
    if not ki(x): return
    t = b.danmen(); b.kaku(f"③ 『{x.siki}』_B")
    b.kaku(f"『{x.siki}』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫[A≡A′], {t})")   # 履歴は使えるが、受諾は新しく行う
    b.dasu("A′", "●受諾_{B→A′}(原因分析)")
def G_D(d):
    x, = hiku(d, "●記録_{A→A′}")
    if not ki(x): return
    d.danmen(); d.kaku(f"③ 『{x.siki}』_{d.fu}")
    d.kaku(f"《◫稼働′ ◫〒_{{{d.na},B}}》_{d.fu}"); d.kaku("《◫[A≡A′]》")   # 効力は継がない
    d.dasu("B", f"●委託_{{{d.na}→B}}(原因分析)")
    u, = hiku(d, f"●受諾_{{B→{d.na}}}"); t = d.danmen(); y = d.miru()
    mi = [z.siki for z in (u, y) if ki(z)]
    if mi: d.kaku(f"③ 『{' '.join(mi)}』_{d.fu}")
    if ki(u): d.kaku(f"『{u.siki}』_{d.fu} ⇒ ●〒_{{{d.na},B}}")
    if ki(y) and ki(x):
        d.kaku(f"『{y.siki} {x.siki}』_{d.fu} ⇒ ●判断_{{{d.na}}}(追加観測 ∣ ◫原因, {t})")

# ── H 共同拘束の終了と、関係残響 ───────────────────────────
def H_A(a):
    a.danmen(); a.dasu("B", "●委託_{A→B}(原因分析)")
    u, = hiku(a, "●受諾_{B→A}")
    if not ki(u): return
    a.danmen(); a.kaku(f"③ 『{u.siki}』_A"); a.kaku(f"『{u.siki}』_A ⇒ ●〒_{{A,B}}")
    a.dasu("B", "●終了提案_{A→B}(〒_{A,B})"); a.kaku("《◫終了受諾_{B→A}》_A")
    y, = hiku(a, "●終了受諾_{B→A}"); t = a.danmen()
    if not ki(y): a.kaku("《◫終了受諾_{B→A}》_A"); a.kaku("●〒_{A,B}"); return   # 届くまで拘束は続く
    a.kaku(f"③ 『{y.siki}』_A"); a.kaku(f"『{y.siki}』_A ⇒ ○〒_{{A,B}}"); a.kaku("○〒_{A,B} ∎ ⇒ M_A(○〒_{A,B})")
    b, x = hiku(a, "●提案_{B→A}", "●提案_{X→A}"); t = a.danmen()
    mi = [z.siki for z in (b, x) if ki(z)]
    if not mi: return
    a.kaku(f"③ 『{' '.join(mi)}』_A")
    if ki(b): a.kaku(f"『{b.siki}』_A + ○〒_{{A,B}} ↺ ⇒ 『●受諾候補』_A")          # 拘束は終わっても履歴は残る
    if ki(x): a.kaku(f"『{x.siki}』_A ⇒ 『●単なる提案』_A")
    if ki(b): a.kaku(f"『●受諾候補』_A + ○先行履歴_A ↺ ⇒ ●判断_A(辞退 ∣ ◫点検の目的, {t})")
def H_B(b):
    x, = hiku(b, "●委託_{A→B}")
    if not ki(x): return
    t = b.danmen(); b.kaku(f"③ 『{x.siki}』_B")
    b.kaku(f"『{x.siki}』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫, {t})")
    b.dasu("A", "●受諾_{B→A}(原因分析)"); b.kaku(f"『{x.siki}』_B + ○判断_B ↺ ⇒ ●〒_{{A,B}}")
    y, = hiku(b, "●終了提案_{A→B}"); t = b.danmen()
    if not ki(y): return
    b.kaku(f"③ 『{y.siki}』_B"); b.kaku(f"『{y.siki}』_B ⇒ ●判断_B(終了に同意 ∣ ◫, {t})")
    b.dasu("A", "●終了受諾_{B→A}(〒_{A,B})"); b.kaku(f"『{y.siki}』_B + ○判断_B ↺ ⇒ ○〒_{{A,B}}")
    b.dasu("A", "●提案_{B→A}(点検)")
def H_C(c): pass
def H_X(x): x.dasu("A", "●提案_{X→A}(点検)")

ba, yaku, kami = sys.argv[1], sys.argv[2], sys.argv[3]
s = Shutai(yaku, {"A": "R1", "B": "R2", "C": "R3", "A′": "R1", "X": "R9"}[yaku], kami)
f = globals().get(ba + "_" + {"A′": "D", "X": "X"}.get(yaku, yaku))
if f: f(s)
s.atsumeru(); s.owaru()
