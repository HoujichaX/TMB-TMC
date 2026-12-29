# -*- coding: utf-8 -*-
"""TMB構文 v0.10 のパーサ。

文法は『TMB 構文——原典の記法の形式化』§10 による。
原典の式に対する被覆率を測るために書いている——合否より、
落ちた理由の分布を見るためのもの。

v0.2 で §10.6 の七つの穴を実装:
  重み[0.6] / 場の中の並置 / 添字は任意の式 / ▷の後の前置き /
  位相に括弧付きの名前 / プライム / スコープにラベル

v0.3:
  - 括弧の対応を照合(《…〕 を拒否)。括弧は認識場・座標系を担うので
    不一致は構文の誤りではなく体系の構造の破壊にあたる
  - ↯ は接続位相に作用する(01.txt:59)。●A↭●B↯ = (●A↭●B)↯
  - 断面の添字・=: の命名先が空なら拒否
  - 頭部標識の自動補完はしない。⟹ は時制写像(対象の時間)、①②③ は
    記述行為の向き——直交しているので ⟹ から ② は導けない

v0.4:
  - 括弧を半角と全角で分ける。半角 ( ) は作用子の引数、全角 （ ） は
    和文の注釈(↯（接続位相）など)。原典が両者を使い分けている

v0.5:
  - ⊚ を前置きへ(01.txt:256 ⊚x / 01.txt:274 ⊚＊x)
  - ⇌ を遷移から外す。】⇌【 という形でスコープ間に立つ(03.txt:56)。
    局面をまたいでも去数は残響する(03.txt:173)ので位相遷移ではない
  - 局面列 ::= スコープ ( ⇌ スコープ )* を追加

v0.6:
  - ＋(全角)を変調子の合成、+(半角)を反数として分ける。
    『M(○pork)＋P(＊炒飯食べたい)』(08.txt:136)の ＋ は
    ●+(−●)=○(01.txt:100)の + とは別物

v0.10:
  - 並置・並列(;)・遷移列・非導出(↛) を別の節にする。段は dan() で取り出す
  - ↛ は流れではなく制約(doc2:366)。左だけでは右を確定できない、の意
  - 並置と遷移の強さは場の直下で逆になる(06.txt:99 と 07.txt:155)
  - 断面の添字は + を飲まない(doc1:164)
  - 中置き作用子の主体と観測枠、▽^{(O,R,τ)}(p,q)(doc2:243)
  - 付帯記録は 《◫[命題]》 だけ(doc2:266)
回帰: test_kouzou.py(期待木) / ../proto03/check_03a.py / snapshot.py(原典全式の差分)
"""
import re

PHASE   = "●○◫⊘＊？"
POSTFIX = "⤋⤊↻↺✧⊝∎⊗￥＄￠⁂〆҈∼@⊙⊡✓★☒▷◁↯"     # 後置き(単項)
INFIX   = "↭▽≟ゝ"                                     # 中置き(二項)。ゝは X ゝ Y で翻訳(08.txt:180,198)
PREFIX  = "⟼⟻⊚"                                      # 前置き。⊚は01.txt:256,274
# ⊚ は前置きと中置きの両方に現れる(TMB構文 §6.5.5・§12で(a)案を採用)。
#   前置き  01.txt:274 ⊚＊x ／ 03.txt:157 ⊚ P(＊pork_fried_rice)   ←3件とも式の先頭
#   中置き  06.txt:142 P(素材視点) ⊚ ○切粉 ／ 06.txt:144           ←2件とも P( ) の直後
# 項の位置にあれば前置き、完結した項の後ろなら中置き——原典の用例は重ならない。
# 先例は ▽ で、原典は中置き(01.txt:129)と関数適用形(06.txt:37 ▽(●error))の両方を使う。
DUAL    = "⊚"
TRANS   = "⟹⇒→"       # 流れを作る遷移だけ。⇌ はスコープ間の転換(03.txt:35,173)
HIDOU   = "↛"          # 非導出。流れではなく制約(doc2:366)
SHURUI  = {"→": "位相遷移", "⇒": "誘発", "⟹": "時制写像"}
FIELD   = {"《": "》", "『": "』", "〔": "〕"}
SCOPE   = {"【": "】", "［": "］"}
IDENT   = r"[0-9A-Za-z_\.〒Ͱ-Ͽ₀-₉぀-ヿ一-鿿]+"
JIKOKU  = re.compile(r"[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?(?![:0-9A-Za-z_\.〒Ͱ-Ͽ₀-₉぀-ヿ一-鿿])")
REL     = {"〒"}        # 主体リストを受け取れる構文(doc3:140)


class Fail(Exception):
    def __init__(self, why, at=""):
        super().__init__(why)
        self.why, self.at = why, at


