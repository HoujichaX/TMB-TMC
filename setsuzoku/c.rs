// C 安全の評価
mod tmc; use tmc::*;
fn main() {
    let mut c = Shutai::new("C", "R3", &std::env::args().nth(1).unwrap());
    loop {
        match c.matsu() {
            Uke::Mado => break,
            Uke::Michaku(_) => {}
            Uke::Todoita(Mono { shubetsu, siki, .. }) if shubetsu == "報告" && siki.starts_with("●委託_") => {
                c.danmen(); c.kaku(&format!("③ 『{siki}』_C"));
                // 観測が来ても来なくても、締結値が無いので安全性は未確定のまま報告する
                if let Uke::Todoita(Mono { siki: y, .. }) = c.miru() { c.kaku(&format!("③ 『{y}』_C")); }
                c.kaku("《◫安全性》_C");
                c.dasu("A", "●report_{C→A}(《◫安全性》 ∣ R3)");
            }
            Uke::Todoita(Mono { siki, .. }) => { c.danmen(); c.kaku(&format!("③ 『{siki}』_C")); }   // 届いたことは残す
        }
    }
    c.owaru();
}
