# -*- coding: utf-8 -*-
"""TMBプログラム(複数の帳簿)を読み、式をまたぐ不正な推論を検出する。

書式
  契約:                    ↛ だけを置く。「左だけでは右を確定できない」(doc2:366)
  辞書:                    〘 作用列 〙 =: 名前 だけを置く。Layer2 の流れの辞書(07.txt:52)
                           辞書はドメインごとに差し替える。普遍コアは変えない(07.txt:§5)
  (self, R, τ):            帳簿の見出し。既定枠の宣言(設計文書 §2.7.4)
    式
中立な記録者はいない(doc3:45)ので、帳簿の外に主張は置けない。

結果は二つに分ける。
  違反  根拠の無い確定
  突合  帳簿どうしの食い違い。違反ではない(doc3:272)

検査しないこと: 語彙表に無い語の意味、値の正しさ、判断の良し悪し。
"""
import re, sys
from itertools import chain
from decimal import Decimal
import parse_tmb as T

# 主体の内側にある語。他主体の帳簿からは、報告の中身としてしか書けない(doc2:139)
NAISOU = {"判断", "目的", "目標", "問題", "影響評価", "採用", "事後検証"}
# 主体から主体へ外在化される語。_{S→T} で差出人と宛先を持つ
KISOKU = ["R1要求から実現", "R2未確定から確定", "R3判断から状態変化", "R4契約が禁じる導出",
          "R5他主体の内側", "R6意味一致の確定", "R7同名から同一", "R8帳簿の外の主張", "R9観測の根拠なし", "R10過去の判断の書き換え", "R11経路の成立が未観測", "R12断面の不整合", "R13往復則", "R14辞書の食い違い", "R15展開が宣言と違う", "R16立てていない予測の照合"]


# ── 読み込み ─────────────────────────────────────────────
class Prog(list):
    """式の並び。aru は見出しのある主体。見出しだけで式の無い帳簿も「在る」と数える。"""
    def __init__(self): super().__init__(); self.aru = set()

def load(text):
    prog, cur = Prog(), None
    for ln, raw in enumerate(text.split("\n"), 1):
        s = raw.split("#")[0].strip()
        if not s: continue
        if s in ("契約:", "辞書:"): cur = {"主体": None, "契約": True, "辞書": s == "辞書:"}; continue
        m = re.fullmatch(r"\(\s*([^,()]+),\s*([^,()]+),\s*([^,()]+)\)\s*:", s)
        if m: cur = {"主体": m[1].strip(), "経路": m[2].strip(), "断面": m[3].strip(), "契約": False, "辞書": False}; prog.aru.add(cur["主体"]); continue
        prog.append({"行": ln, "文": s, "枠": cur, "木": T.parse(s)})
    return prog


# ── 木の道具 ─────────────────────────────────────────────
SUJI = re.compile(r"-?\d+(\.\d+)?\Z")
def suji(n):
    """帳簿に居座った数値。重み [0.6]・単位・断面のラベルは項ではないので数えない(04.txt:79)。"""
    if isinstance(n, list): return [y for x in n for y in suji(x)]
    if not isinstance(n, tuple): return []
    if n[0] == "名前" and SUJI.match(str(n[1])): return [n[1]]
    if n[0] in ("位相項", "位相項引数") and SUJI.match(str(n[2])): return [n[2]] + suji(n[3] if len(n) > 3 else [])
    if n[0] in ("重み", "断面"): return suji(n[1])
    return [y for x in n[1:] for y in suji(x)]


def subj(nm):
    """判断_A → A / 委託_{A→B} → A(差出人) / 〒_{A,B} → None(複数)"""
    if "_" not in str(nm): return None
    x = str(nm).split("_", 1)[1].strip("{}")
    if "→" in x: return x.split("→")[0]
    return None if "," in x else x
def base(nm): return str(nm).split("_", 1)[0]
def yuki(nm):
    m = re.search(r"_\{([^→{}]+)→([^→{}]+)\}$", str(nm)); return (m[1], m[2]) if m else None

def leaf(n):
    """場にも引数にも入らず、その場で主張されている項を返す。"""
    if not isinstance(n, tuple): return []
    if n[0] in ("位相項", "位相項引数"): return [n]
    if n[0] == "後継": return [("後継項",) + x[1:] for x in leaf(n[1])]
    if n[0] in ("作用", "断面", "重み", "断相", "括り", "観測枠", "命題付き"): return leaf(n[1])
    if n[0] in ("加算", "変調合成"): return leaf(n[1]) + leaf(n[2])
    if n[0] == "接続": return leaf(n[1]) + leaf(n[3])
    if n[0] == "並置": return [y for x in n[1] for y in leaf(x)]
    return []

def fields(n):
    """その場で開いている場を (括弧, 主体, 中身の木のリスト) で返す。"""
    if not isinstance(n, tuple): return []
    if n[0] == "主体添字" and n[1][0] == "場": return [(n[1][1], str(n[2]).strip("{}"), n[1][2])]
    if n[0] == "場": return [(n[1], None, n[2])]
    if n[0] in ("作用", "断面", "括り"): return fields(n[1])
    if n[0] in ("加算", "変調合成"): return fields(n[1]) + fields(n[2])
    if n[0] == "接続": return fields(n[1]) + fields(n[3])
    if n[0] == "並置": return [y for x in n[1] for y in fields(x)]
    return []

def parts(n):
    """根拠を数えるために、起点を独立した成分に分ける。"""
    if n[0] in ("加算", "変調合成"): return parts(n[1]) + parts(n[2])
    if n[0] == "並置": return [y for x in n[1] for y in parts(x)]
    if n[0] in ("作用", "断面", "括り"): return parts(n[1])
    return [n]

KAKU = ("●", "○", "⊘")
def is_kaku(l): return l[1] in KAKU
def nokaku(n, me, ks):
    """自分の場 ks の中の確定項。"""
    return [l for k, s, c in fields(n) if k in ks and s in (None, me) for e in c for l in leaf(e) if is_kaku(l)]