def tokenize(s):
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            toks.append(("SP", c)); i += 1; continue
        if s[i:i+2] == "=:":
            toks.append(("NAMES", "=:")); i += 2; continue
        if c == "|":
            toks.append(("CUT", c)); i += 1; continue
        if c == "∣":   # ∣ 引数の区切り(doc1:164 ●判断_B(a∣◫,τ))
            toks.append(("ARGBAR", c)); i += 1; continue
        if c in ",、，":  toks.append(("COMMA", c)); i += 1; continue
        if c == "⇌":    toks.append(("KAN", c)); i += 1; continue
        if c in TRANS:   toks.append(("TRANS", c)); i += 1; continue
        if c in HIDOU:   toks.append(("HIDOU", c)); i += 1; continue
        if c in PHASE:   toks.append(("PHASE", c)); i += 1; continue
        if c in INFIX:   toks.append(("INFIX", c)); i += 1; continue
        if c in PREFIX:  toks.append(("PREFIX", c)); i += 1; continue
        if c in POSTFIX: toks.append(("POST", c)); i += 1; continue
        if c in FIELD:          toks.append(("F_O", c)); i += 1; continue
        if c in FIELD.values(): toks.append(("F_C", c)); i += 1; continue
        if c in SCOPE:          toks.append(("S_O", c)); i += 1; continue
        if c in SCOPE.values(): toks.append(("S_C", c)); i += 1; continue
        if c == "〘": toks.append(("FL_O", c)); i += 1; continue
        if c == "〙": toks.append(("FL_C", c)); i += 1; continue
        if c in "①②③": toks.append(("MARK", c)); i += 1; continue
        if c == "(":   toks.append(("P_O", c)); i += 1; continue   # 半角＝引数
        if c == ")":   toks.append(("P_C", c)); i += 1; continue
        if c == "（":                                                # 全角＝和文注釈
            j = s.find("）", i)
            if j < 0: raise Fail("全角括弧が閉じていない", c)
            toks.append(("NOTE", s[i:j+1])); i = j + 1; continue
        if c == "）":  raise Fail("対応しない全角閉じ括弧", c)
        if c in "[［":  toks.append(("B_O", c)); i += 1; continue
        if c in "]］":  toks.append(("B_C", c)); i += 1; continue
        if c == "∘":   toks.append(("COMPOSE", c)); i += 1; continue
        if c in ";；":  toks.append(("SEMI", c)); i += 1; continue
        if c in "=＝":  toks.append(("EQ", c)); i += 1; continue
        if c == "+":    toks.append(("PLUS", c)); i += 1; continue    # 半角＝反数(法則6)
        if c == "＋":   toks.append(("MOD", c)); i += 1; continue     # 全角＝変調子の合成
        if c in "-−":   toks.append(("MINUS", c)); i += 1; continue
        if c == "Δ":    toks.append(("DELTA", c)); i += 1; continue
        if c == "…":    toks.append(("ELLIP", c)); i += 1; continue
        if c in "'′":   toks.append(("PRIME", c)); i += 1; continue
        if c == "^":
            j = i + 1
            if j < n and s[j] == "{":               # ▽^{(O)} 観測枠(doc3:264)
                k = s.find("}", j)
                if k < 0: raise Fail("観測枠の波括弧が閉じていない", "^")
                toks.append(("HAT", s[j+1:k])); i = k + 1; continue
            toks.append(("HAT", "")); i += 1; continue
        # | の直後の時刻は一つの断面名(|10:00)。: はここ以外では読まない。=: は上で先に取る
        m = JIKOKU.match(s, i) if s[:i].rstrip().endswith("|") else None
        if m:
            toks.append(("NAME", m.group())); i = m.end(); continue
        m = re.match(IDENT, s[i:])
        if m:
            nm = m.group(); i += len(nm)
            if i < n and s[i] == "{":      # ○〒_{A,B} の添字群
                j = s.find("}", i)
                if j < 0: raise Fail("添字の波括弧が閉じていない", nm)
                nm += s[i:j+1]; i = j + 1
            toks.append(("NAME", nm)); continue
        toks.append(("UNKNOWN", c)); i += 1
    return [t for t in toks if t[0] not in ("SP", "NOTE")]


