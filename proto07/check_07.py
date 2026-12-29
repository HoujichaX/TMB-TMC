# -*- coding: utf-8 -*-
"""試作07(中継・取り付け・不在・集まり)。通ること、拾うこと、見ないことを確かめる。"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T, program as G

rd = lambda f: open(HERE + "/" + f, encoding="utf-8").read()
MUKI = rd("muki.tsv").split("\n")
def hyou_(name, *mes): return [(m, z) for m in mes for z in rd(f"{name}_{m}.l1").split("\n") if z]
SAKU = {"chuukei": ("D", "E"), "toritsuke": ("C", "E"), "fuzai": (), "atsumari": ("M",)}
SRC = {n: rd(n + ".tmb") for n in SAKU}
HYOU = {n: hyou_(n, *m) for n, m in SAKU.items()}
SHIKI = ("check_operator_args", "check_juxtaposition", "check_ninshiki", "check_hitsubushi")

def kekka(n, src=None, hyou=None):
    """(違反の規則, 突合の (種類, 名前), 照合の種類, 通らない式ごとの検査)"""
    p = G.load(SRC[n] if src is None else src)
    h = HYOU[n] if hyou is None else hyou
    return ({x[0] for x in G.check(p)}, {x[:2] for x in G.totsugou(p)},
            {x[0] for x in G.shoukai(p, h, MUKI)} if h else set(),
            {c for l in p for c in SHIKI if getattr(T, c)(l["木"])})

ok = ng = 0
def onaji(nm, got, want):
    global ok, ng
    ok, ng = ok + (got == want), ng + (got != want)
    if got != want: print("NG", nm, got)
def kae(n, a, b):
    assert a in SRC[n], (n, a)
    return SRC[n].replace(a, b, 1)
def nuku(n, a): return kae(n, a, "")

# 作例。突合に残るのは、帳簿を置かなかった X の分だけ
MOTO = {"chuukei": {("照合不能", "知らせ_{X→A}")}, "toritsuke": {("照合不能", "知らせ_{X→A}")}, "fuzai": set(), "atsumari": set()}
for n, t in MOTO.items():
    onaji(n + " は通る", kekka(n), (set(), t, set(), set()))
    r = subprocess.run([sys.executable, HERE + "/../lang/program.py", f"{HERE}/{n}.tmb"]
                       + [f"{m}={HERE}/{n}_{m}.l1" for m in SAKU[n]] + ([HERE + "/muki.tsv"] if SAKU[n] else []),
                       capture_output=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    onaji(n + " はコマンドでも終了コード 0", r.returncode, 0)

def ihan(n, src): return kekka(n, src)[0]
def tsui(n, src): return kekka(n, src)[1] - MOTO[n]
def shougou(n, src=None, hyou=None): return kekka(n, src, hyou)[2]

# ── 中継 ──
SA_B = "▽^{(B,R2,τ2)}(●知らせ_{A→B}(●知らせ_{X→A}(損失)), ●損失) → 《◫差》_B"
onaji("自分に無い痕跡との ▽ から、差を確定できない", ihan("chuukei", kae("chuukei", SA_B, SA_B.replace("《◫差》", "『●一致』"))), {"R9"})
UKETORI = "『●知らせ_{B→D}(●知らせ_{A→B}(●知らせ_{X→A}(損失)))』_D ⇒ 『●損失』_D"
def d_ni(gyou): return kae("chuukei", "  《●損失 ●損失なし》_D", "  " + gyou + "\n  《●損失 ●損失なし》_D")
onaji("知らせから中身へ進むと、契約が止める", ihan("chuukei", d_ni(UKETORI)), {"R4"})
KEIYAKU = "  ●知らせ_{B→D} ↛ 損失\n"
onaji("その契約の行が無ければ、同じ式が黙って通る(穴)", ihan("chuukei", d_ni(UKETORI).replace(KEIYAKU, "")), set())
onaji("③ に中身を直接書けば通る(穴)", ihan("chuukei", d_ni("③ 『●損失』_D")), set())
onaji("他主体の判断は自分の帳簿に書けない", ihan("chuukei", d_ni("●判断_B(引き出す ∣ ◫理由, τ3)")), {"R5", "R9"})
onaji("未確定な命題を値にできない", ihan("chuukei", d_ni("《◫[損失≡事実]》 = 0")) >= {"R2"}, True)
# 途中で中身や包みを変えて受け取ると、全部の帳簿があれば突合に出る
onaji("受け取った字面が送った字面と違うと出る",
      {k for k, _ in tsui("chuukei", kae("chuukei", "③ 『●知らせ_{A→B}(●知らせ_{X→A}(損失))』_B", "③ 『●知らせ_{A→B}(損失)』_B"))},
      {"発行記録なし", "受領記録なし"})
OKURI = "●知らせ_{B→D}(●知らせ_{A→B}(●知らせ_{X→A}(損失)))"
onaji("中継者が内側を変えて送り直すと、区間ごとの字面は合うので通る(穴)",
      (SRC["chuukei"].count(OKURI) >= 2, kekka("chuukei", SRC["chuukei"].replace(OKURI, OKURI.replace("(損失)", "(倒産)")))),
      (True, (set(), MOTO["chuukei"], set(), set())))
# 段数。知らせの包みの深さと記録票の値が合うことは、この試験で見る。検査器は見ない
def dansuu(src, sate, nm):
    """src の中で、sate が受け取った nm の知らせの包みの段数。"""
    for l in G.load(src):
        w = l["枠"]
        if w and w["主体"] == sate:
            s = l["文"]
            i = s.find("●" + nm)
            if i >= 0 and s.startswith("③"):
                d = k = 0
                for c in s[i:]:
                    d += c == "("; d -= c == ")"
                    k = max(k, d)
                    if d == 0 and k: break
                return k
for me, h in (("D", "chuukei_D.l1"), ("E", "chuukei_E.l1")):
    for z in rd(h).split("\n"):
        c = z.split("\t")
        if c[0] == "値":
            nm = c[2].split(".")[0]
            onaji("段数の記録と包みが合う " + nm, dansuu(SRC["chuukei"], me, nm), int(c[3]))
def d_hyou(a, b):
    assert any(a in z for _, z in HYOU["chuukei"])
    return [(m, z.replace(a, b) if m == "D" else z) for m, z in HYOU["chuukei"]]
onaji("段数の大小の書き違いは出る", shougou("chuukei", hyou=d_hyou("3>1", "3<1")), {"計算が成り立たない"})
onaji("段数を偽っても、比 が合えば通る(穴)",
      shougou("chuukei", hyou=[(m, z.replace("\t3\t段", "\t1\t段").replace("3>1", "1=1")) for m, z in HYOU["chuukei"]]), set())
onaji("段の多い側を採っても通る(どちらを採るかは主体の方針)", ihan("chuukei", kae("chuukei", "銀行の側を仮に採る", "噂の側を仮に採る")), set())
onaji("混ぜた重みを書いても通る(穴)", ihan("chuukei", kae("chuukei", "《●損失 ●損失なし》_E", "《●損失[0.5] ●損失なし[0.5]》_E")), set())

# ── 取り付け ──
def c_ni(gyou): return kae("toritsuke", "  《◫理由》_B\n", "  " + gyou + "\n  《◫理由》_B\n")
onaji("行列を見ただけでは、他人の判断は書けない", ihan("toritsuke", c_ni("●判断_A(引き出す ∣ ◫噂, τ1)")), {"R5", "R9"})
onaji("行列から損失は確定できない(契約)", ihan("toritsuke", c_ni("『●行列』_B ⇒ 『●損失』_B")), {"R4"})
onaji("行列から支払停止は確定できない(契約)", ihan("toritsuke", c_ni("『●行列』_B ⇒ ●支払停止")), {"R4"})
onaji("契約に無い理由は黙って立つ(穴)", ihan("toritsuke", c_ni("『●行列』_B ⇒ 『●不正』_B")), set())
onaji("引き出しを受け取っていないと出る",
      {k for k, _ in tsui("toritsuke", kae("toritsuke", "●引き出し_{B→C} ", ""))}, {"受領記録なし"})
onaji("出していない引き出しを受けたと出る",
      {k for k, _ in tsui("toritsuke", nuku("toritsuke", "  ① ●引き出し_{D→C}\n"))}, {"発行記録なし"})
onaji("金額を引数で帳簿に書くと出る", ihan("toritsuke", c_ni("③ 『●現金(100) ●行列』_B")) >= {"R13"}, True)
onaji("角括弧の金額は重みと読まれて通る(穴)", ihan("toritsuke", c_ni("③ 『●現金[100] ●行列』_B")), set())
onaji("人数の向きの語が逆だと出る", shougou("toritsuke", kae("toritsuke", "『●増加』_E", "『●減少』_E")), {"向きが逆"})
onaji("払戻の 比 を書き違えると出る",
      shougou("toritsuke", hyou=[(m, z.replace("120>100", "120<100")) for m, z in HYOU["toritsuke"]]), {"計算が成り立たない"})
onaji("他人の帳簿の原因を言い切っても通る(因果は見ない。穴)",
      ihan("toritsuke", kae("toritsuke", "《◫[原因(支払停止)≡引き出し]》", "『●知らせ_{C→O}(払戻請求が現金を超えた)』_O ⇒ 『●引き出しが原因』_O")), set())

# ── 不在 ──
TEISHI = "  《◫知らせ_{取引所→A}(再開)》_A\n"
def t_ni(gyou): return kae("fuzai", TEISHI, TEISHI + "  " + gyou + "\n")
onaji("停止から ⊘買い手 は確定できない", ihan("fuzai", t_ni("『●停止(取引)』_A ⇒ ⊘買い手")) >= {"R4"}, True)
onaji("《◫買い手》 は 0 ではない", ihan("fuzai", t_ni("《◫買い手》 = 0")) >= {"R2"}, True)
onaji("未確定から「買い手なし」を確定できない", ihan("fuzai", t_ni("《◫買い手》_A ⇒ 『●買い手なし』_A")), {"R2"})
onaji("取引所が再開を出していなければ、待ちが突合に出る",
      {k for k, _ in tsui("fuzai", nuku("fuzai", "  ① ●知らせ_{取引所→A}(再開)\n").replace("  ③ 『●知らせ_{取引所→A}(再開)』_A\n", ""))},
      {"発行記録なし"})
onaji("停止中に 《◫買い手》 と書いても通る(軟い・硬いは見ない。穴)", ihan("fuzai", t_ni("《◫買い手》_A")), set())
onaji("停止中に売り注文を出しても、自分の帳簿では通る(穴)", ihan("fuzai", t_ni("① ●注文_{A→取引所}(停止中の売り)")), set())
onaji("その注文は、取引所に受領が無いと出る", {k for k, _ in tsui("fuzai", t_ni("① ●注文_{A→取引所}(停止中の売り)"))}, {"受領記録なし"})
onaji("《⊘買い手》 は黙って通る(穴)", ihan("fuzai", t_ni("《⊘買い手》_A")), set())
onaji("③ に ⊘買い手 を直接書くと通る(穴)", ihan("fuzai", t_ni("③ 『⊘買い手』_A")), set())
onaji("主体で相対化した ⊘ は、確定として書くと根拠が要る", ihan("fuzai", t_ni("〘F_A〙⊘買い手")), {"R9"})

# ── 集まり ──
def m_ni(gyou): return kae("atsumari", "  《◫買い手》_M", "  " + gyou + "\n  《◫買い手》_M")
onaji("値だけを見る M は、人の判断を書けない", ihan("atsumari", m_ni("●判断_D(買う ∣ ◫理由, 冬)")), {"R5", "R9"})
onaji("M は人の認識を書けない", ihan("atsumari", m_ni("《◫他の買い手》_D")), {"R5"})
onaji("出していない儲け話を受けたと出る",
      {k for k, _ in tsui("atsumari", nuku("atsumari", "  ① ●知らせ_{B→D}(儲かった)\n"))}, {"発行記録なし"})
onaji("出来高の向きの語が逆だと出る", shougou("atsumari", kae("atsumari", "『●減少』_M", "『●増加』_M")), {"向きが逆"})
onaji("M が群れの気持ちを ③ に書いても通る(穴)", ihan("atsumari", m_ni("③ 『●熱狂』_M")), set())

print(f"試作07: OK {ok} / NG {ng}")
sys.exit(bool(ng))