def is_req(n): return n[0] == "入れ子" and n[1] == "①"
def is_micro(n):                                  # 中身が ◫ だけの 《 》
    f = fields(n)
    return len(f) == 1 and f[0][0] == "《" and all(
        l[1] == "◫" for e in f[0][2] for l in leaf(e)) and bool([1 for e in f[0][2] for _ in leaf(e)])
def is_handan(n):
    l = leaf(n); return bool(l) and all(base(x[2]) == "判断" for x in l)

def match(pat, l):
    """契約に書いた項 pat が、主張 l に当たるか。引数の無い pat はどの引数にも当たる。"""
    if not (pat and l) or pat[2] != l[2]: return False
    return len(pat) < 4 or (len(l) > 3 and [T._src(x) for x in pat[3]] == [T._src(x) for x in l[3]])

def shin(n):
    """根拠の芯。場・① を外して、何を拠り所にしているかを取り出す。"""
    if n[0] == "入れ子": return shin(n[2])
    f = [l for _, _, c in fields(n) for e in c for l in leaf(e)]
    return f or leaf(n) or [n]

def uhen(migi, l):
    """契約の右辺 migi が、確定項 l(● ○ ⊘)に当たるか。

    位相記号がある右辺は、記号まで同じときだけ当たる(doc2:662)。
    記号の無い裸の名前は ● ○ ⊘ のどれにも当たる(持ち主の決定。原典に明文は無い)。
    名前は字面が同じものだけ。引数などが付いた形にはこの読みを広げていない。"""
    if migi[0] == "名前": return migi[1] == l[2]
    R = leaf(migi)
    return bool(R) and R[0][1] == l[1] and match(R[0], l)

def keiyaku_ihan(src, l, keiyaku):
    """起点がすべて契約の左辺に当たり、終点が右辺に当たるなら、その契約を返す。
    左辺のほかに根拠(関係履歴など)があれば契約は禁じていない(doc1:238)。"""
    for k in keiyaku:
        Ls = [z for x in parts(k[1]) for z in shin(x)]
        def hit(c): return any(match(L, c) if L[0].startswith("位相項") and c[0].startswith("位相項")
                               else T._src(L) == T._src(c) for L in Ls)
        # 左辺の記号は比べていない(未決)
        if uhen(k[2], l) and all(hit(c) for x in src for c in shin(x)): return k
    return None

def stmts(tree):
    """式を文に分ける。(標識, 文)"""
    _, mark, b = tree
    return [(mark, x) for x in (b[1] if b[0] == "並列" else [b])]


def hiraku(n):
    """fields() に加えて、P『…』(09.txt:135)は中の場を読む。R16 だけで使う。"""
    if n[0] == "場付き名前": return fields(n[2])
    return fields(n)

def shougou(n):
    """その帳簿で書いた ≟ の左辺。引数の中(報告の中身)は辿らない。"""
    if isinstance(n, list): return [y for x in n for y in shougou(x)]
    if not isinstance(n, tuple) or not n or n[0] in ("位相項引数", "適用引数"): return []
    hidari = [n[1]] if n[0] == "接続" and n[2] == "≟" else []
    return hidari + [y for x in n for y in shougou(x)]


