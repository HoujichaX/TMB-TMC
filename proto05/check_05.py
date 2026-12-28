# -*- coding: utf-8 -*-
"""試作05(架空の株の一日)。通ること、拾うこと、書けない・見ないことを確かめる(rounds/13.md)。"""
import os, re, subprocess, sys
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
onaji("届かない断面に値がある", kekka(hyou=HYOU + [("A", "値\t13:20\t架空株.終値\t1055\t円\tR1")]), shougou("観測が無い"))

# ── 見ないもの(rounds/13.md)。見るようにしたら、ここを直す ──
TAKANE = hi("9:10", ("高値\t1012", "高値\t1001"), ("1012>1004\t", "1001<1004\t"), ("1012>1010\t", "1001<1010\t"))
onaji("高値が始値より低くても、比 が正直なら通る(値幅は別に見ない)", kekka(hyou=TAKANE), NASHI)
onaji("値幅が 高値−安値 と違っても通る", kekka(hyou=hi("9:00", ("値幅\t12", "値幅\t999"))), NASHI)
onaji("前終値が前の断面の終値と違っても通る", kekka(hyou=hi("9:10", ("前終値\t1004", "前終値\t1001"), ("1010>1004\t架空株.終値,架空株.前終値", "1010>1001\t架空株.終値,架空株.前終値"))), NASHI)
onaji("比 を書き忘れると向きは黙って通る", kekka(kae("9:10", "『●上昇 ●", "『●下降 ●"), [h for h in HYOU if not ("\t9:10\t" in h[1] and "架空株.前終値" in h[1] and h[1].startswith("比"))])[2] & {"向きが逆"}, set())
onaji("当たった候補だけを引いて照合できる", kekka(kae("9:50", "《●上昇[0.3] ●下降[0.6] ●横ばい[0.1]》 ≟", "《●上昇[0.3]》 ≟")), NASHI)
onaji("予測の先の時刻を書いても、別の時刻の照合を通す", kekka(tasu("15:00", "《●上昇[0.3] ●下降[0.6] ●横ばい[0.1]》 ≟ 〔●上昇 ∎〕")), NASHI)
onaji("時刻の順は見ない", kekka(SRC.replace("9:10", "15:30"), [(m, z.replace("9:10", "15:30")) for m, z in HYOU]), NASHI)
onaji("根拠の無い評価も通る", kekka(tasu("9:00", "＊荒い ⊝ → ？荒い")), NASHI)
onaji("知らせの本文は何でも通る", kekka(hyou=[(m, z.replace("架空の増益の発表", "架空の減益の発表")) for m, z in HYOU]), NASHI)
onaji("同じ断面に値が二行あると、前の行は黙って捨てる", kekka(hyou=[("A", "値\t9:10\t架空株.終値\t9999\t円\tR1")] + HYOU), NASHI)
onaji("根拠なしに語だけ書くと出る", kekka(tasu("9:10", "『●陰線』_A")), ihan("R9"))
onaji("区間内の向き(陽線・陰線)は、③ で書けば値と逆でも通る", kekka(tasu("9:10", "③ 『●陰線』_A")), NASHI)

# 長い区間の差に、10分の語を使うと誤って出る(比 の 前終値 と当たる)
NAGAI = "▽^{(A,R1,13:10)}(●架空株|13:10, ●架空株|10:00) → 『●下降』_A"
onaji("長い区間の差に同じ語を使うと、正しくても『向きが逆』", kekka(tasu("13:10", NAGAI)), shougou("向きが逆"))

# ── 書けない(解析できない) ──
for s in ("●架空株|12月28日9:00", "●架空株|1日目9:00"):
    try: T.parse(s); onaji("解析できない " + s, "解析できた", "解析できない")
    except T.Fail: onaji("解析できない " + s, "解析できない", "解析できない")

print(f"試作05: OK {ok} / NG {ng}")
sys.exit(bool(ng))