class P:
    def __init__(self, toks):
        self.t, self.i = toks, 0
        self.in_ba = False # 場の直下か(並置と遷移の強さが逆になる)
        self.in_args = 0   # 引数リストの中か(∣ の二義を分ける)

    def peek(self, k=0):
        return self.t[self.i+k] if self.i+k < len(self.t) else (None, None)

    def at(self, *kinds):
        return self.peek()[0] in kinds

    def eat(self, kind):
        ty, v = self.peek()
        if ty != kind:
            raise Fail(f"{kind} を期待したが {ty}", str(v))
        self.i += 1
        return v

    def eat_closer(self, kind, opener, table):
        """括弧は認識場や座標系を担うので、開きと閉じが対応していなければ拒否する。
        《●x〕 のような混在は、場の間の移動を担う作用が書かれていないまま
        場を乗り換えたことになり、体系の構造を壊す。"""
        v = self.eat(kind)
        if v != table[opener]:
            raise Fail(f"括弧の不一致 {opener}…{v}", f"{opener} には {table[opener]}")
        return v

    def nakami(self, f, ba):
        """括弧の内側を f で読む。場の規則は場の直下だけに効く。"""
        old, self.in_ba = self.in_ba, ba
        try:
            return f()
        finally:
            self.in_ba = old

    # 式 ::= [頭部標識] 本体 [= 本体]
    def shiki(self):
        mark = self.eat("MARK") if self.at("MARK") else None
        body = self.hontai()
        if mark and body[0] == "非導出":
            # ①op ↛ 成立(doc2:203)。① は op の標識であって、
            # 「①op だけでは成立を確定できない」という制約の標識ではない
            body = ("非導出", ("入れ子", mark, body[1]), body[2]); mark = None
        elif mark and body[0] == "並列" and any(x[0] == "非導出" for x in body[1]):
            raise Fail("標識の範囲が定まらない(↛ と ; にまたがる)。式を分けるか括弧で囲む", mark)
        if self.at("EQ"):
            self.eat("EQ")
            body = ("等式", body, self.hontai())
        if self.i < len(self.t):
            ty, v = self.peek()
            raise Fail(f"末尾に未消費 {ty}", str(v))
        return ("式", mark, body)

    # 本体 ::= 制約 ( ; 制約 )*
    def hontai(self):
        """括弧の内側も式の先頭もここを通る。場の規則は継がない。"""
        return self.nakami(self._hontai, False)

    def _hontai(self):
        parts = [self.rentai()]
        while self.at("SEMI"):
            self.eat("SEMI"); parts.append(self.rentai())
        node = ("並列", parts) if len(parts) > 1 else parts[0]
        # 局面列 ::= スコープ ( ⇌ スコープ )*
        # ⇌ は項ではなくスコープを繋ぐ(03.txt:56 】⇌)
        if self.at("KAN"):
            kyokumen = [node]
            while self.at("KAN"):
                self.eat("KAN")
                kyokumen.append(self.hontai() if self.i < len(self.t) else None)
            return ("局面列", kyokumen)
        return node

    # 制約 ::= 流れ [ ↛ 流れ ]
    def rentai(self):
        """A ↛ B は「A だけでは B を確定できない」。流れではない。

        doc2:366 ↛ は新しい作用子ではなく、仕様上の禁止を表すメタ記法。体系内では
        ゝ の空復帰として実現する —— A ゝ B ⇒ 《◫B》。
        A から B へ進むこと自体を禁じてはいない。流れより弱く結ぶ。"""
        node = self.nagare()
        if self.at("HIDOU"):
            self.eat("HIDOU")
            node = ("非導出", node, self.nagare())
            if self.at("HIDOU"):
                raise Fail("↛ は連鎖しない。制約を一つずつ書く", "↛")
        return node

    # 流れ ::= 並び ( 遷移 並び )*
    def nagare(self):
        """遷移列は ("遷移列", [項0, 項1, …], [記号1, …])。段の両端は dan() で取り出す。

        並置と遷移の強さは、場の直下かどうかで逆になる。
          場の外・圧縮  〘 ●lettuce ●tomato → 調理 → … 〙       並置が先(07.txt:155)
          場の直下      《●上昇→7階[0.6] ●下降→3階[0.3]》       遷移が先(06.txt:99)
        場は候補の分布なので、並ぶのは流れである。"""
        kou, kigou = [self.narabi()], []
        while self.at("TRANS"):
            kigou.append(self.eat("TRANS")); kou.append(self.narabi())
        return ("遷移列", kou, kigou) if kigou else kou[0]

    # 並び ::= 接続 ( + 接続 | ＋ 接続 | 接続 )*
    def narabi(self):
        seq = [self.setsuzoku()]
        while True:
            if self.at("PLUS"):
                # 半角＋は法則6の加算。二項演算なので直前の項に畳む
                self.eat("PLUS")
                seq[-1] = ("加算", seq[-1], self.setsuzoku())
            elif self.at("MOD"):
                # 全角＋は認識論側の変調子の合成(08.txt:136 / 06.txt:99,178,224)
                self.eat("MOD")
                seq[-1] = ("変調合成", seq[-1], self.setsuzoku())
            elif not self.in_ba and (self.at("ELLIP", "PHASE")
                  or (self.at("PREFIX") and self.t[self.i][1] not in DUAL)):
                # 場の直下では次の候補なので、ここでは続けない。
                # ⊚ は中置きとして setsuzoku が先に食う
                seq.append(self.setsuzoku())
            else:
                break
        return ("並置", seq) if len(seq) > 1 else seq[0]

    # 接続 ::= 単位 (中置き 単位)*   中置きは遷移より強く結合(01.txt:235 優先順位1)
    def setsuzoku(self):
        """接続 ::= 単位 (中置き 単位)*
        中置きは遷移より強く結合する(01.txt:235 優先順位1)。
        ↯ は接続位相に作用する(01.txt:59)ので、右辺ではなく接続全体に掛ける——
        ●A↭●B↯ は (●A↭●B)↯ であって ●A↭(●B↯) ではない。"""
        node = self.tani()
        while self.at("INFIX") or (self.at("PREFIX") and self.t[self.i][1] in DUAL):
            op = self.eat("INFIX") if self.at("INFIX") else self.eat("PREFIX")
            op = self.dare(op)
            right = self.tani(allow_dan=False)
            node = ("接続", node, op, right)
            while self.at("POST") and self.peek()[1] == "↯":
                self.eat("POST")
                node = ("断相", node)
        return node

    def dare(self, op):
        """中置き作用子に付く主体と観測枠。『u』_B ゝ_B ○受諾(doc3:49)
        付いていなければ作用子の記号のまま返す。"""
        subj = None
        if self.at("NAME") and str(self.peek()[1]).startswith("_"):
            subj = str(self.eat("NAME"))[1:]
        waku = self.waku() if self.at("HAT") else None
        return ("作用子", op, subj, waku) if subj or waku else op

    def waku(self):
        """^{(O,R,τ)} → ["O","R","τ"]。TMC が主体・経路・断面を特定できるように分けて持つ。"""
        f = self.eat("HAT")
        if not f and self.at("NAME"):
            f = self.eat("NAME")
        f = f.strip()
        if f.startswith("(") and f.endswith(")"):
            f = f[1:-1]
        out = [x.strip() for x in f.split(",")]
        if not all(out):
            raise Fail("観測枠の添字が無い", "^")
        return out

    def tani(self, allow_dan=True):
        ty, v = self.peek()
        if ty == "FL_O":
            self.eat("FL_O"); inner = self.hontai(); self.eat("FL_C")
            if self.at("NAMES"):
                self.eat("NAMES")
                if not self.at("NAME"):
                    raise Fail("=: の命名先が無い", "=:")
                return ("命名流", inner, self.eat("NAME"))
            return ("流れ", inner)
        if ty == "S_O":
            o = self.eat("S_O")
            label = None
            # 【一日 ▷朝 … 】 ラベル＋中身(03.txt:37)
            if self.at("NAME") and self.peek(1)[0] not in ("P_O", "CUT", "B_O", "S_C"):
                label = self.eat("NAME")
            inner = self.hontai() if not self.at("S_C") else None
            self.eat_closer("S_C", o, SCOPE)
            return ("スコープ", o, label, inner)
        if ty == "MARK":
            return ("入れ子", self.eat("MARK"), self.tani())
        if ty == "PREFIX":
            return ("送出", self.eat("PREFIX"), self.tani())
        if ty == "INFIX" and self.t[self.i][1] == "▽" and \
                self.i + 1 < len(self.t) and self.t[self.i + 1][0] == "HAT":
            # ▽^{(O,R,τ)}(p,q) 外在記録どうしの差(doc2:149,243 / doc3:66,216)
            self.eat("INFIX"); waku = self.waku()
            if self.at("P_O"):
                return self.postfixes(("差分", self.hikisuu(), waku), allow_dan)
            # 引数が無ければ差分子そのものへの言及(doc3:264)
            return self.postfixes(("観測枠", ("作用子", "▽"), waku), allow_dan)
        if ty == "INFIX" and self.t[self.i][1] == "▽" and \
                self.i + 1 < len(self.t) and self.t[self.i + 1][0] == "P_O":
            # ▽(x) 関数適用形。原典は中置き(01.txt:129)と両方使う(06.txt:37,59,217)
            self.eat("INFIX"); self.eat("P_O")
            inner = self.hontai(); self.eat("P_C")
            return ("差分", inner)
        if ty == "MINUS":
            self.eat("MINUS"); return ("反数", self.tani())
        if ty == "DELTA":
            self.eat("DELTA"); self.eat("P_O"); inner = self.hontai(); self.eat("P_C")
            return self.postfixes(("差分", inner), allow_dan)
        if ty == "ELLIP":
            self.eat("ELLIP"); return ("略", None)
        if ty == "P_O":
            self.eat("P_O"); inner = self.hontai(); self.eat("P_C")
            return self.postfixes(("括り", inner), allow_dan)
        if ty == "B_O":
            # 半角 [ は三義ある。位置で分ける:
            #   完結した項の後ろ            重み・単位 [0.6] [g]   → postfixes が食う
            #   項の位置 + 後ろに項が続く    主体リスト [A,B]〒(…)  (doc3:140)
            #   項の位置 + 後ろに項が無い    命題 《◫[ゝ_A≡ゝ_B]》  (doc2:322)
            # 命題は TMB が中身を計算しない「結べないことの刻印」(doc2:266)なので、
            # 生のまま持つ。重みと同じ扱い。
            self.eat("B_O")
            items, raw = [], []
            while not self.at("B_C", None):
                if self.at("COMMA"):
                    self.i += 1; raw.append(","); continue
                raw.append(str(self.t[self.i][1]))
                items.append(self.t[self.i][1]); self.i += 1
            self.eat("B_C")
            if not items:
                raise Fail("角括弧の中身が空", "[]")
            # 主体リストと認めるのは、主体リストを受け取れる構文が続くときだけ。
            # 「後ろに項が続くか」では並置と区別できない(TMBは並置を許す)。
            if self.at("NAME") and str(self.t[self.i][1]) in REL:
                return ("主体付き", items, self.tani(allow_dan))
            src = "".join(raw)
            if not any(r in src for r in ("≡", "≠", "≟")):
                # 重みは完結した項の後ろにしか立たない。
                # 関係記号を含まない角括弧が項の位置に来る読みは無い。
                raise Fail("項の位置の [ ] は 〒 の主体リストか命題のみ", src)
            return self.postfixes(self._meidai(raw), allow_dan)
        return self.kou(allow_dan)

    def hikisuu(self):
        """引数リスト ::= "(" [ 本体 ( (∣|,) 本体 )* ] ")"
        ∣ は主引数と条件の区切り、, は並び(doc1:164 ●判断_B(a∣◫,τ))。
        《◫…》 は引数ではなく付帯記録なので(doc2:266)、
        引数欄に置かれていても ("付帯記録", …) として別に印を付ける。"""
        self.eat("P_O")
        args = []
        self.in_args += 1
        try:
            if not self.at("P_C"):
                args.append(self.hontai())
                while self.at("ARGBAR", "COMMA"):
                    self.i += 1
                    args.append(self.hontai())
        finally:
            self.in_args -= 1
        self.eat("P_C")
        return [self._futai(a) for a in args]

    @staticmethod
    def _meidai(raw):
        """[命題] を構造として持つ。
        TMB は真偽を評価しないが(doc2:266「結べないことの刻印」)、
        評価しないことと解析しないことは別である。TMC へ渡すときに
        翻訳対象と未確定部分を特定できる必要があるので、
        参照対象・主体・命題の範囲は保持する。"""
        src = "".join(raw)
        for rel in ("≡", "≠", "≟"):
            if rel in src:
                l, r = src.split(rel, 1)
                return ("命題", rel, P._kou_ref(l.strip()), P._kou_ref(r.strip()))
        # 知らない関係記号(≢ など)を対象名に飲み込まない
        if re.search(r"\)[^)]*\(", src): raise Fail("命題の関係記号が分からない", src)
        return ("命題", None, P._kou_ref(src.strip()), None)

    @staticmethod
    def _kou_ref(t):
        """命題の片辺。ゝ_A(x) のように 作用子_主体(対象) の形を取る。"""
        if not t:
            return ("参照", None, None, None)
        op = t[0] if t[0] in "ゝ▽≟⊚⁂〆" else None
        rest = t[1:] if op else t
        subj = obj = None
        if rest.startswith("_"):
            rest = rest[1:]
            if "(" in rest and rest.endswith(")"):
                subj, obj = rest.split("(", 1)
                obj = obj[:-1]
            else:
                subj = rest
        elif "(" in rest and rest.endswith(")"):
            subj, obj = None, rest.split("(", 1)[1][:-1]
        else:
            obj = rest or None
        return ("参照", op, subj or None, obj or None)

    @staticmethod
    def _futai(a):
        """《◫[命題]》 は引数でなく付帯記録(doc2:266「結べないことの刻印」)。

        命題を伴わない 《◫安全性》 は未確定な対象そのもので、引数である。
        ●report_C(《◫安全性》 ∣ …) の本文を注記に落とさない。"""
        if (isinstance(a, tuple) and a[0] == "場" and a[1] == "《" and len(a[2]) == 1
                and a[2][0][0] == "命題付き" and a[2][0][1][:2] == ("位相項", "◫")):
            return ("付帯記録", a)
        return a

    def kou(self, allow_dan=True):
        ty, v = self.peek()
        if ty == "F_O":                                  # 《 項* 》 並置＝分布
            o = self.eat("F_O")
            items = []
            while not self.at("F_C", None):
                items.append(self.nakami(self.rentai, True))
            self.eat_closer("F_C", o, FIELD)
            node = ("場", o, items)
        elif ty == "PHASE":
            ph = self.eat("PHASE")
            if self.at("P_O"):                           # ◫(recipe_pot)
                self.eat("P_O"); nm = self.hontai(); self.eat("P_C")
                node = ("位相項", ph, nm)
            else:
                nm = self.eat("NAME") if self.at("NAME") else ""
                if self.at("P_O"):       # ●判断_B(a∣◫,τ) ●採用_A(F) ●影響(起点,…)
                    node = ("位相項引数", ph, nm, self.hikisuu())
                else:
                    node = ("位相項", ph, nm)
            if self.at("PRIME"):                         # ●pop'
                self.eat("PRIME"); node = ("後継", node)
        elif ty == "NAME":
            nm = self.eat("NAME")
            if self.at("P_O"):                           # P(x) calorie(A) 〒(●x∣scope,…)
                args = self.hikisuu()
                if len(args) <= 1:
                    node = ("適用", nm, args[0] if args else None)
                else:
                    node = ("適用引数", nm, args)
            elif self.at("F_O"):          # P『…』 M〔…〕 (09.txt:135)
                node = ("場付き名前", nm, self.kou())
            else:
                node = ("名前", nm)
        elif ty == "POST":                               # ▷朝 ◁夜
            op = self.eat("POST")
            nm = self.eat("NAME") if self.at("NAME") else ""
            node = ("事象項", op, nm)
        else:
            raise Fail(f"項を期待したが {ty}", str(v))
        return self.postfixes(node, allow_dan)

    def soeji(self, bar):
        """添字 ::= 名前 ( (+|−) 名前 )*   |τ |n+1 |τ+Δ |5階
        + は後ろに添字が続くときだけ添字の一部。《…》∣τ + ○履歴 の + は
        法則6の加算であって添字ではない(doc1:164)。"""
        def atom(k):
            return self.i + k < len(self.t) and self.t[self.i + k][0] in ("NAME", "DELTA")
        if not atom(0):
            raise Fail("断面の添字が無い", bar)
        out = [str(self.t[self.i][1])]; self.i += 1
        while self.at("PLUS", "MINUS") and atom(1):
            out += [str(self.t[self.i][1]), str(self.t[self.i + 1][1])]; self.i += 2
        return "".join(out)

    def postfixes(self, node, allow_dan=True):
        while True:
            ty, v = self.peek()
            if ty == "POST":
                if v == "↯" and not allow_dan:
                    break
                op = self.eat("POST")
                mode = None
                if self.at("P_O"):                       # ∼(亀3) ￠(Layer1) ＄(2日)
                    self.eat("P_O"); mode = []
                    depth = 1
                    while self.i < len(self.t):
                        t2, v2 = self.peek()
                        if t2 == "P_O": depth += 1
                        elif t2 == "P_C":
                            depth -= 1
                            if depth == 0: break
                        mode.append(v2); self.i += 1
                    self.eat("P_C")
                node = ("作用", node, op, mode)
            elif ty == "COMPOSE":
                self.eat("COMPOSE"); node = ("合成", node, self.eat("POST"))
            elif ty == "ARGBAR" and not self.in_args:
                # 引数リストの中の ∣ は常に区切り。
                # 引数の内側で断面を書くときは九分冊の | を使う——
                # ●判断_B(●x|τ₁ ∣ 条件, τ₂)。
                # 二義を入れ子にすると最後の引数まで断面に吸われるので、
                # 区切りと断面で文字を分ける(仕様。doc1:164 は引数内に断面を書いていない)
                # ∣ は二義。引数リストの中なら区切り、外なら断面。
                # 文書Cは 九分冊の | と同じ役で ∣ を使う(doc1:164 《…》∣τ)
                self.i += 1
                node = ("断面", node, self.soeji("∣"))
            elif ty == "CUT":                            # |τ |n |t+1 |5階
                self.eat("CUT")
                node = ("断面", node, self.soeji("|"))
            elif ty == "B_O":                            # [0.6] 重み / [命題]
                self.eat("B_O")
                w = []
                while not self.at("B_C", None):
                    w.append(str(self.t[self.i][1])); self.i += 1
                self.eat("B_C")
                src = "".join(w)
                # 空位 ◫ の直後、かつ中身が関係記号を含むなら命題
                # (doc2:322 《◫[ゝ_A(x)≡ゝ_B(x)]》)。重みは数値のみ。
                if any(r in src for r in ("≡", "≠", "≟")) or \
                        not re.fullmatch(r"[0-9.\s]*[0-9A-Za-z³²]*", src):
                    node = ("命題付き", node, self._meidai([src]))
                else:
                    node = ("重み", node, src)
            elif ty == "NAME" and str(v).startswith("_"):
                # 『受諾候補』_B / 『Model』_D / M_O —— 場や項に付く主体添字。
                # 名前の内側の _ は IDENT が吸うので、ここに来るのは
                # 完結した項の直後に独立して現れた _X だけ(doc1:238 / doc2:618)
                self.i += 1
                node = ("主体添字", node, str(v)[1:])
            elif ty == "HAT":
                # ▽^{(O)} 観測枠の添字(doc3:264)。(O,R,τ) は落とせない(doc2:552)
                node = ("観測枠", node, self.waku())
            elif ty == "PRIME":
                self.eat("PRIME"); node = ("後継", node)
            else:
                break
        return node


