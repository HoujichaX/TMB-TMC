// 03-A の三つの役(Rust)。使い方: 役 帳簿の書き先
mod tmc; use tmc::*;
fn yaku_a(a: &mut Shutai) {
    a.danmen(); a.kaku("〘 ●機械 → 検出 → 変換 → 伝送 → 受領 〙 =: R1");
    let Uke::Todoita(x) = a.miru() else { a.kaku("《◫稼働 ◫振動値》_A"); return };
    a.kaku(&format!("③ 『{}』_A", x.siki));
    if !a.kurabe("振動値", ">", "閾値") {
        a.kaku("▽^{(A,R1,τA1)}(●振動値, ●閾値) → 『●範囲内』_A"); a.kaku("『●範囲内』_A ⇒ ●判断_A(稼働維持 ∣ ◫, τA1)"); return;
    }
    for s in ["▽^{(A,R1,τA1)}(●振動値, ●閾値) → 『●超過』_A", "P(●超過) → ＊異常", "《◫原因 ◫安全性》_A", "●問題_A(振動異常)", "●目的_A(正常稼働)", "●目標_A(復旧 ∣ 振動値が閾値未満)"] { a.kaku(s) }
    a.danmen();
    a.dasu("B", "●委託_{A→B}(原因分析)"); a.dasu("C", "●委託_{A→C}(安全評価)");
    a.dasu("B", "[A,B]〒(●原因分析 ∣ 原因の報告まで, 観測値を共有, 復旧の可否は含まない, 《◫[ゝ_A(原因)≡ゝ_B(原因)]》)");
    a.dasu("C", "[A,C]〒(●安全評価 ∣ 安全条件の報告まで, 観測値を共有, 判断は各自, 《◫[ゝ_A(安全性)≡ゝ_C(安全性)]》)");
    a.kaku("《◫受諾_{B→A} ◫受諾_{C→A}》_A");

    let [ub, uc] = a.atsumeru(["●受諾_{B→A}", "●受諾_{C→A}"]); a.danmen();
    let u = [("B", ub), ("C", uc)];
    let kita: Vec<(&str, &Mono)> = u.iter().filter_map(|(k, r)| r.as_ref().ok().map(|m| (*k, m))).collect();
    if !kita.is_empty() { a.kaku(&format!("③ 『{}』_A", kita.iter().map(|x| x.1.siki.clone()).collect::<Vec<_>>().join(" "))) }
    for (k, m) in &kita { a.kaku(&format!("『{}』_A ⇒ ●〒_{{A,{k}}}", m.siki)) }
    for (k, _) in &kita { a.kaku(&format!("●〒_{{A,{k}}} ∎ ⇒ M_A(○〒_{{A,{k}}})")) }
    for (k, r) in &u { if r.is_err() { a.kaku(&format!("《◫受諾_{{{k}→A}}》_A")) } }
    // 受諾を受けていない拘束は根拠にしない
    let rireki = |k: &str| if kita.iter().any(|x| x.0 == k) { format!(" + ○〒_{{A,{k}}} ↺") } else { String::new() };

    let r = a.atsumeru(["●report_{B→A}", "●report_{C→A}"]); let t = a.danmen();
    let ki: Vec<String> = r.iter().flatten().map(|m| m.siki.clone()).collect();
    if !ki.is_empty() { a.kaku(&format!("③ 『{}』_A", ki.join(" "))) }
    match &r[0] { Ok(b) => a.kaku(&format!("『{}』_A{} ⇒ 『●受諾候補』_A", b.siki, rireki("B"))), Err(_) => a.kaku("《◫report_{B→A}》_A") }
    a.kaku("《●影響(●稼働, ●機械, ●目的_A, 振動値が閾値未満, 阻害)》_A"); a.kaku("●影響評価_A(●影響 ∣ R1, 阻害)");
    if r[0].is_ok() { a.kaku("『●受諾候補』_A ⟹ 《●復旧実行[0.4] ●追加観測[0.4] ●中断[0.2]》_A") }
    a.kaku(&format!("《◫安全性》_A{} ⇒ ●判断_A(中断 ∣ ◫, {t})", rireki("C"))); a.kaku(&format!("●判断_A(追加観測 ∣ ◫, {t})"));
    a.dasu_ato("世界", "【停止せよ】", " → 《◫中断》_A"); a.dasu("C", "●委託_{A→C}(停止状態で再評価)");

    a.danmen();
    match a.miru() {
        Uke::Todoita(y) => { a.kaku(&format!("③ 『{}』_A", y.siki)); a.kaku(if y.siki == "●中断" { "●稼働 → ○稼働 ; ●中断" } else { "《◫停止しない理由》_A" }) }
        _ => a.kaku("《◫中断》_A"),
    }
    let [r] = a.atsumeru(["●report_{C→A}"]); let t = a.danmen();
    let Ok(r) = r else { a.kaku(&format!("《◫report_{{C→A}}》_A + ▷作業窓の終わり ⇒ ●判断_A(中断維持 ∣ ◫安全性, {t})")); return };
    a.kaku(&format!("③ 『{}』_A", r.siki));
    if !r.siki.starts_with("●report_{C→A}(●安全条件の充足 ") { a.kaku(&format!("『{}』_A{} ⇒ ●判断_A(中断維持 ∣ ◫復旧の時期, {t})", r.siki, rireki("C"))); return }
    a.kaku(&format!("『{}』_A{} ⇒ ●判断_A(復旧実行 ∣ ◫, {t})", r.siki, rireki("C")));
    a.dasu_ato("世界", "【復旧せよ】", " → 《◫復旧完了》_A"); a.kaku("《●復旧完了[0.8]》_A");

    let t = a.danmen();
    match a.miru() {
        Uke::Todoita(y) if y.siki.starts_with("●復旧完了") => {
            a.kaku(&format!("③ 『{}』_A", y.siki));
            for s in ["●中断 → ○中断 ; ●稼働′", "《●復旧完了[0.8]》 ≟ 〔●復旧完了 ∎〕", "〔●復旧完了 ∎〕 ⇒ M_A(○復旧完了)", "〔●判断_A ∎〕 ⇒ M_A(○判断_A)"] { a.kaku(s) }
            return;
        }
        Uke::Todoita(y) => { a.kaku(&format!("③ 『{}』_A", y.siki)); a.kaku(&format!("《●復旧完了[0.8]》 ≟ 〔{} ∎〕", y.siki)) }
        _ => a.kaku("《◫復旧完了》_A"),
    }
    a.kaku(&format!("《◫復旧しない理由》_A ⇒ ●判断_A(人間へ返却 ∣ ◫復旧しない理由, {t})"));
}
fn yaku_b(b: &mut Shutai) {
    let [Ok(x)] = b.atsumeru(["●委託_{A→B}"]) else { return };
    let t = b.danmen(); b.kaku(&format!("③ 『{}』_B", x.siki)); b.kaku("●目的_B(原因特定)");
    b.kaku(&format!("『{}』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫, {t})", x.siki)); b.dasu("A", "●受諾_{B→A}(原因分析)");
    b.danmen();
    let Uke::Todoita(y) = b.miru() else { b.kaku("《◫波形 ◫原因》_B"); return };
    let mi = "《●軸受摩耗[0.7] ●緩み[0.3]》";
    b.kaku(&format!("③ 『{}』_B", y.siki)); b.kaku(&format!("『{}』_B ⟹ {mi}_B", y.siki)); b.kaku("《◫原因》_B");
    b.dasu("A", &format!("●report_{{B→A}}({mi} ∣ R2)")); b.kaku("〔●判断_B ∎〕 ⇒ M_B(○判断_B)");
}
fn yaku_c(c: &mut Shutai) {
    let [Ok(x)] = c.atsumeru(["●委託_{A→C}(安全評価"]) else { return };
    let t = c.danmen(); c.kaku(&format!("③ 『{}』_C", x.siki)); c.kaku("●目的_C(安全維持)");
    c.kaku(&format!("『{}』_C + ○先行履歴_C ↺ ⇒ ●判断_C(受諾 ∣ ◫, {t})", x.siki)); c.dasu("A", "●受諾_{C→A}(安全評価)");
    c.danmen(); if let Uke::Todoita(y) = c.miru() { c.kaku(&format!("③ 『{}』_C", y.siki)) }
    c.kaku("《◫安全性》_C"); c.dasu("A", "●report_{C→A}(《◫安全性》 ∣ R3)");
    let [Ok(x)] = c.atsumeru(["●委託_{A→C}(停止状態"]) else { return };
    let t = c.danmen(); let y = c.miru();
    let mut m = x.siki; if let Uke::Todoita(y) = &y { m += " "; m += &y.siki }
    c.kaku(&format!("③ 『{m}』_C"));
    match y {
        Uke::Todoita(y) if y.atai.contains_key("締結値") => {
            let k = if c.kurabe("許容範囲.下限", "<=", "締結値") && c.kurabe("締結値", "<=", "許容範囲.上限") { "充足" } else { "不充足" };
            c.kaku(&format!("▽^{{(C,R3,{t})}}(●締結値, ●許容範囲) → 『●安全条件の{k}』_C")); c.dasu("A", &format!("●report_{{C→A}}(●安全条件の{k} ∣ R3)"));
        }
        _ => { c.kaku("《◫安全性》_C"); c.dasu("A", "●report_{C→A}(《◫安全性》 ∣ R3)"); }
    }
    c.kaku("〔●判断_C ∎〕 ⇒ M_C(○判断_C)");
}
fn main() {
    let v: Vec<String> = std::env::args().collect();
    let (r, f): (&str, fn(&mut Shutai)) = match v[1].as_str() { "A" => ("R1", yaku_a), "B" => ("R2", yaku_b), _ => ("R3", yaku_c) };
    let mut s = Shutai::new(&v[1], r, &v[2]); f(&mut s); s.atsumeru([]); s.owaru();
}
