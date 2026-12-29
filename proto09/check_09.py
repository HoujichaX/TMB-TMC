# -*- coding: utf-8 -*-
"""試作09(増資・合併・社債・貸株の料・成行注文・手数料と税・銀行間の連鎖・決算・為替)。
通ること、拾うこと、見ないこと、書けないことを確かめる(proto09/README.md)。"""
import glob, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T, program as G

rd = lambda f: open(f, encoding="utf-8").read()
TSV = [HERE + "/../jisho/muki.tsv", HERE + "/muki.tsv"]
MUKI = [z for f in TSV for z in rd(f).split("\n")]
SHIKI = ("check_operator_args", "check_juxtaposition", "check_ninshiki", "check_hitsubushi")
NAMAE = sorted(os.path.basename(f)[:-4] for f in glob.glob(HERE + "/*.tmb"))
def l1(n): return [(os.path.basename(f)[len(n) + 1:-3], f) for f in sorted(glob.glob(f"{HERE}/{n}_*.l1"))]
def src(n): return rd(f"{HERE}/{n}.tmb")
def hyou(n): return [(me, z) for me, f in l1(n) for z in rd(f).split("\n") if z]

def kekka(n, s=None, h=None, muki=MUKI):
    """(違反の規則, 突合の種類, 照合の種類, 通らない式ごとの検査)"""
    p = G.load(src(n) if s is None else s)
    return ({x[0] for x in G.check(p)}, {x[0] for x in G.totsugou(p)},
            {x[0] for x in G.shoukai(p, hyou(n) if h is None else h, muki)},
            {c for l in p for c in SHIKI if getattr(T, c)(l["木"])})
def kae(n, a, b):
    s = src(n); assert a in s, (n, a)
    return s.replace(a, b, 1)
def ato(n, a, *gyou): return kae(n, a, a + "".join("\n  " + g for g in gyou))
def hi(n, *kumi):
    """記録票の行を書き換える。kumi は (前, 後)。"""
    out = hyou(n)
    for a, b in kumi:
        assert any(a in z for _, z in out), (n, a)
        out = [(m, z.replace(a, b)) for m, z in out]
    return out
def san_nuki(h):
    """算 の行を外した記録票。算 と関わらない点を見る試験で使う。"""
    return [x for x in h if not x[1].startswith("算")]

ok = ng = 0
def onaji(nm, got, want):
    global ok, ng
    ok, ng = ok + (got == want), ng + (got != want)
    if got != want: print("NG", nm, got)
NASHI = (set(), set(), set(), set())
def ihan(*r): return (set(r), set(), set(), set())
def shougou(*r): return (set(), set(), set(r), set())

# ── 通る ──
onaji("帳簿の一覧", NAMAE, ["gappei", "kashikabu", "kawase", "kessan", "nariyuki",
                            "rensa", "shasai", "tesuryo", "zoushi"])
