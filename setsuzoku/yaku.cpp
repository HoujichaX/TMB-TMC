// 03-A の三つの役(C++)。使い方: 役 帳簿の書き先
#include "tmc.hpp"
using namespace tmc;
static bool h(const S& s, const char* p) { return s.rfind(p, 0) == 0; }
template <class V> static const Todoita* kita(const V& x) { return std::get_if<Todoita>(&x); }
static void yakuA(Shutai& a) {
    a.danmen(); a.kaku("〘 ●機械 → 検出 → 変換 → 伝送 → 受領 〙 =: R1");
    auto x0 = a.miru(); auto* x = kita(x0);
    if (!x) { a.kaku("《◫稼働 ◫振動値》_A"); return; }
    a.kaku("③ 『" + x->siki + "』_A"); bool cho = a.kurabe("振動値", ">", "閾値");
    a.kaku(S("▽^{(A,R1,τA1)}(●振動値, ●閾値) → 『●") + (cho ? "超過" : "範囲内") + "』_A");
    if (!cho) { a.kaku("『●範囲内』_A ⇒ ●判断_A(稼働維持 ∣ ◫, τA1)"); return; }
    for (auto s : {"P(●超過) → ＊異常", "《◫原因 ◫安全性》_A", "●問題_A(振動異常)", "●目的_A(正常稼働)", "●目標_A(復旧 ∣ 振動値が閾値未満)"}) a.kaku(s);
    a.danmen();
    a.dasu("B", "●委託_{A→B}(原因分析)"); a.dasu("C", "●委託_{A→C}(安全評価)");
    a.dasu("B", "[A,B]〒(●原因分析 ∣ 原因の報告まで, 観測値を共有, 復旧の可否は含まない, 《◫[ゝ_A(原因)≡ゝ_B(原因)]》)");
    a.dasu("C", "[A,C]〒(●安全評価 ∣ 安全条件の報告まで, 観測値を共有, 判断は各自, 《◫[ゝ_A(安全性)≡ゝ_C(安全性)]》)");
    a.kaku("《◫受諾_{B→A} ◫受諾_{C→A}》_A");

    auto u = a.atsumeru({"●受諾_{B→A}", "●受諾_{C→A}"}); a.danmen();
    const S K[] = {"B", "C"};
    auto matome = [](const auto& v) { S r; for (auto& e : v) if (auto* m = kita(e)) r += (r.empty() ? "" : " ") + m->siki; return r; };
    if (S m = matome(u); !m.empty()) a.kaku("③ 『" + m + "』_A");
    for (int i = 0; i < 2; i++) if (auto* m = kita(u[i])) a.kaku("『" + m->siki + "』_A ⇒ ●〒_{A," + K[i] + "}");
    for (int i = 0; i < 2; i++) if (kita(u[i])) a.kaku("●〒_{A," + K[i] + "} ∎ ⇒ M_A(○〒_{A," + K[i] + "})");
    for (int i = 0; i < 2; i++) if (!kita(u[i])) a.kaku("《◫受諾_{" + K[i] + "→A}》_A");
    auto rireki = [&](int i) { return kita(u[i]) ? " + ○〒_{A," + K[i] + "} ↺" : S(); };   // 受諾を受けていない拘束は根拠にしない

    auto r = a.atsumeru({"●report_{B→A}", "●report_{C→A}"}); S t = a.danmen(); auto* b = kita(r[0]);
    if (S m = matome(r); !m.empty()) a.kaku("③ 『" + m + "』_A");
    a.kaku(b ? "『" + b->siki + "』_A" + rireki(0) + " ⇒ 『●受諾候補』_A" : S("《◫report_{B→A}》_A"));
    a.kaku("《●影響(●稼働, ●機械, ●目的_A, 振動値が閾値未満, 阻害)》_A"); a.kaku("●影響評価_A(●影響 ∣ R1, 阻害)");
    if (b) a.kaku("『●受諾候補』_A ⟹ 《●復旧実行[0.4] ●追加観測[0.4] ●中断[0.2]》_A");
    a.kaku("《◫安全性》_A" + rireki(1) + " ⇒ ●判断_A(中断 ∣ ◫, " + t + ")"); a.kaku("●判断_A(追加観測 ∣ ◫, " + t + ")");
    a.dasu("世界", "【停止せよ】", " → 《◫中断》_A"); a.dasu("C", "●委託_{A→C}(停止状態で再評価)");

    a.danmen(); auto y0 = a.miru();
    if (auto* y = kita(y0)) { a.kaku("③ 『" + y->siki + "』_A"); a.kaku(y->siki == "●中断" ? "●稼働 → ○稼働 ; ●中断" : "《◫停止しない理由》_A"); }
    else a.kaku("《◫中断》_A");

    auto q = a.atsumeru({"●report_{C→A}"}); t = a.danmen(); auto* c = kita(q[0]);
    if (!c) { a.kaku("《◫report_{C→A}》_A + ▷作業窓の終わり ⇒ ●判断_A(中断維持 ∣ ◫安全性, " + t + ")"); return; }
    a.kaku("③ 『" + c->siki + "』_A");
    if (!h(c->siki, "●report_{C→A}(●安全条件の充足 ")) { a.kaku("『" + c->siki + "』_A" + rireki(1) + " ⇒ ●判断_A(中断維持 ∣ ◫復旧の時期, " + t + ")"); return; }
    a.kaku("『" + c->siki + "』_A" + rireki(1) + " ⇒ ●判断_A(復旧実行 ∣ ◫, " + t + ")");
    a.dasu("世界", "【復旧せよ】", " → 《◫復旧完了》_A"); a.kaku("《●復旧完了[0.8]》_A");

    t = a.danmen(); auto z0 = a.miru(); auto* z = kita(z0);
    if (z) a.kaku("③ 『" + z->siki + "』_A");
    if (z && h(z->siki, "●復旧完了")) {
        for (auto s : {"●中断 → ○中断 ; ●稼働′", "《●復旧完了[0.8]》 ≟ 〔●復旧完了 ∎〕", "〔●復旧完了 ∎〕 ⇒ M_A(○復旧完了)", "〔●判断_A ∎〕 ⇒ M_A(○判断_A)"}) a.kaku(s);
        return;
    }
    a.kaku(z ? "《●復旧完了[0.8]》 ≟ 〔" + z->siki + " ∎〕" : S("《◫復旧完了》_A"));
    a.kaku("《◫復旧しない理由》_A ⇒ ●判断_A(人間へ返却 ∣ ◫復旧しない理由, " + t + ")");
}
static void yakuB(Shutai& b) {
    auto r = b.atsumeru({"●委託_{A→B}"}); auto* x = kita(r[0]); if (!x) return;
    S t = b.danmen(); b.kaku("③ 『" + x->siki + "』_B"); b.kaku("●目的_B(原因特定)");
    b.kaku("『" + x->siki + "』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫, " + t + ")"); b.dasu("A", "●受諾_{B→A}(原因分析)");
    b.danmen(); auto y0 = b.miru(); auto* y = kita(y0);
    if (!y) { b.kaku("《◫波形 ◫原因》_B"); return; }
    S mi = "《●軸受摩耗[0.7] ●緩み[0.3]》";
    b.kaku("③ 『" + y->siki + "』_B"); b.kaku("『" + y->siki + "』_B ⟹ " + mi + "_B"); b.kaku("《◫原因》_B");
    b.dasu("A", "●report_{B→A}(" + mi + " ∣ R2)"); b.kaku("〔●判断_B ∎〕 ⇒ M_B(○判断_B)");
}
static void yakuC(Shutai& c) {
    auto r = c.atsumeru({"●委託_{A→C}(安全評価"}); auto* x = kita(r[0]); if (!x) return;
    S t = c.danmen(); c.kaku("③ 『" + x->siki + "』_C"); c.kaku("●目的_C(安全維持)");
    c.kaku("『" + x->siki + "』_C + ○先行履歴_C ↺ ⇒ ●判断_C(受諾 ∣ ◫, " + t + ")"); c.dasu("A", "●受諾_{C→A}(安全評価)");
    c.danmen(); auto y0 = c.miru(); if (auto* y = kita(y0)) c.kaku("③ 『" + y->siki + "』_C");
    c.kaku("《◫安全性》_C"); c.dasu("A", "●report_{C→A}(《◫安全性》 ∣ R3)");
    auto r2 = c.atsumeru({"●委託_{A→C}(停止状態"}); x = kita(r2[0]); if (!x) return;
    t = c.danmen(); auto z0 = c.miru(); auto* z = kita(z0);
    c.kaku("③ 『" + x->siki + (z ? " " + z->siki : S()) + "』_C");
    if (z && z->atai.count("締結値")) {
        S k = c.kurabe("許容範囲.下限", "<=", "締結値") && c.kurabe("締結値", "<=", "許容範囲.上限") ? "充足" : "不充足";
        c.kaku("▽^{(C,R3," + t + ")}(●締結値, ●許容範囲) → 『●安全条件の" + k + "』_C"); c.dasu("A", "●report_{C→A}(●安全条件の" + k + " ∣ R3)");
    } else { c.kaku("《◫安全性》_C"); c.dasu("A", "●report_{C→A}(《◫安全性》 ∣ R3)"); }
    c.kaku("〔●判断_C ∎〕 ⇒ M_C(○判断_C)");
}
int main(int, char** v) {
    S n = v[1]; Shutai s(n, n == "A" ? "R1" : n == "B" ? "R2" : "R3", v[2]);
    (n == "A" ? yakuA : n == "B" ? yakuB : yakuC)(s); s.atsumeru({}); s.owaru();
}
