# -*- coding: utf-8 -*-
"""試作06(数量と条件)。通ること、拾うこと、見ないことを確かめる(proto06/README.md)。"""
import glob, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T, program as G

rd = lambda f: open(f, encoding="utf-8").read()
TSV = [HERE + "/../jisho/muki.tsv", HERE + "/muki.tsv"]
MUKI = [z for f in TSV for z in rd(f).split("\n")]
SHIKI = ("check_operator_args", "check_juxtaposition", "check_ninshiki", "check_hitsubushi")
# 帳簿ごとの記録票の持ち主
MOCHI = {"sashine": "A", "bubun": "A", "songiri": "M", "oisho": "B", "kaitsuke": "A", "bunkatsu": "A", "ribarai": "A",
         "norikae": "A", "haitou": "A", "ukewatashi": "A", "sentaku": "A", "teishi": "A", "saitei": "A"}
def l1(n): return [(MOCHI[n], HERE + f"/{n}.l1")] + ([("A", HERE + "/oisho_A.l1")] if n == "oisho" else [])
def src(n): return rd(HERE + f"/{n}.tmb")
def hyou(n): return [(me, z) for me, f in l1(n) for z in rd(f).split("\n") if z]

def kekka(n, s=None, h=None, muki=MUKI):
    """(違反の規則, 突合の種類, 照合の種類, 式ごとの検査)"""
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
    """算 の行を外した記録票。算 と関わらない点だけを見る試験で使う
    (値 を書き換えると、残した 算 の被演算子とも食い違うため)。"""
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
onaji("帳簿の一覧が漏れていない", sorted(os.path.basename(f)[:-4] for f in glob.glob(HERE + "/*.tmb")), sorted(MOCHI))
for n in MOCHI:
    r = subprocess.run([sys.executable, HERE + "/../lang/program.py", HERE + f"/{n}.tmb"]
                       + [f"{m}={f}" for m, f in l1(n)] + TSV, capture_output=True,
                       encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    mati = 1 if n == "oisho" else 0          # 追証は、客の入金が出ないまま期限が来る筋
    onaji("コマンド " + n, (r.returncode, r.stdout.split("\n")[0]),
          (0, f"{len(G.load(src(n)))}式 / 違反 0 / 突合の食い違い {mati} / 照合の食い違い 0"))
    onaji("式ごとの検査も通る " + n, kekka(n), (set(), {"発行記録なし"}, set(), set()) if mati else NASHI)
# 第25回で sonota/(形だけの10題)を無くした。10・11 は proto08(kinri・houkai)、
# 04・07・13・15・26・28・33・34 は proto10 に、記録票つきで書き直した
onaji("sonota は無い", os.path.isdir(HERE + "/sonota"), False)
onaji("書き直した先がある", [os.path.isfile(HERE + f"/../{p}") for p in
                        ("proto08/kinri.tmb", "proto08/houkai.tmb", "proto10/karauri.tmb", "proto10/uwasa.tmb",
                         "proto10/haishi.tmb", "proto10/yomi.tmb", "proto10/kainyuu.tmb", "proto10/furikou.tmb",
                         "proto10/teisei.tmb", "proto10/shougai.tmb")], [True] * 10)

# ── 拾うもの ──
onaji("比 が成り立たない", "計算が成り立たない" in kekka("songiri", h=hi("songiri", ("930<950", "930>950")))[2], True)
onaji("値 と 比 の数が違う", kekka("songiri", h=hi("songiri", ("甲.終値\t930", "甲.終値\t960"))), shougou("値と計算が違う"))
onaji("￠ゝ で訳した量が記録票に無い", kekka("bubun", h=[x for x in hyou("bubun") if "残り" not in x[1]]), shougou("訳せていない"))
onaji("値が下がったのに上昇と書く(配当の ▽)", kekka("haitou", kae("haitou", "『●下降』", "『●上昇』")), shougou("向きが逆"))
onaji("値が下がったのに上昇と書く(値洗いの ▽)", kekka("norikae", kae("norikae", "『●下降』", "『●上昇』")), shougou("向きが逆"))
onaji("契約を置いた所: 基準内だけから売る判断を導く",
      kekka("songiri", ato("songiri", "③ 『●基準内』_M", "『●基準内』_M ⇒ ●判断_M(売る ∣ ●基準内, τ2)")), ihan("R4"))
onaji("契約を置いた所: 指値到達だけから約定を導く",
      kekka("sashine", ato("sashine", "③ 『●指値到達』_A", "『●指値到達』_A ⇒ 『●約定』_A")), ihan("R4"))
onaji("同じ断面の判断の条件を書き足して変える", kekka("songiri", ato("songiri", "① 【売れ】", "●判断_M(売る ∣ ●大幅安, τ3)")), ihan("R10"))
onaji("数値を帳簿に書く", kekka("songiri", ato("songiri", "① 【売れ】", "《●基準(950)》_M")), ihan("R13"))
onaji("追証の請求を出した側の発行が無い", len(G.totsugou(G.load(kae("oisho", "  ① ●追証請求_{B→A}\n", "")))), 2)
onaji("取消の知らせを出した側の発行が無い", kekka("bubun", kae("bubun", "  ① ●知らせ_{B→A}(取消)\n", ""))[1], {"発行記録なし"})

# ── ③ で観測した条件の語と、同じ断面の 比(proto06/muki.tsv) ──
UE, WARE = "③ 『●基準内』_M", "③ 『●基準割れ』_M\n"
TOB = hi("kaitsuke", ("応募数\t620000", "応募数\t100000"), ("620000>=500000", "100000<500000"))
onaji("基準の下なのに 基準内 と観測する(損切り)",
      kekka("songiri", kae("songiri", WARE + "  『●基準割れ』_M ⇒ ●判断_M(売る ∣ ●基準割れ, τ3)", "③ 『●基準内』_M")), shougou("向きが逆"))
for n, a, b in (("songiri", "③ 『●基準内』_M", "③ 『●基準割れ』_M"), ("sashine", "③ 『●指値未達』_A", "③ 『●指値到達』_A"),
                ("sashine", "③ 『●指値到達』_A", "③ 『●指値未達』_A"), ("teishi", "③ 『●停止値段到達』_A", "③ 『●停止値段の内』_A"),
                ("teishi", "③ 『●停止値段の内』_A", "③ 『●停止値段到達』_A")):
    onaji("逆の語 " + n + " " + b, kekka(n, kae(n, a, b)), shougou("向きが逆"))
onaji("注文より多い約定を 一部約定 と観測する",     # 算 の行を残すので、被演算子との食い違いも出る
      kekka("bubun", h=hi("bubun", ("約定数量\t300", "約定数量\t800"), ("300<500", "800>500"))),
      shougou("向きが逆", "値と計算が違う"))
onaji("応募が下限に足りないのに 下限到達 と観測する", kekka("kaitsuke", h=TOB), shougou("向きが逆"))
onaji("足りているのに 担保不足 と観測する",         # 同上。算 の被演算子(評価額)とも食い違う
      kekka("oisho", h=hi("oisho", ("評価額\t240000", "評価額\t340000"), ("240000<300000", "340000>300000"))),
      (set(), {"発行記録なし"}, {"向きが逆", "値と計算が違う"}, set()))
onaji("行使価格の上なのに 行使価格割れ と観測する", kekka("sentaku", h=hi("sentaku", ("終値\t960", "終値\t1060"), ("960<1000", "1060>1000"))), shougou("向きが逆"))
onaji("比 の左右が逆の書き方でも読む", kekka("songiri", kae("songiri", WARE + "  『●基準割れ』_M ⇒ ●判断_M(売る ∣ ●基準割れ, τ3)", "③ 『●基準内』_M"),
      h=hi("songiri", ("930<950\t甲.終値,甲.基準", "950>930\t甲.基準,甲.終値"))), shougou("向きが逆"))

# 照合だけを見る。songiri の3日目は 930<950 なので、ここに 基準内 を置くと、当てる書き方なら食い違う
def gyaku(*gyou, h=()):
    p = G.load(ato("songiri", "① 【売れ】", *gyou))
    return [k for k, _, _ in G.muki_awase(p, hyou("songiri") + list(h), MUKI)]
onaji("③ に足した逆の語は拾う", gyaku("③ 『●基準内』_M"), ["向きが逆"])
onaji("同じ断面のラベルを持つ語は拾う", gyaku("③ 『●基準内|3日目』_M"), ["向きが逆"])
for nm, g in (("予測の 《 》", "《●基準内[0.6] ●基準割れ[0.4]》_M"), ("⟹ の先", "『●甲』_M ⟹ 《●基準内》"),
              ("○ の語", "③ 『○基準内』_M"), ("別の断面のラベル", "③ 『●基準内|2日目』_M"),
              ("〔 〕 の記録", "〔●基準内 ∎〕 ⇒ M_M(○基準内|3日目)"), ("③ でない行の 『 』", "『●基準内』_M ⇒ 《◫約定》_M"),
              ("③ の行の 《 》", "③ 《●基準内》_M")):
    onaji("照合しない " + nm, gyaku(g), [])
def atai(*z): return [("M", x) for x in z]
onaji("同じ名前を持つ対象が二つなら黙る(値だけ)", gyaku("③ 『●基準内』_M", h=atai("値\t3日目\t乙.終値\t800\t円\tR1")), [])
onaji("同じ名前を持つ対象が二つなら黙る(比 も)", gyaku("③ 『●基準内』_M", h=atai(
    "値\t3日目\t乙.終値\t800\t円\tR1", "値\t3日目\t乙.基準\t900\t円\tR1", "比\t3日目\t800<900\t乙.終値,乙.基準")), [])
onaji("他の主体の 比 は読まない", [k for k, _, _ in G.muki_awase(G.load(ato("songiri", "① 【売れ】", "③ 『●基準内』_M")),
      [("A", z) for _, z in hyou("songiri")], MUKI)], [])
# 対象は語ごとに数える。行ごとに一つでも、合わせて二つなら黙る(上昇の行は 値,前 と 終値,前終値)
def agaru(*hi):
    p = G.load("(M, R1, τ1):\n  ③ 『●甲 ●指数 ●上昇』_M")
    return [k for k, _, _ in G.muki_awase(p, atai(*hi), MUKI)]
KOU, SHI = "比\tτ1\t110>100\t甲.終値,甲.前終値", "比\tτ1\t90<100\t指数.値,指数.前"
onaji("一断面に二つの対象が別々の行に当たるなら黙る", agaru(KOU, SHI), [])
onaji("対象が指数だけなら読む", agaru(SHI), ["向きが逆"])
# 観測の行だけを見る。③ でない行の矢印の無い 『 』 と、③ の行の矢印の中は見ない
onaji("照合しない ③ でない行の矢印の無い 『 』", gyaku("『●基準内』_M"), [])
for k in ("→", "⇒", "⟹"):
    onaji("照合しない ③ の行の矢印 " + k, gyaku(f"③ 『●基準内』_M {k} 《◫約定》_M"), [])
    onaji("照合しない ③ の行の矢印の先 " + k, gyaku(f"③ 《◫約定》_M {k} 『●基準内』_M"), [])
# 限界: ③ の語は対象を書かない。記録票に無い対象(乙)の話でも、残った一つ(甲)と引き合わせる
onaji("限界: 記録票に無い対象の語も、残った対象と合わせる", gyaku("③ 『●乙 ●基準内』_M"), ["向きが逆"])

# ── 算 の行。足し算と引き算だけ。第一項が結果で、残りが被演算子(位置に意味がある) ──
SAN, NA = "200=500-300", "注文.残り,注文.注文数量,注文.約定数量"
onaji("算 の式が合わない", kekka("bubun", h=hi("bubun", (SAN, "200=500-200"))),
      shougou("計算が成り立たない", "値と計算が違う"))
onaji("算 の結果の名前の値が違う", kekka("bubun", h=hi("bubun", ("注文.残り\t200", "注文.残り\t999"))),
      shougou("値と計算が違う"))                 # 式だけ検算しても通ってしまう穴
onaji("算 の被演算子の値が違う(式は合っている)", kekka("bubun", h=hi("bubun", (SAN, "200=400-200"))),
      shougou("値と計算が違う"))
onaji("算 の項の順を逆にすると食い違う", kekka("bubun", h=hi("bubun", (SAN, "200=300-500"))),
      shougou("計算が成り立たない", "値と計算が違う"))
onaji("算 の名前だけ入れ替えても食い違う", kekka("bubun", h=hi("bubun", (NA, "注文.残り,注文.約定数量,注文.注文数量"))),
      shougou("値と計算が違う"))
onaji("算 の結果の名前が記録票に無ければ食い違う", kekka("bubun", h=hi("bubun", (NA, "注文.余り,注文.注文数量,注文.約定数量"))),
      shougou("値と計算が違う"))
for nm, shiki in (("掛け算", "150000=500*300"), ("割り算", "200=600/3"), ("項が一つ", "200=200"),
                  ("名前の式", "残り=注文数量-約定数量"), ("時刻の字面", "1:00=9:30-8:30")):
    onaji("算 に書けない " + nm, kekka("bubun", h=hi("bubun", (SAN, shiki))), shougou("読めない計算"))
onaji("算 の名前の数が項と合わない", kekka("bubun", h=hi("bubun", (NA, "注文.残り,注文.注文数量"))), shougou("読めない計算"))
onaji("算 は三項以上も読む", kekka("bubun", h=hi("bubun", (SAN, "200=500-200-100"), (NA, NA + ",注文.約定数量"))),
      shougou("値と計算が違う"))                 # 式は成り立つ。300≠200 と 300≠100 の食い違いだけ
onaji("追証の不足の算が合わない", kekka("oisho", h=hi("oisho", ("60000=300000-240000", "60000=300000-200000"))),
      (set(), {"発行記録なし"}, {"計算が成り立たない", "値と計算が違う"}, set()))
onaji("算 は 値 の代わりにならない", kekka("bubun", h=[x for x in hyou("bubun") if not x[1].startswith("値\t9:30\t注文.残り")]),
      shougou("訳せていない", "値と計算が違う"))
# 符号は演算子。左辺と右辺の一つ目は符号ごと、二つ目以降は符号を落として 値 と突き合わせる
FUGO = ("値\t9:30\t注文.差\t0\t株\tR1", "値\t9:30\t注文.正\t100\t株\tR1",
        "算\t9:30\t0=-100+100\t注文.差,注文.負,注文.正")
def fugo(*z):
    return [(k, nm) for k, nm, _ in G.shoukai(G.load(src("bubun")), hyou("bubun") + [("A", x) for x in FUGO + z])]
onaji("算 の一つ目の被演算子は符号ごと突き合わせる", fugo("値\t9:30\t注文.負\t100\t株\tR1"),
      [("値と計算が違う", "注文.負")])
onaji("符号どおりの値なら食い違わない(二つ目は +100 も 100 も同じ)", fugo("値\t9:30\t注文.負\t-100\t株\tR1"), [])
# 列が足りない行は、照合に渡す前に retsu_busoku() が位置を返す(読めない式なら止めない)
def retsu(*z):
    return G.retsu_busoku(G.load(src("bubun")), hyou("bubun") + [("A", x) for x in z])
onaji("算 の列が足りない", retsu("算\t9:30\t" + SAN), len(hyou("bubun")))
onaji("算 の式が読めなければ、列が足りなくても止めない", retsu("算\t9:30\t200=500*300"), None)
onaji("算 がある断面の 値 は四列目まで要る", retsu("値\t9:00\t注文.注文数量", "算\t9:00\t500=400+100\t注文.注文数量,注文.甲,注文.乙"),
      len(hyou("bubun")))
onaji("そのままの記録票は列が足りない行が無い", retsu(), None)
# 算 の行は向きの照合(muki_awase)が読まない。対象の数にも数えない
onaji("算 の行は対象の数に数えない", gyaku("③ 『●基準内』_M", h=atai("算\t3日目\t900=1000-100\t乙.終値,乙.前終値,乙.下げ")),
      ["向きが逆"])

# ── 見ないもの。見るようにしたら、ここと README を直す ──
onaji("基準の上なのに 売れ と命じても通る", kekka("songiri", ato("songiri", UE, "① 【売れ】")), NASHI)
onaji("条件を別の語にした判断は、契約に当たらない", kekka("songiri", ato("songiri", UE, "『●基準内』_M ⇒ ●判断_M(売る ∣ ◫下落, τ2)")), NASHI)
onaji("基準割れなのに 持て と命じても通る", kekka("songiri", kae("songiri", "【売れ】", "【持て】")), NASHI)
onaji("判断の条件に、観測していない語を書いても通る", kekka("songiri", kae("songiri", "売る ∣ ●基準割れ", "売る ∣ ●大暴騰")), NASHI)
onaji("誤字の語も通る", kekka("sashine", kae("sashine", "『●指値未達』", "『●指値味達』")), NASHI)
onaji("表に無い語や誤字は、▽ の結果でも通る", kekka("haitou", kae("haitou", "『●下降』", "『●下隆』")), NASHI)
onaji("③ で直接 約定 と書けば、値に関係なく通る", kekka("sashine", ato("sashine", "③ 『●指値到達』_A", "③ 『●約定』_A")), NASHI)
onaji("応募が下限に足りないのに 成立 と書いても通る(下限到達の行は無し)",
      kekka("kaitsuke", kae("kaitsuke", "  ③ 『●下限到達』_A\n", ""), h=TOB), NASHI)
onaji("二つの帳簿で同じ不足額が食い違っても通る", kekka("oisho", h=hi("oisho", ("追証請求_{B→A}.不足\t60000", "追証請求_{B→A}.不足\t1"))),
      (set(), {"発行記録なし"}, set(), set()))
onaji("期限の日を過ぎたかは見ない", kekka("oisho", h=hi("oisho", ("期限\t3\t", "期限\t30\t"))), (set(), {"発行記録なし"}, set(), set()))
onaji("基準を日ごとに動かしても通る", kekka("songiri", h=hi("songiri", ("2日目\t甲.基準\t950", "2日目\t甲.基準\t800"), ("970>=950", "970>=800"))), NASHI)
onaji("算 の行が無ければ 残り = 注文 − 約定 は見ない",
      kekka("bubun", h=san_nuki(hi("bubun", ("残り\t200", "残り\t999")))), NASHI)
onaji("算 の行を外せば、一部約定 の語が無い限り注文より多い約定も通る",
      kekka("bubun", kae("bubun", "  ③ 『●一部約定』_A\n", ""),
            h=san_nuki(hi("bubun", ("約定数量\t300", "約定数量\t800"), ("300<500", "800>500")))), NASHI)
onaji("分割比と株数の掛け算は見ない", kekka("bunkatsu", h=hi("bunkatsu", ("200\t株", "999\t株"))), NASHI)
onaji("利息 = 額面 × 利率 は見ない", kekka("ribarai", h=hi("ribarai", ("利息\t2000", "利息\t9"))), NASHI)
onaji("値洗いの損益の符号は見ない", kekka("norikae", h=hi("norikae", ("-40000", "40000"))), NASHI)
onaji("配当の受取 = 株数 × 配当 は見ない", kekka("haitou", h=hi("haitou", ("受取\t3000", "受取\t9"))), NASHI)
onaji("比べる二つの単位が違っても通る", kekka("teishi", h=hi("teishi", ("10:00\t甲.下限値段\t850\t円", "10:00\t甲.下限値段\t850\tUSD"))), NASHI)
onaji("二つの対象の値の差は、向きを見ない", kekka("saitei", h=hi("saitei", ("値西.値段\t1008", "値西.値段\t900"), ("1008>1000", "900<1000"))), NASHI)
BETSU = [x for x in hyou("ukewatashi") if not x[1].startswith(("値\t受渡日\t約定.代金", "比"))] + [("A", "値\t受渡日\t現金.代金\t1\t円\tR1")]
onaji("訳した量は名前の末尾だけで探す(別の対象の値でも通る)", kekka("ukewatashi", h=BETSU), NASHI)

# ── 書けない ──
for nm, gyou in (("時刻の大小", "比\t20日目\t12時00分<15時00分\t買付け.期限,買付け.締切"),
                 ("掛け算", "比\t20日目\t1000=500*2\t買付け.数,買付け.下限")):
    onaji("比 に書けない " + nm, "読めない計算" in kekka("kaitsuke", h=hyou("kaitsuke") + [("A", gyou)])[2], True)

print(f"試作06: OK {ok} / NG {ng}")
sys.exit(bool(ng))
