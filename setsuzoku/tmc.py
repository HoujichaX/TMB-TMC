# -*- coding: utf-8 -*-
"""PythonTMC 最小版。帳簿と、外へ出す①・届いたものの受領だけを持つ。

TMB の式は生のまま運び、読まない。見るのは末尾の _{S→T}(差出人と宛先)だけ。"""
import re, sys
def su(v):
    """どの言語でも同じ字で書く。帳簿には入れず、記録票にだけ書く数値。"""
    return f"{v:.15g}"
for f in (sys.stdin, sys.stdout): f.reconfigure(encoding="utf-8")

class Michaku:
    """まだ届いていない。偽でも空でもないので、真偽として読めない。"""
    def __init__(self, na): self.na = na
    def __bool__(self): raise TypeError(f"《◫{self.na}》 は真偽ではない。届いたかどうかは isinstance で分ける")

class Todoita:
    def __init__(self, i, shubetsu, siki, atai=""):
        self.id, self.shubetsu, self.siki = i, shubetsu, siki
        self.atai, self.tani = {}, {}            # 数値と単位(Layer1)。計算はホスト側
        for x in atai.split():
            k, v = x.split("="); v, _, t = v.partition(":")
            self.atai[k] = float(v); self.tani[k] = t or "-"
class Mado:                                  # ▷ 作業窓の終わり。届いたものではない
    pass

def okuri(siki):
    m = re.match(r"●[^_(]+_\{([^→{}]+)→([^→{}]+)\}", siki); return m.groups() if m else None

def uketori(t):
    """受領として帳簿に書く式(接続仕様 §4 の表)。環境判定は届いた式そのもの ●環境判定(番号, 機構エラー)。"""
    if t.shubetsu == "重複": return f"●重複受領({t.id})"
    if t.shubetsu == "宛先違い": return f"●宛先違いの受領({t.id})"
    return t.siki

