// 03-C〜H の役(C++)。使い方: 場面 役 帳簿の書き先。中身は ba.py と対になる
#include "tmc.hpp"
using namespace tmc;
template <class V> static const Todoita* kita(const V& x) { return std::get_if<Todoita>(&x); }
static bool fukumu(const S& s, const char* p) { return s.find(p) != S::npos; }
template <class V> static S matome(const V& v) { S r; for (auto& e : v) if (auto* m = kita(e)) r += (r.empty() ? "" : " ") + m->siki; return r; }

// ── C 評価の相違 ──
static void C_A(Shutai& a) {
    a.danmen(); auto x0 = a.miru(); auto* x = kita(x0); if (!x) return;
    a.kaku("③ 『" + x->siki + "』_A"); a.kaku("●目的_A(正常稼働)");
    a.dasu("B", "●照会_{A→B}(稼働継続の可否)"); a.dasu("C", "●照会_{A→C}(稼働継続の可否)");
    auto r = a.atsumeru({"●report_{B→A}", "●report_{C→A}"}); S t = a.danmen();
    auto* rb = kita(r[0]); auto* rc = kita(r[1]);
    if (!(rb && rc)) { a.kaku("《◫稼働継続の可否》_A"); a.kaku("《◫稼働継続の可否》_A ⇒ ●判断_A(中断 ∣ ◫稼働継続の可否, " + t + ")"); return; }
    a.kaku("③ 『" + rb->siki + " " + rc->siki + "』_A");
    auto naka = [](const S& s) { auto p = s.find("(") + 1; auto q = s.find(" ∣ ", p); return s.substr(p, q == S::npos ? q : q - p); };
    bool onaji = naka(rb->siki) == naka(rc->siki);                      // 中身の字面が同じか。意味の一致ではない
    a.kaku("▽^{(A,R1," + t + ")}(○report_{B→A}, ○report_{C→A}) → 『●" + (onaji ? "評価の一致" : "評価差") + "』_A");
    if (onaji) { a.kaku("『●評価の一致』_A ⇒ ●判断_A(稼働維持 ∣ ◫, " + t + ")"); return; }
    a.kaku("《◫差の理由》_A"); a.kaku("《◫差の理由》_A ⇒ ●判断_A(中断 ∣ ◫差の理由, " + t + ")");
    a.dasu("C", "●照会_{A→C}(観測した項目)");
    auto q = a.atsumeru({"●report_{C→A}(●締結値"}); t = a.danmen(); auto* c = kita(q[0]);
    if (!c) { a.kaku("《◫差の理由》_A"); return; }
    a.kaku("③ 『" + c->siki + "』_A");
    a.kaku("『●評価差 " + c->siki + "』_A ⟹ 《●経路の差[0.7] ●基準の差[0.3]》_A");
    a.kaku("〔●評価差 ∎〕 ⇒ M_A(○評価差)");
}
static const char* YOI = "《●継続可[0.8] ●継続不可[0.2]》";
static const char* WARUI = "《●継続不可[0.8] ●継続可[0.2]》";
static void C_mi(Shutai& s, const S& na, const S& keiro, const S& toi, const S& nm, const S& kijun, const S& en, const S& takai, const S& hikui) {
    auto r = s.atsumeru({"●照会_{A→" + na + "}(" + toi}); auto* x = kita(r[0]); if (!x) return;
    S t = s.danmen(); s.kaku("③ 『" + x->siki + "』_" + na); auto y0 = s.miru(); auto* y = kita(y0);
    if (!y || !y->atai.count(nm)) {
        s.kaku("《◫" + toi + "》_" + na); s.dasu("A", "●report_{" + na + "→A}(《◫" + toi + "》 ∣ " + toi + ", " + keiro + ", " + t + ")"); return;
    }
    s.kaku("③ 『" + y->siki + "』_" + na);
    S mi = s.kurabe(nm, en, kijun) ? takai : hikui;
    s.kaku("『●" + nm + "』_" + na + " ⟹ " + mi + "_" + na);
    s.dasu("A", "●report_{" + na + "→A}(" + mi + " ∣ " + toi + ", " + keiro + ", " + t + ")");
}
static void C_B(Shutai& b) { C_mi(b, "B", "R2", "稼働継続の可否", "振動値", "閾値", ">", WARUI, YOI); }
static void C_C(Shutai& c) {
    C_mi(c, "C", "R3", "稼働継続の可否", "締結値", "下限", "<", WARUI, YOI);
    auto r = c.atsumeru({"●照会_{A→C}(観測した項目"}); auto* x = kita(r[0]); if (!x) return;
    S t = c.danmen(); c.kaku("③ 『" + x->siki + "』_C"); c.dasu("A", "●report_{C→A}(●締結値 ∣ 観測した項目, R3, " + t + ")");
}