# ── 検査 ─────────────────────────────────────────────────
def check(prog, off=()):
    """off に規則の番号(R1 など)を入れると、その規則を外す(ガード試験用)。"""
    out = []
    def ng(r, line, msg):
        if r not in off: out.append((r, line["行"], line["文"], msg))
    keiyaku = [b for l in prog if l["枠"] and l["枠"]["契約"] for _, b in stmts(l["木"]) if b[0] == "非導出"]
    keiyaku += [b for l in prog if not (l["枠"] and l["枠"]["契約"]) for _, b in stmts(l["木"]) if b[0] == "非導出"]
    # Layer2 の辞書。流れの名前 → 作用列。宣言は辞書にも帳簿にも書ける(07.txt:52)
    jisho = {}
    for l in prog:
        for _, b in stmts(l["木"]):
            if b[0] != "命名流": continue
            x = T._src(b[1])
            if jisho.setdefault(b[2], x) != x:
                ng("R14", l, f"流れ {b[2]} が、すでに別の作用列で宣言されている。辞書を混ぜない(07.txt:§5)")
    hanrei = {}                          # (主体, 判断, 選択, 断面) → 最初に書かれた条件
    keiro = {}                           # 主体ごとに、成立を認めた経路。最初の見出しの経路は宣言で与える
    mita, tatta, kieta = {}, {}, {}      # 主体ごとに: 観測した項 / 根拠を得て立った項 / ○になった名前
    yosoku = {}                          # 主体ごとに: 前の行までに立てた予測(候補の集合)

    for line in prog:
        w = line["枠"]
        if w is None:
            ng("R8", line, "帳簿の見出しが無い。誰の観測か決まらない(doc2:552)"); continue
        if w["契約"]:
            for _, b in stmts(line["木"]):
                if w["辞書"]:
                    if b[0] != "命名流": ng("R8", line, "辞書に 〘 〙 =: 以外の主張がある")
                    for x in suji(b):
                        ng("R13", line, f"数値 {x} を流れに書いた。⤊(3.8) のような密輸入はしない(04.txt:179-180)")
                elif b[0] != "非導出": ng("R8", line, "契約に ↛ 以外の主張がある")
            continue
        me = w["主体"]; M = mita.setdefault(me, []); K = tatta.setdefault(me, []); X = kieta.setdefault(me, set())
        kr = keiro.setdefault(me, {w["経路"]})
        if w["経路"] not in kr:
            if any(z[1] == "●" and z[2] == w["経路"] for z in chain(M, K)): kr.add(w["経路"])
            else: ng("R11", line, f"{me} は経路 {w['経路']} の成立を観測していない。採用や要求だけでは観測に使えない(目的論 §11.4)")
        # R16 ≟ は立てた予測と記録の照合(08.txt:106)。左辺の場の候補は、前の行の一つの予測に
        # 揃っていること。一部だけの照合は原典にある(08.txt:157→165)。当否は判定しない
        Y, tateta = yosoku.setdefault(me, []), []
        for _, b in stmts(line["木"]):
            if b[0] == "非導出": continue
            for h in shougou(b):
                for k, s, c in hiraku(h):
                    x = {T._src(e) for e in c}
                    if k in "《『" and s in (None, me) and not any(x <= y for y in reversed(Y)):
                        ng("R16", line, f"{k}{' '.join(sorted(x))}{T.FIELD[k]} は、{me} の帳簿で前に立てた予測に無い。照合するのは立てた予測(08.txt:106)")
            # 予測と数えるのは、式に直接書いた 《 》 と、⟹ の先の 《 》『 』(08.txt:97,130-138)。
            # 報告の引数の中の 《 》 は他から届いた中身なので数えない
            # ≟ を含む文からは一つも数えない(《x》 ＋ M ≟ 〔x〕 の 《x》 は照合する側にもなりうる)
            if shougou(b): continue
            dans = T.dan(b)
            saki = [(d["終点"], "《『" if d["記号"] == "⟹" else "《") for d in dans]
            moto = [(d["起点"], "《") for d in dans] if dans else [(b, "《")]
            for item, kakko in moto + saki:
                tateta += [{T._src(e) for e in c} for k, s, c in hiraku(item) if k in kakko and s in (None, me)]
        Y += tateta
        for mark, b in stmts(line["木"]):
            if b[0] == "非導出": continue
            for d in ([x for z in T.dan(b) for x in (z["起点"], z["終点"])] or [b]):
                for k, _, c in fields(d):
                    if k != "『": continue
                    L = [l for e in c for l in leaf(e)]
                    for x in {l[2] for l in L if l[1] == "●"} & {l[2] for l in L if l[1] == "○"}:
                        ng("R12", line, f"同じ断面の焦点場に ●{x} と ○{x} がある(01.txt:186)")
            for x in suji(b):
                ng("R13", line, f"数値 {x} が位相層に居座っている。計算は ￠(Layer1) で降りて行い、持ち帰るのは位相(04.txt:79)")
            for nm in hirogeru(b):
                if nm not in jisho:
                    ng("R15", line, f"宣言のない流れ {nm} を展開した。名前は圧縮された作用列(07.txt:52)")
            naisou(b, me, lambda m: ng("R5", line, m))
            icchi(b, lambda m: ng("R6", line, m))
            if b[0] == "等式":
                l, r = leaf(b[1]), leaf(b[2])
                if any(is_micro(x) for x in (b[1], b[2])):
                    ng("R2", line, "《◫》 は値ではない。0 とも False とも等しくない(01.txt:36)")
                if l and r and subj(l[0][2]) != subj(r[0][2]) and base(l[0][2]) == base(r[0][2]):
                    ng("R7", line, "主体が違う同名の対象を等しいとした。未確認は 《◫[x≡y]》 で持つ(doc2:679)")
                continue
            for l in handan(b):
                k = (me, l[2], T._src(l[3][0]), T._src(l[3][-1])); c = [T._src(x) for x in l[3][1:-1]]
                if hanrei.setdefault(k, c) != c:
                    ng("R10", line, f"{k[3]} の判断の条件を {','.join(hanrei[k])} から {','.join(c)} に書き換えた。当時の無知を後の知識で消さない(doc1:178)")
            dans = T.dan(b); owari = []      # この文で ○ になった名前。文を見終えてから効く
            for i, d in enumerate(dans):
                src = parts(d["起点"]); end = d["終点"]
                if mark == "①" and i == 0: src = [("入れ子", "①", x) for x in src]
                # 終点が場なら確定ではない。① の入れ子・M への記録は別の行為
                kaku = [l for l in leaf(end) if is_kaku(l)]
                miru = nokaku(end, me, "『〔")          # 観測・記録として確定させた項
                moto = {l[2] for x in src for _, _, c in fields(x) for e in c for l in leaf(e)}
                num = end[0] == "名前" and end[1] in ("0", "0.0", "False", "false", "偽", "無")
                if all(is_req(x) for x in src) and kaku + miru:
                    ng("R1", line, f"① の要求だけから {T._src(end)} を確定した。言えるのは 《◫…》 まで(doc2:203)")
                elif any(is_micro(x) for x in src) and all(is_micro(x) or x[0] == "事象項" for x in src) and (
                        # 時間が過ぎたこと ▷ は、相手が何をしたかの根拠にならない(doc3:168 途絶)
                        
                        num or [l for l in kaku if base(l[2]) != "判断"] or [l for l in miru if l[2] not in moto]):
                    # 《◫x》→『●x』 は観測そのもの(TMB構文 §6.9)なので、同じ名前なら許す
                    ng("R2", line, f"未確定だけから {T._src(end)} を確定した。未着は拒否でも不存在でもない(doc1:134)")
                elif all(is_handan(x) for x in src) and [l for l in kaku + miru if base(l[2]) != "判断"]:
                    ng("R3", line, f"判断だけから {T._src(end)} が成立した。判断は方向を選ぶだけ(目的論 §7.8)")
                # ▽ は両項が自分の痕跡に揃わなければ 《◫差》 へ空復帰する(doc2:556)
                for x in src:
                    if x[0] == "差分" and isinstance(x[1], list) and kaku + miru:
                        for a in [l for e in x[1] for l in leaf(e) if is_kaku(l)]:
                            if not any(z[2] == a[2] for z in chain(M, K)):
                                ng("R9", line, f"▽ の項 {a[1]}{a[2]} が {me} の帳簿に無い。言えるのは 《◫差》 まで(doc2:556)")
                if not all(is_req(x) for x in src):
                    for l in kaku + [z for z in miru if z[2] not in moto]:
                        k = keiyaku_ihan(src, l, keiyaku)
                        if k: ng("R4", line, f"契約 {T._src(k[1])}↛{T._src(k[2])}。左辺を観測していても、それだけでは右辺を確定できない")
                # 根拠: 起点に、自分が観測した確定項を含むか
                kon = any(k == "『" and s in (None, me) and any(is_kaku(l) for e in c for l in leaf(e))
                          for x in src for k, s, c in fields(x))
                if kon or any(k == "《" for x in src for k, _, _ in fields(x)) or any(
                        any(z[2] == l[2] for z in chain(M, K)) for x in src for l in leaf(x)) or d["起点"][0] == "差分":
                    M += nokaku(end, me, "『") if mark != "①" else []
                for l in kaku:
                    if kon: K.append(l)
                    if l[1] == "○" and (d["記号"] == "→" or any(z[1] == "●" and z[2] == l[2] and len(z) < 4 for z in chain(M, K))):
                        owari.append(l[2])
                for a in leaf(d["起点"]):
                    # 引数まで書いて違うなら別の事象(停止の判断と、電源を切る判断)
                    if a[1] == "○" and any(z[2] == a[2] and z[1] == "●" and z[0] != "後継項" and not (
                            len(a) > 3 and len(z) > 3 and T._src(a)[1:] != T._src(z)[1:]) for z in kaku):
                        ng("R7", line, f"○{a[2]} から同じ ●{a[2]} へ戻した。復活は無い。後継 ●{a[2]}′ を立てる(01.txt:160)")
            # 自分の内側でない確定項を主張するなら、観測か、観測を起点に含む流れが要る
            if mark != "①":
                items = [n for d in dans for n in (d["起点"], d["終点"])] if dans else [b]
                for n in items:
                    if mark == "③" and not dans: break       # 観測の行そのもの
                    for l in nokaku(n, me, "『〔"):
                        if base(l[2]) in NAISOU and subj(l[2]) == me: continue
                        if not any(match(l, z) for z in chain(M, K)):
                            ng("R9", line, f"{T._src(('位相項',)+l[1:3])} を観測していないのに、観測・記録した項として使った(01.txt:177)")
                for n in items:
                    for l in leaf(n):
                        if not is_kaku(l): continue
                        uchi = subj(l[2]) == me and (base(l[2]) in NAISOU or l[1] == "○")   # 自分の内側・自分の履歴
                        if not uchi and not any(z[2] == l[2] for z in chain(M, K)):
                            ng("R9", line, f"{l[1]}{l[2]} の根拠が、{me} の帳簿に無い。観測していないなら 《 》 に置く")
                        if l[1] == "●" and l[0] != "後継項" and l[2] in X and l[2]:
                            ng("R7", line, f"○ になった {l[2]} を同名のまま ● とした。後継 ●{l[2]}′ を立てる(01.txt:160)")
            X.update(owari)
            # 観測: ③ の行で、自分の焦点場に載った確定項
            if mark == "③" and not dans:
                for k, s, c in fields(b):
                    if k == "『" and s in (None, me):
                        M += [l for e in c for l in leaf(e) if is_kaku(l)]
    seen, uniq = set(), []
    for o in out:
        if (o[0], o[1], o[3]) not in seen: seen.add((o[0], o[1], o[3])); uniq.append(o)
    return uniq


