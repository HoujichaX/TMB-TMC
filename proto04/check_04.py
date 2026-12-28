# -*- coding: utf-8 -*-
"""試作04(架空の株の状況を書く)。通ること、誤りが拾われること、拾わないことを確かめる。"""
import os, subprocess, sys, tempfile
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
def r16(nm, s):
    onaji(nm, kekka(s)[0], {"R16"})
    onaji(nm + "(R16 を外すと消える)", kekka(s, off=("R16",))[0], set())

r16("予測の重みを後で書き換える", swap(P2, "《●下降[0.9]》 ≟"))
r16("立てていない候補を照合する", swap(P2, "《●横ばい[0.6]》 ≟"))
r16("二つの予測の候補を混ぜる", swap("《●上昇[0.5] ●下降[0.5]》 ≟", "《●上昇[0.6] ●下降[0.5]》 ≟"))
r16("予測を立てた行が無い", swap(" ⟹ 《●上昇[0.6] ●下降[0.4]》", " ⟹ 《◫値動き》"))
r16("左辺を 『 』 にしても同じ", swap(P2, "『●上昇[0.9]』 ≟"))
HOU = "③ 『●report_{B→A}(《●横ばい[0.9]》)』_A"
r16("報告の中の 《 》 は予測に数えない", swap("  " + P2, "  " + HOU + "\n  《●横ばい[0.9]》 ≟"))
# 数える予測の範囲
YOKO = "《●横ばい[0.9]》"
TSUGI = "\n  " + YOKO + " ≟ 〔●下降 ∎〕"
def mae(*gyou): return swap("  " + P2, "".join("  " + g + "\n" for g in gyou) + "  " + P2)
r16("≟ を含む式の場は予測に数えない", mae(YOKO + " ＋ M_A(○下降) ≟ 〔●下降 ∎〕", YOKO + " ≟ 〔●下降 ∎〕"))
r16("同じ行で立てた予測は数えない", mae(YOKO + " ; " + YOKO + " ≟ 〔●下降 ∎〕"))
r16("予測は主体ごと", swap("(A, R1, τA3)", "(B, R2, τB1):\n  " + YOKO + "\n\n(A, R1, τA3)", mae(YOKO + " ≟ 〔●下降 ∎〕")))
onaji("他主体の添字付きの場は予測に数えない", kekka(mae(YOKO + "_B", YOKO + " ≟ 〔●下降 ∎〕"))[0], {"R5", "R16"})
onaji("他主体の添字付きの場は照合もしない", kekka(mae(YOKO + "_B ≟ 〔●下降 ∎〕"))[0], {"R5"})
onaji("報告の引数の中の ≟ は見ない", kekka(mae("③ 『●report_{B→A}(" + YOKO + " ≟ 〔●下降 ∎〕)』_A"))[0], set())
onaji("P『 』_A は開いて数える", kekka(mae("M_A(○下降) ⟹ P『●横ばい[0.9]』_A", YOKO + " ≟ 〔●下降 ∎〕"))[0], set())
onaji("P『 』_B は開いて、他主体の場なので数えない", kekka(mae("M_A(○下降) ⟹ P『●横ばい[0.9]』_B", YOKO + " ≟ 〔●下降 ∎〕"))[0], {"R5", "R16"})
onaji("候補の一部だけの照合は通る", kekka(swap(P2, "《●上昇[0.6]》 ≟"))[0], set())
MOTO = " ⟹ 《●上昇[0.6] ●下降[0.4]》"
onaji("⟹ 『 』 の予測も数える", kekka(swap(MOTO, " ⟹ 『●上昇[0.6] ●下降[0.4]』"))[0], set())
onaji("⟹ P『 』 の予測も数える", kekka(swap(MOTO, " ⟹ P『●上昇[0.6] ●下降[0.4]』"))[0], set())
onaji("観測していない結果と照合する", kekka(swap("≟ 〔●下降 ∎〕", "≟ 〔●横ばい ∎〕"))[0], {"R9"})
onaji("数値を帳簿に書く", kekka(swap("③ 『●架空株』_A", "③ 『●架空株 ●1000』_A"))[0], {"R13"})
onaji("予測が 1.0", kekka(swap("⟹ 《●上昇[0.6] ●下降[0.4]》", "⟹ 《●上昇[1.0]》"))[2], {"check_hitsubushi"})
onaji("翻訳した値が記録票に無い", kekka(hyou=[h for h in HYOU if not h[1].startswith("値\tτA4\t架空株.値")])[1], {"訳せていない", "値と計算が違う"})
onaji("比に使った値が違う", kekka(hyou=[(m, l.replace("比\tτA2\t1150>1000", "比\tτA2\t1150>900")) for m, l in HYOU])[1], {"値と計算が違う"})

