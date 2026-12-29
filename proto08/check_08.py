# -*- coding: utf-8 -*-
"""試作08(約定・受け渡し・信用・指数・裁定ほか)。通ること、拾うこと、見ないことを確かめる(proto08/README.md)。"""
import glob, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T, program as G

rd = lambda f: open(f, encoding="utf-8").read()
TSV = HERE + "/../jisho/muki.tsv"
MUKI = rd(TSV).split("\n")
SHIKI = ("check_operator_args", "check_juxtaposition", "check_ninshiki", "check_hitsubushi")
NAMAE = sorted(os.path.basename(f)[:-4] for f in glob.glob(HERE + "/*.tmb"))
def l1(n): return [(os.path.basename(f)[len(n) + 1:-3], f) for f in sorted(glob.glob(f"{HERE}/{n}_*.l1"))]
def src(n): return rd(f"{HERE}/{n}.tmb")
def hyou(n): return [(me, z) for me, f in l1(n) for z in rd(f).split("\n") if z]

def kekka(n, s=None, h=None):
    """(違反の規則, 突合の (種類, 名前), 照合の種類, 通らない式ごとの検査)"""
    p = G.load(src(n) if s is None else s)
    h = hyou(n) if h is None else h
    return ({x[0] for x in G.check(p)}, {x[:2] for x in G.totsugou(p)},
            {x[0] for x in G.shoukai(p, h, MUKI)} if h else set(),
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

ok = ng = 0
def onaji(nm, got, want):
    global ok, ng
    ok, ng = ok + (got == want), ng + (got != want)
    if got != want: print("NG", nm, got)
def ihan(n, s=None, h=None): return kekka(n, s, h)[0]
def shougou(n, s=None, h=None): return kekka(n, s, h)[2]

# ── 通る ──
MATI = {("発行記録なし", x) for x in ("株_{K→E}", "代金_{K→F}", "株_{F→K}")}   # 翌受渡日は株が届かない筋
MOTO = {n: (MATI if n == "watashi" else set()) for n in NAMAE}
onaji("帳簿の数", len(NAMAE), 14)
for n in NAMAE:
    onaji("通る " + n, kekka(n), (set(), MOTO[n], set(), set()))
    r = subprocess.run([sys.executable, HERE + "/../lang/program.py", f"{HERE}/{n}.tmb"]
                       + [f"{m}={f}" for m, f in l1(n)] + ([TSV] if l1(n) else []), capture_output=True,
                       encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    onaji("コマンド " + n, (r.returncode, r.stdout.split("\n")[0]),
          (0, f"{len(G.load(src(n)))}式 / 違反 0 / 突合の食い違い {len(MOTO[n])}" + (" / 照合の食い違い 0" if l1(n) else "")))

def chuki():
    """≟ の行の注記と、重みから決まる当否が違う行。"""
    out = []
    for n in NAMAE:
        for w, kiroku, chu in re.findall(r"《(.*)》 ≟ 〔●(\S+) ∎〕\s+# (当たり|外れ)", src(n)):
            w = {k: float(v) for k, v in re.findall(r"●([^\s\[]+)\[([\d.]+)\]", w)}
            if chu != ("当たり" if max(w, key=w.get) == kiroku else "外れ"): out.append((n, chu))
    return out
onaji("当たり・外れの注記が重みと合う", chuki(), [])

# ── 拾うもの ──
onaji("指値の 比 を逆に書く", shougou("itayose", h=hi("itayose", ("1010>1000", "1010<1000"))), {"計算が成り立たない"})
onaji("約定の知らせを取引所が出していない",
      {k for k, _ in kekka("itayose", kae("itayose", "  ① ●知らせ_{取引所→D}(約定)\n", ""))[1]}, {"発行記録なし"})
onaji("出した代金が清算機関に届いていない",
      {k for k, _ in kekka("watashi", kae("watashi", "●代金_{B→K}(取引甲) ●株", "●株"))[1] - MATI}, {"受領記録なし"})
onaji("返済した建玉を同じ名でまた持つ", ihan("shinyou", ato("shinyou", "  ●借入 → ○借入", "●建玉")), {"R7"})
onaji("指数の ▽ の向きを逆に書く", shougou("shisu", kae("shisu", "(●指数|τ2, ●指数|τ1) → 『●下降』", "(●指数|τ2, ●指数|τ1) → 『●上昇』")), {"向きが逆"})
onaji("失効の知らせを成立と受け取ると突合に出る",
      {k for k, _ in kekka("katagawa", kae("katagawa", "●知らせ_{西→A}(失効) ●持ち高東", "●知らせ_{西→A}(約定) ●持ち高東"))[1]},
      {"発行記録なし", "受領記録なし"})
onaji("立てていない分布と照合する(相手の予想)",
      ihan("kinri", kae("kinri", "《●上昇[0.6] ●横ばい[0.4]》 ≟", "《●上昇[0.3] ●横ばい[0.7]》 ≟")), {"R16"})
onaji("相手の予想を自分の帳簿に書く", ihan("kinri", ato("kinri", "  M_A(○上昇|会合後↺) ⇒ P(＊驚き)", "《●上昇[0.6] ●横ばい[0.4]》_B")), {"R5"})
onaji("出来高の向きを逆に書く", shougou("houkai", kae("houkai", "『●下降 ●増加』", "『●下降 ●減少』")), {"向きが逆"})
onaji("持ち分の向きを逆に書く", shougou("bunsan", kae("bunsan", "『●上昇』", "『●下降』")), {"向きが逆"})
onaji("市場の出来高の向きを逆に書く", shougou("kuuki", kae("kuuki", "『●減少』", "『●増加』")), {"向きが逆"})
onaji("他の参加者の認識は書けない", ihan("kuuki", ato("kuuki", "  《◫他の参加者》_A", "《●下降》_B")), {"R5"})
onaji("ドルの束を替えた後でまた持つ", ihan("ryougae", ato("ryougae", "  ●ドルの束 → ○ドルの束", "●ドルの束")), {"R7"})
onaji("基準価額を受け取っていない", {k for k, _ in kekka("toushin", kae("toushin", "③ 『●知らせ_{U→A}(基準価額と口数)』_A", "③ 『●申込』_A"),
      [x for x in hyou("toushin") if x[0] == "U"])[1]}, {"受領記録なし"})
onaji("反対票を賛成として受けると突合に出る",
      {k for k, _ in kekka("soukai", kae("soukai", "●票_{B→K}(反対) ●票_{C", "●票_{B→K}(賛成) ●票_{C"))[1]}, {"発行記録なし", "受領記録なし"})
onaji("格下げだけから支払不能を導く(契約)",
      ihan("kakuzuke", ato("kakuzuke", "  《◫利払い》_A", "『●知らせ_{格付会社→A}(格下げ)』_A ⇒ 『●支払不能』_A")), {"R4"})
onaji("下げた格を同じ名で戻す", ihan("kakuzuke", ato("kakuzuke", "  ① ●知らせ_{格付会社→A}(格下げ)", "●上位の格")), {"R7"})

# ── 見ないもの。見るようにしたら、ここと README を直す ──
JUN = hi("itayose", ("注文_{B→取引所}.受付番号\t1", "注文_{B→取引所}.受付番号\t9"), ("1<2\t", "9>2\t"))
onaji("後から受けた注文を先に約定させても通る", kekka("itayose", h=JUN), (set(), set(), set(), set()))
onaji("指値より高い始値でも通る", shougou("itayose", h=hi("itayose", ("始値.値段\t1000", "始値.値段\t9999"))), set())
onaji("受ける前に渡したと書いても通る(順は見ない)",
      ihan("watashi", kae("watashi", "  ③ 『●代金_{B→K}(取引甲) ●株_{S→K}(取引甲)』_K\n  ① ●株_{K→B}(取引甲)",
                          "  ① ●株_{K→B}(取引甲)\n  ③ 『●代金_{B→K}(取引甲) ●株_{S→K}(取引甲)』_K")), set())
onaji("同じ相手の別の取引が届いていれば、待ちは突合に出ない",
      kekka("watashi", ato("watashi", "  《◫株_{F→K}》_K", "《◫株_{S→K}(取引丙)》_K"))[1], MATI)
onaji("差益 = 値の差 × 株数 − 利息 は見ない", shougou("shinyou", h=hi("shinyou", ("受取\t7700", "受取\t9"))), set())
onaji("二つの帳簿で受取の額が食い違っても通る", shougou("shinyou", h=[(m, z.replace("受取\t7700", "受取\t1") if m == "A" else z) for m, z in hyou("shinyou")]), set())
onaji("指数 = 銘柄の加重 は見ない", shougou("shisu", h=hi("shisu", ("指数.値\t1960", "指数.値\t1"))), set())
onaji("片側の注文だけ出しても通る", kekka("katagawa", kae("katagawa", "  ① ●注文_{A→西}(売り)\n", ""))[0], set())
onaji("合計と内訳が合わなくても通る", shougou("bunsan", h=hi("bunsan", ("τ1\t持ち高.評価額\t170000", "τ1\t持ち高.評価額\t1"))), set())
onaji("適正な値なしに熱狂と書いても通る", ihan("houkai", ato("houkai", "  《◫適正な値》_A", "③ 『●熱狂』_A")), set())
onaji("③ に市場の気持ちを書いても通る", ihan("kuuki", ato("kuuki", "  《◫参加者の理由》_M", "③ 『●不安』_M")), set())
onaji("手数料の分が消えても通る(両替の往復)", shougou("ryougae", h=hi("ryougae", ("戻った束.額\t14900", "戻った束.額\t99999"))), set())
onaji("基準価額 = 純資産 ÷ 口数 は見ない", shougou("toushin", h=hi("toushin", ("基準価額.価額\t1200", "基準価額.価額\t9"))), set())
HIKETSU = hi("soukai", ("賛成\t700", "賛成\t200"), ("700>500", "200<500"))
onaji("賛成が半数に足りないのに可決と書いても通る", kekka("soukai", h=HIKETSU), (set(), set(), set(), set()))
onaji("段の大小を逆にしても、比 が合えば通る",
      shougou("kakuzuke", h=hi("kakuzuke", ("下位の格.段\t5", "下位の格.段\t1"), ("5>3", "1<3"))), set())

for n, a, x in (("shinyou", "  ●借入 → ○借入", "『●建玉』_A"), ("ryougae", "  ●ドルの束 → ○ドルの束", "『●ドルの束』_A"),
                ("kakuzuke", "  ① ●知らせ_{格付会社→A}(格下げ)", "『●上位の格』_格付会社")):
    onaji("去数になった名を ③ で観測し直すと通る " + x, ihan(n, ato(n, a, "③ " + x)), set())

# ── 書けない ──
for nm, gyou in (("足し算", "比\tτ2\t166000=90000+56000+20000\t持ち高.評価額,持ち高.内訳"),
                 ("引き算", "比\tτ2\t170000-4000=166000\t持ち高.評価額,持ち高.内訳"),
                 ("割り算", "比\tτ2\t1200=120000000/100000\t持ち高.評価額,持ち高.内訳")):
    onaji("比 に書けない " + nm, "読めない計算" in shougou("bunsan", h=hyou("bunsan") + [("A", gyou)]), True)
PRIME = [(m, z.replace("戻った束.", "円の束′.")) for m, z in hyou("ryougae")]
onaji("′ 付きの名の値は記録票に置けない",
      shougou("ryougae", src("ryougae").replace("戻った束", "円の束′"), PRIME), {"観測が無い"})

print(f"試作08: OK {ok} / NG {ng}")
sys.exit(bool(ng))