def yaku(n):
    """￠ゝ で量へ訳した、成功の形を返す(06.txt:155 ○切粉 ￠(Layer1)ゝ h → 質量[g])。

    空復帰の形(⇒ 《◫先》)は訳せなかった記述なので、ここには入らない。"""
    if isinstance(n, list): return [y for x in n for y in yaku(x)]
    if not isinstance(n, tuple) or not n: return []
    def naka(x):                                  # 丸括弧はまとめるだけ。《 》『 』は外さない
        while x[0] == "括り": x = x[1]
        return x
    def ryou(x, tani=False):                      # 単位の付いた量の名前。丸括弧の中の ; 並びは一つずつ
        x = naka(x)
        if x[0] == "並列": return [r for y in x[1] for r in ryou(y, tani)]
        if x[0] == "重み": return ryou(x[1], True)
        return [x[1]] if tani and x[0] == "名前" else []
    if n[0] == "遷移列" and n[2] == ["→"] and len(n[1]) == 2:
        a, b = map(naka, n[1])
        if a[0] == "接続" and a[2] == "ゝ":
            f, rs = naka(a[1]), ryou(b)
            if f[0] == "作用" and f[2] == "￠" and rs:
                return [(T._src(naka(f[1])), r) for r in rs]
    return [y for x in n[1:] for y in yaku(x)]


def hirogeru(n):
    """￠ で層を移っている流れの名前を返す(07.txt:80 料理流 ￠(Layer3))。

    展開した結果をどう書くかは原典に無いので、宣言の有無だけを見る。"""
    if isinstance(n, list): return [y for x in n for y in hirogeru(x)]
    if not isinstance(n, tuple) or not n: return []
    if n[0] == "作用" and n[2] == "￠" and n[1][0] == "名前": return [n[1][1]]
    return [y for x in n[1:] for y in hirogeru(x)]


def handan(n):
    """文に現れる 判断_X(選択 ∣ 条件, 断面) をすべて返す。引数が三つ未満なら断面が無いので見ない。"""
    if isinstance(n, list): return [y for x in n for y in handan(x)]
    if not isinstance(n, tuple) or not n: return []
    if n[0] == "位相項引数" and base(n[2]) == "判断" and len(n[3]) >= 3: return [n]
    return [y for x in n for y in handan(x)]


def naisou(n, me, ng):
    """他主体の内側を直接書いていないか。S→T の外在物の引数は報告の中身なので辿らない。"""
    if isinstance(n, list):
        for x in n: naisou(x, me, ng)
        return
    if not isinstance(n, tuple) or not n: return
    if n[0] in ("位相項", "位相項引数"):
        if yuki(n[2]): return
        s = subj(n[2])
        if base(n[2]) in NAISOU and s and s != me:
            ng(f"{n[1]}{n[2]} は {s} の内側。{me} の帳簿には報告としてしか書けない(doc2:139)")
    if n[0] == "主体添字" and str(n[2]).strip("{}") != me:
        ng(f"{n[1][1] if n[1][0]=='場' else ''}…_{n[2]} は {n[2]} の認識。{me} の帳簿には書けない(doc2:139)")
    if n[0] in ("適用", "適用引数") and T._shu(n[1]) and subj(n[1]) not in (None, me):
        ng(f"{n[1]} は他主体の記憶。帳簿は統合しない(doc3:49)")
    for x in n: naisou(x, me, ng)