class Shutai:
    def __init__(self, na, keiro, kami):
        self.na, self.keiro, self.kami = na, keiro, kami
        self.fu = na if na.isalnum() else "{" + na + "}"   # 場に添える形。A′ のような名前は { } で括る
        self.tfu = na if na.isalnum() else "D"             # 断面のラベルと控えの番号の接頭。A′ は D
        self.gyo, self.n, self.k, self.mita, self.tame = [], 0, 0, set(), []
        self.hyou, self.atai, self.tani = [], {}, {}   # 記録票(Layer1)と、届いた値・単位
        self.jisho = set()                       # Layer2 の辞書にある流れの名前
    def danmen(self):
        self.k += 1; self.tau = f"τ{self.tfu}{self.k}"
        self.gyo += ["", f"({self.na}, {self.keiro}, {self.tau}):"]; self.atai, self.tani = {}, {}; return self.tau
    def yakusu(self, kou, saki, ryou):
        """項を ￠(Layer1) へ降ろし、ゝ で量へ訳す。可否は記号ではなく、対応の有無が決める。

        06.txt:204  ○切粉 と ○停止 を記号で区別はしない。○ は一つに保ち、
                    それが物理実体か履歴かは ￠ゝ の翻訳可否が事後的に決める
        04.txt:210  移動は通り、翻訳で止まる
        doc2:368    ゝ の空復帰 ── A ゝ B ⇒ 《◫B》
        """
        kou_na = kou.lstrip("●○◫⊘")
        k = next((x for x in (kou_na + "." + ryou, ryou) if x in self.atai), None)
        if k is None:
            self.kaku(kou + " ￠(Layer1) ゝ " + saki + " ⇒ 《◫" + saki + "》_" + self.fu)
            return Michaku(saki)
        self.kaku(kou + " ￠(Layer1) ゝ " + saki + " → " + ryou + "[" + self.tani[k] + "]")
        return self.atai[k]                      # 持ち帰るのは単位まで。数値は記録票に残る
    def jisho_yomu(self, michi):
        """Layer2 の辞書を読む。辞書に無い流れの名前は、帳簿へ書く前に弾く(07.txt:52)。"""
        for l in open(michi, encoding="utf-8"):
            m = re.search(r"〙\s*=:\s*(\S+)", l.split("#")[0])
            if m: self.jisho.add(m[1])
    def nagare(self, na):
        if self.jisho and na not in self.jisho:
            raise KeyError("流れ " + na + " は辞書に無い。宣言していない名前は使えない")
        return na
    def keiro_kaeru(self, na):
        """見出しの経路を替える。成立を観測してからでないと、検査器(R11)が弾く。"""
        self.keiro = na
    def kurabe(self, a, en, b):
        """￠(Layer1) へ降りて比べ、成り立った式を記録票に残す。帳簿へ持ち帰るのは真偽だけ。"""
        x, y = self.atai[a], self.atai[b]
        r = {"<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[en]
        gyaku = {"<": ">=", ">": "<=", "<=": ">", ">=": "<"}
        self.hyou.append(f"比\t{self.tau}\t{su(x)}{en if r else gyaku[en]}{su(y)}\t{a},{b}"); return r
    def kaku(self, siki): self.gyo.append("  " + siki)
    def dasu(self, ate, siki, ato=""):
        """① を出す。返すのは控えの番号だけで、届いたか・叶ったかは返さない。"""
        self.n += 1; i = f"{self.tfu}{self.n}"
        self.kaku("①" + ("" if siki[0] == "【" else " ") + siki + ato)
        print("①", i, ate, siki, sep="\t", flush=True); return i
    def matsu(self):
        print("待つ", flush=True); return self._yomu()
    def miru(self):
        """自分の経路で観測を求める。値が来なければ Michaku。"""
        print("見る", self.keiro, sep="\t", flush=True); return self._yomu()
    def _yomu(self):
        l = sys.stdin.readline()
        if not l: raise SystemExit(0)
        c = l.rstrip("\n").split("\t")
        if c[0] == "▷": return Mado()
        if c[0] == "◫": return Michaku(c[1])
        t = Todoita(*c[1:5])
        if c[0] == "@" and t.shubetsu == "観測":
            self.atai.update(t.atai); self.tani.update(t.tani)
            self.hyou += [f"値\t{self.tau}\t{k}\t{su(v)}\t{t.tani[k]}\t{self.keiro}" for k, v in t.atai.items()]
        if t.id != "-" and t.id in self.mita: t.shubetsu = "重複"
        self.mita.add(t.id)
        o = okuri(t.siki)
        if t.shubetsu == "報告" and o and o[1] != self.na: t.shubetsu = "宛先違い"
        return t
    def atsumeru(self, *atama):
        """挙げた式がそろうか、作業窓が終わるまで待つ。そろわなかったものは Michaku で返す。
        先に届いた別のものは溜めておき、失わない。"""
        while True:
            r = [next((x for x in self.tame if x.shubetsu == "報告" and x.siki.startswith(h)), Michaku(h)) for h in atama]
            if atama and all(isinstance(x, Todoita) for x in r): break
            u = self.matsu()
            if isinstance(u, Mado): break
            if isinstance(u, Todoita): self.tame.append(u)
        self.tame = [x for x in self.tame if x not in r]; return r
    def owaru(self):
        for x in self.tame:                      # 使わずに終わったものも、届いたことは残す
            self.danmen(); self.kaku(f"③ 『{uketori(x)}』_{self.fu}")
        if not self.gyo: self.gyo = ["", f"({self.na}, {self.keiro}, τ{self.tfu}0):"]   # 何も無かった帳簿も、在ることは残す
        open(self.kami, "w", encoding="utf-8").write("\n".join(self.gyo) + "\n")
        open(self.kami + ".l1", "w", encoding="utf-8").write("".join(x + "\n" for x in self.hyou))
        print("終", flush=True)