def parse(s):
    return P(tokenize(s)).shiki()


# ---- 遷移列の段 --------------------------------------------------------------
_MATAGU = ("加算", "変調合成", "接続", "並置")   # 作用が片側の項だけに掛かりうる組


def _douhan(n):
    """項に掛かっている作用子を (作用子, 作用対象) で、掛かった順に返す。

    場・括弧・引数の内側には入らない(別のスコープ)。"""
    if not isinstance(n, tuple):
        return []
    if n[0] == "作用":
        k = n[1]
        while isinstance(k, tuple) and k[0] == "作用":
            k = k[1]
        return _douhan(n[1]) + [(n[2], _src(k))]
    if n[0] == "断相":
        return _douhan(n[1]) + [("↯", _src(n[1]))]
    if n[0] in _MATAGU:
        out = []
        for c in n[1:]:
            for e in (c if isinstance(c, list) else [c]):
                out += _douhan(e)
        return out
    if n[0] in ("断面", "重み", "主体添字", "観測枠", "命題付き", "後継"):
        return _douhan(n[1])
    return []


def dan(n):
    """遷移列を段に分ける。遷移列でなければ空(並置・並列・非導出は流れではない)。

    同伴は起点に掛かる作用子。●x → ○x ↺ ⇒ ●y の ↺ は二段目の起点 ○x に掛かり、
    一段目の作用ではない。"""
    if not (isinstance(n, tuple) and n[0] == "遷移列"):
        return []
    kou, kigou = n[1], n[2]
    return [{"起点": kou[i], "記号": k, "種類": SHURUI[k], "終点": kou[i + 1],
             "同伴": _douhan(kou[i])} for i, k in enumerate(kigou)]