# 記録票の値と 比 の値は、数として同じなら通す(rounds/10.md)
def atai(v, hi):
    """τA1 の二つの値と 比 一行だけの記録票で、照合の指摘の名前を返す。"""
    h = [("A", f"値\tτA1\ta\t{v}\t-\tR1"), ("A", "値\tτA1\tb\t0\t-\tR1"), ("A", f"比\tτA1\t{hi}>0\ta,b")]
    return {x[0] for x in G.shoukai(G.load("(A, R1, τA1):\n  ③ 『●a ●b』_A"), h)}
for v, hi in (("1150.0", "1150"), ("1150", "1150.00"), ("1.15e3", "1150")):
    onaji(f"値 {v} と 比 {hi} は同じ", atai(v, hi), set())
for v, hi in (("1150.5", "1150"), ("9007199254740993", "9007199254740992"), ("0.10000000000000000001", "0.1"), ("1_150", "1150"), ("千", "1150")):
    onaji(f"値 {v} と 比 {hi} は違う", atai(v, hi), {"値と計算が違う"})
def hikaku(a, op, b):
    """値の行と一致する 比 を一行だけ置き、大小の指摘を返す。"""
    h = [("A", f"値\tτA1\ta\t{a}\t-\tR1"), ("A", f"値\tτA1\tb\t{b}\t-\tR1"), ("A", f"比\tτA1\t{a}{op}{b}\ta,b")]
    return {x[0] for x in G.shoukai(G.load("(A, R1, τA1):\n  ③ 『●a ●b』_A"), h)}
BIG, SML = "9007199254740993", "9007199254740992"
onaji("桁の大きい大小が成り立つ", hikaku(BIG, ">", SML), set())
onaji("小数の細かい大小が成り立つ", hikaku("0.10000000000000000001", ">", "0.1"), set())
onaji("桁の大きい逆向きは成り立たない", hikaku(BIG, "<", SML), {"計算が成り立たない"})
onaji("丸めれば等しい二つは = でない", hikaku(BIG, "=", SML), {"計算が成り立たない"})

# 向きの語と 比 の左右の順は対応づけていない(rounds/10.md の問い)
onaji("比の左右を入れ替えて書いても通る", kekka(hyou=[(m, l.replace("比\tτA3\t900<1150\t架空株.値,架空株.前", "比\tτA3\t1150>900\t架空株.前,架空株.値")) for m, l in HYOU]), NASHI)

# 向きの語と 比 の引き合わせ(rounds/11.md)。対応表を渡したときだけ
MUKI = open(HERE + "/../jisho/muki.tsv", encoding="utf-8").read().split("\n")
HI_HYO = [z for z in MUKI if "," in z]        # 名前二つの行だけ。比 の経路を確かめる(値 の経路は下と試作05)
def muki(src=SRC, hyou=HYOU, hyo=HI_HYO):
    return [(x[0], x[1]) for x in G.shoukai(G.load(src), hyou, hyo)]
# τA3 の「下降」を、帳簿の辻褄が合うように全部「上昇」にする(予測の行は変えない)
GYAKU = swap("〔●下降 ∎〕 ⇒ M_A(○下降|τA3)", "〔●上昇 ∎〕 ⇒ M_A(○上昇|τA3)",
             swap("→ 『●下降』_A", "→ 『●上昇』_A")).replace("≟ 〔●下降 ∎〕", "≟ 〔●上昇 ∎〕").replace("○下降|τA3", "○上昇|τA3")
def hi(a, b, s=HYOU):
    assert any(a in l for _, l in s), a
    return [(m, l.replace(a, b)) for m, l in s]