// ── D 目的の競合 ──
static void D_A(Shutai& a) {
    a.danmen(); auto x0 = a.miru(); auto* x = kita(x0); if (!x) return;
    a.kaku("③ 『" + x->siki + "』_A"); a.kaku("●目的_A(正常稼働)");
    auto r1 = a.atsumeru({"●受諾_{C→A}"}); auto* u = kita(r1[0]);
    if (u) { a.danmen(); a.kaku("③ 『" + u->siki + "』_A"); a.kaku("『" + u->siki + "』_A ⇒ ●〒_{A,C}"); }
    auto r2 = a.atsumeru({"●停止要求_{C→A}"}); S t = a.danmen(); auto* y = kita(r2[0]);
    if (!y) { a.kaku("《◫安全性》_A"); return; }
    S mi = "『" + y->siki + "』_A";
    a.kaku("③ " + mi); a.kaku(mi + " ⟹ 《●競合(●目的_A, 停止要求)[0.8]》_A");
    if (u) a.kaku(mi + " + ○〒_{A,C} ↺ ⇒ 『●受諾候補』_A");
    a.kaku("●判断_A(稼働維持 ∣ ◫安全性, " + t + ") ; ●判断_A(停止 ∣ ◫安全性, " + t + ")");
    a.kaku("●判断_A(減速 ∣ ◫安全性, " + t + ")");                      // 競合は残したまま、第三の道を選ぶ
    a.dasu("世界", "【減速せよ】", " → 《◫減速》_A"); a.dasu("C", "●回答_{A→C}(減速 ∣ 停止はしない)");
    a.danmen(); auto z0 = a.miru(); auto* z = kita(z0);
    a.kaku(z ? "③ 『" + z->siki + "』_A" : S("《◫減速》_A"));
    a.kaku(u ? "●〒_{A,C} ; 《●競合(●目的_A, 停止要求)[0.5]》_A" : "《●競合(●目的_A, 停止要求)[0.5]》_A");
    a.kaku("〔●判断_A ∎〕 ⇒ M_A(○判断_A)");
}
static void D_C(Shutai& c) {
    c.dasu("A", "●受諾_{C→A}(安全評価)");
    S t = c.danmen(); auto x0 = c.miru(); auto* x = kita(x0);
    if (!x) { c.kaku("《◫締結値》_C"); return; }
    c.kaku("③ 『" + x->siki + "』_C"); c.kaku("●目的_C(安全維持)");
    c.kaku("『●締結値』_C ⟹ 《●影響(●稼働, ●機械, ●目的_C, 締結値が許容範囲内, 阻害)》_C");
    c.kaku("『●締結値』_C ⇒ ●判断_C(停止を求める ∣ ◫安全性, " + t + ")");
    c.dasu("A", "●停止要求_{C→A}(機械 ∣ ●目的_C(安全維持))");
    auto r = c.atsumeru({"●回答_{A→C}"}); t = c.danmen(); auto* y = kita(r[0]);
    if (!y) { c.kaku("《◫回答_{A→C}》_C ⇒ ●判断_C(監視を続ける ∣ ◫回答_{A→C}, " + t + ")"); return; }
    c.kaku("③ 『" + y->siki + "』_C"); c.kaku("『" + y->siki + "』_C ⟹ 《●競合(●目的_C, 稼働)[0.6]》_C");
    c.kaku("●判断_C(監視を続ける ∣ ◫安全性, " + t + ")");               // Aに同意しなくてよい
}