def _shu(nm):
    """P・M の種別。M_A のように主体添字が付いていても M。"""
    b = str(nm).split("_", 1)[0]
    return b if b in ("P", "M") else None


# ---- 意味適合性の検査(構文解析とは別の工程) --------------------------------
# 構文として解析できることと、その式が成立することは別である(§10.10)。
# ここは作用子の引数についてだけの、最小の検査。

# 引数を取れる作用子と、引数が何を指すか。
# 判定基準: 引数が「作用子自身の振る舞い」なら許す、「位相の値を動かす量」なら禁じる。
ARG_OK = {
    "∼": "変調倍率(亀/等/鼠・倍率)",     # 05.txt:142-155
    "＄": "遅延の長さ",                   # 05.txt:81
    "￠": "行き先の層",                   # 04.txt:48 ほか
    "▷": "事象の記述",                   # 06.txt:81
    "◁": "事象の記述",
    "￥": "飽和の上限",                   # 05.txt:52
}
# 位相の値に対する増分を引数に取ることは禁じられている。
#   04.txt:179-180 ここに数値(3.8 や x)は一切現れない。⤊(3.8) のような密輸入はしない
ARG_FORBIDDEN = set("⤋⤊↻↺✧⊝∎⊗⁂〆҈@⊙⊡✓★☒↯")
# ⊚ は前置き(PREFIX)なので 作用 ノードを作らず、check_operator_args に
# 到達しない。後置きに誤分類していた頃の残りだったので外した。


def check_operator_args(tree, path="式"):
    """作用子の引数を検査する。問題のリストを返す(空なら適合)。"""
    issues = []

    def walk(n, path):
        if not isinstance(n, tuple):
            return
        if n[0] == "作用":
            _, inner, op, mode = n
            if mode is not None and op in ARG_FORBIDDEN:
                issues.append(
                    f"{path}: {op} は引数を取れない——位相の値への増分の密輸入"
                    f"(04.txt:179-180)。￠(Layer1) で降り ゝ で翻訳し Layer1 で計算する")
            walk(inner, path + f"/{op}")
            return
        for k, c in enumerate(n):
            walk(c, path) if isinstance(c, tuple) else None
            if isinstance(c, list):
                for e in c:
                    walk(e, path)

    walk(tree, path)
    return issues


