# -*- coding: utf-8 -*-
"""試作10(空売り・噂と否定・上場廃止・違う読み・為替介入・債務不履行・統計の訂正・障害)。
通ること、拾うこと、見ないこと、書けないことを確かめる(proto10/README.md)。"""
import glob, os, re, subprocess, sys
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
def nama(n): return re.sub(r"#.*", "", src(n))      # コメントを外した帳簿(数を数えるとき)

def kekka(n, s=None, h=None, muki=MUKI):
    """(違反の規則, 突合の種類, 照合の種類, 通らない式ごとの検査)"""
    p = G.load(src(n) if s is None else s)
    return ({x[0] for x in G.check(p)}, {x[0] for x in G.totsugou(p)},
            {x[0] for x in G.shoukai(p, hyou(n) if h is None else h, muki)},
            {c for l in p for c in SHIKI if getattr(T, c)(l["木"])})
def kae(n, a, b, kai=1):
    s = src(n); assert a in s, (n, a)
    return s.replace(a, b, kai)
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
def nuki(n, atama):
    """記録票から、その書き出しの行を外す。"""
    out = [x for x in hyou(n) if not x[1].startswith(atama)]
    assert len(out) < len(hyou(n)), (n, atama)
    return out

ok = ng = 0
def onaji(nm, got, want):
    global ok, ng
    ok, ng = ok + (got == want), ng + (got != want)
    if got != want: print("NG", nm, got)
NASHI = (set(), set(), set(), set())
def ihan(*r): return (set(r), set(), set(), set())
def shougou(*r): return (set(), set(), set(r), set())