// ── E 観測経路の変更 ──
static void E_A(Shutai& a) {
    a.danmen(); a.kaku("〘 振動 → 変換 → 伝送 → 受領 〙 =: Rs");
    auto x0 = a.miru(); auto* x = kita(x0);
    if (!x || !fukumu(x->siki, "●Rs")) { a.kaku("《◫Rs》_A"); return; }
    a.kaku("③ 『●Rs』_A"); a.keiro_kaeru("Rs");
    a.danmen(); auto y0 = a.miru(); if (auto* y = kita(y0)) a.kaku("③ 『" + y->siki + "』_A");
    S t = a.danmen(); auto z0 = a.miru();
    if (auto* z = kita(z0)) { a.kaku("③ 『" + z->siki + "』_A"); a.kaku("〔●振動値 ∎〕 ⇒ M_A(○振動値)"); return; }
    a.kaku("《◫振動値′》_A"); a.kaku("《◫Rs》_A");                     // 故障か切断かは言えない
    a.kaku("《◫振動値′ ◫Rs》_A ⇒ ●判断_A(別経路 ∣ ◫振動値′, ◫Rs, " + t + ")");
    a.keiro_kaeru("R1"); a.danmen(); a.kaku("〘 電流 → 推定 → 受領 〙 =: Rt");
    a.dasu("世界", "【Rtを構成せよ】", " → 《◫Rt》_A");
    a.danmen(); auto w0 = a.miru(); auto* w = kita(w0);
    if (!(w && fukumu(w->siki, "●Rt"))) { a.kaku("《◫Rt》_A"); return; }  // 要求しただけでは成立しない
    a.kaku("③ 『●Rt』_A"); a.keiro_kaeru("Rt");
    t = a.danmen(); auto v0 = a.miru(); auto* v = kita(v0);
    if (!v) { a.kaku("《◫振動推定》_A"); return; }
    a.kaku("③ 『" + v->siki + "』_A"); a.kaku("《◫[振動値≡振動推定]》");   // 経路が違えば、同じものかは未確認
    a.kaku("『●振動推定』_A ⟹ 《●振動値′[0.6]》_A");
    a.kaku("《◫振動値′》_A + 『●振動推定』_A ⇒ ●判断_A(監視を続ける ∣ ◫振動値′, " + t + ")");
    a.kaku("〔●振動推定 ∎〕 ⇒ M_A(○振動推定)");
}

// ── F 停止を判断しても機械が動く ──
static void F_A(Shutai& a) {
    S t = a.danmen(); auto x0 = a.miru(); auto* x = kita(x0);
    if (!x) { a.kaku("《◫稼働》_A"); return; }
    a.kaku("③ 『" + x->siki + "』_A");
    if (!fukumu(x->siki, "●超過")) { a.kaku("『●稼働』_A ⇒ ●判断_A(稼働維持 ∣ ◫, " + t + ")"); return; }
    S handan = "判断_A(停止 ∣ ◫原因, " + t + ")";                       // 先頭の ● か ○ は使う側で添える
    a.kaku("『●超過』_A ⇒ ●" + handan); a.dasu("世界", "【停止せよ】", " → 《◫停止》_A"); a.kaku("《●停止[0.9]》_A");
    for (int i = 0; i < 2; i++) {
        t = a.danmen(); auto y0 = a.miru(); auto* y = kita(y0);
        if (!y) { a.kaku("《◫停止》_A"); return; }
        a.kaku("③ 『" + y->siki + "』_A");
        if (y->siki == "●停止") {
            a.kaku("●稼働 → ○稼働 ; ●停止"); a.kaku("《◫停止しない理由》_A"); a.kaku("〔●停止 ∎〕 ⇒ M_A(○停止)"); return;
        }
        a.kaku("《●停止[0.9]》 ≟ 〔●稼働 ∎〕"); a.kaku("《◫停止しない理由》_A");
        if (i == 0) {
            a.kaku("『●稼働』_A + ○" + handan + " ↺ ⇒ ●判断_A(電源を切る ∣ ◫停止しない理由, " + t + ")");
            a.dasu("世界", "【電源を切れ】", " → 《◫停止》_A");
        }
    }
}

// ── G 主体の再生成 ──
static void G_A(Shutai& a) {
    S t = a.danmen(); auto x0 = a.miru(); auto* x = kita(x0);
    auto r = a.atsumeru({"●受諾_{B→A}"}); auto* u = kita(r[0]);
    if (x) a.kaku("③ 『" + x->siki + "』_A");
    if (u) { a.kaku("③ 『" + u->siki + "』_A"); a.kaku("『" + u->siki + "』_A ⇒ ●〒_{A,B}"); }
    if (x) a.kaku("『●稼働』_A ⇒ ●判断_A(追加観測 ∣ ◫原因, " + t + ")");
    a.dasu("A′", "●記録_{A→A′}(○〒_{A,B}, ○判断_A, ○稼働)");           // 渡すのは記録だけ
}
static void G_B(Shutai& b) {
    b.dasu("A", "●受諾_{B→A}(原因分析)");
    auto r = b.atsumeru({"●委託_{A′→B}"}); auto* x = kita(r[0]); if (!x) return;
    S t = b.danmen(); b.kaku("③ 『" + x->siki + "』_B");
    b.kaku("『" + x->siki + "』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫[A≡A′], " + t + ")");
    b.dasu("A′", "●受諾_{B→A′}(原因分析)");
}
static void G_D(Shutai& d) {                                             // A′
    auto r = d.atsumeru({"●記録_{A→A′}"}); auto* x = kita(r[0]); if (!x) return;
    d.danmen(); d.kaku("③ 『" + x->siki + "』_{A′}");
    d.kaku("《◫稼働′ ◫〒_{A′,B}》_{A′}"); d.kaku("《◫[A≡A′]》");          // 効力は継がない
    d.dasu("B", "●委託_{A′→B}(原因分析)");
    auto r2 = d.atsumeru({"●受諾_{B→A′}"}); S t = d.danmen(); auto y0 = d.miru();
    auto* u = kita(r2[0]); auto* y = kita(y0);
    S mi = matome(r2); if (y) mi += (mi.empty() ? "" : " ") + y->siki;
    if (!mi.empty()) d.kaku("③ 『" + mi + "』_{A′}");
    if (u) d.kaku("『" + u->siki + "』_{A′} ⇒ ●〒_{A′,B}");
    if (y) d.kaku("『" + y->siki + " " + x->siki + "』_{A′} ⇒ ●判断_{A′}(追加観測 ∣ ◫原因, " + t + ")");
}