# ---------------------------------------------------------------
# P・M の働きを分類する (TMB 構文 §6.5.1)
#
# 区別するのは 遷移のどちら側にあるか。原典 M( 全29件を当てた結果:
#
#   生成  ●x ∎ ⇒ M(○x)        M が遷移の右、左に ∎    5件
#   変調  M(○x↺) ⇒ P(＊y)      M が遷移の左            7件
#         『M(○pork)』 ⟹ 『…[0.7]…』
#         ② M(○上昇) ⟹ P『…』                 ← 場の外・↺なし・それでも変調
#   参照  M(○x) 単独            遷移なし               式としての用例は0件
#
#   05.txt:220 ∎ は履歴 m への永続書込であり、これにより Layer4 の記憶位相 M
#              が生成される。記録軸と意味位相を繋ぐ橋として正式に定義する
#   05.txt:226 ∎ は成否(判定軸)と独立であり、成立しなくても記録は起こりうる
#   08.txt:122 P・M は観測焦点場に置かれると分布を変調する演算子として働く
#
# ↺ は変調の印ではない。全29件で ↺ は M の括弧の内側にあり、去数のほうに
# 作用している(M(○x)↺ の形は0件)。06.txt:99 と 08.txt:130 は ↺ なしで変調する。
# ---------------------------------------------------------------

def _has_op(node, op):
    """部分木に後置き作用子 op が現れるか。"""
    if not isinstance(node, tuple):
        return False
    if node[0] == "作用" and node[2] == op:
        return True
    for c in node:
        if isinstance(c, tuple) and _has_op(c, op):
            return True
        if isinstance(c, list) and any(
                _has_op(e, op) for e in c if isinstance(e, tuple)):
            return True
    return False


def _find_apply(node, out):
    """部分木の ('適用', 'P'|'M', inner) を集める。"""
    if not isinstance(node, tuple):
        return
    if node[0] == "適用" and _shu(node[1]):
        out.append(node)
    for c in node:
        if isinstance(c, tuple):
            _find_apply(c, out)
        elif isinstance(c, list):
            for e in c:
                if isinstance(e, tuple):
                    _find_apply(e, out)


def classify_pm(tree):
    """式に現れる P・M を分類する。

    返り値は [(位相記号, 対象, 働き, 根拠)]。
    """
    out = []
    role = {}       # id(適用ノード) -> (働き, 根拠)

    def mark(n):
        """遷移の段の両端から P・M の働きを決める。↛ は流れではないので見ない。"""
        if not isinstance(n, tuple):
            return
        if n[0] == "遷移列":
            items = n[1]
            for d in dan(n):
                left, right, it = d["起点"], d["終点"], (None, d["記号"])
                # 遷移の右に P・M があり、左に ∎ があれば 生成
                if right is not None and left is not None and _has_op(left, "∎"):
                    for t in (lambda a: (_find_apply(right, a), a)[1])([]):
                        role[id(t)] = ("生成", f"∎ {n and it[1]} (05.txt:222)")
                # 遷移の左に P・M があれば 変調。右はその被変調側
                if left is not None:
                    ls = (lambda a: (_find_apply(left, a), a)[1])([])
                    for t in ls:
                        role.setdefault(
                            id(t), ("変調", f"{it[1]} の左 (08.txt:122)"))
                    if ls and right is not None and not _has_op(left, "∎"):
                        for t in (lambda a: (_find_apply(right, a), a)[1])([]):
                            role.setdefault(
                                id(t), ("被変調",
                                        f"{it[1]} の右——押し上げられる側"
                                        f" (01.txt:276)"))
            for it in items:
                mark(it)
            return
        for c in n:
            if isinstance(c, tuple):
                mark(c)
            elif isinstance(c, list):
                for e in c:
                    if isinstance(e, tuple):
                        mark(e)

    def walk(n):
        if not isinstance(n, tuple):
            return
        if n[0] == "適用" and _shu(n[1]):
            inner = n[2]
            ph = inner[1] if (isinstance(inner, tuple)
                              and inner[0] == "位相項") else None
            if _shu(n[1]) == "M":
                # M は位置が働きを決める。引数の位相は固定(○ 29/29)
                hataraki, moto = role.get(
                    id(n), ("参照", "遷移なし——原典に式としての用例は0件"))
                if ph is not None and ph != "○":
                    hataraki += "(引数違反)"
                    moto += " ／ M の引数は去数 ○ のみ——全冊 M(● は0件"
            else:
                # P は引数の位相が働きを決める (01.txt:265-277)
                if id(n) in role:
                    hataraki, moto = role[id(n)]
                elif ph == "●":
                    hataraki, moto = "主観像化", "P(●x) (01.txt:266)"
                elif ph == "＊":
                    hataraki, moto = "有意味な像", "P(＊x) (01.txt:276)"
                elif ph == "○":
                    hataraki, moto = "去数の像", "原典に用例なし"
                else:
                    hataraki, moto = "注視の切替／総称", \
                        "P(視点) ⊚ 対象——P は実体を二重化しない (06.txt:146)"
            out.append((n[1], _src(inner), hataraki, moto))
            walk(inner)
            return
        for c in n:
            if isinstance(c, tuple):
                walk(c)
            elif isinstance(c, list):
                for e in c:
                    if isinstance(e, tuple):
                        walk(e)

    mark(tree)
    walk(tree)
    return out


def _src(n):
    """部分木をおおまかに文字列に戻す(表示用)。"""
    if not isinstance(n, tuple):
        return str(n)
    if n[0] == "位相項":
        return f"{n[1]}{n[2]}"
    if n[0] == "名前":
        return str(n[1])
    if n[0] == "作用":
        return f"{_src(n[1])}{n[2]}"
    if n[0] == "適用":
        return f"{n[1]}({_src(n[2])})"
    if n[0] == "重み":
        return f"{_src(n[1])}[{n[2]}]"
    if n[0] == "場":
        return n[1] + "".join(_src(e) for e in n[2]) + FIELD[n[1]]
    if n[0] == "並置":
        return " ".join(_src(e) for e in n[1])
    if n[0] == "並列":
        return " ; ".join(_src(e) for e in n[1])
    if n[0] == "遷移列":
        return _src(n[1][0]) + "".join(k + _src(e) for k, e in zip(n[2], n[1][1:]))
    if n[0] == "非導出":
        return f"{_src(n[1])}↛{_src(n[2])}"
    if n[0] == "位相項引数":
        return f"{n[1]}{n[2]}({','.join(_src(e) for e in n[3])})"
    if n[0] == "適用引数":
        return f"{n[1]}({','.join(_src(e) for e in n[2])})"
    if n[0] == "断面":
        return f"{_src(n[1])}|{n[2]}"
    if n[0] == "主体添字":
        return f"{_src(n[1])}_{n[2]}"
    if n[0] == "入れ子":
        return f"{n[1]}{_src(n[2])}"
    if n[0] == "送出":
        return f"{n[1]}{_src(n[2])}"
    if n[0] == "断相":
        return f"{_src(n[1])}↯"
    if n[0] == "接続":
        return f"{_src(n[1])}{_src(n[2])}{_src(n[3])}"
    if n[0] == "作用子" and len(n) == 4:
        return (n[1] + (f"_{n[2]}" if n[2] else "")
                + ("^{(%s)}" % ",".join(n[3]) if n[3] else ""))
    if n[0] == "差分" and len(n) == 3:
        return "▽^{(%s)}(%s)" % (",".join(n[2]), ",".join(_src(e) for e in n[1]))
    if n[0] == "命名流":
        return f"〘{_src(n[1])}〙 =: {n[2]}"
    if n[0] == "括り":
        return f"({_src(n[1])})"
    if n[0] == "加算" and len(n) == 3:
        return f"{_src(n[1])}+{_src(n[2])}"
    if n[0] == "変調合成" and len(n) == 3:
        return f"{_src(n[1])}＋{_src(n[2])}"
    if n[0] == "反数":
        return f"−{_src(n[1])}"
    if n[0] == "等式":
        return f"{_src(n[1])}={_src(n[2])}"
    if n[0] == "差分":
        return f"▽({_src(n[1])})"
    if n[0] == "事象項":
        return f"{n[1]}{n[2]}"
    return str(n)


