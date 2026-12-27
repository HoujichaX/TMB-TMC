// 03-C〜H の役(Rust)。使い方: 場面 役 帳簿の書き先。中身は ba.py と対になる
mod tmc; use tmc::*;
fn tsunagu(v: &[Result<Mono, String>]) -> String { v.iter().flatten().map(|m| m.siki.as_str()).collect::<Vec<_>>().join(" ") }

// ── C 評価の相違 ──
fn c_a(a: &mut Shutai) {
    a.danmen(); let Uke::Todoita(x) = a.miru() else { return };
    a.kaku(&format!("③ 『{}』_A", x.siki)); a.kaku("●目的_A(正常稼働)");
    a.dasu("B", "●照会_{A→B}(稼働継続の可否)"); a.dasu("C", "●照会_{A→C}(稼働継続の可否)");
    let r = a.atsumeru(["●report_{B→A}", "●report_{C→A}"]); let t = a.danmen();
    let [Ok(rb), Ok(rc)] = r else {
        a.kaku("《◫稼働継続の可否》_A"); a.kaku(&format!("《◫稼働継続の可否》_A ⇒ ●判断_A(中断 ∣ ◫稼働継続の可否, {t})")); return };
    a.kaku(&format!("③ 『{} {}』_A", rb.siki, rc.siki));
    fn naka(s: &str) -> &str { s.split_once('(').unwrap().1.split(" ∣ ").next().unwrap() }
    let onaji = naka(&rb.siki) == naka(&rc.siki);                       // 中身の字面が同じか。意味の一致ではない
    a.kaku(&format!("▽^{{(A,R1,{t})}}(○report_{{B→A}}, ○report_{{C→A}}) → 『●{}』_A", if onaji { "評価の一致" } else { "評価差" }));
    if onaji { a.kaku(&format!("『●評価の一致』_A ⇒ ●判断_A(稼働維持 ∣ ◫, {t})")); return }
    a.kaku("《◫差の理由》_A"); a.kaku(&format!("《◫差の理由》_A ⇒ ●判断_A(中断 ∣ ◫差の理由, {t})"));
    a.dasu("C", "●照会_{A→C}(観測した項目)");
    let [r] = a.atsumeru(["●report_{C→A}(●締結値"]); a.danmen();
    let Ok(r) = r else { a.kaku("《◫差の理由》_A"); return };
    a.kaku(&format!("③ 『{}』_A", r.siki));
    a.kaku(&format!("『●評価差 {}』_A ⟹ 《●経路の差[0.7] ●基準の差[0.3]》_A", r.siki));
    a.kaku("〔●評価差 ∎〕 ⇒ M_A(○評価差)");
}
const YOI: &str = "《●継続可[0.8] ●継続不可[0.2]》";
const WARUI: &str = "《●継続不可[0.8] ●継続可[0.2]》";
#[allow(clippy::too_many_arguments)]
fn c_mi(s: &mut Shutai, keiro: &str, toi: &str, nm: &str, kijun: &str, en: &str, takai: &str, hikui: &str) {
    let na = s.na.clone();
    let [Ok(x)] = s.atsumeru([&format!("●照会_{{A→{na}}}({toi}")]) else { return };
    let t = s.danmen(); s.kaku(&format!("③ 『{}』_{na}", x.siki));
    let y = match s.miru() { Uke::Todoita(y) if y.atai.contains_key(nm) => y, _ => {
        s.kaku(&format!("《◫{toi}》_{na}")); s.dasu("A", &format!("●report_{{{na}→A}}(《◫{toi}》 ∣ {toi}, {keiro}, {t})")); return } };
    s.kaku(&format!("③ 『{}』_{na}", y.siki));
    let mi = if s.kurabe(nm, en, kijun) { takai } else { hikui };
    s.kaku(&format!("『●{nm}』_{na} ⟹ {mi}_{na}"));
    s.dasu("A", &format!("●report_{{{na}→A}}({mi} ∣ {toi}, {keiro}, {t})"));
}
fn c_b(b: &mut Shutai) { c_mi(b, "R2", "稼働継続の可否", "振動値", "閾値", ">", WARUI, YOI) }
fn c_c(c: &mut Shutai) {
    c_mi(c, "R3", "稼働継続の可否", "締結値", "下限", "<", WARUI, YOI);
    let [Ok(x)] = c.atsumeru(["●照会_{A→C}(観測した項目"]) else { return };
    let t = c.danmen(); c.kaku(&format!("③ 『{}』_C", x.siki)); c.dasu("A", &format!("●report_{{C→A}}(●締結値 ∣ 観測した項目, R3, {t})"));
}

