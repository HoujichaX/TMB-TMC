# -*- coding: utf-8 -*-
"""試作05(架空の株の一日)。通ること、拾うこと、書けない・見ないことを確かめる(rounds/13.md)。"""
import os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T, program as G

TMB, L1, TSV = HERE + "/kabu.tmb", HERE + "/kabu.l1", HERE + "/../jisho/muki.tsv"
rd = lambda f: open(f, encoding="utf-8").read()
SRC, MUKI = rd(TMB), rd(TSV).split("\n")
HYOU = [("A", z) for z in rd(L1).split("\n") if z]
SHIKI = ("check_operator_args", "check_juxtaposition", "check_ninshiki", "check_hitsubushi")

def kekka(src=SRC, hyou=HYOU):
    """(違反の規則, 突合の種類, 照合の種類, 式ごとの検査)"""
    p = G.load(src)
    return ({x[0] for x in G.check(p)}, {x[0] for x in G.totsugou(p)}, {x[0] for x in G.shoukai(p, hyou, MUKI)},
            {c for l in p for c in SHIKI if getattr(T, c)(l["木"])})

def danmen(t):
    """A の一つの断面の文字列。"""
    return re.search(rf"^\(A, R1, {t}\):.*?(?=\n\n)", SRC, re.M | re.S)[0]
def kae(t, a, b):
    """断面 t の中の a を b に置き換えた帳簿。"""
    d = danmen(t); assert a in d, (t, a)
    return SRC.replace(d, d.replace(a, b, 1))
def tasu(t, gyou): return SRC.replace(danmen(t), danmen(t) + "\n  " + gyou)
def hi(t, *kumi):
    """断面 t の記録票の行を書き換える。kumi は (前, 後)。"""
    out = list(HYOU)
    for a, b in kumi:
        i = [k for k, (_, z) in enumerate(out) if z.split("\t")[1] == t and a in z]; assert i, (t, a)
        for k in i: out[k] = ("A", out[k][1].replace(a, b))
    return out

ok = ng = 0
def onaji(nm, got, want):
    global ok, ng
    ok, ng = ok + (got == want), ng + (got != want)
    if got != want: print("NG", nm, got)
NASHI = (set(), set(), set(), set())
def ihan(*r): return (set(r), set(), set(), set())
def shougou(*r): return (set(), set(), set(r), set())