# ---------------------------------------------------------------
# 構造忠実性の検査：場の外の並置 (TMB 構文 §6.5.5)
#
# 並置＝分布 と読めるのは 場『』《》〔〕 または 圧縮〘〙 の中だけである。
# 原典の分布の用例は五つあり、すべて括弧の中にある:
#   08.txt:53  《A[0.5] B[0.5]》 → 『A[0.8] B[0.2]』
#   08.txt:130 『●fried_rice[0.7] ●stir_fry[0.2] ●soup[0.1]』
#   08.txt:153 『○pork ○milk ○lettuce』
#   06.txt:99  《●上昇→7階[0.6] ●下降→3階[0.3] ●下降→1階[0.1]》
#   07.txt:152 〘 ●pork ●rice ●egg → 調理 → … 〙
#
# 括弧の外の並置は確定した用例が一つだけで、それは分布ではない:
#   06.txt:142 P(素材視点) ⊚ ○切粉   「二段構えの変調子を対象に適用」
#   06.txt:178 P ＋ 注視 ⊚           ← 原典自身がこう書いている
#   06.txt:224 見え方は認識論の P＋⊚。二段構え
#
# 並置は ("並置", …)、遷移は ("遷移列", …) で別の節になる。この検査は並置だけを見る。
# ---------------------------------------------------------------

MODULATOR_HEAD = ("適用", "送出")   # P(…) M(…) / ⊚… ⟼… ⟻…


def check_juxtaposition(tree, path="式"):
    """場の外の並置を報告する。問題のリストを返す(空なら適合)。"""
    issues = []

    def walk(n, in_field, path):
        if not isinstance(n, tuple):
            return
        if n[0] == "場":
            for e in n[2]:
                walk(e, True, path + n[1])
            return
        if n[0] in ("命名流", "流れ"):   # 名前の無い 〘 〙 も圧縮(07.txt:152)
            walk(n[1], True, path + "〘〙")
            return
        if n[0] == "並置":
            _report(n[1], in_field, path)
            for it in n[1]:
                walk(it, in_field, path)
            return
        for c in n:
            if isinstance(c, tuple):
                walk(c, in_field, path)
            elif isinstance(c, list):
                for e in c:
                    if isinstance(e, tuple):
                        walk(e, in_field, path)

    def _report(run, in_field, path):
        if len(run) < 2 or in_field:
            return
        if any(isinstance(x, tuple) and x[0] in MODULATOR_HEAD for x in run):
            issues.append(
                f"{path}: {' '.join(_src(x) for x in run)}"
                f" — 場の外の並置。分布ではなく変調子の適用として読む"
                f"(06.txt:142 P(視点) ⊚ 対象／06.txt:224 P＋⊚ 二段構え)")
        else:
            issues.append(
                f"{path}: {' '.join(_src(x) for x in run)}"
                f" — 場の外の並置。分布の用例は五つともに括弧の中にあり、"
                f"括弧の外で分布を表す用例は原典に無い")

    walk(tree, False, path)
    return issues


# ---------------------------------------------------------------
# 認識場の三律 (TMB 構文 §6.6)
#
# 存在流カタログ 6.2 の五律のうち、三つが認識場についての律である。
# つまり認識流カタログの核は原典に既にある(A:直接継承)。
#
#   01.txt:177 観測経由律   固定場へは必ず観測焦点場を経由する
#                           《◫》→〔◫〕の直行は無い(観測を経ず固定できない)
#   01.txt:181 作用子連続律 写像 ⟹ は作用子列の合成としてのみ存在
#                           ○milk⟹〔宇宙滅亡∎〕のような飛躍は無い
#   01.txt:184 断面整合律   観測焦点場 『』 は整合した一枚である
#                           同一xが同一τで『●x』かつ『○x』は成立しない
#
# 残る二律(時間方向律・保存律)は存在位相についての律であり、認識場の検査には
# 掛からない。
# ---------------------------------------------------------------

def _names_by_phase(node, out):
    """部分木の (名前 -> 位相の集合) を集める。"""
    if not isinstance(node, tuple):
        return
    if node[0] == "位相項":
        out.setdefault(node[2], set()).add(node[1])
        return
    if node[0] == "位相項引数":   # 引数が違えば別の対象。採用_A(F) と 採用_A(G)
        out.setdefault(_src(node)[1:], set()).add(node[1])
        return
    if node[0] == "場":          # 入れ子の場は別の一枚なので辿らない
        return
    for c in node:
        if isinstance(c, tuple):
            _names_by_phase(c, out)
        elif isinstance(c, list):
            for e in c:
                if isinstance(e, tuple):
                    _names_by_phase(e, out)