// ── D 目的の競合 ──
fn d_a(a: &mut Shutai) {
    a.danmen(); let Uke::Todoita(x) = a.miru() else { return };
    a.kaku(&format!("③ 『{}』_A", x.siki)); a.kaku("●目的_A(正常稼働)");
    let [u] = a.atsumeru(["●受諾_{C→A}"]);
    if let Ok(u) = &u { a.danmen(); a.kaku(&format!("③ 『{}』_A", u.siki)); a.kaku(&format!("『{}』_A ⇒ ●〒_{{A,C}}", u.siki)) }
    let [y] = a.atsumeru(["●停止要求_{C→A}"]); let t = a.danmen();
    let Ok(y) = y else { a.kaku("《◫安全性》_A"); return };
    let mi = format!("『{}』_A", y.siki);
    a.kaku(&format!("③ {mi}")); a.kaku(&format!("{mi} ⟹ 《●競合(●目的_A, 停止要求)[0.8]》_A"));
    if u.is_ok() { a.kaku(&format!("{mi} + ○〒_{{A,C}} ↺ ⇒ 『●受諾候補』_A")) }
    a.kaku(&format!("●判断_A(稼働維持 ∣ ◫安全性, {t}) ; ●判断_A(停止 ∣ ◫安全性, {t})"));
    a.kaku(&format!("●判断_A(減速 ∣ ◫安全性, {t})"));                      // 競合は残したまま、第三の道を選ぶ
    a.dasu_ato("世界", "【減速せよ】", " → 《◫減速》_A"); a.dasu("C", "●回答_{A→C}(減速 ∣ 停止はしない)");
    a.danmen();
    match a.miru() { Uke::Todoita(z) => a.kaku(&format!("③ 『{}』_A", z.siki)), _ => a.kaku("《◫減速》_A") }
    a.kaku(if u.is_ok() { "●〒_{A,C} ; 《●競合(●目的_A, 停止要求)[0.5]》_A" } else { "《●競合(●目的_A, 停止要求)[0.5]》_A" });
    a.kaku("〔●判断_A ∎〕 ⇒ M_A(○判断_A)");
}
fn d_c(c: &mut Shutai) {
    c.dasu("A", "●受諾_{C→A}(安全評価)");
    let t = c.danmen();
    let Uke::Todoita(x) = c.miru() else { c.kaku("《◫締結値》_C"); return };
    c.kaku(&format!("③ 『{}』_C", x.siki)); c.kaku("●目的_C(安全維持)");
    c.kaku("『●締結値』_C ⟹ 《●影響(●稼働, ●機械, ●目的_C, 締結値が許容範囲内, 阻害)》_C");
    c.kaku(&format!("『●締結値』_C ⇒ ●判断_C(停止を求める ∣ ◫安全性, {t})"));
    c.dasu("A", "●停止要求_{C→A}(機械 ∣ ●目的_C(安全維持))");
    let [y] = c.atsumeru(["●回答_{A→C}"]); let t = c.danmen();
    let Ok(y) = y else { c.kaku(&format!("《◫回答_{{A→C}}》_C ⇒ ●判断_C(監視を続ける ∣ ◫回答_{{A→C}}, {t})")); return };
    c.kaku(&format!("③ 『{}』_C", y.siki)); c.kaku(&format!("『{}』_C ⟹ 《●競合(●目的_C, 稼働)[0.6]》_C", y.siki));
    c.kaku(&format!("●判断_C(監視を続ける ∣ ◫安全性, {t})"));               // Aに同意しなくてよい
}

// ── E 観測経路の変更 ──
fn e_a(a: &mut Shutai) {
    a.danmen(); a.kaku("〘 振動 → 変換 → 伝送 → 受領 〙 =: Rs");
    match a.miru() { Uke::Todoita(x) if x.siki.contains("●Rs") => {}, _ => { a.kaku("《◫Rs》_A"); return } }
    a.kaku("③ 『●Rs』_A"); a.keiro_kaeru("Rs");
    a.danmen(); if let Uke::Todoita(y) = a.miru() { a.kaku(&format!("③ 『{}』_A", y.siki)) }
    let t = a.danmen();
    if let Uke::Todoita(z) = a.miru() { a.kaku(&format!("③ 『{}』_A", z.siki)); a.kaku("〔●振動値 ∎〕 ⇒ M_A(○振動値)"); return }
    a.kaku("《◫振動値′》_A"); a.kaku("《◫Rs》_A");                     // 故障か切断かは言えない
    a.kaku(&format!("《◫振動値′ ◫Rs》_A ⇒ ●判断_A(別経路 ∣ ◫振動値′, ◫Rs, {t})"));
    a.keiro_kaeru("R1"); a.danmen(); a.kaku("〘 電流 → 推定 → 受領 〙 =: Rt");
    a.dasu_ato("世界", "【Rtを構成せよ】", " → 《◫Rt》_A");
    a.danmen();
    match a.miru() { Uke::Todoita(w) if w.siki.contains("●Rt") => {}, _ => { a.kaku("《◫Rt》_A"); return } }  // 要求しただけでは成立しない
    a.kaku("③ 『●Rt』_A"); a.keiro_kaeru("Rt");
    let t = a.danmen();
    let Uke::Todoita(v) = a.miru() else { a.kaku("《◫振動推定》_A"); return };
    a.kaku(&format!("③ 『{}』_A", v.siki)); a.kaku("《◫[振動値≡振動推定]》");   // 経路が違えば、同じものかは未確認
    a.kaku("『●振動推定』_A ⟹ 《●振動値′[0.6]》_A");
    a.kaku(&format!("《◫振動値′》_A + 『●振動推定』_A ⇒ ●判断_A(監視を続ける ∣ ◫振動値′, {t})"));
    a.kaku("〔●振動推定 ∎〕 ⇒ M_A(○振動推定)");
}