def icchi(n, ng):
    """二主体の読みの一致を確定していないか。《◫[ゝ_A≡ゝ_B]》 だけが許される(doc2:266)。"""
    if isinstance(n, list):
        for x in n: icchi(x, ng)
        return
    if not isinstance(n, tuple) or not n: return
    if n[0] == "命題付き" and n[1][:2] == ("位相項", "◫"): return
    if n[0] == "命題" and n[1] in ("≡", "≠") and n[2] and n[3] and n[2][2] != n[3][2]:
        ng("主体の異なる読みの一致・不一致を確定した。〒 からも ▽ からも導けない。《◫[…]》 で持つ(doc2:266・§9.2)")
    for x in n: icchi(x, ng)


# ── 突合 ─────────────────────────────────────────────────
def totsugou(prog):
    """第三者 O が帳簿を並べて、差出人の ① と宛先の ③『』 を引き合わせる(doc3:264)。

    食い違いは違反ではない。ここで分かることは O の観測であって、
    当事者の帳簿には書き戻さない。帳簿が手元に無ければ、それも ◫ のまま返す。"""
    okuri, uke, mati = [], [], []
    aru = prog.aru
    for l in prog:
        w = l["枠"]
        if not w or w["契約"]: continue
        for mark, b in stmts(l["木"]):
            if b[0] == "非導出": continue
            for d in ([x for z in T.dan(b) for x in (z["起点"], z["終点"])] or [b]):
                mati += [(w["主体"], x[2], l["行"]) for k, s, c in fields(d) if k == "《"
                         for e in c for x in leaf(e) if x[1] == "◫" and yuki(x[2]) and yuki(x[2])[1] == w["主体"]]
            if T.dan(b): continue
            if mark == "①":
                okuri += [(w["主体"], T._src(x), x[2], l["行"]) for x in leaf(b) if yuki(x[2])]
            elif mark == "③":
                uke += [(w["主体"], T._src(x), x[2], l["行"]) for k, s, c in fields(b) if k == "『"
                        for e in c for x in leaf(e) if yuki(x[2])]
    out = []
    for me, s, nm, ln in uke:
        S = yuki(nm)[0]
        if S not in aru: out.append(("照合不能", nm, f"{me} は {s} を受けたが、{S} の帳簿が手元に無い"))
        elif not any(a == S and t == s for a, t, _, _ in okuri):
            out.append(("発行記録なし", nm, f"{me} が受けた {s} の発行が {S} の帳簿に無い"))
    for me, s, nm, ln in okuri:
        D = yuki(nm)[1]
        if D not in aru: out.append(("照合不能", nm, f"{me} は {s} を出したが、{D} の帳簿が手元に無い"))
        elif not any(a == D and t == s for a, t, _, _ in uke):
            out.append(("受領記録なし", nm, f"{me} は {s} を出した。{D} の帳簿に受領が無い"))
    for me, nm in dict.fromkeys((m, n) for m, n, _ in mati):
        if any(a == me and x == nm for a, _, x, _ in uke): continue
        S = yuki(nm)[0]
        if S not in aru: out.append(("照合不能", nm, f"{me} は {nm} を待っている。{S} の帳簿が手元に無い"))
        elif not any(a == S and x == nm for a, _, x, _ in okuri):
            out.append(("発行記録なし", nm, f"{me} は {nm} を待っている。{S} の帳簿に発行が無い"))
    # 〒 は当事者それぞれの帳簿に載る。最後に書かれた位相を並べる
    kou = {}
    for l in prog:
        w = l["枠"]
        if not w or w["契約"]: continue
        for _, b in stmts(l["木"]):
            for d in T.dan(b):
                for x in leaf(d["終点"]):
                    if base(x[2]) == "〒" and is_kaku(x): kou.setdefault(x[2], {})[w["主体"]] = x[1]
    for nm, d in kou.items():
        if len(set(d.values())) > 1:
            out.append(("拘束の記載差", nm, "、".join(f"{m} の帳簿では {p}{nm}" for m, p in d.items())))
    return out


KAZU = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")
def onaji_atai(a, b):
    """記録票の値と 比・算 の値が同じか。字面が同じか、数として同じ(1150.0 と 1150)。
    Decimal は字面のとおりに持つので、桁の大きい値を丸めて同じにしない。"""
    if a == b: return True
    return bool(a is not None and KAZU.fullmatch(a) and KAZU.fullmatch(b)) and Decimal(a) == Decimal(b)


# 算 の式。足し算と引き算だけを読む(持ち主の決定)。掛け算・割り算は読めないまま
SUU = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
SAN_SHIKI = re.compile(rf"\s*([+-]?{SUU})\s*=\s*([+-]?{SUU}(?:\s*[+-]\s*{SUU})*)\s*\Z")
SAN_KOU = re.compile(rf"([+-]?)\s*({SUU})")

def san_shiki(s):
    """算 の式を (結果の値, [被演算子の値…], 計算が成り立つか) で返す。読めなければ None。

    **第一項(左辺)が結果**で、右辺の項が被演算子。項の並びは名前の並びと位置で対応する。
    比 は並べた項が全部 被演算子 だが、算 は位置に意味がある。引き算は順序が効くので
    (500-300 ≠ 300-500)、項を入れ替えると別の式になる。
    読むのは足し算と引き算だけ。右辺は二項以上(演算子が一つ以上)。
    掛け算・割り算・括弧・名前の式・時刻の字面(9:30)は読まない。
    符号は演算子として読むので、名前と突き合わせる数は位置で変わる。
    左辺(結果)と右辺の一つ目の被演算子は符号を持ったまま(0=-100+100 の一つ目は -100)、
    二つ目以降は符号を落とす(+100 は 100、-300 は 300)。"""
    m = SAN_SHIKI.fullmatch(s)
    if not m: return None
    kou = SAN_KOU.findall(m[2])
    if len(kou) < 2: return None
    wa = Decimal(kou[0][0] + kou[0][1])
    for fu, su in kou[1:]: wa += Decimal(su) if fu == "+" else -Decimal(su)
    return (m[1].strip(), [kou[0][0] + kou[0][1]] + [su for _, su in kou[1:]], wa == Decimal(m[1].strip()))


# 不等号が許す大小(第一項が 小 -1 / 同 0 / 大 1)。値は比べず、書かれた記号だけを読む
FUTOUGOU = {">": {1}, "<": {-1}, "=": {0}, ">=": {0, 1}, "<=": {-1, 0}}
HIKAKU = re.compile(r"([^<>=!]+)(<=|>=|<|>|=)([^<>=!]+)")