MOTO, IREKAE = "比\tτA3\t900<1150\t架空株.値,架空株.前", "比\tτA3\t1150>900\t架空株.前,架空株.値"
onaji("作例に表を渡しても指摘は無い", muki(), [])
onaji("書き換えた帳簿は検査を通る", kekka(GYAKU), NASHI)
onaji("下降を上昇に書き換えると指摘が出る", muki(GYAKU), [("向きが逆", "上昇")])
onaji("向きの指摘は違反でない", G.check(G.load(GYAKU)), [])
onaji("左右を入れ替えた比も、名前で読む", muki(hyou=hi(MOTO, IREKAE)), [])
onaji("左右を入れ替えた比でも、逆の語は出る", muki(GYAKU, hi(MOTO, IREKAE)), [("向きが逆", "上昇")])
onaji("比 が = なら、上昇とも下降とも合わない", muki(hyou=hi("900<1150", "900=1150")), [("計算が成り立たない", "τA3"), ("向きが逆", "下降")])
onaji("<= は下降と矛盾しない", muki(hyou=hi("900<1150", "900<=1150")), [])
onaji("<= は上昇と矛盾する方だけ出る", muki(GYAKU, hi("900<1150", "900<=1150")), [("向きが逆", "上昇")])
NASHI_HI = [h for h in HYOU if not h[1].startswith("比\tτA3")]
onaji("比 の行が無ければ黙って通す", muki(GYAKU, NASHI_HI), [])
onaji("名前が表と合わなければ向きは黙って通す(値の照合だけが出る)", {x[0] for x in muki(GYAKU, hi("架空株.値,架空株.前", "架空株.値,架空株.昨"))}, {"値と計算が違う"})
onaji("表に無い語は黙って通す", muki(GYAKU, hyo=["下降\t<\t値,前"]), [])
FUTATSU = swap("→ 『●下降』_A", "→ 『●下降 ●上昇』_A")
onaji("一つの断面に語が二つなら、合わない方が出る", muki(FUTATSU), [("向きが逆", "上昇")])
onaji("別の対象の 比 は使わない", [x for x in muki(GYAKU, hi("架空株.値,架空株.前", "別株.値,別株.前")) if x[0] == "向きが逆"], [])
onaji("▽ を通さない語は見ない", muki(swap("▽^{(A,R1,τA3)}(●架空株|τA3, ●架空株|τA2) → 『●上昇』_A", "『●架空株』_A → 『●上昇』_A", GYAKU)), [])
onaji("語は表が持つ。別の語でも同じに働く", muki(GYAKU.replace("『●上昇』_A", "『●増加』_A"), hyo=["増加\t>\t値,前"]), [("向きが逆", "増加")])
onaji("読めない表の行は知らせる", [x[0] for x in muki(hyo=["上昇 > 値,前"])], ["読めない表"])

# 全部の表。二つの断面に 値 がそろうので、比 でなく 値 で判定する(rounds/14.md)
onaji("全部の表でも作例に指摘は無い", muki(hyo=MUKI), [])
onaji("全部の表で、下降を上昇に書き換えると出る", muki(GYAKU, hyo=MUKI), [("向きが逆", "上昇")])
onaji("比 の行が無くても 値 で出る", muki(GYAKU, NASHI_HI, MUKI), [("向きが逆", "上昇")])
onaji("比 の行が無くても、上昇を下降にすれば 値 で出る",
      muki(SRC.replace("→ 『●上昇』_A", "→ 『●下降』_A", 1), [h for h in HYOU if not h[1].startswith("比")], MUKI), [("向きが逆", "下降")])

SA = "▽^{(A,R1,τA3)}(●架空株|τA3, ●架空株|τA2)"
ATO = SA + " → 『●下降』_A"
def ato(gyou, hyou=HYOU):
    """τA3 の下降の行の後に一行足して、表を渡した照合を返す。"""
    return muki(swap(ATO, ATO + "\n  " + gyou), hyou)
onaji("同じ形の → の行なら出る", ato(SA + " → 『●上昇』_A"), [("向きが逆", "上昇")])
onaji("⟹ の先は予測なので見ない", ato(SA + " ⟹ 『●上昇』_A"), [])
onaji("他主体の添字の場は見ない", ato(SA + " → 『●上昇』_B"), [])
onaji("《 》 の語は見ない", ato(SA + " → 《●上昇》_A"), [])
onaji("P『 』 の語は黙って通る", ato(SA + " → P『●上昇』_A"), [])
onaji("括弧なしの語は黙って通る", ato(SA + " → ●上昇"), [])
BETSU = HYOU + [("A", "比\tτA3\t900<1150\t別株.値,別株.前")]   # 両方の対象に「上昇」と逆の比を置く
onaji("▽ の二項の対象が違えば見ない", [x for x in ato("▽^{(A,R1,τA3)}(●架空株|τA3, ●別株|τA2) → 『●上昇』_A", BETSU) if x[0] == "向きが逆"], [])
# 比 は主体ごと。B の「架空株」の比は A の語に使わず、A の比は B の語に使わない
B_HI = [("B", l.replace("900<1150", "1150>900")) for _, l in HYOU if l.startswith("比\tτA3")]
onaji("別の主体の 比 は使わない", [x for x in muki(hyou=HYOU + B_HI) if x[0] == "向きが逆"], [])
onaji("自分の 比 が無ければ、他の主体の 比 があっても黙って通す",
      [x for x in muki(GYAKU, NASHI_HI + [("B", l) for _, l in HYOU if l.startswith("比\tτA3")]) if x[0] == "向きが逆"], [])
