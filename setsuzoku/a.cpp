// A 機械の制御。proto03/03b.tmb の A の帳簿と同じ進み方をする
#include "tmc.hpp"
using namespace tmc;
static bool hajimaru(const S& s, const char* h) { return s.rfind(h, 0) == 0; }
int main(int, char** v) {
    Shutai a("A", "R1", v[1]);
    Matsu<S> rB = Michaku{"report_{B→A}"}, rC = Michaku{"report_{C→A}"};
    bool musubi = false; int mado = 0; S handan;           // handan: 中断を判断した式。後から書き換えない
    a.danmen();
    auto x = a.miru();
    if (auto* t = std::get_if<Todoita>(&x)) a.kaku("③ 『" + t->siki + "』_A"); else a.kaku("《◫稼働》_A");
    a.kaku("●目的_A(正常稼働)");
    a.dasu("B", "●委託_{A→B}(原因分析)");
    a.dasu("C", "●委託_{A→C}(安全評価)");
    a.dasu("B", "[A,B]〒(●原因分析 ∣ 原因の報告まで, 観測値を共有, 復旧の可否は含まない, 《◫[ゝ_A(原因)≡ゝ_B(原因)]》)");

    // 止める要求を出し、止まったかは自分で見る。出したことからは何も決めない
    auto tomeru = [&] {
        a.dasu("世界", "【停止せよ】", " → 《◫中断》_A");
        a.kaku("〔●判断_A ∎〕 ⇒ M_A(○判断_A)");
        for (int i = 0; i < 2; i++) {
            S t = a.danmen(); auto y = a.miru();
            auto* k = std::get_if<Todoita>(&y);
            if (!k) { a.kaku("《◫中断》_A"); return; }
            a.kaku("③ 『" + k->siki + "』_A");
            if (k->siki == "●中断") {
                a.kaku("●稼働 → ○稼働 ; ●中断");
                a.kaku(std::holds_alternative<Michaku>(rB) ? "《◫原因 ◫report_{B→A}》_A" : "《◫原因》_A"); return;
            }
            a.kaku("《◫停止しない理由》_A");
            if (i == 0) {
                a.kaku("『" + k->siki + "』_A + ○" + handan.substr(S("●").size()) + " ↺ ⇒ ●判断_A(電源を切る ∣ ◫停止しない理由, " + t + ")");
                a.dasu("世界", "【電源を切れ】", " → 《◫中断》_A");
            }
        }
    };
    auto kimeru = [&](const S& moto, const S& joken, const S& t) {
        handan = "●判断_A(中断 ∣ " + joken + ", " + t + ")"; a.kaku(moto + " ⇒ " + handan); tomeru();
    };
    while (true) {
        auto u = a.matsu();
        if (std::holds_alternative<Mado>(u)) {
            if (!handan.empty()) break;
            S t = a.danmen(); ++mado;
            bool b = std::holds_alternative<Michaku>(rB);
            if (mado == 1 && b) {
                a.kaku("《◫report_{B→A}》_A + ▷作業窓の終わり ⇒ ●判断_A(再送要求 ∣ ◫, " + t + ")");
                a.dasu("B", "●再送要求_{A→B}(原因分析)"); a.kaku("《◫report_{B→A}》_A");
            } else if (b) kimeru("《◫report_{B→A} ◫安全性》_A + ▷作業窓の終わり", "◫report_{B→A}, ◫安全性", t);
            else kimeru("《◫安全性》_A + ▷作業窓の終わり", "◫安全性", t);
            continue;
        }
        auto* d = std::get_if<Todoita>(&u); if (!d) continue;
        const S& s = d->siki; S mi = "『" + s + "』_A"; S t = a.danmen();
        if (d->shubetsu == "重複") { a.kaku("③ 『●重複受領(" + d->id + ")』_A"); continue; }
        if (d->shubetsu == "宛先違い") { a.kaku("③ 『●宛先違いの受領(" + d->id + ")』_A"); continue; }
        a.kaku("③ " + mi);
        if (d->shubetsu == "環境判定") { a.kaku("《◫report_{B→A}》_A"); continue; }
        if (hajimaru(s, "●受諾_{B→A}")) {
            a.kaku(mi + " ⇒ ●〒_{A,B}"); a.kaku("●〒_{A,B} ∎ ⇒ M_A(○〒_{A,B})"); a.kaku("《◫report_{B→A}》_A"); musubi = true;
        } else if (hajimaru(s, "●report_{B→A}")) {
            rB = s;
            if (!handan.empty()) {
                a.kaku("○" + handan.substr(S("●").size()) + " + " + mi + " ↺ ⇒ ●事後検証_A"); a.kaku("〔●事後検証_A ∎〕 ⇒ M_A(○事後検証_A)");
            } else if (musubi) a.kaku(mi + " + ○〒_{A,B} ↺ ⇒ 『●受諾候補』_A");
        } else if (hajimaru(s, "●report_{C→A}")) {
            rC = s; bool b = std::holds_alternative<Michaku>(rB);
            // B と C の報告は問いが違うので、揃っていても差は取らない(試作03 §5)
            if (b) {
                a.kaku("▽^{(A,R1," + t + ")}(○report_{B→A}, ○report_{C→A}) → 《◫差》_A");
                a.kaku(S("《◫report_{B→A}》_A") + (musubi ? " + ○〒_{A,B} ↺" : "") + " ⇒ ●判断_A(待機 ∣ ◫, " + t + ")");
            } else a.kaku("《◫安全性》_A");
        }
    }
    a.owaru();
}