r = subprocess.run([sys.executable, HERE + "/../lang/program.py", TMB, "A=" + L1, TSV], capture_output=True,
                   encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
N = len(G.load(SRC))
onaji("コマンド一行で三つの件数が出る", (r.returncode, r.stdout), (0, f"{N}式 / 違反 0 / 突合の食い違い 0 / 照合の食い違い 0\n"))
onaji("作例は式ごとの検査も通る", kekka(), NASHI)
onaji("断面の数", len(re.findall(r"^\(A, R1,", SRC, re.M)), 32)
ATARI = re.findall(r"# (当たり|外れ)\(", SRC)
def chuki():
    """≟ の行の注記と、重みから決まる注記が違う断面。"""
    out = []
    for t in re.findall(r"^\(A, R1, ([\d:]+)\):", SRC, re.M):
        for w, kiroku, chu in re.findall(r"《(.*)》 ≟ 〔●(\S+) ∎〕\s+# (\S+?)\(", danmen(t)):
            w = {k: float(v) for k, v in re.findall(r"●([^\s|\[]+)\[([\d.]+)\]", w)}
            top = [k for k in w if w[k] == max(w.values())]
            if chu != ("同率" if len(top) > 1 else "当たり" if top == [kiroku] else "外れ"): out.append((t, chu))
    return out
onaji("当たり・外れ・同率の注記が重みと合う", chuki(), [])
onaji("当たる予測と外れる予測の両方がある", set(ATARI), {"当たり", "外れ"})

# ── 拾うもの ──
onaji("値の向きの語が逆", kekka(kae("9:10", "『●上昇 ●", "『●下降 ●"))[2], {"向きが逆"})
onaji("出来高の語が逆", kekka(kae("9:10", "●増加』", "●減少』")), shougou("向きが逆"))
onaji("値幅の語が逆", kekka(kae("9:10", "●縮小 ", "●拡大 ")), shougou("向きが逆"))
onaji("前に立てていない予測と照合する", kekka(kae("9:50", "《●上昇[0.3] ●下降[0.6] ●横ばい[0.1]》 ≟", "《●上昇[0.8]》 ≟")), ihan("R16"))
onaji("安値の値だけを書き換える", kekka(hyou=hi("9:10", ("安値\t1002", "安値\t1003"))), shougou("値と計算が違う"))
onaji("五つの量のどれかが記録票に無い", "訳せていない" in kekka(hyou=[h for h in HYOU if not h[1].startswith("値\t9:10\t架空株.出来高")])[2], True)
onaji("知らせを受けていないのに出した側にある", kekka(SRC.replace(danmen("9:50"), "\n".join(z for z in danmen("9:50").split("\n") if "知らせ" not in z).replace(" ＋ M_A(○増益|9:50)", "")))[1], {"受領記録なし"})
onaji("知らせを出した側の帳簿が無い", kekka(SRC.split("# ── 知らせを出す側")[0])[1], {"照合不能"})
onaji("未観測の有数(《●》)の断面に値がある", kekka(hyou=HYOU + [("A", "値\t13:20\t架空株.終値\t1055\t円\tR1")]), shougou("観測が無い"))

# ▽ の語を一つずつ、同じ組の別の語に替える。全部「向きが逆」になる
KUMI = {("終値", "前終値"): ("上昇", "下降", "横ばい"), ("値幅", "前値幅"): ("拡大", "縮小", "同幅"),
        ("出来高", "前出来高"): ("増加", "減少", "同量"), ("終値", "寄値"): ("日中高", "日中安", "日中同値")}
def shoku(src, hyou=HYOU): return {x[0] for x in G.shoukai(G.load(src), hyou, MUKI)}
kazu, nogashi = 0, []
for t in re.findall(r"^\(A, R1, ([\d:]+)\):", SRC, re.M):
    for go in re.findall(r"→ 『(.*)』_A", danmen(t)):
        for w in re.findall(r"●([^\s』]+)", go):
            for betsu in next(g for g in KUMI.values() if w in g):
                if betsu == w: continue
                kazu += 1
                if shoku(kae(t, go, go.replace("●" + w, "●" + betsu))) != {"向きが逆"}: nogashi.append((t, w, betsu))
onaji("帳簿の語を一つずつ替えると全部出る", (kazu > 0, nogashi), (True, []))

# 作例に出ない向きもあるので、二つの断面の数を >, <, = に作り替えて、対応表の行を一つずつ当てる
def gyou(t, ryou): return f"値\t{t}\t架空株.{ryou}\t"
def atai(t, ryou): return next(z.split("\t")[3] for _, z in HYOU if z.startswith(gyou(t, ryou)))
def kaeru(t, ryou, v=None, tani=None):
    """断面 t の 値 の行の数か単位を替えた記録票。"""
    out = []
    for m, z in HYOU:
        if z.startswith(gyou(t, ryou)):
            c = z.split("\t"); c[3], c[4] = v or c[3], tani or c[4]; z = "\t".join(c)
        out.append((m, z))
    return out
def mukidake(src, hyou): return {x[0] for x in G.muki_awase(G.load(src), hyou, MUKI)}
MOTO = re.search(r"→ 『(.*)』_A", danmen("9:10"))[1]
def kotae(hyou, ryou, go):
    """9:10 の語を go の一つずつに替えて、照合の種類を返す。"""
    ima = next(w for w in KUMI_ALL[ryou] if "●" + w in MOTO)
    return {w: mukidake(kae("9:10", MOTO, MOTO.replace("●" + ima, "●" + w)), hyou) for w in go}
KUMI_ALL = {a: go for (a, b), go in KUMI.items() if b != "寄値"}
for ryou, go in KUMI_ALL.items():
    x = int(atai("9:10", ryou))
    for fugou, sa, tadashii in ((">", -1, go[0]), ("<", 1, go[1]), ("=", 0, go[2])):
        want = {w: set() if w == tadashii else {"向きが逆"} for w in go}
        onaji(f"値: {ryou} が {fugou} なら {tadashii} だけ", kotae(kaeru("9:00", ryou, str(x + sa)), ryou, go), want)
        # 前の断面の 値 が無い時は、その断面の 比(前…)を読む
        hyou = [(m, z) for m, z in HYOU if not z.startswith(gyou("9:00", ryou))]
        hyou.append(("A", f"比\t9:10\t{x}{fugou}{x + sa}\t架空株.{ryou},架空株.前{ryou}"))
        onaji(f"比: {ryou} が {fugou} なら {tadashii} だけ", kotae(hyou, ryou, go), want)

# 単位
onaji("二つの断面で単位が違うと出る", kekka(hyou=kaeru("9:00", "出来高", tani="千株")), shougou("単位が違う"))
onaji("単位が違う時は 比 に逃げない", mukidake(SRC, kaeru("9:00", "終値", tani="USD") + [("A", "比\t9:10\t1<2\t架空株.終値,架空株.前終値")]), {"単位が違う"})

onaji("単位が違う時は、逆の語でも向きは言わない",
      mukidake(kae("9:10", "『●上昇 ●", "『●下降 ●"), kaeru("9:00", "終値", tani="USD")), {"単位が違う"})

# 値 は主体ごと・対象ごと。9:10 の語は A の「架空株」のもの(上昇が正しい)
def yoso(me="A", taishou="架空株"):
    """9:00 と 9:10 の終値を下降の向きにした、別の持ち主か別の対象の行。"""
    return [(me, f"値\t{t}\t{taishou}.終値\t{v}\t円\tR1") for t, v in (("9:00", 2000), ("9:10", 1000))]
NAI = [(m, z) for m, z in HYOU if not z.startswith((gyou("9:00", "終値"), gyou("9:10", "終値")))]
GYAKU = kae("9:10", "『●上昇 ●", "『●下降 ●")
def koko(src, hyou):
    """9:10 の行の指摘だけ。他の断面の指摘が混ざると、見落としに気づけない。"""
    return {x[0] for x in G.muki_awase(G.load(src), hyou, MUKI) if x[2].startswith("A 9:10:")}
for nm, betsu in (("主体", yoso(me="B")), ("対象", yoso(taishou="別株"))):
    for ichi, hyou in (("後", HYOU + betsu), ("前", betsu + HYOU)):
        onaji(f"別の{nm}の 値 は使わない(記録の{ichi})", koko(SRC, hyou), set())
        onaji(f"別の{nm}の 値 があっても、自分の 値 で逆は出る(記録の{ichi})", koko(GYAKU, hyou), {"向きが逆"})
    onaji(f"自分の 値 が無ければ、別の{nm}の 値 があっても黙って通す", koko(SRC, NAI + betsu), set())

# 値 で比べた量の 比 は読まないが、別の量の 比 は読む(終値 は 値 で上昇、値,前 の 比 は下降)
BETSURYOU = HYOU + [("A", "比\t9:10\t900<1000\t架空株.値,架空株.前")]
onaji("終値を 値 で比べても、別の量の 比 は読む", mukidake(SRC, BETSURYOU), {"向きが逆"})
onaji("値 で比べた量の 比 は読まない", mukidake(SRC, HYOU + [("A", "比\t9:10\t900<1000\t架空株.終値,架空株.前終値")]), set())

# 長い区間。13:10 の終値 1053 は 10:00 の 1055 より低く、13:00 の 1051 より高い
def nagai(go): return tasu("13:10", f"▽^{{(A,R1,13:10)}}(●架空株|13:10, ●架空株|10:00) → 『●{go}』_A")
TOCHUU = HYOU + [("A", "値\t13:10\t架空株.前終値\t1051\t円\tR1"), ("A", "比\t13:10\t1053>1051\t架空株.終値,架空株.前終値")]
onaji("長い区間は両端の 値 で読む", (atai("10:00", "終値"), atai("13:00", "終値"), atai("13:10", "終値")), ("1055", "1051", "1053"))
onaji("途中の断面の 比 があっても、長い区間の正しい語は出ない", kekka(nagai("下降"), TOCHUU), NASHI)
onaji("長い区間の逆の語は出る", kekka(nagai("上昇"), TOCHUU), shougou("向きが逆"))
HASHI = [(m, z) for m, z in TOCHUU if not z.startswith(gyou("10:00", "終値"))]
onaji("端の 値 が無く 比 があると、比 を読んで誤って出る(残る穴)", mukidake(nagai("下降"), HASHI), {"向きが逆"})

# ── 見ないもの(rounds/13.md)。見るようにしたら、ここを直す ──
TAKANE = hi("9:10", ("高値\t1012", "高値\t1001"), ("1012>1004\t", "1001<1004\t"), ("1012>1010\t", "1001<1010\t"))
onaji("高値が始値より低くても、比 が正直なら通る(値幅は別に見ない)", kekka(hyou=TAKANE), NASHI)
onaji("値幅が 高値−安値 と違っても通る", kekka(hyou=hi("9:00", ("値幅\t12", "値幅\t999"))), NASHI)
onaji("片方の断面の 値 が無く 比 も無ければ、逆の語も黙って通る", mukidake(kae("9:10", "『●上昇 ●", "『●下降 ●"), [(m, z) for m, z in HYOU if not z.startswith(gyou("9:00", "終値"))]), set())
onaji("経路が違う値どうしでも比べる", mukidake(SRC, [(m, z.replace("\tR1", "\tR2") if z.startswith(gyou("9:00", "終値")) else z) for m, z in HYOU]), set())
onaji("当たった候補だけを引いて照合できる", kekka(kae("9:50", "《●上昇[0.3] ●下降[0.6] ●横ばい[0.1]》 ≟", "《●上昇[0.3]》 ≟")), NASHI)
onaji("時刻を付けない予測は、後の断面の照合にも使える", kekka(tasu("15:00", "《●上昇[0.3] ●下降[0.6] ●横ばい[0.1]》 ≟ 〔●上昇 ∎〕")), NASHI)
onaji("時刻の順は見ない", kekka(SRC.replace("9:10", "15:30"), [(m, z.replace("9:10", "15:30")) for m, z in HYOU]), NASHI)
onaji("値が未観測の《●》も、後の照合の「予測」に数える", kekka(tasu("13:30", "《●架空株》 ≟ 〔●上昇 ∎〕")), NASHI)
onaji("根拠の無い評価も通る", kekka(tasu("9:00", "＊荒い ⊝ → ？荒い")), NASHI)
onaji("知らせの本文は何でも通る", kekka(hyou=[(m, z.replace("架空の増益の発表", "架空の減益の発表")) for m, z in HYOU]), NASHI)
onaji("同じ断面に値が二行あると、前の行は黙って捨てる", kekka(hyou=[("A", "値\t9:10\t架空株.終値\t9999\t円\tR1")] + HYOU), NASHI)
onaji("根拠なしに語だけ書くと出る", kekka(tasu("9:10", "『●陰線』_A")), ihan("R9"))
onaji("区間内の向き(陽線・陰線)は、③ で書けば値と逆でも通る", kekka(tasu("9:10", "③ 『●陰線』_A")), NASHI)

# ▽ の引数の書き方。前… の 比 を抜いたので、断面の無い引数は黙る(rounds/14.md)
HIKI = "(●架空株|9:10, ●架空株|9:00)"
def hiki(arg, go):
    d = danmen("9:10"); assert HIKI in d
    return mukidake(SRC.replace(d, d.replace(HIKI, arg).replace("『●上昇 ●縮小 ●増加』", f"『●{go}』")), HYOU)
for arg in ("(●架空株|9:10, ●架空株)", "(●架空株, ●架空株|9:00)", "(●架空株, ●架空株)"):
    onaji("断面の無い引数は、逆の語も黙って通る " + arg, hiki(arg, "下降"), set())
IREKAE = "(●架空株|9:00, ●架空株|9:10)"
# 順が逆(rounds/15.md)。帳簿に断面が現れる順で見る
onaji("(前, 後)の順は、正しい語でも「順が逆」だけ", hiki(IREKAE, "上昇"), {"順が逆"})
onaji("(前, 後)の順は、逆の語でも「順が逆」だけ", hiki(IREKAE, "下降"), {"順が逆"})
GYJ = kae("9:10", HIKI, IREKAE)
onaji("順が逆は違反でも突合でもない", kekka(GYJ), shougou("順が逆"))
onaji("対応表を渡さなければ出さない", {x[0] for x in G.shoukai(G.load(GYJ), HYOU)}, set())
with tempfile.TemporaryDirectory() as tmp:
    f = os.path.join(tmp, "g.tmb"); open(f, "w", encoding="utf-8").write(GYJ)
    r2 = subprocess.run([sys.executable, HERE + "/../lang/program.py", f, "A=" + L1, TSV], capture_output=True,
                        encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
onaji("順が逆は終了コードに入れない", (r2.returncode, r2.stdout.split("\n")[0].endswith("照合の食い違い 1")), (0, True))
onaji("順が逆でも単位の違いは出る",           # 9:00 は一日の ▽ も使うので、9:10 の ▽ の指摘だけを見る
      {x[0] for x in G.muki_awase(G.load(GYJ), kaeru("9:00", "終値", tani="USD"), MUKI) if "9:10" in x[2]},
      {"順が逆", "単位が違う"})
NO9 = [(m, z) for m, z in HYOU if not z.startswith(gyou("9:00", "終値"))]
HIGYAKU = NO9 + [("A", "比\t9:10\t1010<1011\t架空株.終値,架空株.前終値")]
onaji("比 の経路: 正しい順なら 比 と逆の語が出る", koko(SRC, HIGYAKU), {"向きが逆"})
onaji("比 の経路: 順が逆なら 比 の向きも言わない", koko(GYJ, HIGYAKU), {"順が逆"})
onaji("値 の行も 比 も無く ▽ だけでも、順は出る", mukidake(GYJ, []), {"順が逆"})
onaji("表に無い語の ▽ には言わない", koko(GYJ.replace(IREKAE + " → 『●上昇 ●縮小 ●増加』", IREKAE + " → 『●観察』"), HYOU), set())
onaji("同じ断面どうしは順が逆でない", "順が逆" in hiki("(●架空株|9:10, ●架空株|9:10)", "横ばい"), False)
onaji("同じ断面の見出しを後でもう一度開いても、初めの位置で見る", mukidake(SRC + "\n(A, R1, 9:00):\n  ③ 『●架空株』_A\n", HYOU), set())
onaji("別の主体の同じ名の断面が先にあっても混ざらない", mukidake("(B, R1, 9:10):\n  ③ 『●架空株』_B\n\n" + SRC, HYOU), set())
MAE = "(●架空株|9:10, ●架空株|8:50)"
onaji("帳簿に無い断面は順が分からないので黙る", hiki(MAE, "上昇"), set())
onaji("その断面が別の主体にしか無くても黙る", mukidake(kae("9:10", HIKI, MAE) + "\n(B, R1, 8:50):\n  ③ 『●架空株』_B\n", HYOU), set())
FURIKAERI = kae("9:10", HIKI, MAE) + "\n(A, R1, 8:50):\n  ③ 『●架空株』_A\n"
onaji("後から過去の断面を書き足すと、時刻が正しくても順が逆と出る(残る穴)", mukidake(FURIKAERI, HYOU), {"順が逆"})
import decimal
try: mukidake(SRC, kaeru("9:00", "終値", "1e9999999999999999999")); EXP = "落ちない"
except decimal.InvalidOperation: EXP = "落ちる"
onaji("値 の指数が極端だと例外で落ちる", EXP, "落ちる")

# ── 書ける ──
def nichime(s): return re.sub(r"(?<![\d.])(\d{1,2}):(\d\d)(?!\d)", r"2日目\1時\2分", s)
NS, NH = nichime(SRC), [(m, nichime(z)) for m, z in HYOU]
onaji("日付と時刻を 2日目9時00分 の形で書く(帳簿・記録票・見出し)", ("(A, R1, 2日目9時00分):" in NS, kekka(NS, NH)), (True, NASHI))
onaji("その形でも向きの逆は出る", shoku(NS.replace("『●上昇 ●縮小", "『●下降 ●縮小", 1), NH), {"向きが逆"})

JUU = "《●上昇[0.4] ●下降[0.4] ●横ばい[0.2]》"
def saki(p, q):
    """9:00 の予測に先の時刻 p、9:10 の照合の左辺に q を付ける。"""
    lab = lambda t: f"《●上昇|{t}[0.4] ●下降|{t}[0.4] ●横ばい|{t}[0.2]》"
    s = kae("9:00", JUU, lab(p)); d = danmen("9:10"); assert JUU + " ≟" in d
    return s.replace(d, d.replace(JUU + " ≟", lab(q) + " ≟", 1))
onaji("予測に先の時刻を付けて、同じ時刻で照合する", kekka(saki("9:10", "9:10")), NASHI)
onaji("片方の時刻だけ違うと出る", kekka(saki("9:10", "9:20")), ihan("R16"))
onaji("先の時刻と、照合を書いた断面の違いは見ない", kekka(saki("9:50", "9:50")), NASHI)

# ── 書けない(解析できない) ──
for s in ("●架空株|12月28日9:00", "●架空株|1日目9:00"):  # 日付の後に : を使う形だけ
    try: T.parse(s); onaji("解析できない " + s, "解析できた", "解析できない")
    except T.Fail: onaji("解析できない " + s, "解析できない", "解析できない")

print(f"試作05: OK {ok} / NG {ng}")
sys.exit(bool(ng))