MAZE = hi("架空株.値,架空株.前", "架空株.値,別株.前")
onaji("二つの名前の対象が違う 比 は使わない", [x for x in muki(GYAKU, MAZE) if x[0] == "向きが逆"], [])

# コマンドから帳簿・記録票・対応表を渡す(rounds/12.md)
TMB, L1, TSV = HERE + "/kabu.tmb", HERE + "/kabu.l1", HERE + "/../jisho/muki.tsv"
def cli(*a):
    r = subprocess.run([sys.executable, HERE + "/../lang/program.py", *a], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"), encoding="utf-8")
    return r.returncode, r.stdout, r.stderr
with tempfile.TemporaryDirectory() as W:
    def kaku(nm, s):
        open(f"{W}/{nm}", "w", encoding="utf-8").write(s); return f"{W}/{nm}"
    N = len(G.load(SRC))
    onaji("帳簿だけの出力は前と同じ", cli(TMB), (0, f"{N}式 / 違反 0 / 突合の食い違い 0\n", ""))
    onaji("記録票と表を渡すと照合の数が出る", cli(TMB, "A=" + L1, TSV), (0, f"{N}式 / 違反 0 / 突合の食い違い 0 / 照合の食い違い 0\n", ""))
    onaji("引数の順は問わない", cli(TSV, "A=" + L1, TMB), cli(TMB, "A=" + L1, TSV))
    G_TMB = kaku("gyaku.tmb", GYAKU)
    rc, out, err = cli(G_TMB, "A=" + L1, TSV)
    t("照合の食い違いは表示し、終了コードに入れない", rc == 0 and "照合の食い違い 1\n  照合 [向きが逆]" in out and not err, (rc, out, err))
    rc, out, err = cli(G_TMB, "A=" + L1)
    t("表が無ければ向きは出ない", rc == 0 and "照合の食い違い 0" in out, (rc, out, err))
    rc, out, err = cli(kaku("ihan.tmb", swap("③ 『●架空株』_A", "③ 『●架空株 ●1000』_A")), "A=" + L1)
    t("違反があれば終了コードは 1", rc == 1 and "違反 1" in out and "照合の食い違い 0" in out, (rc, out, err))
    for nm, args, go in (("持ち主の無い記録票は止める", (TMB, L1), "持ち主が分からない"),
                         ("主体が空なら止める", (TMB, "=" + L1), "持ち主が分からない"),
                         ("知らない拡張子は止める", (TMB, W + "/x.txt"), "拡張子が分からない"),
                         ("記録票の無い対応表は止める", (TMB, TSV), "記録票と一緒に渡す")):
        rc, out, err = cli(*args)
        t(nm, rc == 2 and not out and go in err and "使い方" in err, (rc, out, err))
    for nm, gyou in (("一列", "値"), ("値の行が二列", "値\tτA1"), ("比の行が三列", "比\tτA2\t1150>1000")):
        rc, out, err = cli(TMB, "A=" + kaku("m.l1", "\n" + gyou + "\n"))
        t("列の足りない記録票は行を言って止める: " + nm, rc == 2 and not out and "列が足りない" in err and "m.l1 2行" in err, (rc, out, err))
    rc, out, err = cli(TMB, "A=" + kaku("s.l1", "値\tτA1\t架空株.値\n"))
    t("照合が読まない列が無いだけなら止めない", rc == 0 and "照合の食い違い" in out and not err, (rc, out, err))
    for nm, args in (("無い帳簿", (W + "/nai.tmb",)), ("無い記録票", (TMB, "A=" + W + "/nai.l1")), ("無い表", (TMB, "A=" + L1, W + "/nai.tsv"))):
        rc, out, err = cli(*args)
        t("読めないファイルは終了コード 2: " + nm, rc == 2 and not out and "ファイルが読めない" in err, (rc, out, err))
    open(f"{W}/sjis.tmb", "wb").write("(A, R1, τA1):\n  ③ 『●架空株』_A\n".encode("cp932", "replace"))
    rc, out, err = cli(W + "/sjis.tmb")
    t("UTF-8 でないファイルは終了コード 2", rc == 2 and "ファイルが読めない" in err, (rc, out, err))
    BOM = kaku("bom.l1", "\ufeff" + open(L1, encoding="utf-8").read())
    onaji("BOM 付きの記録票は BOM 無しと同じ", cli(TMB, "A=" + BOM, TSV), cli(TMB, "A=" + L1, TSV))
    # 主体が二人。記録票を二つ、それぞれの持ち主を付けて渡す
    FUTARI = kaku("futari.tmb", "(A, R1, τA1):\n  ③ 『●a』_A\n(B, R2, τB1):\n  ③ 『●b』_B\n")
    a1, b1 = kaku("a.l1", "値\tτA1\ta\t1\t-\tR1\n"), kaku("b.l1", "値\tτB1\tb\t2\t-\tR2\n")
    onaji("記録票は複数渡せる", cli(FUTARI, "A=" + a1, "B=" + b1)[1], "2式 / 違反 0 / 突合の食い違い 0 / 照合の食い違い 0\n")
    t("持ち主を取り違えると照合に出る", "照合の食い違い 2" in cli(FUTARI, "B=" + a1, "A=" + b1)[1])

# 拾わない(rounds/07.md の「解析は通るが見ていない」。見るようにしたら、ここを直す)
onaji("結果の後で、≟ の前の行に予測を書き足すと通る", kekka(swap("  " + P2, "  《●下降[0.9]》\n  《●下降[0.9]》 ≟")), NASHI)
onaji("逆向き 〔 〕 ≟ 《 》 は見ない", kekka(swap(P2 + " 〔●下降 ∎〕", "〔●下降 ∎〕 ≟ 《●横ばい[0.9]》"))[0], set())
onaji("左辺が場でない ≟ は見ない", kekka(swap(P2, "P(●横ばい) ≟")), NASHI)
onaji("評価の語は何でも通る", kekka(swap("＊荒い", "＊穏やか")), NASHI)
onaji("対応表を渡さなければ、差の向きが比と逆でも通る", kekka(SRC.split("\n(A, R1, τA3)")[0].replace("→ 『●上昇』_A", "→ 『●下降』_A").replace("〔●上昇 ∎〕 ⇒ M_A(○上昇|τA2)", "〔●下降 ∎〕 ⇒ M_A(○下降|τA2)").replace("M_A(○上昇|τA2)』", "M_A(○下降|τA2)』"),
                                 [h for h in HYOU if h[1].split("\t")[1] in ("τA1", "τA2")]), NASHI)
onaji("前の断面の値を揃えて書き換えても通る", kekka(hyou=[(m, l.replace("1000", "1100")) for m, l in HYOU]), NASHI)
onaji("日本語の単位は翻訳の照合に掛からない", kekka(swap("値[JPY]", "値[円]"), hyou=[h for h in HYOU if not h[1].startswith("値\tτA1\t")]), NASHI)

# 時刻。10時00分 も 10:00 も断面名として見出し・本文・記録票で使える
onaji("断面名が時刻", kekka(SRC.replace("τA4", "10時00分"), [(m, l.replace("τA4", "10時00分")) for m, l in HYOU]), NASHI)
JI = lambda s: s.replace("τA4", "10:00").replace("τA3", "9:30:15")
onaji("断面名が 10:00(本文も)", kekka(JI(SRC), [(m, JI(l)) for m, l in HYOU]), NASHI)
t("|10:00 は一つの断面名", T.parse("●架空株|10:00")[2] == ("断面", ("位相項", "●", "架空株"), "10:00"))
onaji("記録票の値が時刻", kekka(hyou=HYOU + [("A", "値\tτA4\t架空株.時刻\t10:00\t時刻\tR1")]), NASHI)

# 書けない(解析できない)
for s in ("●架空株 ⤴", "●架空株 ⤵", "●架空株|10：00", "●架空株|10:00x", "●架空株|10:", "●架空株|10 : 00", "●架空株 10:00", "●判断_A(x ∣ ◫, 10:00)"):
    try: T.parse(s); t("解析できない " + s, False, "解析できた")
    except T.Fail: t("解析できない " + s, True)

print(f"試作04: OK {ok} / NG {ng}")
sys.exit(bool(ng))