// ── F 停止を判断しても機械が動く ──
fn f_a(a: &mut Shutai) {
    let t = a.danmen();
    let Uke::Todoita(x) = a.miru() else { a.kaku("《◫稼働》_A"); return };
    a.kaku(&format!("③ 『{}』_A", x.siki));
    if !x.siki.contains("●超過") { a.kaku(&format!("『●稼働』_A ⇒ ●判断_A(稼働維持 ∣ ◫, {t})")); return }
    let handan = format!("判断_A(停止 ∣ ◫原因, {t})");                   // 先頭の ● か ○ は使う側で添える
    a.kaku(&format!("『●超過』_A ⇒ ●{handan}")); a.dasu_ato("世界", "【停止せよ】", " → 《◫停止》_A"); a.kaku("《●停止[0.9]》_A");
    for i in 0..2 {
        let t = a.danmen();
        let Uke::Todoita(y) = a.miru() else { a.kaku("《◫停止》_A"); return };
        a.kaku(&format!("③ 『{}』_A", y.siki));
        if y.siki == "●停止" {
            a.kaku("●稼働 → ○稼働 ; ●停止"); a.kaku("《◫停止しない理由》_A"); a.kaku("〔●停止 ∎〕 ⇒ M_A(○停止)"); return;
        }
        a.kaku("《●停止[0.9]》 ≟ 〔●稼働 ∎〕"); a.kaku("《◫停止しない理由》_A");
        if i == 0 {
            a.kaku(&format!("『●稼働』_A + ○{handan} ↺ ⇒ ●判断_A(電源を切る ∣ ◫停止しない理由, {t})"));
            a.dasu_ato("世界", "【電源を切れ】", " → 《◫停止》_A");
        }
    }
}

// ── G 主体の再生成 ──
fn g_a(a: &mut Shutai) {
    let t = a.danmen(); let x = a.miru();
    let [u] = a.atsumeru(["●受諾_{B→A}"]);
    if let Uke::Todoita(x) = &x { a.kaku(&format!("③ 『{}』_A", x.siki)) }
    if let Ok(u) = &u { a.kaku(&format!("③ 『{}』_A", u.siki)); a.kaku(&format!("『{}』_A ⇒ ●〒_{{A,B}}", u.siki)) }
    if let Uke::Todoita(_) = x { a.kaku(&format!("『●稼働』_A ⇒ ●判断_A(追加観測 ∣ ◫原因, {t})")) }
    a.dasu("A′", "●記録_{A→A′}(○〒_{A,B}, ○判断_A, ○稼働)");           // 渡すのは記録だけ
}
fn g_b(b: &mut Shutai) {
    b.dasu("A", "●受諾_{B→A}(原因分析)");
    let [Ok(x)] = b.atsumeru(["●委託_{A′→B}"]) else { return };
    let t = b.danmen(); b.kaku(&format!("③ 『{}』_B", x.siki));
    b.kaku(&format!("『{}』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫[A≡A′], {t})", x.siki));
    b.dasu("A′", "●受諾_{B→A′}(原因分析)");
}
fn g_d(d: &mut Shutai) {                                                 // A′
    let [Ok(x)] = d.atsumeru(["●記録_{A→A′}"]) else { return };
    d.danmen(); d.kaku(&format!("③ 『{}』_{{A′}}", x.siki));
    d.kaku("《◫稼働′ ◫〒_{A′,B}》_{A′}"); d.kaku("《◫[A≡A′]》");          // 効力は継がない
    d.dasu("B", "●委託_{A′→B}(原因分析)");
    let [u] = d.atsumeru(["●受諾_{B→A′}"]); let t = d.danmen(); let y = d.miru();
    let mut mi: Vec<&str> = u.iter().map(|m| m.siki.as_str()).collect();
    if let Uke::Todoita(y) = &y { mi.push(&y.siki) }
    if !mi.is_empty() { d.kaku(&format!("③ 『{}』_{{A′}}", mi.join(" "))) }
    if let Ok(u) = &u { d.kaku(&format!("『{}』_{{A′}} ⇒ ●〒_{{A′,B}}", u.siki)) }
    if let Uke::Todoita(y) = &y { d.kaku(&format!("『{} {}』_{{A′}} ⇒ ●判断_{{A′}}(追加観測 ∣ ◫原因, {t})", y.siki, x.siki)) }
}

