# -*- coding: utf-8 -*-
"""原典の式に対する TMB 文法の被覆率を測る。

原典の式は散文や表の中に埋め込まれているので、行単位では測れない。
各行から「解析できる最長の部分文字列」を貪欲に切り出し、
式の単位で数える。切り出せずに残った記号が、文法の穴にあたる。
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys, glob, re, collections
sys.path.insert(0, HERE + "/../lang")
import parse_tmb as T

SYM = set('●○◫⊘⤋⤊↻↺✧↭↯▷◁∎⊗￥＄⁂〆￠ゝ▽≟《》『』〔〕〘〙＊？⊚⊝҈∼⟼⟻⊙⊡✓★☒〒@')


def extract(line):
    """解析できる部分式を貪欲に切り出す。(式のリスト, 覆えなかった記号) を返す。"""
    found, covered = [], [False] * len(line)
    i = 0
    while i < len(line):
        if line[i] not in SYM and line[i] not in "①②③(（【［〘":
            i += 1; continue
        best = None
        for end in range(len(line), i, -1):
            t = line[i:end].rstrip()
            if len(t) < 2 or sum(1 for c in t if c in SYM) < 1:
                continue
            try:
                T.parse(t)
                best = t
                break
            except Exception:
                pass
        if best:
            found.append(best)
            for k in range(i, i + len(best)):
                covered[k] = True
            i += len(best)
        else:
            i += 1
    leftover = ''.join(c for k, c in enumerate(line) if c in SYM and not covered[k])
    return found, leftover


GROUPS = {
    "九分冊": HERE + "/../gensho/zip8txt/*.txt",
    "文書B/C": HERE + "/../gensho/docs3/*.txt",
}
LABEL = {"do": "doc", "01": "01", "02": "02"}


def run(pattern):
    exprs, leftovers, lines = [], [], 0
    per_vol = collections.Counter()
    for f in sorted(glob.glob(pattern)):
        vol = f.split('/')[-1].replace('.txt', '')[:4]
        for i, ln in enumerate(open(f, encoding='utf-8', errors='ignore'), 1):
            s = ln.strip()
            if not s or len(s) > 120: continue
            if sum(1 for c in s if c in SYM) < 1: continue
            if re.search(r'"""|#\s|return |def |print\(|self\.', s): continue
            lines += 1
            found, left = extract(s)
            for e in found:
                exprs.append((vol, i, e)); per_vol[vol] += 1
            if left:
                leftovers.append((vol, i, s, left))

    return exprs, leftovers, lines, per_vol


def main(top=10):
    for name, pat in GROUPS.items():
        exprs, leftovers, lines, per_vol = run(pat)
        sym_total = sum(len(l) for _, _, _, l in leftovers)
        print(f"=== {name} ===")
        print(f"  記号を含む行        {lines}行")
        print(f"  切り出せた式        {len(exprs)}個")
        print(f"  覆えなかった行      {len(leftovers)}行 (記号 {sym_total}個)")
        for v, n in sorted(per_vol.items()):
            print(f"    {v}  {n:3d}")
        if top:
            print(f"  -- 覆えなかった記号が多い行(上位{top}) --")
            for v, i, s, l in sorted(leftovers, key=lambda x: -len(x[3]))[:top]:
                print(f"    {v}:{i:4d} 残={l}")
                print(f"              {s[:68]}")
        print()


if __name__ == "__main__":
    main(top=int(sys.argv[1]) if len(sys.argv) > 1 else 10)
