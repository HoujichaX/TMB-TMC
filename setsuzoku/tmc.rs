// RustTMC 最小版。未着は Option の None ではなく、名前を持った値にする。
/// 他の二言語の %.15g と同じ字にする(有効 15 桁。指数が -5 以下か 15 以上なら指数表記)。
pub fn su(v: f64) -> String {
    if v.is_nan() { return "nan".into() }
    if v.is_infinite() { return format!("{v}") }
    let kezuru = |s: String| if s.contains('.') { s.trim_end_matches('0').trim_end_matches('.').to_string() } else { s };
    let e = format!("{v:.14e}"); let (kasuu, shisuu) = e.split_once('e').unwrap(); let x: i32 = shisuu.parse().unwrap();
    if !(-4..15).contains(&x) { format!("{}e{}{:02}", kezuru(kasuu.into()), if x < 0 { '-' } else { '+' }, x.abs()) }
    else { kezuru(format!("{:.*}", (14 - x) as usize, v)) }
}
use std::{collections::{HashMap, HashSet}, fs, io::{self, BufRead, Write}};

#[derive(Clone)] pub struct Mono { pub id: String, pub shubetsu: String, pub siki: String, pub atai: HashMap<String, f64> }
pub enum Uke { Todoita(Mono), Michaku(String), Mado }
#[derive(Clone)] pub struct Hikae(#[allow(dead_code)] pub String);   // 出した控え。届いたか・叶ったかは持たない