def onaji_danmen_dake(n, dan):
    """断面 dan と違うラベル(●x|τ2)の付いた所を取り除いた木を返す。"""
    if isinstance(n, list): return [onaji_danmen_dake(x, dan) for x in n]
    if not isinstance(n, tuple) or not n: return n
    if n[0] == "断面" and str(n[2]) != dan: return ("除いた",)
    return tuple(onaji_danmen_dake(x, dan) for x in n)


def muki_awase(prog, hyou, muki):
    """帳簿の語と記録した向きが逆でないかを引き合わせる。違反ではなく食い違い。

    muki は対応表の行「語 <TAB> 不等号 <TAB> 名前」か「… <TAB> 名前,名前」。語も名前も表が持つ(07.txt:94 用途ごとに違う)。
    見る語は二通り。▽(●X…, ●X…) → 『●語』 の結果と、③ の行で自分の焦点場 『 』 に置いた ●語。
    ほかの書き方の語(《 》、⟹ の先、〔 〕、○、別の断面のラベルを持つ語)は見ない。
    ▽ の語がどの対象のものかは ▽ の項から取る。
    ③ の語は対象を書かないので、同じ主体・同じ断面の記録票(値・比)に、その語の全部の行の名前のどれかを持つ
    対象がちょうど一つある時だけ、その対象の 比 を読む(名前二つの行だけ)。二つ以上なら黙る。
    限界: 語が指す対象の名前が記録票のその断面に無ければ、残った一つの対象と引き合わせる。
    名前一つ: ▽ が名指した二つの断面の 値 を比べる(第一項が後の断面。01.txt:129)。単位が違えば食い違い。
    名前二つ: その断面の 比 の不等号を読む。同じ量(名前の一つ目)を 値 で比べられた時は読まない。
    順が逆: ▽ の第二項の断面が、第一項より後に同じ主体の帳簿へ現れる。時刻の字面は比べない。
    順が逆は、表にある語の ▽ だけに言い、その ▽ の向きは判定しない。帳簿に無い断面がある時は黙る。"""
    out, hyo, ne = [], {}, {}                  # 語 → [(許す大小, 名前1, 名前2)]、語 → [(許す大小, 名前)]
    for z in muki:
        if not z.strip() or z.startswith("#"): continue
        c = [x.strip() for x in z.split("\t")]
        na = [x.strip() for x in c[2].split(",")] if len(c) == 3 else []
        if len(na) not in (1, 2) or not all(na) or len(set(na)) != len(na) or c[1] not in FUTOUGOU:
            out.append(("読めない表", z, f"対応表の行が読めない: {z}")); continue
        if len(na) == 1: ne.setdefault(c[0], []).append((FUTOUGOU[c[1]], na[0]))
        else: hyo.setdefault(c[0], []).append((FUTOUGOU[c[1]], na[0], na[1]))
    jun = {}                                   # (主体, 断面) → 帳簿に初めて現れた順(局所の順序)
    for l in prog:
        w = l["枠"]
        if w and not w["契約"]: jun.setdefault((w["主体"], w["断面"]), len(jun))
    atai = {}                                  # (主体, 断面, 名前) → (値, 単位)。同じ行が二つなら後の行
    for me, ln in hyou:
        c = ln.split("\t")
        if c[0] == "値" and len(c) > 3: atai[(me, c[1], c[2])] = (c[3].strip(), c[4].strip() if len(c) > 4 else "")
    hi = {}                                    # (主体, 断面, 対象) → [(名前1, 名前2, 大小, 式)]
    for me, ln in hyou:
        c = ln.split("\t")
        if c[0] != "比" or len(c) < 4: continue
        m, na = HIKAKU.fullmatch(c[2]), [x.rsplit(".", 1) for x in c[3].split(",")]
        if not m or len(na) != 2 or any(len(x) != 2 for x in na) or na[0][0] != na[1][0]: continue
        hi.setdefault((me, c[1], na[0][0]), []).append((na[0][1], na[1][1], FUTOUGOU[m[2]], c[2]))
    motsu = {}                                 # (主体, 断面) → 記録票の {(対象, 名前)}
    for me, ln in hyou:
        c = ln.split("\t")
        if c[0] not in ("値", "比") or len(c) < (3 if c[0] == "値" else 4): continue
        for z in (c[2:3] if c[0] == "値" else c[3].split(",")):
            x = z.rsplit(".", 1)
            if len(x) == 2: motsu.setdefault((me, c[1]), set()).add(tuple(x))
    def hi_awase(me, sec, x, go, a, bb, yurusu):     # 対象 x の 比 の不等号を読む
        for n1, n2, ookii, shiki in hi.get((me, sec, x), []):
            if (n1, n2) == (a, bb): jissai = ookii
            elif (n1, n2) == (bb, a): jissai = {-v for v in ookii}    # 左右が逆の書き方
            else: continue
            if not yurusu & jissai:
                out.append(("向きが逆", go, f"{me} {sec}: 帳簿は {x} を {go} と書き、記録票の比は {shiki}({n1},{n2})"))
    for l in prog:
        w = l["枠"]
        if not w or w["契約"]: continue
        for mark, b in stmts(l["木"]):
            if mark == "③":     # 観測の行。矢印のある式は fields() が中を読まないので入らない
                for k, s, e in fields(onaji_danmen_dake(b, w["断面"])):
                    if k != "『" or s not in (None, w["主体"]): continue
                    for go in [y[2] for i in e for y in leaf(i) if y[1] == "●"]:
                        gyou = hyo.get(go, [])             # 対象は語ごとに、表の全部の行の候補を合わせて数える
                        na = {n for _, a, bb in gyou for n in (a, bb)}
                        kouho = {x for x, ryou in motsu.get((w["主体"], w["断面"]), ()) if ryou in na}
                        if len(kouho) != 1: continue
                        x = kouho.pop()
                        for yurusu, a, bb in gyou: hi_awase(w["主体"], w["断面"], x, go, a, bb, yurusu)
            for d in T.dan(b):
                if d["記号"] == "⟹": continue          # 時制写像の先は予測。記録した向きではない(08.txt:97)
                if d["起点"][0] != "差分" or not isinstance(d["起点"][1], list): continue
                taishou = {x[2] for a in d["起点"][1] for x in leaf(a)}
                if len(taishou) != 1: continue
                x = taishou.pop()
                a2 = d["起点"][1]
                futa = [t[2] for t in a2] if len(a2) == 2 and all(t[0] == "断面" for t in a2) else []
                gos = [y[2] for k, s, e in fields(d["終点"]) if k in "『〔" and s in (None, w["主体"])
                       for i in e for y in leaf(i) if y[1] == "●"]
                ichi = [jun.get((w["主体"], s)) for s in futa]
                gyaku = len(ichi) == 2 and None not in ichi and ichi[1] > ichi[0]
                if gyaku and any(go in ne or go in hyo for go in gos):
                    out.append(("順が逆", x, f"{w['主体']} {w['断面']}: {x} の ▽ の第二項 {futa[1]} が、第一項 {futa[0]} より後に"
                                "帳簿へ現れる。この ▽ の向きは見ていない"))
                for go in gos:
                    mita = set()               # 値 で比べた量
                    for yurusu, ryou in (ne.get(go, []) if futa else []):
                        (v, u), (v0, u0) = [atai.get((w["主体"], s, f"{x}.{ryou}"), ("", "")) for s in futa]
                        if not (KAZU.fullmatch(v) and KAZU.fullmatch(v0)): continue
                        mita.add(ryou)
                        if u != u0:
                            out.append(("単位が違う", f"{x}.{ryou}",
                                        f"{w['主体']} {x}.{ryou}: {futa[1]} は {u0 or '単位なし'}、{futa[0]} は {u or '単位なし'}"))
                            continue
                        if gyaku: continue
                        if (Decimal(v) > Decimal(v0)) - (Decimal(v) < Decimal(v0)) not in yurusu:
                            out.append(("向きが逆", go, f"{w['主体']} {w['断面']}: 帳簿は {x} を {go} と書き、"
                                        f"記録票の {ryou} は {futa[1]} の {v0} から {futa[0]} の {v}"))
                    for yurusu, a, bb in ([] if gyaku else hyo.get(go, [])):
                        if a not in mita: hi_awase(w["主体"], w["断面"], x, go, a, bb, yurusu)
    return list(dict.fromkeys(out))