# ── 通る ──
onaji("帳簿の一覧", NAMAE, ["furikou", "haishi", "kainyuu", "karauri", "shougai", "teisei", "uwasa", "yomi"])
onaji("記録票の無い帳簿は無い", [n for n in NAMAE if not l1(n)], [])
for n in NAMAE:
    onaji("式ごとの検査も通る " + n, kekka(n), NASHI)
    r = subprocess.run([sys.executable, HERE + "/../lang/program.py", f"{HERE}/{n}.tmb"]
                       + [f"{m}={f}" for m, f in l1(n)] + TSV, capture_output=True,
                       encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    onaji("コマンド " + n, (r.returncode, r.stdout.split("\n")[0]),
          (0, f"{len(G.load(src(n)))}式 / 違反 0 / 突合の食い違い 0 / 照合の食い違い 0"))

# 置いた行の数(README の表と合っているか)
GYOU = [z for n in NAMAE for _, z in hyou(n)]
onaji("算 の行の数", len([z for z in GYOU if z.startswith("算")]), 11)
onaji("比 の行の数", len([z for z in GYOU if z.startswith("比")]), 16)
onaji("▽ を書いた所の数", sum(nama(n).count("▽") for n in NAMAE), 9)
onaji("形だけの題は残っていない", os.path.isdir(HERE + "/../proto06/sonota"), False)
# 照合できる条件の語。表の「名前二つ」の語のうち、どれかの帳簿の ③ に書いてあるもの
HYO = {z.split("\t")[0] for z in rd(HERE + "/muki.tsv").split("\n")
       if z.strip() and not z.startswith("#") and len(z.split("\t")) == 3 and "," in z.split("\t")[2]}
GO = [(n, g) for n in NAMAE for g in HYO
      for _ in re.findall(rf"③ 『[^』]*●{re.escape(g)}[ 』]", nama(n))]
onaji("③ に書いた照合できる語(語の数, か所)", (len({g for _, g in GO}), len(GO)), (14, 15))

# ≟ の行の注記(当たり・外れ・同率)が、立てた予測の重みと合うか(check_05・check_08・check_09 と同じ)
def chuki():
    out = []
    for n in NAMAE:
        for w, kiroku, chu in re.findall(r"《(.*)》 ≟ 〔●(\S+) ∎〕\s+# (当たり|外れ|同率)", src(n)):
            w = {k: float(v) for k, v in re.findall(r"●([^\s\[]+)\[([\d.]+)\]", w)}
            top = [k for k in w if w[k] == max(w.values())]
            tadashii = "同率" if len(top) > 1 else "当たり" if top == [kiroku] else "外れ"
            if chu != tadashii: out.append((n, chu, tadashii))
    return out
onaji("≟ の注記が重みと合う", chuki(), [])
onaji("≟ を書いた帳簿", sorted(n for n in NAMAE if "≟" in nama(n)), ["furikou", "haishi", "karauri", "shougai"])
# 26 為替介入は、第21回で外した 《●介入》 ≟ 〔知らせ〕 を書かない
onaji("為替介入に ≟ は無い", "≟" in nama("kainyuu"), False)
onaji("為替介入は原因を 《◫》 で持つ", nama("kainyuu").count("《◫[原因(節目割れ)≡介入]》"), 2)

# ── 拾うもの: 算 の行(足し算と引き算) ──
# 結果の名前の値を替える。式だけを検算していたら、ここが穴になる
for n, a, b in (("karauri", "決済.差損\t300000", "決済.差損\t999"),
                ("uwasa", "売買.出来高\t800000", "売買.出来高\t999"),
                ("haishi", "売却.差損\t800000", "売却.差損\t999"),
                ("yomi", "配当.減配額\t20", "配当.減配額\t999"),
                ("kainyuu", "持ち高.差損\t20000", "持ち高.差損\t999"),
                ("furikou", "回収.評価損\t750000", "回収.評価損\t999"),
                ("teisei", "統計.増加数\t120000", "統計.増加数\t999"),
                ("shougai", "停止.超過分\t30", "停止.超過分\t999")):
    onaji("算 の結果の名前の値を替える " + n, kekka(n, h=hi(n, (a, b))), shougou("値と計算が違う"))
# 被演算子の名前の値を替える(式は書き換えない)
for n, a, b in (("furikou", "回収.受取\t300000", "回収.受取\t999"),
                ("shougai", "停止.告知分\t60", "停止.告知分\t65")):
    onaji("算 の被演算子の値を替える " + n, kekka(n, h=hi(n, (a, b)))[2], {"値と計算が違う"})
# 式そのものを壊す
onaji("算 の足し算が合わない(噂の出来高)",
      kekka("uwasa", h=hi("uwasa", ("800000=300000+500000", "800000=300000+400000"))),
      shougou("計算が成り立たない", "値と計算が違う"))
# 引き算は順序が効く(500-300 ≠ 300-500)
for n, a, b in (("karauri", "300000=2300000-2000000", "300000=2000000-2300000"),
                ("teisei", "40000=5000000-4960000", "40000=4960000-5000000")):
    onaji("算 の引き算の順を替える " + n, kekka(n, h=hi(n, (a, b)))[2],
          {"計算が成り立たない", "値と計算が違う"})
# 名前だけ入れ替える(式はそのまま)
onaji("算 の名前だけ入れ替える(統計)",
      kekka("teisei", h=hi("teisei", ("統計.増加数,統計.今月雇用者数,統計.前月雇用者数",
                                      "統計.増加数,統計.前月雇用者数,統計.今月雇用者数")))[2],
      {"値と計算が違う"})
# 算 は同じ断面の中でしか突き合わせない。前の断面の 値 は右辺に使えない
onaji("算 の右辺に前の断面の名前を使う(統計の訂正幅)",
      kekka("teisei", h=hyou("teisei") + [("A", "算\t翌月\t160000=5120000-4960000\t"
                                           "統計.訂正幅,統計.発表値,統計.今月雇用者数")])[2],
      {"値と計算が違う"})
# 算 は 値 の代わりにならない
onaji("算 は 値 の代わりにならない(停止の超過分)",
      kekka("shougai", h=nuki("shougai", "値\t障害中\t停止.超過分"))[2],
      {"訳せていない", "値と計算が違う"})

# ── 拾うもの: ③ で観測した条件の語と、同じ断面の 比(proto10/muki.tsv) ──
# 語を逆の語に替える(記録票はそのまま)。14語・15か所の全部を一つずつ
for nm, n, a, b, kai in (("高値圏", "karauri", "●高値圏", "●安値圏", 2),
                         ("買い戻し損", "karauri", "●買い戻し損", "●買い戻し益", 1),
                         ("出来高急増", "uwasa", "●出来高急増", "●出来高並み", 1),
                         ("売却損", "haishi", "●売却損", "●売却益", 1),
                         ("減配(A)", "yomi", "●減配", "●増配", 1),
                         ("減配(B)", "yomi", "●知らせ_{N→B}(減配) ●甲 ●配当 ●減配",
                          "●知らせ_{N→B}(減配) ●甲 ●配当 ●増配", 1),
                         ("割安", "yomi", "●減配 ●割安』_B", "●減配 ●割高』_B", 1),
                         ("節目超え", "kainyuu", "●節目超え", "●節目割れ", 1),
                         ("節目割れ", "kainyuu", "●持ち高 ●節目割れ』_A", "●持ち高 ●節目超え』_A", 1),
                         ("評価割れ", "kainyuu", "●評価割れ", "●評価増", 1),
                         ("元本割れ", "furikou", "●回収 ●元本割れ』_A", "●回収 ●元本超え』_A", 1),
                         ("一部回収", "furikou", "●一部回収", "●全額回収", 1),
                         ("雇用増", "teisei", "●雇用増』", "●雇用減』", 1),
                         ("雇用減", "teisei", "●雇用減』", "●雇用増』", 1),
                         ("告知超え", "shougai", "●告知超え", "●告知内", 1)):
    onaji("条件の語を逆の語に替える " + nm, kekka(n, kae(n, a, b, kai))[2], {"向きが逆"})
# 記録票のほうを逆にする(語はそのまま)。▽ と 算 が混ざらない組で見る
for nm, n, kumi in (("割安", "yomi", (("甲.適正値\t1900", "甲.適正値\t1200"), ("1500<1900", "1500>1200"))),
                    ("告知超え", "shougai", (("停止.告知分\t60", "停止.告知分\t95"), ("60<90", "95>90"))),
                    ("元本割れ", "furikou", (("回収.評価額\t250000", "回収.評価額\t2500000"),
                                           ("250000<1000000", "2500000>1000000")))):
    onaji("記録票のほうを逆にする " + nm, {x[0] for x in G.shoukai(
        G.load(src(n)), san_nuki(hi(n, *kumi)), MUKI)}, {"向きが逆"})
# 対応表に無い語は照合しない(値の向きは ▽ の仕事)
onaji("表に無い ●値上がり は照合しない", kekka("karauri", kae("karauri", "●値上がり", "●値下がり"))[2], set())
onaji("表に無い ●売り抜け は照合しない", kekka("haishi", kae("haishi", "●売り抜け ●売却損", "●売れ残り ●売却損"))[2], set())

# ── 拾うもの: ▽ の結果に置いた向きの語(9か所) ──
for n, a, b in (("karauri", "(●甲|買い戻し日, ●甲|注文日) → 『●上昇』", "(●甲|買い戻し日, ●甲|注文日) → 『●下降』"),
                ("uwasa", "(●甲|噂の日, ●甲|前日) → 『●上昇』", "(●甲|噂の日, ●甲|前日) → 『●下降』"),
                ("uwasa", "(●甲|否定の日, ●甲|噂の日) → 『●下降』", "(●甲|否定の日, ●甲|噂の日) → 『●上昇』"),
                ("haishi", "(●甲|最終売買日, ●甲|発表日) → 『●下降』", "(●甲|最終売買日, ●甲|発表日) → 『●上昇』"),
                ("kainyuu", "(●ドル円|τ1, ●ドル円|τ0) → 『●上昇』", "(●ドル円|τ1, ●ドル円|τ0) → 『●下降』"),
                ("kainyuu", "(●ドル円|τ2, ●ドル円|τ1) → 『●下降』", "(●ドル円|τ2, ●ドル円|τ1) → 『●上昇』"),
                ("kainyuu", "(●ドル円|翌月, ●ドル円|τ2) → 『●下降』", "(●ドル円|翌月, ●ドル円|τ2) → 『●上昇』"),
                ("teisei", "(●統計|翌月, ●統計|発表日) → 『●下降』", "(●統計|翌月, ●統計|発表日) → 『●上昇』"),
                ("shougai", "(●甲|復旧後, ●甲|注文日) → 『●下降』", "(●甲|復旧後, ●甲|注文日) → 『●上昇』")):
    onaji("▽ の向きが逆 " + n + " " + a.split("|")[1].split(",")[0], kekka(n, kae(n, a, b))[2], {"向きが逆"})
# 統計の訂正は、▽ が「発表された今月雇用者数」を二断面で比べている
# 訂正の向きは ▽ が見る。語と 比 を 雇用増 でそろえても、発表された数が上がっていれば ▽ で出る
onaji("訂正後の今月雇用者数を上に替えると ▽ だけが出る",
      [x[2] for x in G.shoukai(G.load(kae("teisei", "●雇用減』", "●雇用増』")), san_nuki(
          hi("teisei", ("統計.今月雇用者数\t4960000", "統計.今月雇用者数\t5500000"),
             ("4960000<5000000", "5500000>5000000"))), MUKI)],
      ["A 翌月: 帳簿は 統計 を 下降 と書き、記録票の 今月雇用者数 は 発表日 の 5120000 から 翌月 の 5500000"])

# ── 拾うもの: 翻訳・突合 ──
for n, atama, machi in (("karauri", "値\t買い戻し日\t決済.買戻代金", {"訳せていない", "値と計算が違う"}),
                        ("kainyuu", "値\t翌月\t持ち高.評価円貨", {"訳せていない", "値と計算が違う"}),
                        ("furikou", "値\t利払日\t債券.利率", {"訳せていない"}),
                        ("shougai", "値\t注文日\t注文.指値", {"訳せていない"}),
                        ("uwasa", "値\t否定の日\t売買.出来高", {"訳せていない"})):
    onaji("￠ゝ で訳した量の 値 の行が無い " + n, kekka(n, h=nuki(n, atama))[2], machi)
for n, a in (("karauri", "  ① ●知らせ_{B→A}(貸し出した)\n"),
             ("uwasa", "  ① ●噂_{X→A}(買収)\n"),
             ("haishi", "  ① ●知らせ_{取引所→A}(廃止した)\n"),
             ("yomi", "  ① ●知らせ_{N→B}(減配)\n"),
             ("kainyuu", "  ① ●知らせ_{当局→A}(介入した)\n"),
             ("furikou", "  ① ●知らせ_{会社→A}(払えない)\n"),
             ("teisei", "  ① ●知らせ_{庁→A}(訂正で雇用は減った)\n"),
             ("shougai", "  ① ●知らせ_{取引所→A}(再開)\n")):
    onaji("受けた知らせの発行が無い " + n, kekka(n, kae(n, a, ""))[1], {"発行記録なし"})
onaji("出した注文の受領が無い(売り注文)",
      kekka("yomi", kae("yomi", "  ③ 『●売り注文_{A→C}』_C\n", ""))[1], {"受領記録なし"})
onaji("出した知らせの受領が無い(売買停止)",
      kekka("shougai", kae("shougai", "③ 『●知らせ_{取引所→A}(売買停止) ●注文 ●停止 ●告知超え』_A",
                           "③ 『●注文 ●停止 ●告知超え』_A"))[1], {"受領記録なし"})

# ── 拾うもの: 去数になった名を地の文でまた立てる(R7) ──
# 二主体の読みの一致を確定すると R6(《◫[…]》 を外した形)
onaji("読みの一致を確定する(R6)",
      kekka("yomi", kae("yomi", "《◫[ゝ_A(減配)≡ゝ_B(減配)]》", "[ゝ_A(減配)≡ゝ_B(減配)]"))[0], {"R6"})
# R6 が見ているのは 参照 に付いた主体添字だけ。同じ主体どうし・主体添字の落ちる形では出ない
for b in ("[ゝ_A(減配)≡ゝ_A(減配)]", "[M_A(○減配)≡M_B(○減配)]", "[噂≡事実]"):
    onaji("主体添字がそろわないと R6 は出ない " + b,
          kekka("yomi", kae("yomi", "《◫[ゝ_A(減配)≡ゝ_B(減配)]》", b))[0], set())
# M の引数は去数だけ(M(● は原典に0件。docs/TMB 構文 §6.5、kyosuu/INDEX.md 18番)
onaji("M(● と書いた所は無い", [n for n in NAMAE if re.search(r"M(_[^(\s]+)?\(●", nama(n))], [])

for n, a, g in (("haishi", "  ●保有 → ○保有", "●保有"),
                ("karauri", "  ●返す義務 → ○返す義務", "●返す義務"),
                ("shougai", "  ●注文 → ○注文", "●注文")):
    onaji("○ になった名を地の文で立てる " + n, kekka(n, ato(n, a, g))[0], {"R7"})

# ── 見ないもの。見るようにしたら、ここと README を直す ──
# 単位。算 も 比 も単位を見ない(見るのは ▽ で同じ量を二断面で比べる所だけ)
onaji("算 の被演算子の単位が違っても通る(円 − 株)",
      kekka("karauri", h=hi("karauri", ("決済.買戻代金\t2300000\t円", "決済.買戻代金\t2300000\t株"))), NASHI)
onaji("算 の結果の単位が違っても通る(分 → 円)",
      kekka("shougai", h=hi("shougai", ("停止.超過分\t30\t分", "停止.超過分\t30\t円"))), NASHI)
onaji("比 の二つの単位が違っても通る(人 と 円)",
      kekka("teisei", h=hi("teisei", ("統計.前月雇用者数\t5000000\t人", "統計.前月雇用者数\t5000000\t円"))), NASHI)
onaji("▽ は同じ量の単位を二断面で比べるので、そこだけは出る",
      kekka("kainyuu", h=hi("kainyuu", ("τ2\tドル円.値\t152\t円", "τ2\tドル円.値\t152\tUSD")))[2], {"単位が違う"})
# 掛け算・割り算で決まる数は、どれも見ない
onaji("株数×売値(空売りの売却代金)は見ない",
      kekka("karauri", h=hi("karauri", ("借りた株.株数\t1000", "借りた株.株数\t999"))), NASHI)
onaji("口数×額面(債券の投資額)は見ない",
      kekka("furikou", h=hi("furikou", ("保有.口数\t10000", "保有.口数\t999"))), NASHI)
onaji("株数×終値(廃止の売却代金)は、算 が成り立つ範囲で何でも通る",
      kekka("haishi", h=hi("haishi", ("保有.株数\t2000", "保有.株数\t1"))), NASHI)
onaji("数量×値(持ち高の評価円貨)は見ない",
      kekka("kainyuu", h=hi("kainyuu", ("持ち高.数量\t10000", "持ち高.数量\t1"))), NASHI)
# 算 の行が無ければ、足し引きも見ない
onaji("算 を外せば超過分を 999 にしても通る",
      kekka("shougai", h=san_nuki(hi("shougai", ("停止.超過分\t30", "停止.超過分\t999")))), NASHI)
onaji("比 にも在る量は、算 を外しても読む(噂の出来高)",
      kekka("uwasa", h=san_nuki(hi("uwasa", ("売買.出来高\t800000", "売買.出来高\t999"))))[2],
      {"値と計算が違う"})
# 去数になった名を ③ で観測し直すと通る(第22回で持ち主が直さないと決めた穴。rounds/karigime.md)
onaji("○ になった名を ③ で観測し直すと通る",
      kekka("haishi", ato("haishi", "  ●保有 → ○保有", "③ 『●保有』_A")), NASHI)
# 待ちは名前(差出人と宛先)だけで満たされる。再開を待ちながら受けたのは売買停止
onaji("再開の発行も受領も外しても、待ちは突合に出ない",
      kekka("shougai", kae("shougai", "  ① ●知らせ_{取引所→A}(再開)\n", "").replace(
          "③ 『●知らせ_{取引所→A}(再開) ●甲 ●注文 ●失効』_A", "③ 『●甲 ●注文 ●失効』_A"))[1], set())
# 条件と判断は結びつかない
onaji("観測していない語を判断の条件に書いても通る",
      kekka("yomi", kae("yomi", "●判断_A(売る ∣ ●減配, 発表日)", "●判断_A(売る ∣ ●増配, 発表日)")), NASHI)
onaji("二つの帳簿で今期配当が食い違っても通る",
      kekka("yomi", h=[(m, z.replace("配当.今期配当\t30", "配当.今期配当\t1").replace("20=50-30", "49=50-1")
                        .replace("配当.減配額\t20", "配当.減配額\t49").replace("30<50", "1<50")
                        if m == "B" else z) for m, z in hyou("yomi")]), NASHI)
# @ は系内因果から生成されない(05.txt:241)が、検査器は見ない
onaji("系内の履歴から @障害 を出しても通る",
      kekka("shougai", ato("shougai", "  @障害", "●注文↺ ⇒ @障害")), NASHI)
onaji("@障害 の行を外しても通る", kekka("shougai", kae("shougai", "  @障害\n  @障害 ⇒ 《◫約定》_A\n", "")), NASHI)
# 《◫[…]》 の中身は検査されない
onaji("《◫[噂≡事実]》 の中身を替えても通る",
      kekka("uwasa", kae("uwasa", "《◫[噂≡事実]》", "《◫[噂≡嘘]》")), NASHI)
# R6 が見るのは 主体つきの読み(ゝ_A)だけ。主体の付かない名前の ≡ は、裸にしても出ない
onaji("[噂≡事実] を裸にしても R6 は出ない",
      kekka("uwasa", kae("uwasa", "《◫[噂≡事実]》", "[噂≡事実]"))[0], set())
# 立てた予測は、照合しなくても通る(噂の 《●買収 ●買収なし》、訂正の 《●好景気 ●一時的》)
onaji("≟ を書かない予測があっても通る", ("≟" in nama("uwasa"), "≟" in nama("teisei")), (False, False))

# ── 書けない ──
for nm, n, d, shiki, na in (
        ("掛け算(株数×終値)", "karauri", "買い戻し日", "2300000=1000*2300", "決済.買戻代金,借りた株.株数,甲.終値"),
        ("割り算(出来高の倍率)", "uwasa", "噂の日", "4=800000/200000", "売買.倍率,売買.出来高,売買.平常出来高"),
        ("時刻の字面", "uwasa", "噂の日", "9:30=9:00+0:30", "売買.終わり,売買.始め,売買.長さ")):
    onaji("算 に書けない " + nm, kekka(n, h=hyou(n) + [(l1(n)[0][0], f"算\t{d}\t{shiki}\t{na}")])[2],
          {"読めない計算"})
onaji("比 に書けない 掛け算", "読めない計算" in kekka(
    "haishi", h=hyou("haishi") + [("A", "比\t最終売買日\t600000=2000*300\t売却.代金,保有.株数")])[2], True)

print(f"試作10: OK {ok} / NG {ng}")
sys.exit(bool(ng))