onaji("記録票の無い帳簿は無い", [n for n in NAMAE if not l1(n)], [])
for n in NAMAE:
    onaji("式ごとの検査も通る " + n, kekka(n), NASHI)
    r = subprocess.run([sys.executable, HERE + "/../lang/program.py", f"{HERE}/{n}.tmb"]
                       + [f"{m}={f}" for m, f in l1(n)] + TSV, capture_output=True,
                       encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    onaji("コマンド " + n, (r.returncode, r.stdout.split("\n")[0]),
          (0, f"{len(G.load(src(n)))}式 / 違反 0 / 突合の食い違い 0 / 照合の食い違い 0"))

# ── 拾うもの: 算 の行(足し算と引き算) ──
# 結果の名前の値を替える。式だけを検算していたら、ここが穴になる
for n, a, b in (("zoushi", "甲.発行後株数\t1200000", "甲.発行後株数\t999"),
                ("gappei", "丙.発行済株数\t1500000", "丙.発行済株数\t999"),
                ("shasai", "社債.発行後残高\t3000000000", "社債.発行後残高\t999"),
                ("kashikabu", "貸株料.合計\t19726", "貸株料.合計\t999"),
                ("nariyuki", "約定.約定数量\t1000", "約定.約定数量\t999"),
                ("tesuryo", "売却.受取\t958270", "売却.受取\t999"),
                ("rensa", "所要額.不足\t2800000000", "所要額.不足\t999"),
                ("kessan", "決算.増益額\t1200000000", "決算.増益額\t999"),
                ("kawase", "外貨預金.評価円貨\t1440000", "外貨預金.評価円貨\t999")):
    onaji("算 の結果の名前の値を替える " + n, kekka(n, h=hi(n, (a, b))), shougou("値と計算が違う"))
# 被演算子の名前の値を替える(式は書き換えない)
onaji("算 の被演算子の値を替える(丙の枠)", kekka("rensa", h=hi("rensa", ("調達枠.乙の枠\t2000000000", "調達枠.乙の枠\t999"))),
      shougou("値と計算が違う"))
onaji("算 の被演算子の値を替える(税)", kekka("tesuryo", h=hi("tesuryo", ("売却.税\t40630", "売却.税\t999"))),
      shougou("値と計算が違う"))
# 式そのものを壊す
onaji("算 の式が合わない(合併)", kekka("gappei", h=hi("gappei", ("1500000=1000000+500000", "1500000=1000000+400000"))),
      shougou("計算が成り立たない", "値と計算が違う"))
onaji("算 の三項の足し算が合わない(成行)", kekka("nariyuki", h=hi("nariyuki", ("1000=500+300+200", "1000=500+300+100"))),
      shougou("計算が成り立たない", "値と計算が違う"))
# 引き算は順序が効く。三項の引き算の順を入れ替えると落ちる
onaji("算 の三項の引き算の順を替える(手数料と税)",
      kekka("tesuryo", h=hi("tesuryo", ("958270=1000000-1100-40630", "958270=1100-1000000-40630"))),
      shougou("計算が成り立たない", "値と計算が違う"))
onaji("算 の名前だけ入れ替える(増資)",
      kekka("zoushi", h=hi("zoushi", ("甲.発行後株数,甲.発行前株数,増資.新株数", "甲.発行後株数,増資.新株数,甲.発行前株数"))),
      shougou("値と計算が違う"))
# 算 は同じ断面の中でしか突き合わせない。前の断面の 値 は右辺に使えない
onaji("算 の右辺に前の断面の名前を使う(増資)",
      kekka("zoushi", h=hyou("zoushi") + [("A", "算\t払込日\t1200000=1000000+200000\t甲.発行後株数,甲.発行済株数,増資.新株数")])[2],
      {"値と計算が違う"})
onaji("算 は 値 の代わりにならない(増資)",
      kekka("zoushi", h=[x for x in hyou("zoushi") if not x[1].startswith("値\t払込日\t甲.発行後株数")]),
      shougou("訳せていない", "値と計算が違う"))

# ── 拾うもの: ③ で観測した条件の語と、同じ断面の 比(proto09/muki.tsv) ──
# 記録票の数を逆にする(語はそのまま)
for nm, n, kumi in (
        ("希薄化", "zoushi", (("保有.持ち分率\t0.83", "保有.持ち分率\t1.83"), ("0.83<1.00", "1.83>1.00"))),
        ("額面割れ", "shasai", (("社債.流通価格\t98", "社債.流通価格\t102"), ("98<100", "102>100"))),
        ("調達難", "kashikabu", (("借株.貸出可能数\t8000", "借株.貸出可能数\t18000"), ("8000<15000", "18000>15000"))),
        ("滑り", "nariyuki", (("約定.約定値段\t1504", "約定.約定値段\t1496"), ("1504>1500", "1496<1500"))),
        ("資金不足", "rensa", (("所要額.手元額\t1200000000", "所要額.手元額\t9200000000"),
                               ("1200000000<4000000000", "9200000000>4000000000"))),
        ("増益", "kessan", (("決算.今期純利益\t6200000000", "決算.今期純利益\t4200000000"),
                            ("6200000000>5000000000", "4200000000<5000000000"))),
        ("円高", "kawase", (("ドル円.値\t144", "ドル円.値\t156"), ("144<150", "156>150")))):
    # 算 の被演算子でもある量を替えた所は、値と計算の食い違いも一緒に出る
    machi = {"向きが逆"} | ({"値と計算が違う"} if nm in ("資金不足", "増益") else set())
    onaji("条件の語と記録が逆 " + nm, kekka(n, h=hi(n, *kumi))[2], machi)
# 語のほうを逆の語に替える
onaji("売却益 を 売却損 に替える", kekka("tesuryo", kae("tesuryo", "●売却益", "●売却損")), shougou("向きが逆"))
onaji("増益 を 減益 に替える", kekka("kessan", kae("kessan", "●決算 ●増益』", "●決算 ●減益』"))[2], {"向きが逆"})
onaji("円高 を 円安 に替える", kekka("kawase", kae("kawase", "●外貨預金 ●円高』", "●外貨預金 ●円安』"))[2], {"向きが逆"})

# ── 拾うもの: ▽ の結果に置いた向きの語 ──
for n, d in (("zoushi", "払込日"), ("shasai", "1年後"), ("kessan", "発表後"), ("kawase", "τ2")):
    onaji("▽ の向きが逆 " + n, kekka(n, kae(n, "→ 『●下降』", "→ 『●上昇』"))[2], {"向きが逆"})

# ── 拾うもの: 翻訳・突合 ──
onaji("￠ゝ で訳した量の 値 の行が無い",          # 算 の被演算子でもあるので、両方出る
      kekka("kashikabu", h=[x for x in hyou("kashikabu") if not x[1].startswith("値\t月末\t貸株料.乙分")])[2],
      {"訳せていない", "値と計算が違う"})
onaji("料率の 値 の行が無い(算 とは関わらない)",
      kekka("kashikabu", h=[x for x in hyou("kashikabu") if not x[1].startswith("値\t月末\t貸株料.甲の料率")])[2],
      {"訳せていない"})
onaji("合併の知らせを出した側の発行が無い", kekka("gappei", kae("gappei", "  ① ●知らせ_{甲→A}(合併)\n", ""))[1],
      {"発行記録なし"})
onaji("貸し出した知らせの発行が無い", kekka("kashikabu", kae("kashikabu", "  ① ●知らせ_{B→A}(貸し出した)\n", ""))[1],
      {"発行記録なし"})
onaji("申込を受けた側に発行が無い", kekka("shasai", kae("shasai", "  ① ●申込_{A→K}\n", ""))[1], {"発行記録なし"})
onaji("貸付停止の知らせを受けた側の帳簿を外す",
      kekka("rensa", kae("rensa", "③ 『●知らせ_{乙→丙}(新規貸付停止) ●調達枠』_丙", "③ 『●調達枠』_丙"))[1],
      {"受領記録なし"})

# ── 拾うもの: 去数になった名を地の文でまた立てる(R7) ──
for n, a, g in (("gappei", "  ●保有乙 → ○保有乙", "●甲"),
                ("tesuryo", "  ●保有 → ○保有", "●保有")):
    onaji("○ になった名を地の文で立てる " + n, kekka(n, ato(n, a, g))[0], {"R7"})

# ── 見ないもの。見るようにしたら、ここと README を直す ──
# 単位。算 も 比 も単位を見ない(見るのは ▽ で同じ量を二断面で比べる所だけ)
onaji("算 の被演算子の単位が違っても通る(円 − 株)",
      kekka("zoushi", h=hi("zoushi", ("甲.発行前株数\t1000000\t株", "甲.発行前株数\t1000000\t円"))), NASHI)
onaji("算 の結果の単位が違っても通る",
      kekka("tesuryo", h=hi("tesuryo", ("売却.受取\t958270\t円", "売却.受取\t958270\t株"))), NASHI)
onaji("比 の二つの単位が違っても通る",
      kekka("shasai", h=hi("shasai", ("1年後\t社債.額面\t100\t円", "1年後\t社債.額面\t100\tUSD"))), NASHI)
onaji("▽ は同じ量の単位を二断面で比べるので、そこだけは出る",
      kekka("kawase", h=hi("kawase", ("τ2\tドル円.値\t144\t円", "τ2\tドル円.値\t144\tUSD")))[2], {"単位が違う"})
# 掛け算・割り算で決まる数は、どれも見ない
onaji("交換比率×株数(合併の受取株数)は見ない", kekka("gappei", h=hi("gappei", ("保有丙.株数\t10000", "保有丙.株数\t999"))), NASHI)
onaji("持ち分率(保有÷発行済)は見ない",
      kekka("zoushi", h=hi("zoushi", ("保有.持ち分率\t0.83", "保有.持ち分率\t0.50"), ("0.83<1.00", "0.50<1.00"))), NASHI)
onaji("利率(額面×利率の利息)は見ない", kekka("shasai", h=hi("shasai", ("社債.利率\t1.2", "社債.利率\t99"))), NASHI)
onaji("税額(差益×税率)は、算 が成り立つ範囲で何でも通る",
      kekka("tesuryo", h=hi("tesuryo", ("売却.税\t40630", "売却.税\t1"), ("売却.受取\t958270", "売却.受取\t998899"),
                            ("958270=1000000-1100-40630", "998899=1000000-1100-1"))), NASHI)
onaji("為替差損(数量×値幅)は見ない", kekka("kawase", h=hi("kawase", ("外貨預金.数量\t10000", "外貨預金.数量\t1"))), NASHI)
onaji("貸株の料(残高×料率×日数)は、合計が合えば何でも通る",
      kekka("kashikabu", h=hi("kashikabu", ("貸株料.甲分\t11836", "貸株料.甲分\t19000"),
                              ("貸株料.乙分\t7890", "貸株料.乙分\t726"),
                              ("19726=11836+7890", "19726=19000+726"))), NASHI)
# 算 の行が無ければ、足し引きも見ない
onaji("算 の行を外せば結果を 999 にしても通る",
      kekka("zoushi", h=san_nuki(hi("zoushi", ("甲.発行後株数\t1200000", "甲.発行後株数\t999")))), NASHI)
# 去数になった名を ③ で観測し直すと通る(第22回で持ち主が直さないと決めた穴。rounds/karigime.md)
onaji("○ になった名を ③ で観測し直すと通る", kekka("gappei", ato("gappei", "  ●保有乙 → ○保有乙", "③ 『●甲』_A")), NASHI)
# 待ちは名前(差出人と宛先)だけで満たされる。丙 は 再開 を待っているが、停止 を受けているので出ない
onaji("同じ相手の別の知らせが届いていれば、待っている知らせは突合に出ない", kekka("rensa")[1], set())
onaji("受けた行を外すと、待ちのほうが突合に出る",
      kekka("rensa", kae("rensa", "③ 『●知らせ_{乙→丙}(新規貸付停止) ●調達枠』_丙", "③ 『●調達枠』_丙"))[1],
      {"受領記録なし"})
# 条件と判断は結びつかない
onaji("資金が足りていても貸付を止める判断は通る",
      kekka("rensa", kae("rensa", "●判断_乙(新規の貸付を止める ∣ ●資金不足, τ2)", "●判断_乙(新規の貸付を止める ∣ ●手元資金, τ2)")), NASHI)
onaji("二つの帳簿で額面が食い違っても通る",
      kekka("shasai", h=hi("shasai", ("条件決定日\t社債.額面\t100", "条件決定日\t社債.額面\t1"))), NASHI)

# ── 書けない ──
for nm, n, shiki, na in (
        ("掛け算(交換比率)", "gappei", "10000=8000*1.25", "保有丙.株数,保有乙.株数,合併.交換比率"),
        ("割り算(持ち分率)", "zoushi", "0.83=10000/1200000", "保有.持ち分率,保有.株数,甲.発行後株数")):
    d = {"gappei": "合併日", "zoushi": "払込日"}[n]
    onaji("算 に書けない " + nm, kekka(n, h=hyou(n) + [(l1(n)[0][0], f"算\t{d}\t{shiki}\t{na}")])[2],
          {"読めない計算"})
onaji("比 に書けない 掛け算", "読めない計算" in kekka(
    "gappei", h=hyou("gappei") + [("A", "比\t合併日\t10000=8000*1.25\t保有丙.株数,保有乙.株数")])[2], True)

print(f"試作09: OK {ok} / NG {ng}")
sys.exit(bool(ng))