// ── H 共同拘束の終了と、関係残響 ──
fn h_a(a: &mut Shutai) {
    a.danmen(); a.dasu("B", "●委託_{A→B}(原因分析)");
    let [Ok(u)] = a.atsumeru(["●受諾_{B→A}"]) else { return };
    a.danmen(); a.kaku(&format!("③ 『{}』_A", u.siki)); a.kaku(&format!("『{}』_A ⇒ ●〒_{{A,B}}", u.siki));
    a.dasu("B", "●終了提案_{A→B}(〒_{A,B})"); a.kaku("《◫終了受諾_{B→A}》_A");
    let [y] = a.atsumeru(["●終了受諾_{B→A}"]); a.danmen();
    let Ok(y) = y else { a.kaku("《◫終了受諾_{B→A}》_A"); a.kaku("●〒_{A,B}"); return };   // 届くまで拘束は続く
    a.kaku(&format!("③ 『{}』_A", y.siki)); a.kaku(&format!("『{}』_A ⇒ ○〒_{{A,B}}", y.siki)); a.kaku("○〒_{A,B} ∎ ⇒ M_A(○〒_{A,B})");
    let r = a.atsumeru(["●提案_{B→A}", "●提案_{X→A}"]); let t = a.danmen();
    let mi = tsunagu(&r); if mi.is_empty() { return }
    a.kaku(&format!("③ 『{mi}』_A"));
    let [b, x] = r;
    if let Ok(b) = &b { a.kaku(&format!("『{}』_A + ○〒_{{A,B}} ↺ ⇒ 『●受諾候補』_A", b.siki)) }   // 拘束は終わっても履歴は残る
    if let Ok(x) = &x { a.kaku(&format!("『{}』_A ⇒ 『●単なる提案』_A", x.siki)) }
    if b.is_ok() { a.kaku(&format!("『●受諾候補』_A + ○先行履歴_A ↺ ⇒ ●判断_A(辞退 ∣ ◫点検の目的, {t})")) }
}
fn h_b(b: &mut Shutai) {
    let [Ok(x)] = b.atsumeru(["●委託_{A→B}"]) else { return };
    let t = b.danmen(); b.kaku(&format!("③ 『{}』_B", x.siki));
    b.kaku(&format!("『{}』_B + ○先行履歴_B ↺ ⇒ ●判断_B(受諾 ∣ ◫, {t})", x.siki));
    b.dasu("A", "●受諾_{B→A}(原因分析)"); b.kaku(&format!("『{}』_B + ○判断_B ↺ ⇒ ●〒_{{A,B}}", x.siki));
    let [y] = b.atsumeru(["●終了提案_{A→B}"]); let t = b.danmen();
    let Ok(y) = y else { return };
    b.kaku(&format!("③ 『{}』_B", y.siki)); b.kaku(&format!("『{}』_B ⇒ ●判断_B(終了に同意 ∣ ◫, {t})", y.siki));
    b.dasu("A", "●終了受諾_{B→A}(〒_{A,B})"); b.kaku(&format!("『{}』_B + ○判断_B ↺ ⇒ ○〒_{{A,B}}", y.siki));
    b.dasu("A", "●提案_{B→A}(点検)");
}
fn h_x(x: &mut Shutai) { x.dasu("A", "●提案_{X→A}(点検)"); }

fn main() {
    let v: Vec<String> = std::env::args().collect();
    let (ba, na) = (v[1].as_str(), v[2].as_str());
    let keiro = match na { "B" => "R2", "C" => "R3", "X" => "R9", _ => "R1" };
    let mut s = Shutai::new(na, keiro, &v[3]);
    let f: Option<fn(&mut Shutai)> = match (ba, na) {
        ("C", "A") => Some(c_a), ("C", "B") => Some(c_b), ("C", "C") => Some(c_c), ("D", "A") => Some(d_a), ("D", "C") => Some(d_c),
        ("E", "A") => Some(e_a), ("F", "A") => Some(f_a), ("G", "A") => Some(g_a), ("G", "B") => Some(g_b), ("G", "A′") => Some(g_d),
        ("H", "A") => Some(h_a), ("H", "B") => Some(h_b), ("H", "X") => Some(h_x), _ => None,
    };
    if let Some(f) = f { f(&mut s) }
    s.atsumeru([]); s.owaru();
}
