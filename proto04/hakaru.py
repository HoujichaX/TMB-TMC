# -*- coding: utf-8 -*-
"""架空の帳簿を断面の数を変えて作り、解析と検査の時間を測る(rounds/09.md)。
使い方: python3 proto04/hakaru.py 100 1000 4000   値も銘柄も架空。乱数の種は固定。"""
import os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T, program as G

def tsukuru(n):
    """kabu.tmb と同じ形を n 断面ぶん。(帳簿の文字列, 記録票の行) を返す。"""
    rnd, L, H, atai, mae = random.Random(9), [], [], 1000, None
    for k in range(1, n + 1):
        s = f"τA{k}"
        ima = atai + rnd.choice((-1, 1)) * rnd.randint(1, 50); ima = ima if ima != atai else ima + 1
        L += [f"(A, R1, {s}):", "  ③ 『●架空株』_A", "  ●架空株 ￠(Layer1)ゝ x → 値[JPY]"]
        H.append(f"値\t{s}\t架空株.値\t{ima}\t円\tR1")
        if k > 1:
            muki = "上昇" if ima > atai else "下降"
            L += [f"  ▽^{{(A,R1,{s})}}(●架空株|{s}, ●架空株|τA{k-1}) → 『●{muki}』_A",
                  f"  〔●{muki} ∎〕 ⇒ M_A(○{muki}|{s})"]
            if mae: L.append(f"  {mae} ≟ 〔●{muki} ∎〕")
            L.append(f"  M_A(○{muki}|{s}↺) ⇒ P(＊荒い)")
            w = rnd.randint(1, 9)
            mae = f"《●上昇[0.{w}] ●下降[0.{10-w}]》"
            L.append(f"  『●架空株|{s} ＋ M_A(○{muki}|{s})』 ⟹ {mae}")
            H += [f"値\t{s}\t架空株.前\t{atai}\t円\tR1",
                  f"比\t{s}\t{ima}{'>' if ima > atai else '<'}{atai}\t架空株.値,架空株.前"]
        atai = ima
    return "\n".join(L) + "\n", [("A", h) for h in H]

SHIKI = ("check_operator_args", "check_juxtaposition", "check_ninshiki", "check_hitsubushi")

def hakaru(n):
    src, hyou = tsukuru(n)
    out = {"断面": n}
    def toki(nm, f):
        t = time.perf_counter(); r = f(); out[nm] = time.perf_counter() - t; return r
    p = toki("解析", lambda: G.load(src))
    e = toki("帳簿検査", lambda: G.check(p))
    tg = toki("突合", lambda: G.totsugou(p))
    sh = toki("記録票照合", lambda: G.shoukai(p, hyou))
    ex = toki("式ごと", lambda: [x for l in p for c in SHIKI for x in getattr(T, c)(l["木"])])
    out.update(式=len(p), 記録票=len(hyou), 指摘=len(e) + len(tg) + len(sh) + len(ex))
    return out

if __name__ == "__main__":
    for n in map(int, sys.argv[1:] or ["100", "500", "1000", "2000"]):
        r = hakaru(n)
        print(" ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()), flush=True)