def shoukai(prog, hyou, muki=()):
    """第三者が記録票(Layer1)を帳簿と引き合わせる。値そのものの正しさは見ない。

    記録票は時間数学上の存在ではなく、実装・文書・ログ側の形式(doc2:699)。
    見るのは三つだけ: その断面があるか、その名前を観測しているか、書かれた計算が成り立つか。
    行は三種。値(断面 名前 値 単位 経路)、比(断面 成り立った式 項の名前)、
    算(断面 成り立った式 結果の名前,被演算子の名前…)。
    算 は足し算と引き算だけを読み、**第一項だけが結果**(比 は並べた項が全部 被演算子)。
    検算だけでなく、結果の名前も被演算子の名前も、同じ断面の 値 の行と突き合わせる。
    TMB は計算しない。比 も成り立ちを検算しているが、比 が新しい数を出さないのに対し、
    算 は照合が 500-300 を計算して 200 を出す。判断6「数を読むが算術を持たない」の境はそこで、
    算 は実装側で一歩進んでいる(E／実装便宜)。帳簿に数は入らず、計算は Layer1 の仕事(04.txt:231)。
    足し算が Layer1 の側にあるのは 01.txt:287・10.txt:306。行の形は記録票と同じ実装側の形式(doc2:699)。
    muki(対応表の行)を渡したときだけ、帳簿の語と記録の向きも引き合わせる(muki_awase)。"""
    out = []
    dan = {}                                   # (主体, 断面) → その断面で観測した名前
    for l in prog:
        w = l["枠"]
        if not w or w["契約"]: continue
        k = (w["主体"], w["断面"]); dan.setdefault(k, set())
        for mark, b in stmts(l["木"]):
            if b[0] == "非導出": continue
            for d in ([x for z in T.dan(b) for x in (z["起点"], z["終点"])] or [b]):
                dan[k] |= {x[2] for kk, s, c in fields(d) if kk in "『〔" and s in (None, w["主体"])
                           for e in c for x in leaf(e)}
    atai_gyou = {}                             # (主体, 断面) → 値の行。行ごとに記録票を読み直さない
    for me, z in hyou:
        c = z.split("\t")
        if c[0] == "値" and len(c) >= 2: atai_gyou.setdefault((me, c[1]), []).append(c)
    def atai_no(me, sec):                      # その断面の 値 の行。名前 → 値
        return {z[2]: z[3] for z in atai_gyou.get((me, sec), []) if len(z) > 2}
    for me, ln in hyou:
        c = ln.split("\t")
        if (me, c[1]) not in dan:
            out.append(("断面が無い", c[1], f"{me} の帳簿に断面 {c[1]} が無い")); continue
        if c[0] == "値":
            x = c[2].split(".")[0]
            if x not in dan[(me, c[1])]:
                out.append(("観測が無い", c[2], f"{me} は {c[1]} で {x} を観測していない。値だけが在る"))
        elif c[0] == "比":
            m = re.fullmatch(r"([^<>=!]+)(<=|>=|<|>|=)([^<>=!]+)", c[2])
            if not m: out.append(("読めない計算", c[1], f"{me} {c[1]}: {c[2]}")); continue
            try: x, y = float(m[1]), float(m[3])
            except ValueError: out.append(("読めない計算", c[1], f"{me} {c[1]}: {c[2]}")); continue
            if KAZU.fullmatch(m[1].strip()) and KAZU.fullmatch(m[3].strip()):     # 大小も丸めずに比べる
                x, y = Decimal(m[1].strip()), Decimal(m[3].strip())
            if not {"<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y, "=": x == y}[m[2]]:
                out.append(("計算が成り立たない", c[1], f"{me} {c[1]}: {c[2]}"))
            atai = atai_no(me, c[1])
            for nm, v in zip(c[3].split(","), (m[1], m[3])):
                if not onaji_atai(atai.get(nm), v):
                    out.append(("値と計算が違う", nm, f"{me} {c[1]}: {nm} は {atai.get(nm, '記録票に無い')} なのに {v} で計算している"))
        elif c[0] == "算":
            # 第一項が結果、残りが被演算子。名前は項と位置で対応する(引き算は順序が効く)
            s = san_shiki(c[2])
            if s is None: out.append(("読めない計算", c[1], f"{me} {c[1]}: {c[2]}")); continue
            kekka, hien, naritatsu = s
            na = [x.strip() for x in c[3].split(",")]
            if len(na) != len(hien) + 1 or not all(na):
                out.append(("読めない計算", c[1], f"{me} {c[1]}: {c[2]} は項が {len(hien) + 1} 個だが、"
                            f"名前は {c[3]}。第一項が結果、残りが被演算子"))
                continue
            if not naritatsu:
                out.append(("計算が成り立たない", c[1], f"{me} {c[1]}: {c[2]}"))
            atai = atai_no(me, c[1])
            for i, (nm, v) in enumerate(zip(na, [kekka] + hien)):
                if onaji_atai(atai.get(nm), v): continue
                doko = "算の結果は" if i == 0 else "被演算子は"
                out.append(("値と計算が違う", nm, f"{me} {c[1]}: {nm} は {atai.get(nm, '記録票に無い')} なのに、{doko} {v}"))
    # 翻訳の照合。成功と書いた行には、その量の値が記録票に要る(04.txt:102 部分写像)
    for l in prog:
        w = l["枠"]
        if not w or w["契約"]: continue
        for _, b in stmts(l["木"]):
            for nm, ryou in yaku(b):
                atta = any(z[2].split(".")[-1] == ryou for z in atai_gyou.get((w["主体"], w["断面"]), []))
                if not atta:
                    out.append(("訳せていない", ryou,
                                f"{w['主体']} {w['断面']}: {nm} を {ryou} へ訳したと書いたが、記録票に値が無い"))
    return out + (muki_awase(prog, hyou, muki) if muki else [])


TSUKAIKATA = "使い方: python3 lang/program.py 帳簿.tmb … [主体=記録票.l1 …] [対応表.tsv …]"

def hikisuu(args):
    """引数を拡張子で分ける。(帳簿のパス, [(主体, 記録票のパス)], 対応表のパス)。

    記録票の中に持ち主は書かれていないので、引数で言う。推測しない。"""
    tmb, l1, tsv = [], [], []
    def yameru(why):
        print(why + "\n" + TSUKAIKATA, file=sys.stderr); sys.exit(2)
    for a in args:
        if a.endswith(".tmb"): tmb.append(a)
        elif a.endswith(".tsv"): tsv.append(a)
        elif a.endswith(".l1"):
            me, eq, f = a.partition("=")
            if not (eq and me.strip() and f): yameru(f"記録票の持ち主が分からない: {a} (主体=ファイル.l1 と書く)")
            l1.append((me.strip(), f))
        else: yameru(f"拡張子が分からない: {a} (.tmb / .l1 / .tsv)")
    if tsv and not l1: yameru("対応表は記録票と一緒に渡す(照合する記録が無い)")
    return tmb, l1, tsv


def retsu_busoku(prog, hyou):
    """列が足りなくて shoukai() が例外になる最初の行の位置を返す(無ければ None)。

    短くても照合が読まない列なら止めない。shoukai() の読み方を変えたら、ここも合わせる。"""
    aru = {(l["枠"]["主体"], l["枠"]["断面"]) for l in prog if l["枠"] and not l["枠"]["契約"]}
    gyou = [(i, me, z.split("\t")) for i, (me, z) in enumerate(hyou)]
    def keisan(c):                              # 比・算 の式が読めれば、四列目と値の四列目を読む
        if c[0] == "算": return san_shiki(c[2]) is not None
        m = re.fullmatch(r"([^<>=!]+)(<=|>=|<|>|=)([^<>=!]+)", c[2])
        try: return bool(m) and None is not (float(m[1]), float(m[3]))
        except ValueError: return False
    yomu = {(me, c[1]) for _, me, c in gyou if c[0] in ("比", "算") and len(c) > 2 and (me, c[1]) in aru and keisan(c)}
    for i, me, c in gyou:
        if len(c) < 2: return i
        if (me, c[1]) not in aru or c[0] not in ("値", "比", "算"): continue
        if len(c) < 3: return i
        if len(c) < 4 and ((c[0] in ("比", "算") and keisan(c)) or (c[0] == "値" and (me, c[1]) in yomu)): return i
    return None


if __name__ == "__main__":
    tmb, l1, tsv = hikisuu(sys.argv[1:])
    def yomu(f, enc="utf-8"):
        try:
            with open(f, encoding=enc) as h: return h.read()
        except (OSError, UnicodeDecodeError) as x:     # 違反(終了コード 1)と区別する
            print(f"ファイルが読めない: {f} ({type(x).__name__})", file=sys.stderr); sys.exit(2)
    pr = load("\n".join(yomu(f) for f in tmb))
    e = check(pr); t = totsugou(pr)
    basho = [(me, z, f, n) for me, f in l1 for n, z in enumerate(yomu(f, "utf-8-sig").split("\n"), 1) if z]
    hyou = [(me, z) for me, z, _, _ in basho]
    i = retsu_busoku(pr, hyou)
    if i is not None:
        print(f"記録票の列が足りない: {basho[i][2]} {basho[i][3]}行", file=sys.stderr); sys.exit(2)
    s = shoukai(pr, hyou, [z for f in tsv for z in yomu(f).split("\n")]) if l1 else []
    print(f"{len(pr)}式 / 違反 {len(e)} / 突合の食い違い {len(t)}" + (f" / 照合の食い違い {len(s)}" if l1 else ""))
    for r, ln, bun, m in e: print(f"  {r} {ln}行 {bun}\n     {m}")
    for k, _, m in t: print(f"  突合 [{k}] {m}")
    for k, _, m in s: print(f"  照合 [{k}] {m}")
    sys.exit(bool(e))
