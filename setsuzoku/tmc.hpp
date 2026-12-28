// C++TMC 最小版
#pragma once
#include <cwctype>
#include <fstream>
#include <locale>
#include <map>
#include <iomanip>
#include <sstream>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <set>
#include <string>
#include <variant>
#include <vector>
namespace tmc {
using S = std::string;
inline S su(double v) { std::ostringstream q; q << std::setprecision(15) << v; return q.str(); }
// 名前がすべて英数字か。tmc.py の isalnum、tmc.rs の is_alphanumeric に合わせ、ASCII の外の字も数える(′ は英数字でない)
inline bool eisuuji(const S& s) {
    static const std::locale loc("C.UTF-8");
    for (size_t i = 0; i < s.size();) {
        unsigned char c = s[i]; int m = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4;
        wchar_t w = m == 1 ? c : c & (0x7F >> m);
        for (int j = 1; j < m; ++j) w = (w << 6) | (s.at(i + j) & 0x3F);
        if (!std::isalnum(w, loc) && !(w >= 0x2080 && w <= 0x2089)) return false;   // ₀〜₉ は他の二言語と検査器が名前の字として読む
        i += m;
    }
    return !s.empty();
}
struct Michaku { S na; explicit operator bool() const = delete; };   // 《◫na》。真偽として読むとコンパイルが通らない
struct Todoita { S id, shubetsu, siki; std::map<S, double> atai{}; explicit operator bool() const = delete; };
struct Mado {};
using Uke = std::variant<Todoita, Michaku, Mado>;
struct Hikae { S id; explicit operator bool() const = delete; };     // 出した控え。成否は持たない
template <class T> using Matsu = std::variant<Michaku, T>;           // 待っているもの

inline std::optional<std::pair<S, S>> okuri(const S& s) {
    if (s.rfind("●", 0)) return {};
    auto a = s.find("_{"), b = s.find("}", a), y = s.find("→", a), k = s.find("(");
    if (a == S::npos || b == S::npos || y == S::npos || y > b || k < a) return {};
    return std::pair{s.substr(a + 2, y - a - 2), s.substr(y + S("→").size(), b - y - S("→").size())};
}
// 受領として帳簿に書く式(接続仕様 §4 の表)。環境判定は届いた式そのもの ●環境判定(番号, 機構エラー)
inline S uketori(const Todoita& t) {
    if (t.shubetsu == "重複") return "●重複受領(" + t.id + ")";
    if (t.shubetsu == "宛先違い") return "●宛先違いの受領(" + t.id + ")";
    return t.siki;
}
class Shutai {
    S na, keiro, kami; std::vector<S> gyo; int n = 0, k = 0; std::set<S> mita; std::vector<Todoita> tame; S tau; std::vector<S> hyou; std::map<S, double> atai; std::map<S, S> tani; std::set<S> jisho;
    S fu() const { return eisuuji(na) ? na : "{" + na + "}"; }
    S tfu() const { return eisuuji(na) ? na : "D"; }   // 断面のラベルと控えの番号の接頭(tmc.py と同じ。A′ は D)
    static std::vector<S> kiru(const S& l) {
        std::vector<S> r{""}; for (char c : l) if (c == '\t') r.push_back(""); else r.back() += c; return r;
    }
    Uke yomu() {
        S l; if (!std::getline(std::cin, l)) std::exit(0);
        auto c = kiru(l);
        if (c[0] == "▷") return Mado{};
        if (c[0] == "◫") return Michaku{c.at(1)};
        Todoita t{c.at(1), c.at(2), c.at(3)};
        if (c[0] == "@" && t.shubetsu == "観測" && c.size() > 4) {
            std::istringstream q(c[4]); S w;
            while (q >> w) {
                auto e = w.find('='), p = w.find(':', e);
                double v = std::stod(w.substr(e + 1, p == S::npos ? p : p - e - 1));
                atai[w.substr(0, e)] = v;
                tani[w.substr(0, e)] = (p == S::npos ? "-" : w.substr(p + 1));
                hyou.push_back("値\t" + tau + "\t" + w.substr(0, e) + "\t" + su(v) + "\t" +
                               (p == S::npos ? "-" : w.substr(p + 1)) + "\t" + keiro);
            }
        }
        if (c.size() > 4) { std::istringstream q(c[4]); S w;
            while (q >> w) { auto e = w.find('='), p = w.find(':', e);
                             t.atai[w.substr(0, e)] = std::stod(w.substr(e + 1, p == S::npos ? p : p - e - 1)); } }
        if (t.id != "-" && !mita.insert(t.id).second) t.shubetsu = "重複";
        else if (auto o = okuri(t.siki); t.shubetsu == "報告" && o && o->second != na) t.shubetsu = "宛先違い";
        return t;
    }
public:
    Shutai(S a, S r, S p) : na(a), keiro(r), kami(p) {}
    S danmen() { S t = "τ" + tfu() + std::to_string(++k); gyo.push_back(""); gyo.push_back("(" + na + ", " + keiro + ", " + t + "):"); tau = t; atai.clear(); tani.clear(); return t; }
    // ￠(Layer1) へ降りて比べ、成り立った式を記録票に残す。帳簿へ持ち帰るのは真偽だけ
    bool kurabe(const S& a, const S& en, const S& b) {
        double x = atai.at(a), y = atai.at(b);
        bool r = en == "<" ? x < y : en == ">" ? x > y : en == "<=" ? x <= y : x >= y;
        S g = en == "<" ? ">=" : en == ">" ? "<=" : en == "<=" ? ">" : "<";
        hyou.push_back("比\t" + tau + "\t" + su(x) + (r ? en : g) + su(y) + "\t" + a + "," + b); return r;
    }
    void keiro_kaeru(const S& r) { keiro = r; }   // 成立を観測してからでないと、検査器(R11)が弾く
    void kaku(const S& s) { gyo.push_back("  " + s); }
    Hikae dasu(const S& ate, const S& s, const S& ato = "") {
        S i = tfu() + std::to_string(++n);
        kaku(S("①") + (s.rfind("【", 0) == 0 ? "" : " ") + s + ato);
        std::cout << "①\t" << i << "\t" << ate << "\t" << s << std::endl; return {i};
    }
    // 項を ￠(Layer1) へ降ろし、ゝ で量へ訳す。可否は記号ではなく、対応の有無が決める
    // 06.txt:204 / 04.txt:210 / doc2:368 ゝ の空復帰 ── A ゝ B ⇒ 《◫B》
    Matsu<double> yakusu(const S& kou, const S& saki, const S& ryou) {
        S na = kou;
        for (auto p : {"●", "○", "◫", "⊘"}) if (na.rfind(p, 0) == 0) na = na.substr(S(p).size());
        S k = atai.count(na + "." + ryou) ? na + "." + ryou : atai.count(ryou) ? ryou : "";
        if (k.empty()) { kaku(kou + " ￠(Layer1) ゝ " + saki + " ⇒ 《◫" + saki + "》_" + fu()); return Michaku{saki}; }
        kaku(kou + " ￠(Layer1) ゝ " + saki + " → " + ryou + "[" + tani.at(k) + "]");   // 持ち帰るのは単位まで
        return atai.at(k);
    }
    // Layer2 の辞書を読む。辞書に無い流れの名前は、帳簿へ書く前に弾く(07.txt:52)
    void jisho_yomu(const S& michi) {
        std::ifstream f(michi); S l;
        while (std::getline(f, l)) {
            l = l.substr(0, l.find('#'));
            auto a = l.find("〙"); if (a == S::npos) continue;
            auto b = l.find("=:", a); if (b == S::npos) continue;
            S n = l.substr(b + 2);
            n.erase(0, n.find_first_not_of(" \t")); n.erase(n.find_last_not_of(" \t\r") + 1);
            jisho.insert(n);
        }
    }
    S nagare(const S& na) {
        if (!jisho.empty() && !jisho.count(na)) throw std::runtime_error("流れ " + na + " は辞書に無い。宣言していない名前は使えない");
        return na;
    }
    Uke matsu() { std::cout << "待つ" << std::endl; return yomu(); }
    Uke miru() { std::cout << "見る\t" << keiro << std::endl; return yomu(); }
    // 挙げた式がそろうか、作業窓が終わるまで待つ。そろわなかったものは Michaku のまま返す
    std::vector<Matsu<Todoita>> atsumeru(const std::vector<S>& atama) {
        auto sagasu = [&](const S& h) { size_t i = 0; while (i < tame.size() && !(tame[i].shubetsu == "報告" && tame[i].siki.rfind(h, 0) == 0)) ++i; return i; };
        auto zenbu = [&] { for (auto& h : atama) if (sagasu(h) == tame.size()) return false; return !atama.empty(); };
        while (!zenbu()) {
            auto u = matsu(); if (std::holds_alternative<Mado>(u)) break;
            if (auto* t = std::get_if<Todoita>(&u)) tame.push_back(*t);
        }
        std::vector<Matsu<Todoita>> r;
        for (auto& h : atama) {
            auto i = sagasu(h);
            if (i == tame.size()) r.push_back(Michaku{h}); else { r.push_back(tame[i]); tame.erase(tame.begin() + i); }
        }
        return r;
    }
    void owaru() {
        for (auto& x : tame) { danmen(); kaku("③ 『" + uketori(x) + "』_" + fu()); }
        if (gyo.empty()) gyo = {"", "(" + na + ", " + keiro + ", τ" + tfu() + "0):"};
        std::ofstream f(kami); for (auto& g : gyo) f << g << "\n"; f.close();
        std::ofstream h(kami + ".l1"); for (auto& x : hyou) h << x << "\n"; h.close(); std::cout << "終" << std::endl; }
};
}
