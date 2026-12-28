# -*- coding: utf-8 -*-
"""試作04(架空の株の状況を書く)。通ること、誤りが拾われること、拾わないことを確かめる。"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T, program as G

SRC = open(HERE + "/kabu.tmb", encoding="utf-8").read()
HYOU = [("A", l) for l in open(HERE + "/kabu.l1", encoding="utf-8").read().split("\n") if l]
SHIKI = ("check_operator_args", "check_juxtaposition", "check_ninshiki", "check_hitsubushi")

def kekka(src=SRC, hyou=HYOU, off=()):
    """(帳簿の規則, 記録票の照合, 式ごとの検査) の名前の集合。"""
    p = G.load(src)
    return ({x[0] for x in G.check(p, off)}, {x[0] for x in G.shoukai(p, hyou)},
            {c for l in p for c in SHIKI if getattr(T, c)(l["木"])})

def swap(a, b, s=SRC):
    assert a in s, a
    return s.replace(a, b, 1)

ok = ng = 0
def t(nm, c, info=""):
    global ok, ng
    ok, ng = ok + bool(c), ng + (not c)
    if not c: print("NG", nm, info)
def onaji(nm, got, want): t(nm, got == want, got)

NASHI = (set(), set(), set())
P2 = "《●上昇[0.6] ●下降[0.4]》 ≟"
onaji("作例は通る", kekka(), NASHI)
t("突合の食い違い無し", G.totsugou(G.load(SRC)) == [])

# 拾う
for nm, s in (("予測の重みを後で書き換える", swap(P2, "《●下降[0.9]》 ≟")),
              ("立てていない候補を照合する", swap(P2, "《●横ばい[0.6]》 ≟")),
              ("二つの予測の候補を混ぜる", swap("《●上昇[0.5] ●下降[0.5]》 ≟", "《●上昇[0.6] ●下降[0.5]》 ≟")),
              ("予測を立てた行が無い", swap(" ⟹ 《●上昇[0.6] ●下降[0.4]》", " ⟹ 《◫値動き》"))):
    onaji(nm, kekka(s)[0], {"R16"})
    onaji(nm + "(R16 を外すと消える)", kekka(s, off=("R16",))[0], set())
onaji("候補の一部だけの照合は通る", kekka(swap(P2, "《●上昇[0.6]》 ≟"))[0], set())
onaji("観測していない結果と照合する", kekka(swap("≟ 〔●下降 ∎〕", "≟ 〔●横ばい ∎〕"))[0], {"R9"})
onaji("数値を帳簿に書く", kekka(swap("③ 『●架空株』_A", "③ 『●架空株 ●1000』_A"))[0], {"R13"})
onaji("予測が 1.0", kekka(swap("⟹ 《●上昇[0.6] ●下降[0.4]》", "⟹ 《●上昇[1.0]》", swap(P2, "《●上昇[1.0]》 ≟")))[2], {"check_hitsubushi"})
onaji("翻訳した値が記録票に無い", kekka(hyou=[h for h in HYOU if not h[1].startswith("値\tτA4\t架空株.値")])[1], {"訳せていない", "値と計算が違う"})
onaji("比に使った値が違う", kekka(hyou=[(m, l.replace("比\tτA2\t1150>1000", "比\tτA2\t1150>900")) for m, l in HYOU])[1], {"値と計算が違う"})

# 拾わない(rounds/07.md の「解析は通るが見ていない」。見るようにしたら、ここを直す)
onaji("評価の語は何でも通る", kekka(swap("＊荒い", "＊穏やか")), NASHI)
onaji("差の向きが比と逆でも通る", kekka(SRC.split("\n(A, R1, τA3)")[0].replace("→ 『●上昇』_A", "→ 『●下降』_A").replace("〔●上昇 ∎〕 ⇒ M_A(○上昇|τA2)", "〔●下降 ∎〕 ⇒ M_A(○下降|τA2)").replace("M_A(○上昇|τA2)』", "M_A(○下降|τA2)』"),
                                 [h for h in HYOU if h[1].split("\t")[1] in ("τA1", "τA2")]), NASHI)
onaji("前の断面の値を揃えて書き換えても通る", kekka(hyou=[(m, l.replace("1000", "1100")) for m, l in HYOU]), NASHI)
onaji("日本語の単位は翻訳の照合に掛からない", kekka(swap("値[JPY]", "値[円]"), hyou=[h for h in HYOU if not h[1].startswith("値\tτA1\t")]), NASHI)

# 書けない(解析できない)
for s in ("●架空株 ⤴", "●架空株 ⤵", "③ 『●架空株|10:00』"):
    try: T.parse(s); t("解析できない " + s, False, "解析できた")
    except T.Fail: t("解析できない " + s, True)

print(f"試作04: OK {ok} / NG {ng}")
sys.exit(bool(ng))