pub fn okuri(s: &str) -> Option<(String, String)> {
    let r = s.strip_prefix('●')?; let a = r.find("_{")?;
    if r[..a].contains('(') { return None; }
    let r = &r[a + 2..]; let (o, t) = r[..r.find('}')?].split_once('→')?;
    Some((o.into(), t.into()))
}
/// 受領として帳簿に書く式(接続仕様 §4 の表)。環境判定は届いた式そのもの ●環境判定(番号, 機構エラー)。
pub fn uketori(t: &Mono) -> String {
    match t.shubetsu.as_str() {
        "重複" => format!("●重複受領({})", t.id),
        "宛先違い" => format!("●宛先違いの受領({})", t.id),
        _ => t.siki.clone(),
    }
}
pub struct Shutai { pub na: String, keiro: String, kami: String, gyo: Vec<String>, n: u32, k: u32, mita: HashSet<String>, tame: Vec<Mono>, tau: String, hyou: Vec<String>, atai: HashMap<String, f64>, tani: HashMap<String, String>, jisho: std::collections::HashSet<String> }
impl Shutai {
    pub fn new(na: &str, keiro: &str, kami: &str) -> Self {
        Shutai { na: na.into(), keiro: keiro.into(), kami: kami.into(), gyo: vec![], n: 0, k: 0, mita: HashSet::new(), tame: vec![], tau: String::new(), hyou: vec![], atai: HashMap::new(), tani: HashMap::new(), jisho: std::collections::HashSet::new() }
    }
    pub fn danmen(&mut self) -> String {
        self.k += 1; let t = format!("τ{}{}", self.tfu(), self.k);
        self.gyo.push(String::new()); self.gyo.push(format!("({}, {}, {}):", self.na, self.keiro, t));
        self.tau = t.clone(); self.atai.clear(); self.tani.clear(); t
    }
    /// ￠(Layer1) へ降りて比べ、成り立った式を記録票に残す。帳簿へ持ち帰るのは真偽だけ。
    pub fn kurabe(&mut self, a: &str, en: &str, b: &str) -> bool {
        let (x, y) = (self.atai[a], self.atai[b]);
        let r = match en { "<" => x < y, ">" => x > y, "<=" => x <= y, _ => x >= y };
        let g = match en { "<" => ">=", ">" => "<=", "<=" => ">", _ => "<" };
        self.hyou.push(format!("比\t{}\t{}{}{}\t{a},{b}", self.tau, su(x), if r { en } else { g }, su(y)));
        r
    }
    pub fn kaku(&mut self, s: &str) { self.gyo.push(format!("  {s}")); }
    pub fn dasu(&mut self, ate: &str, s: &str) -> Hikae { self.dasu_ato(ate, s, "") }
    pub fn dasu_ato(&mut self, ate: &str, s: &str, ato: &str) -> Hikae {
        self.n += 1; let i = format!("{}{}", self.tfu(), self.n);
        self.kaku(&format!("①{}{s}{ato}", if s.starts_with('【') { "" } else { " " }));
        okuru(&format!("①\t{i}\t{ate}\t{s}")); Hikae(i)
    }
    /// 項を ￠(Layer1) へ降ろし、ゝ で量へ訳す。可否は記号ではなく、対応の有無が決める。
    /// 06.txt:204 / 04.txt:210 / doc2:368 ゝ の空復帰 ── A ゝ B ⇒ 《◫B》
    pub fn yakusu(&mut self, kou: &str, saki: &str, ryou: &str) -> Result<f64, String> {
        let na = kou.trim_start_matches(['●', '○', '◫', '⊘']);
        let k = [format!("{na}.{ryou}"), ryou.to_string()].into_iter().find(|x| self.atai.contains_key(x));
        match k {
            None => { let fu = self.fu(); self.kaku(&format!("{kou} ￠(Layer1) ゝ {saki} ⇒ 《◫{saki}》_{fu}")); Err(saki.into()) }
            Some(k) => {                     // 持ち帰るのは単位まで。数値は記録票に残る
                let t = self.tani[&k].clone();
                self.kaku(&format!("{kou} ￠(Layer1) ゝ {saki} → {ryou}[{t}]")); Ok(self.atai[&k])
            }
        }
    }
    /// Layer2 の辞書を読む。辞書に無い流れの名前は、帳簿へ書く前に弾く(07.txt:52)
    pub fn jisho_yomu(&mut self, michi: &str) {
        for l in fs::read_to_string(michi).unwrap().lines() {
            if let Some((a, b)) = l.split('#').next().unwrap().split_once("〙") {
                let _ = a;
                if let Some(n) = b.trim().strip_prefix("=:") { self.jisho.insert(n.trim().to_string()); }
            }
        }
    }
    pub fn nagare(&self, na: &str) -> String {
        assert!(self.jisho.is_empty() || self.jisho.contains(na), "流れ {na} は辞書に無い。宣言していない名前は使えない");
        na.into()
    }
    fn fu(&self) -> String {
        if self.na.chars().all(char::is_alphanumeric) { self.na.clone() } else { format!("{{{}}}", self.na) }
    }
    fn tfu(&self) -> &str { if self.na.chars().all(char::is_alphanumeric) { &self.na } else { "D" } }   // 断面のラベルと控えの番号の接頭(tmc.py と同じ)
    /// 見出しの経路を替える。成立を観測してからでないと、検査器(R11)が弾く。
    pub fn keiro_kaeru(&mut self, r: &str) { self.keiro = r.into(); }
    pub fn matsu(&mut self) -> Uke { okuru("待つ"); self.yomu() }
    pub fn miru(&mut self) -> Uke { okuru(&format!("見る\t{}", self.keiro)); self.yomu() }
    fn yomu(&mut self) -> Uke {
        let mut l = String::new();
        if io::stdin().lock().read_line(&mut l).unwrap() == 0 { std::process::exit(0) }
        let c: Vec<&str> = l.trim_end_matches('\n').split('\t').collect();
        match c[0] {
            "▷" => Uke::Mado,
            "◫" => Uke::Michaku(c[1].into()),
            _ => {
                let mut sh = c[2].to_string();
                if c[1] != "-" && !self.mita.insert(c[1].into()) { sh = "重複".into() }
                else if sh == "報告" && okuri(c[3]).is_some_and(|o| o.1 != self.na) { sh = "宛先違い".into() }
                let atai: HashMap<String, f64> = c.get(4).unwrap_or(&"").split_whitespace()
                    .filter_map(|x| x.split_once('='))
                    .map(|(k, v)| (k.to_string(), v.split(':').next().unwrap().parse().unwrap())).collect();
                if c[0] == "@" && sh == "観測" {
                    for w in c.get(4).unwrap_or(&"").split_whitespace() {
                        let (k, v) = w.split_once('=').unwrap();
                        let (v, t) = match v.split_once(':') { Some((a, b)) => (a, b), None => (v, "-") };
                        self.hyou.push(format!("値\t{}\t{k}\t{}\t{t}\t{}", self.tau, su(v.parse().unwrap()), self.keiro));
                        self.tani.insert(k.to_string(), t.to_string());
                    }
                    self.atai.extend(atai.clone());
                }
                Uke::Todoita(Mono { id: c[1].into(), shubetsu: sh, siki: c[3].into(), atai })
            }
        }
    }
    /// 挙げた式がそろうか、作業窓が終わるまで待つ。そろわなかったものは None ではなく Err(待っていた名前)
    pub fn atsumeru<const N: usize>(&mut self, atama: [&str; N]) -> [Result<Mono, String>; N] {
        let ari = |t: &Vec<Mono>, h: &str| t.iter().position(|x| x.shubetsu == "報告" && x.siki.starts_with(h));
        while N == 0 || !atama.iter().all(|h| ari(&self.tame, h).is_some()) {
            match self.matsu() { Uke::Mado => break, Uke::Todoita(m) => self.tame.push(m), Uke::Michaku(_) => {} }
        }
        atama.map(|h| match ari(&self.tame, h) { Some(i) => Ok(self.tame.remove(i)), None => Err(h.into()) })
    }
    pub fn owaru(mut self) {
        for x in std::mem::take(&mut self.tame) {
            self.danmen();
            let s = uketori(&x);
            let fu = self.fu(); self.kaku(&format!("③ 『{s}』_{fu}"));
        }
        if self.gyo.is_empty() { self.gyo = vec![String::new(), format!("({}, {}, τ{}0):", self.na, self.keiro, self.tfu())] }
        fs::write(&self.kami, self.gyo.join("\n") + "\n").unwrap();
        fs::write(self.kami.clone() + ".l1", self.hyou.iter().map(|x| x.clone() + "\n").collect::<String>()).unwrap();
        okuru("終"); }
}
fn okuru(s: &str) { let mut o = io::stdout().lock(); writeln!(o, "{s}").unwrap(); o.flush().unwrap(); }
