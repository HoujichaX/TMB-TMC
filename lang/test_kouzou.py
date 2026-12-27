# -*- coding: utf-8 -*-
"""構造忠実性の常設試験。期待する木を明示して照合する(通るかどうかは問わない)。

ノード
  ('並置', [項…])                 複数の対象を置く
  ('並列', [式…])                 ; 同時
  ('遷移列', [項0,項1,…], [記号…])  流れ。段の両端は T.dan() で取り出す
  ('非導出', 左, 右)               ↛ 左だけでは右を確定できない(doc2:366)。流れではない
  場の中身のリストは、それ自体が並置(分布)である
"""
import sys
import parse_tmb as T
def p(ph, nm="", *a): return ("位相項引数", ph, nm, list(a)) if a else ("位相項", ph, nm)
def n(x): return ("名前", x)
def op(x, o, m=None): return ("作用", x, o, m)
def ba(o, *xs): return ("場", o, list(xs))
def w(x, v): return ("重み", x, v)
def seq(t, *r):
    return ("遷移列", [t] + list(r[1::2]), list(r[0::2]))

KI = [  # (分類, 式, 期待する本体, 期待する標識)
 ("並置", "●a ●b", ("並置", [p("●","a"), p("●","b")]), None),
 ("同時", "●a ; ●b", ("並列", [p("●","a"), p("●","b")]), None),
 ("同時と遷移", "●a → ○a ; ●b", ("並列", [seq(p("●","a"),"→",p("○","a")), p("●","b")]), None),
 ("位相遷移", "●x → ○x", seq(p("●","x"),"→",p("○","x")), None),
 ("誘発", "○x ⇒ ●y", seq(p("○","x"),"⇒",p("●","y")), None),
 ("時制写像", "『●x』 ⟹ 『●y』", seq(ba("『",p("●","x")),"⟹",ba("『",p("●","y"))), None),
 ("非導出", "A ↛ B", ("非導出", n("A"), n("B")), None),
 ("複合遷移", "●x → ○x ↺ ⇒ ●y", seq(p("●","x"),"→",op(p("○","x"),"↺"),"⇒",p("●","y")), None),
 ("流れからの非導出", "●x → ○x ↛ ●y", ("非導出", seq(p("●","x"),"→",p("○","x")), p("●","y")), None),
 ("標識は左辺に掛かる", "①【動け】 ↛ ●上昇",
  ("非導出", ("入れ子","①",("スコープ","【",None,n("動け"))), p("●","上昇")), None),
 ("標識は流れ全体", "③ ●x → ○x", seq(p("●","x"),"→",p("○","x")), "③"),
 ("場の中は流れの並置(06:99)", "《●上昇→7階[0.6] ●下降→3階[0.3]》",
  ba("《", seq(p("●","上昇"),"→",w(n("7階"),"0.6")), seq(p("●","下降"),"→",w(n("3階"),"0.3"))), None),
 ("圧縮の中は並置からの遷移(07:155)", "〘 ●lettuce ●tomato → 調理 → ●salad 〙 =: 夕食流",
  ("命名流", seq(("並置",[p("●","lettuce"),p("●","tomato")]),"→",n("調理"),"→",p("●","salad")), "夕食流"), None),
 ("場の中の括弧は場の規則を継がない", "『(●a ●b → ●c)』",
  ba("『", ("括り", seq(("並置",[p("●","a"),p("●","b")]),"→",p("●","c")))), None),
 ("分布", "『○pork ○milk』", ba("『", p("○","pork"), p("○","milk")), None),
 ("断面は + を飲まない(doc1:164)", "《◫o(I)》∣τ + ○h_B ↺ ⇒ ●判断_B(a∣◫,τ)",
  seq(("加算", ("断面", ba("《", p("◫","o",n("I"))), "τ"), op(p("○","h_B"),"↺")), "⇒",
      p("●","判断_B", n("a"), p("◫"), n("τ"))), None),
 ("添字の加算は残る", "『●pop|n+1』", ba("『", ("断面", p("●","pop"), "n+1")), None),
 ("添字の加算は残る(06:61)", "『error|τ』⟹『error|τ+Δ』",
  seq(ba("『",("断面",n("error"),"τ")),"⟹",ba("『",("断面",n("error"),"τ+Δ"))), None),
 ("翻訳子の主体(doc3:49)", "『u』_B ゝ_B ○受諾",
  ("接続", ("主体添字", ba("『", n("u")), "B"), ("作用子","ゝ","B",None), p("○","受諾")), None),
 ("翻訳子の観測枠の添字群(doc2:627)", "●Spec ゝ_{O,R_O,τ_O} 『M』_O",
  ("接続", p("●","Spec"), ("作用子","ゝ","{O,R_O,τ_O}",None), ("主体添字", ba("『", n("M")), "O")), None),
 ("観測枠つきの差分(doc2:243)", "▽^{(O,R,τ)}(p,q) → ●d",
  seq(("差分", [n("p"),n("q")], ["O","R","τ"]), "→", p("●","d")), None),
 ("未確定な対象は引数", "●report_C(《◫安全性》 ∣ R)", p("●","report_C", ba("《",p("◫","安全性")), n("R")), None),
 ("意味同一性の刻印は付帯記録(doc2:266)", "〒(●x ∣ 《◫[ゝ_A(x)≡ゝ_B(x)]》)",
  ("適用引数","〒",[p("●","x"),("付帯記録",ba("《",("命題付き",p("◫"),("命題","≡",("参照","ゝ","A","x"),("参照","ゝ","B","x")))))]), None),
 ("法則6", "●+(−●)=○", ("等式", ("加算", p("●"), ("括り",("反数",p("●")))), p("○")), None),
]
KYOHI = [("非導出の連鎖", "A ↛ B ↛ C"), ("標識が制約と並列にまたがる", "① A ↛ B ; C"),
         ("断面の添字が空", "●x| → ○x"), ("右辺の無い遷移", "●x →"), ("右辺の無い非導出", "A ↛")]