// ── H 共同拘束の終了と、関係残響 ──
static void H_A(Shutai& a) {
    a.danmen(); a.dasu("B", "●委託_{A→B}(原因分析)");
    auto r1 = a.atsumeru({"●受諾_{B→A}"}); auto* u = kita(r1[0]); if (!u) return;
    a.danmen(); a.kaku("③ 『" + u->siki + "』_A"); a.kaku("『" + u->siki + "』_A ⇒ ●〒_{A,B}");
    a.dasu("B", "●終了提案_{A→B}(〒_{A,B})"); a.kaku("《◫終了受諾_{B→A}》_A");
    auto r2 = a.atsumeru({"●終了受諾_{B→A}"}); S t = a.danmen(); auto* y = kita(r2[0]);
    if (!y) { a.kaku("《◫終了受諾_{B→A}》_A"); a.kaku("●〒_{A,B}"); return; }   // 届くまで拘束は続く
    a.kaku("③ 『" + y->siki + "』_A"); a.kaku("『" + y->siki + "』_A ⇒ ○〒_{A,B}"); a.kaku("○〒_{A,B} ∎ ⇒ M_A(○〒_{A,B})");
    auto r3 = a.atsumeru({"●提案_{B→A}", "●提案_{X→A}"}); t = a.danmen();
    auto* b = kita(r3[0]); auto* x = kita(r3[1]);
    S mi = matome(r3); if (mi.empty()) return;
    a.kaku("③ 『" + mi + "』_A");
    if (b) a.kaku("『" + b->siki + "』_A + ○〒_{A,B} ↺ ⇒ 『●受諾候補』_A");   // 拘束は終わっても履歴は残る
    if (x) a.kaku("『" + x->siki + "』_A ⇒ 『●単なる提案』_A");
    if (b) a.kaku("『●受諾候補』_A + ○先行履歴_A ↺ ⇒ ●判断_A(辞退 ∣ ◫点検の目的, " + t + ")");
}
static void H_B(Shutai& b) {
    auto r1 = b.atsumeru({"●委託_{A→B}"}); auto* x = kita(r1[0]); if (!x) return;
    S t = b.danmen(); b.kaku("③ 『" + x->siki + "』_B");
    b.kaku("『" + x->siki + "』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫, " + t + ")");
    b.dasu("A", "●受諾_{B→A}(原因分析)"); b.kaku("『" + x->siki + "』_B + ○判断_B ↺ ⇒ ●〒_{A,B}");
    auto r2 = b.atsumeru({"●終了提案_{A→B}"}); t = b.danmen(); auto* y = kita(r2[0]); if (!y) return;
    b.kaku("③ 『" + y->siki + "』_B"); b.kaku("『" + y->siki + "』_B ⇒ ●判断_B(終了に同意 ∣ ◫, " + t + ")");
    b.dasu("A", "●終了受諾_{B→A}(〒_{A,B})"); b.kaku("『" + y->siki + "』_B + ○判断_B ↺ ⇒ ○〒_{A,B}");
    b.dasu("A", "●提案_{B→A}(点検)");
}
static void H_X(Shutai& x) { x.dasu("A", "●提案_{X→A}(点検)"); }

int main(int, char** v) {
    S ba = v[1], n = v[2];
    Shutai s(n, n == "B" ? "R2" : n == "C" ? "R3" : n == "X" ? "R9" : "R1", v[3]);
    const std::map<S, void (*)(Shutai&)> yaku{
        {"C A", C_A}, {"C B", C_B}, {"C C", C_C}, {"D A", D_A}, {"D C", D_C}, {"E A", E_A}, {"F A", F_A},
        {"G A", G_A}, {"G B", G_B}, {"G A′", G_D}, {"H A", H_A}, {"H B", H_B}, {"H X", H_X}};
    if (auto f = yaku.find(ba + " " + n); f != yaku.end()) f->second(s);
    s.atsumeru({}); s.owaru();
}