def check_ninshiki(tree, path="式"):
    """認識場の三律を検査する。問題のリストを返す(空なら適合)。"""
    issues = []

    def walk(n, path):
        if not isinstance(n, tuple):
            return
        if n[0] == "遷移列":
            items = n[1]
            for d in dan(n):
                left, right, it = d["起点"], d["終点"], (None, d["記号"])
                lb = left[1] if left[0] == "場" else None
                rb = right[1] if right[0] == "場" else None
                # 観測経由律：《 》から〔 〕へ直行できない
                if lb == "《" and rb == "〔":
                    issues.append(
                        f"{path}: {_src(left)} {it[1]} {_src(right)}"
                        f" — 観測経由律違反。固定場へは必ず観測焦点場 『 』 を"
                        f"経由する(01.txt:177)。観測を経ず固定はできない")
                # 作用子連続律：場でない項から〔 〕へ ⟹ で飛べない
                if rb == "〔" and lb is None and it[1] == "⟹":
                    issues.append(
                        f"{path}: {_src(left)} ⟹ {_src(right)}"
                        f" — 作用子連続律違反のおそれ。⟹ は作用子列の合成と"
                        f"してのみ存在する(01.txt:181)。飛躍を作用子列に"
                        f"展開できるか確かめること")
            for it in items:
                walk(it, path)
            return
        if n[0] == "場":
            if n[1] == "『":
                # 断面整合律：一枚の焦点場に同じ名前が二つの位相で載らない
                byname = {}
                for e in n[2]:
                    _names_by_phase(e, byname)
                for nm, phs in byname.items():
                    if len(phs) > 1:
                        issues.append(
                            f"{path}: 『…{''.join(sorted(phs))}{nm}…』"
                            f" — 断面整合律違反。観測焦点場は整合した一枚で"
                            f"あり、同一 x が同一 τ で "
                            f"{' かつ '.join(f'『{q}{nm}』' for q in sorted(phs))}"
                            f" は成立しない(01.txt:184)")
            for e in n[2]:
                walk(e, path + n[1])
            return
        for c in n:
            if isinstance(c, tuple):
                walk(c, path)
            elif isinstance(c, list):
                for e in c:
                    if isinstance(e, tuple):
                        walk(e, path)

    walk(tree, path)
    return issues


# ---------------------------------------------------------------
# 非潰律 (TMB 構文 §6.7)
#
# 観測も変調も分布を一点には潰さない。収束は行動 ∎ だけ。
# 原典が三箇所で言葉として明言している(A:直接継承)。
#
#   08.txt:58  観測は分布を尖らせるが一点には潰さない。確定は行動した瞬間に、∎
#   08.txt:141 [0.9] であって [1.0] ではない——観測焦点場ではまだ揺れている
#   09.txt:133 の変調で分布は傾くが、一点には潰れない
#
# したがって 《 》 と 『 』 の中の重みは 1.0 を取れない。〔 〕 は ∎ で収束した
# 後なので対象外。
# ---------------------------------------------------------------

def check_hitsubushi(tree, path="式"):
    """非潰律を検査する。問題のリストを返す(空なら適合)。"""
    issues = []

    def weights(node, out):
        if not isinstance(node, tuple):
            return
        if node[0] == "重み":
            out.append((_src(node[1]), node[2]))
        if node[0] == "場":          # 入れ子の場は別の一枚
            return
        for c in node:
            if isinstance(c, tuple):
                weights(c, out)
            elif isinstance(c, list):
                for e in c:
                    if isinstance(e, tuple):
                        weights(e, out)

    def walk(n, path):
        if not isinstance(n, tuple):
            return
        if n[0] == "場":
            if n[1] in ("《", "『"):
                ws = []
                for e in n[2]:
                    weights(e, ws)
                for name, w in ws:
                    try:
                        v = float(w)
                    except ValueError:
                        continue
                    if v >= 1.0:
                        issues.append(
                            f"{path}: {n[1]}…{name}[{w}]…{FIELD[n[1]]}"
                            f" — 非潰律違反。観測も変調も分布を一点には潰さない"
                            f"(08.txt:58／09.txt:133)。収束は行動 ∎ で "
                            f"〔 〕 に入ってから(08.txt:141)")
            for e in n[2]:
                walk(e, path + n[1])
            return
        for c in n:
            if isinstance(c, tuple):
                walk(c, path)
            elif isinstance(c, list):
                for e in c:
                    if isinstance(e, tuple):
                        walk(e, path)

    walk(tree, path)
    return issues


# ---------------------------------------------------------------
# 往復則 (TMB 構文 §6.8)
#
#   04.txt:79  次元子の禁止規則：移動は往復しなければならない(￠で降りたら
#              ￠で戻る)。降りたまま戻らないと「Layer3が本体」が崩れ、数値が
#              位相層に居座って混線する。斬って通り、斬って戻る——二太刀で閉じる
#   04.txt:241 ￠：層間の視点移動。()で行き先指定。往復必須
#
# ただし原典自身が片道の ￠ を書いている。
#   06.txt:155 ○切粉 ￠(Layer1)ゝ h → 質量[g]・体積[mm³]   降りて戻らない
#   07.txt:80  料理流 ￠(Layer3)                           Layer2→Layer3
#   07.txt:82  料理流 ￠(Layer1) ゝ …                      降りて戻らない
#   04.txt:184 『●pop|n』￠(Layer1) … ￠(Layer3)            完全な往復(唯一の例)
#
# 04.txt:79 が挙げる害は「数値が位相層に居座って混線する」ことであり、
# 06.txt:155 の結果 質量[g] は Layer1 に留まるので混線しない。つまり往復則は
# 各式に相棒の ￠ を要求する規則ではなく、数値を位相層へ持ち帰らせない規則である。
# その違反形 ⤊(3.8) は check_operator_args が見ている(04.txt:16,198)。
#
# ￠ は視点移動子であって対象移動子ではない(04.txt:48)。対象は Layer3 に
# 居続けるので、視点だけが降りて戻る。
# ---------------------------------------------------------------

HOME_LAYER = "Layer3"   # 04.txt:79「Layer3が本体」


def check_oufuku(tree, path="式"):
    """￠ の移動を辿る。戻っていない降下を『注意』として報告する。

    違反ではなく注意である——原典にも片道の例が3件ある(上の注記)。
    数値が位相層に居座る違反のほうは check_operator_args が見る。
    """
    moves = []

    def collect(n):
        if not isinstance(n, tuple):
            return
        if n[0] == "作用" and n[2] == "￠":
            arg = n[3][0] if len(n) > 3 and n[3] else None
            moves.append(arg)
            collect(n[1])
            return
        for c in n:
            if isinstance(c, tuple):
                collect(c)
            elif isinstance(c, list):
                for e in c:
                    if isinstance(e, tuple):
                        collect(e)

    collect(tree)
    if not moves:
        return []
    # 本体層へ行くだけの ￠ は降下ではない(07.txt:80 の展開)
    if all(m == HOME_LAYER for m in moves):
        return []
    if moves[-1] != HOME_LAYER:
        return [f"{path}: ￠ の移動が {' → '.join(str(m) for m in moves)}"
                f" で、本体層 {HOME_LAYER} へ戻っていない(注意)。"
                f"往復則は ￠ で降りたら ￠ で戻ることを求める(04.txt:79)。"
                f"ただし原典も片道で書く場合がある——数値を位相層へ持ち帰らなければ"
                f"混線しないため。持ち帰りの違反は check_operator_args が見る"]
    return []