def run():
    ok, ng = 0, []
    for nm, s, body, mark in KI:
        try: got = T.parse(s)
        except T.Fail as e: got = f"拒否: {e}"
        if got == ("式", mark, body): ok += 1
        else: ng.append((nm, s, ("式", mark, body), got))
    for nm, s in KYOHI:
        try: ng.append((nm, s, "拒否", T.parse(s)))
        except T.Fail: ok += 1
    # 段の両端・種類・同伴
    def eq(nm, a, b):
        nonlocal ok
        if a == b: ok += 1
        else: ng.append((nm, "", b, a))
    if hasattr(T, "dan"):
        d = T.dan(T.parse("●x → ○x ↺ ⇒ ●y")[2])
        eq("段: 起点と終点", [(T._src(x["起点"]), x["記号"], T._src(x["終点"])) for x in d],
           [("●x","→","○x↺"), ("○x↺","⇒","●y")])
        eq("段: 種類", [x["種類"] for x in d], ["位相遷移","誘発"])
        eq("段: 同伴作用子と作用対象", [x["同伴"] for x in d], [[], [("↺","○x")]])
        d = T.dan(T.parse("●a + ○h ↺ ⇒ ●y")[2])
        eq("段: 加算の片側だけに掛かる作用", d[0]["同伴"], [("↺","○h")])
        d = T.dan(T.parse("●x ⤋↻ → ○x")[2])
        eq("段: 作用子列の順", d[0]["同伴"], [("⤋","●x"), ("↻","●x")])
        eq("段: 非導出は段を持たない", T.dan(T.parse("A ↛ B")[2]), [])
    else: ng.append(("段の取り出し", "", "T.dan", "無い"))
    # 検査器が ↛ を遷移として扱わない
    P = T.parse
    eq("律を述べた式は律の違反ではない", T.check_ninshiki(P("《◫x》 ↛ 〔◫x〕")), [])
    eq("直行は違反のまま", len(T.check_ninshiki(P("《◫x》 → 〔◫x〕"))), 1)
    eq("飛躍は違反のまま", len(T.check_ninshiki(P("○milk⟹〔宇宙滅亡∎〕"))), 1)
    eq("↛ は変調を作らない", [x[2] for x in T.classify_pm(P("M(○x) ↛ P(＊y)"))], ["参照","有意味な像"])
    eq("主体添字つきの M も分類する", [(x[0],x[2]) for x in T.classify_pm(P("〔●判断_A ∎〕 ⇒ M_A(○判断_A)"))], [("M_A","生成")])
    eq("主体添字つきの M も引数を検査", "引数違反" in T.classify_pm(P("M_A(●x)"))[0][2] if T.classify_pm(P("M_A(●x)")) else None, True)
    eq("場の外の並置を報告", len(T.check_juxtaposition(P("●a ●b"))), 1)
    eq("遷移は並置として報告しない", T.check_juxtaposition(P("●a → ○a")), [])
    eq("場の中の並置は適合", T.check_juxtaposition(P("『●a ●b』")), [])
    eq("断面整合律", len(T.check_ninshiki(P("『●x ○x』"))), 1)
    eq("断面整合律(引数つき・同じ対象)", len(T.check_ninshiki(P("『●採用_A(F) ○採用_A(F)』"))), 1)
    eq("断面整合律(引数つき・別の対象)", T.check_ninshiki(P("『●採用_A(F) ○採用_A(G)』")), [])
    return ok, ng

if __name__ == "__main__":
    ok, ng = run()
    for nm, s, e, g in ng: print(f"NG {nm}  {s}\n   期待 {e}\n   実際 {g}")
    print(f"構造忠実性: OK {ok} / NG {len(ng)}"); sys.exit(bool(ng))
