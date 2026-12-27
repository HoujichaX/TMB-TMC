// 旋盤(Rust)。訳せる ○ と訳せない ○ を、同じ書き方で試す
mod tmc; use tmc::*;
fn main() {
    let v: Vec<String> = std::env::args().collect();
    let mut a = Shutai::new("A", "R1", &v[1]);
    if v.len() > 2 { a.jisho_yomu(&v[2]) }
    a.danmen();
    if let Uke::Todoita(x) = a.miru() {
        a.kaku(&format!("③ 『{}』_A", x.siki));
        let n = a.nagare("切削流AB"); a.kaku(&format!("{n} ￠(Layer3)"));   // 辞書の流れを展開して見る
    }
    a.danmen();
    if let Uke::Todoita(y) = a.miru() {
        a.kaku(&format!("③ 『{}』_A", y.siki));
        let _ = a.yakusu("○切粉", "h", "質量");                             // 物理実体
        let _ = a.yakusu("○切粉", "h", "体積");
    }
    a.danmen();
    if let Uke::Todoita(z) = a.miru() {
        a.kaku(&format!("③ 『{}』_A", z.siki));
        a.kaku("●稼働 → ○稼働 ; ●停止");
        let _ = a.yakusu("○停止", "h", "時刻");                             // 履歴上の位相
    }
    a.atsumeru([]); a.owaru();
}
