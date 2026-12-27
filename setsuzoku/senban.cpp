// 旋盤(C++)。訳せる ○ と訳せない ○ を、同じ書き方で試す
#include "tmc.hpp"
using namespace tmc;
int main(int c, char** v) {
    Shutai a("A", "R1", v[1]);
    if (c > 2) a.jisho_yomu(v[2]);
    a.danmen();
    auto x = a.miru();
    if (auto* t = std::get_if<Todoita>(&x)) {
        a.kaku("③ 『" + t->siki + "』_A");
        a.kaku(a.nagare("切削流AB") + " ￠(Layer3)");            // 辞書の流れを展開して見る
    }
    a.danmen();
    auto y = a.miru();
    if (auto* t = std::get_if<Todoita>(&y)) {
        a.kaku("③ 『" + t->siki + "』_A");
        a.yakusu("○切粉", "h", "質量");                          // 物理実体
        a.yakusu("○切粉", "h", "体積");
    }
    a.danmen();
    auto z = a.miru();
    if (auto* t = std::get_if<Todoita>(&z)) {
        a.kaku("③ 『" + t->siki + "』_A");
        a.kaku("●稼働 → ○稼働 ; ●停止");
        a.yakusu("○停止", "h", "時刻");                          // 履歴上の位相
    }
    a.atsumeru({}); a.owaru();
}
