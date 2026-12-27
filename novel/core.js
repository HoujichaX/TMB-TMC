'use strict';
/* ============================================================
   tm_core: tm_state.py の必要部分を JS へ移植したもの + 「僕と犬としょぼい花」の場面データ
   2つの観測者を持つ: boku(僕=語り手) / yomi(読者=作者側パターンが意味を付ける)
   ============================================================ */
const MEAN = { NONE: 'n/a', SIG: '＊', DIL: '？' };
const ABS = { NONE: 'n/a', SOFT: '軟い不在', HARD: '硬い不在' };
class TMError extends Error {}

class Store {
  constructor(subject, onEvent) {
    this.subject = subject; this.ents = new Map(); this.pending = new Map();
    this.scene = ''; this.seq = 0; this.onEvent = onEvent || (() => {});
  }
  _e(n) {
    if (!this.ents.has(n)) this.ents.set(n, { name: n, phase: '◫', value: null, absence: ABS.NONE,
      meaning: MEAN.NONE, inMemory: false, unattended: 0, kind: null, links: new Set(), history: [] });
    return this.ents.get(n);
  }
  get(n) { return this._e(n); }
  _log(e, op, note, from, to) {
    e.history.push({ scene: this.scene, seq: ++this.seq, op, note: note || '',
      from: from === undefined ? e.phase : from, to: to === undefined ? e.phase : to });
  }
  _emit(op, name) { this.onEvent({ subject: this.subject, op, name }); }
  invent(n, value, note, op) {
    const e = this._e(n);
    if (e.phase === '⊘') throw new TMError(`⊘✧→●${n} は禁止: 完全無からの創発はできない`);
    if (e.phase === '●') throw new TMError(`●${n}✧ は無効: 発明は◫からのみ`);
    const f = e.phase; e.phase = '●'; if (value !== undefined && value !== null) e.value = value;
    e.absence = ABS.NONE; this._log(e, op || '✧', note || `現れた: ${f}→●`, f, '●');
    this._emit(op || '✧', n); return e;
  }
  record(n, note) {
    const e = this._e(n); if (!e.kind) e.kind = 'record';
    if (e.phase === '◫') this.invent(n, null, note, '〔〕'); else this._log(e, '〔〕', note);
    return e;
  }
  _need(n, ph, sym) {
    const e = this._e(n);
    if (e.phase !== ph) throw new TMError(`${e.phase}${n}${sym} は無効`);
    return e;
  }
  grow(n, k = 1) { const e = this._need(n, '●', '⤊'); this._log(e, '⤊'.repeat(k), `上昇圧+${k}`); return e; }
  decay(n, k = 1) { const e = this._need(n, '●', '⤋'); this._log(e, '⤋'.repeat(k), `崩壊圧+${k}`); return e; }
  recede(n, note) {
    const e = this._need(n, '●', '↻'); this._log(e, '↻', note || '去った(消滅ではなく○)', '●', '○');
    e.phase = '○'; this._emit('↻', n); return e;
  }
  echo(src, newN, value, note) {
    const e = this._need(src, '○', '↺');
    const ne = this._e(newN);
    if (ne.phase === '⊘') throw new TMError(`⊘${newN} への↺は禁止`);
    const f = ne.phase; ne.phase = '●'; ne.value = value === undefined ? ne.value : value;
    if (e.inMemory) {
      ne.meaning = MEAN.SIG; this._log(ne, 'S4', `M(${src}↺)⇒P(＊${newN}): 記憶があるので最初から＊`, f, '●');
      this._emit('S4', newN);
    } else {
      this._log(ne, '↺', note || `${src}の残響(非可逆: ${src}そのものではない)`, f, '●');
      this._emit('↺', newN);
    }
    this._log(e, '↺⇒', `${newN}へ残響`); return ne;
  }
  combine(a, b, newN, note) {
    const ea = this._need(a, '●', '↭'), eb = this._need(b, '●', '↭');
    const ne = this._e(newN); const f = ne.phase; ne.phase = '●'; ne.links.add(a); ne.links.add(b);
    ea.links.add(newN); eb.links.add(newN); this._log(ne, '↭', note || `${a}+${b}`, f, '●');
    this._emit('↭', newN); return ne;
  }
  observe(n, reading) {
    const e = this._e(n); e.meaning = MEAN.SIG; e.unattended = 0; if (reading) e.reading = reading;
    this._log(e, 'P1+S1', reading || '観測により＊'); this._emit('observe', n); return e;
  }
  remember(n) { const e = this._e(n); e.inMemory = true; this._log(e, 'M1', '記憶として残る'); return e; }
  attend(n) {
    const e = this._e(n); if (e.meaning === MEAN.NONE) return e;
    e.unattended = 0; if (e.meaning === MEAN.DIL) e.meaning = MEAN.SIG; this._log(e, 'S3', '注視'); return e;
  }
  tick(th = 3) {
    for (const e of this.ents.values()) if (e.meaning === MEAN.SIG) {
      e.unattended++; if (e.unattended > th) { e.meaning = MEAN.DIL; this._log(e, 'S2', `注視なしで${e.unattended}場面→？`); }
    }
  }
  seal(n, hard, reason) {
    const e = this._e(n);
    if (hard) { const f = e.phase; e.phase = '⊘'; e.absence = ABS.HARD; this._log(e, '@', `硬い不在: ${reason}`, f, '⊘'); }
    else { e.absence = ABS.SOFT; this._log(e, '@', `軟い不在: ${reason}`); }
    return e;
  }
  report(n, source, phase, conf) {
    const e = this._e(n); if (!this.pending.has(n)) this.pending.set(n, new Map());
    const b = this.pending.get(n);
    if (b.has(source)) this._log(e, '≟(更新)', `${source}の報告を更新`);
    b.set(source, [phase, conf]); if (!e.kind) e.kind = 'question';
  }
  resolve(n, margin = 0.2, eps = 1e-9) {
    const b = this.pending.get(n); if (!b || !b.size) return null;
    const ranked = [...b.entries()].sort((x, y) => y[1][1] - x[1][1]);
    const e = this._e(n);
    const [src, [ph, cf]] = ranked[0];
    const conflicting = ranked.slice(1).filter(r => r[1][0] !== ph);   // 食い違う主張とだけ比べる
    const agreeing = ranked.slice(1).filter(r => r[1][0] === ph).map(r => r[0]);
    if (conflicting.length && (cf - conflicting[0][1][1]) < (margin - eps)) {
      this._log(e, '≟(未解決)', `拮抗: ${ranked.map(r => `${r[0]}=${r[1][0]}(${r[1][1]})`).join(' / ')}。決めない`);
      return null;
    }
    const f = e.phase; e.phase = ph;
    this._log(e, '≟(採用)', `${src}(確信${cf})を採用。一致: ${agreeing.join(', ') || 'なし'}。却下: ${conflicting.map(r => r[0]).join(', ') || 'なし'}`, f, ph);
    this.pending.delete(n); return ph;
  }
  unresolved() { return [...this.pending.entries()].filter(([, b]) => b.size).map(([n, b]) => [n, [...b.entries()]]); }
}

/* ---------------- 場面データ ---------------- */
function makeScenes() {
  const L = (t, extra) => Object.assign({ t }, extra || {});
  return {
    S1: { title: '家', mood: 'home', bgm: 'home', motifs: ['home', 'mother'], next: 'S2',
      onEnter: g => { g.boku.invent('僕[人]'); g.boku.invent('お母さん'); g.boku.get('飼う犬'); g.boku.get('魔法');
        g.boku.seal('母が泣く理由', true, '僕の側からは回復の手段が無い');
        g.yomi.invent('母が泣く理由', '母側の事情は語られない'); },
      lines: () => [
        L('ぼくは今日、お母さんに「きらい」って言った。'),
        L('だって犬を飼わないって言うんだもん。', { run: g => g.act('きらいと言った') }),
        L('友だちはみんな飼ってる。 柴犬とか、プードルとか、なんかすごいやつ。'),
        L('ぼくも犬がほしかった。かわいいし、一緒に遊べるし、ぜったい楽しい。'),
        L('でもお母さんは「すぐお世話できなくなるでしょ」って言った。'),
        L('だからぼくは泣きながら「大きらい！」って言った。', { run: g => { g.boku.invent('言葉「きらい」'); g.boku.grow('言葉「きらい」'); } }),
        L('そしたらね、お母さんが急に泣きだしたんだ。', { run: g => g.boku.record('母の涙', '母が急に泣きだした') }),
        L('え、そこ泣くとこ？って思った。'),
        L('きらいって言われたら、ちょっと悲しいかもしれないけど、 泣くほどじゃないだろう。'),
        L('ぼくはどうしていいかわからなくなって、家を飛び出した。')] },

    S2: { title: '公園', mood: 'park', bgm: 'park', motifs: ['park', 'pigeon'], next: 'S3',
      lines: () => [
        L('しばらく歩いて、公園に着いた。 だれもいない公園。つまんないな。'),
        L('ベンチにすわったら、白い鳩が一羽、目の前に降りてきた。', { run: g => g.boku.invent('鳩', '白・目が赤い') }),
        L('すっごく白くて、目が赤かった。'),
        L('鳩はぼくを見て言った。 「そんなに犬がほしいのか？」'),
        L('え、しゃべった。 でも、なぜかあんまり驚かなかった。', { run: g => g.boku.invent('魔法', null, '外生: 理由は問わない', '@') }),
        L('「ほしいよ。かわいいもん」'),
        L('すると鳩は羽を広げて言った。 「じゃあ、お前を犬にしてやろう」')],
      choice: () => ({ prompt: '鳩が羽を広げている。', options: [
        { label: '犬にしてもらう', next: 'S3',
          run: g => { g.act('犬になることを受けた'); g.boku.recede('僕[人]', '人であった僕は○として残る'); },
          lines: [L('次の瞬間、ぼくは犬になっていた。', { run: g => g.boku.echo('僕[人]', '僕[犬]') }), L('たぶんビーグル。耳がでかいやつ。')] },
        { label: 'いらない、と言う', next: 'A_no',
          run: g => g.act('犬になることを断った'),
          lines: [L('「いらない」って、思わず言った。'), L('鳩は首をかしげて、「そうか」と言った。'), L('それだけだった。なにも起きなかった。')] }] }) },

    A_no: { title: 'ベンチ', mood: 'park', bgm: 'park', motifs: ['park', 'pigeon'], next: 'S5',
      lines: () => [
        L('鳩は羽をたたんで、ベンチのうしろに歩いていった。'),
        L('ぼくはしばらく、そこにすわっていた。'),
        L('お母さん、まだ泣いてるかな。', { run: g => { g.boku.observe('母の涙', '泣いてるかな'); g.boku.remember('僕[人]'); } }),
        L('ぼくは家に帰ることにした。')] },

    S3: { title: '犬の世界', mood: 'dog', bgm: 'dog', motifs: ['park', 'dog'], next: 'S4',
      lines: () => [
        L('すごかった。 走るのがめちゃくちゃ速い。 ジャンプもできる。 鼻がよくて、なんか全部わかる。',
          { run: g => { g.rec('走る'); g.rec('ジャンプ'); g.rec('鼻がいい'); } }),
        L('学校のにおい、商店街のにおい、 おじさんの家の方向までわかる。',
          { run: g => { g.rec('匂い:学校'); g.rec('匂い:商店街'); g.rec('匂い:おじさんの家'); } }),
        L('これはもう、犬最高だと思った。'),
        L('公園をぐるぐる走って、知らない道にも行って、 ちょっと迷ったけど、なんか楽しかった。', { run: g => g.rec('迷った') }),
        L('途中で川を飛び越えようとして落ちたり、 猫ににらまれて逃げたりしたけど、',
          { run: g => { g.rec('川に落ちた'); g.rec('猫ににらまれた'); } }),
        L('まあ犬だし、そういうもんだと思った。')] },

    S4: { title: '気づき', mood: 'dusk', bgm: 'dusk', motifs: ['park', 'dog'], next: 'S5',
      lines: () => [
        L('でも、ふと思った。'),
        L('お母さん、まだ泣いてるかな。', { fx: 'soft',
          run: g => { g.boku.observe('母の涙', '泣いてるかな'); g.boku.remember('僕[人]'); } })] },

    S5: { title: '帰宅', mood: 'home', bgm: 'home', motifs: ['home', 'mother'],
      lines: g => g.has('犬になることを受けた') ? [
        L('ぼくは家に戻った。 ドアは開けるのが大変だったけど、なんとか入れた。', { run: g => g.rec('帰宅') }),
        L('自分の部屋でベッドに飛び乗って、シーツにくるまった。'),
        L('はだかだったけど、毛があったから、ガサガサだけど、最高だ。'),
        L('しばらくして、お母さんが部屋の前に来た。'),
        L('「私のこと、きらい？」'),
        L('ちょっと困った。 さっきは大きらいだったけど、今はまあ、そこまででもない。')] : [
        L('ぼくは家に戻った。', { run: g => g.rec('帰宅') }),
        L('自分の部屋でベッドにもぐって、シーツにくるまった。'),
        L('しばらくして、お母さんが部屋の前に来た。'),
        L('「私のこと、きらい？」'),
        L('ちょっと困った。 さっきは大きらいだったけど、今はまあ、そこまででもない。')],
      choice: () => ({ prompt: 'どう答える？', options: [
        { label: '「そんなに」', run: g => { g.act('そんなにと答えた'); g.boku.attend('母の涙'); },
          lines: [L('「そんなに」'), L('って答えた。そしたらお母さんはまた泣いた。'),
            L('なんでだよ。', { run: g => { g.boku.decay('母の涙'); g.rec('なんでだよ');
              g.boku.report('「そんなに」の意味', '僕(軽い否定)', '○', 0.6);
              g.boku.report('「そんなに」の意味', '母(まだ好きじゃない)', '●', 0.6); g.boku.resolve('「そんなに」の意味'); } })] },
        { label: '「ううん」', run: g => { g.act('ううんと答えた'); g.boku.attend('母の涙'); },
          lines: [L('「ううん」って答えた。'), L('お母さんは少し黙って、「そう」って言った。 泣かなかった。'),
            L('ちょっと笑ったような気もしたけど、よくわからない。', { run: g => {
              g.boku.report('「ううん」の意味', '僕(否定)', '●', 0.9);
              g.boku.report('「ううん」の意味', '母(読み切れない)', '●', 0.5); g.boku.resolve('「ううん」の意味'); } })] },
        { label: '黙る', run: g => { g.act('黙った'); g.boku.attend('母の涙'); },
          lines: [L('ぼくは、なにも言わなかった。 お母さんも、なにも言わなかった。'),
            L('しばらくして、お母さんは小さく息をして、そのまま立っていた。', { run: g => {
              g.boku.decay('母の涙');
              g.boku.report('黙ったことの意味', '僕(言葉が出ない)', '○', 0.5);
              g.boku.report('黙ったことの意味', '母(答えたくない)', '●', 0.5); g.boku.resolve('黙ったことの意味'); } })] }] }),
      next: g => g.has('犬になることを受けた') ? 'S6' : 'S10_no' },

    S6: { title: '花', mood: 'flower', bgm: 'flower', motifs: ['park', 'dog', 'flower'],
      lines: () => [
        L('そのあとね、ぼくは犬のまま、また外に出た。 なんとなく。', { run: g => g.rec('外に出た') }),
        L('そしたらね、家の前の街に、小さい花が咲いていた。', { run: g => g.boku.invent('花', 'しょぼい') }),
        L('すごく小さくて、正直しょぼかった。')],
      choice: () => ({ prompt: '小さい花が、足もとに咲いている。', options: [
        { label: 'くわえる', next: 'S7', run: g => g.act('花をくわえた'),
          lines: [L('でも、なんか気になったから、くわえた。'),
            L('理由はよくわからない。 犬だからかもしれない。', { run: g => g.rec('くわえた理由') })] },
        { label: 'くわえない', next: 'S7_no', run: g => g.act('花を見送った'),
          lines: [L('でも、なんか気になったけど、くわえなかった。'),
            L('理由はよくわからない。 犬だからかもしれない。', { run: g => g.rec('くわえなかった理由') })] }] }) },

    S7: { title: '花を渡す', mood: 'flower', bgm: 'warm', motifs: ['home', 'mother', 'flower'], next: 'S8',
      lines: () => [
        L('家に戻って、その花をお母さんの前に置いた。', { run: g => g.act('花を渡した') }),
        L('お母さんはびっくりして、 ちょっと笑った。'),
        L('「……ありがとう」', { run: g => g.boku.combine('僕[犬]', 'お母さん', '仲直り') }),
        L('え、これで？'),
        L('花なんて、そのへんに生えてるのに。 しかもめちゃくちゃ小さいのに。へんなの。', { run: g => g.rec('母の涙が止まった理由') }),
        L('でも、お母さんはもう泣いてなかった。', { fx: 'soft', run: g => g.boku.recede('母の涙', '泣いていない。去ったが痕跡は残る') })] },

    S7_no: { title: '手ぶらで', mood: 'home', bgm: 'home', motifs: ['home', 'mother'], next: 'S8',
      lines: () => [
        L('家に戻った。 ぼくは、なにも持っていなかった。', { run: g => g.rec('手ぶらで帰った') }),
        L('お母さんは、部屋の前で、ぼくを見ていた。 まだ目が赤かった。'),
        L('なにか言おうとしたけど、犬だから、ワンとしか言えなかった。'),
        L('お母さんは小さく息をして、「ごはんにしようか」って言った。'),
        L('なんか、ちがう。 でも、ぼくは、どうしていいかわからなかった。')] },

    S8: { title: '人に戻る', mood: 'dusk', bgm: 'dusk', motifs: ['home', 'mother'], next: 'S9',
      lines: () => [
        L('そのあと、気がついたら、ぼくは人に戻っていた。', { fx: 'soft',
          run: g => { g.boku.recede('僕[犬]'); g.boku.echo('僕[人]', "僕'[人]"); } }),
        L('お母さんはぼくの頭をなでて、 「犬は、もう少し大きくなってからね」って言った。', { run: g => {
          g.boku.report('飼う犬', '母(もう少し大きくなってから)', '◫', 0.55);
          g.boku.report('飼う犬', '僕(明日買いに行けるかも)', '●', 0.45); g.boku.resolve('飼う犬'); } })] },

    S9: { title: 'まあ、いいや', mood: 'home', bgm: 'warm', motifs: ['home'], next: 'S10',
      lines: g => [
        L('まあ、いいや。'),
        g.has('花を渡した')
          ? L('だってさ、 しょぼい花で機嫌なおるなら、 次はもっといい花持ってくればいいじゃん。', { run: g => {
              g.boku.invent('母の機嫌', 'しょぼい花で直る'); g.boku.observe('母の機嫌', '花で直るもの');
              g.boku.observe('母の涙', '機嫌のもの。花で直る'); } })
          : L('だってさ、 花でもなんでも持っていけばよかったのかな、ってちょっと思った。', { run: g => g.boku.observe('母の涙', '花でも持っていけばよかったのかも') }),
        L('それに、犬になる方法も、もう知ってるし。', { run: g => { g.boku.invent('犬になる方法を知っている'); g.boku.observe('犬になる方法を知っている', '鳩にもう一回頼めばいい'); } }),
        L('とりあえず今日はラッキーだ。'),
        L('明日、犬買いに行けるかもしれないし。')] },

    S10: { title: '翌日', mood: 'park', bgm: 'park', motifs: ['park', 'pigeon'], next: 'END',
      lines: () => [L('次の日公園を通ったら、白い鳩が降りてきた。 なんか偉そうだった。')],
      choice: () => ({ prompt: '鳩がこっちを見ている。', options: [
        { label: 'もう一回、犬にしてよ、と頼む', next: 'END', fx: 'poo',
          run: g => g.act('もう一回頼んだ'),
          lines: [L('「もう一回、犬にしてよ」 って僕は言った。'),
            L('鳩はこっちを見て、 「ポー」 って鳴いて、どっかに飛んでった。', { fx: 'poo', run: g => {
              g.boku.recede('鳩', '飛んでいった'); g.boku.seal('魔法', true, '回復の手段が、僕にも鳩にも無い');
              g.boku.report('魔法は本当にあったのか', '僕の語り(あった)', '●', 0.6);
              g.boku.report('魔法は本当にあったのか', '翌日の鳩(ただの鳩)', '○', 0.55); g.boku.resolve('魔法は本当にあったのか'); } }),
            L('なんだ。ただの鳩か。')] },
        { label: '黙って通り過ぎる', next: 'END',
          run: g => g.act('頼まなかった'),
          lines: [L('ぼくは、なにも言わなかった。'),
            L('鳩はしばらくこっちを見ていて、 「ポー」 って鳴いて、どっかに飛んでった。', { fx: 'poo', run: g => {
              g.boku.recede('鳩', '飛んでいった');
              g.boku.report('魔法は本当にあったのか', '僕の語り(あった)', '●', 0.6);
              g.boku.report('魔法は本当にあったのか', '翌日の鳩(ただの鳩)', '○', 0.55); g.boku.resolve('魔法は本当にあったのか'); } }),
            L('なんだ。ただの鳩か。')] }] }) },

    S10_no: { title: '翌日', mood: 'park', bgm: 'park', motifs: ['park', 'pigeon'], next: 'END',
      lines: () => [
        L('次の日公園を通ったら、白い鳩が降りてきた。 なんか偉そうだった。'),
        L('ぼくは、なにも言わなかった。'),
        L('鳩はこっちを見て、 「ポー」 って鳴いて、どっかに飛んでった。', { fx: 'poo', run: g => {
          g.rec('昨日のこと'); g.boku.recede('鳩', '飛んでいった');
          g.boku.report('魔法は本当にあったのか', '僕の記憶(しゃべった)', '●', 0.6);
          g.boku.report('魔法は本当にあったのか', '翌日の鳩(ただの鳩)', '○', 0.55); g.boku.resolve('魔法は本当にあったのか'); } }),
        L('なんだ。ただの鳩か。')] }
  };
}

/* ---------------- ゲーム本体 ---------------- */
class Game {
  constructor(onEvent) {
    this.onEvent = onEvent || (() => {});
    this.boku = new Store('僕', this.onEvent); this.yomi = new Store('読者', this.onEvent);
    this.scenes = makeScenes(); this.cur = null; this.queue = []; this.li = 0;
    this.pendingChoice = null; this.choiceDone = false; this.nextOverride = null;
    this.fired = new Set(); this.choices = []; this.visited = []; this.ended = false;
  }
  act(name, note) { return this.boku.record('act:' + name, note || name); }
  rec(name, note) { return this.boku.record('記:' + name, note || name); }
  has(name) { const e = this.boku.ents.get('act:' + name); return !!e && e.phase === '●'; }
  _enter(id) {
    this.cur = this.scenes[id]; this.curId = id; const s = this.cur;
    this.boku.scene = this.yomi.scene = s.title; this.visited.push({ id, title: s.title });
    if (s.onEnter) s.onEnter(this);
    this.queue = typeof s.lines === 'function' ? s.lines(this) : s.lines; this.li = 0;
    this.choiceDone = false; this.nextOverride = null; this.pendingChoice = null;
    return { type: 'scene', id, title: s.title, mood: s.mood, bgm: s.bgm, motifs: s.motifs };
  }
  step() {
    if (this.ended) return { type: 'end' };
    if (!this.cur) return this._enter('S1');
    if (this.pendingChoice) return { type: 'choice', prompt: this.pendingChoice.prompt, options: this.pendingChoice.options.map(o => o.label) };
    if (this.li < this.queue.length) {
      const l = this.queue[this.li++]; if (l.run) l.run(this);
      return { type: 'line', text: l.t, fx: l.fx };
    }
    const s = this.cur;
    if (s.choice && !this.choiceDone) {
      this.pendingChoice = s.choice(this);
      return { type: 'choice', prompt: this.pendingChoice.prompt, options: this.pendingChoice.options.map(o => o.label) };
    }
    this.runPatterns(); this.boku.tick(3); this.yomi.tick(3);
    let nx = this.nextOverride || (typeof s.next === 'function' ? s.next(this) : s.next);
    if (!nx || nx === 'END') { this.ended = true; this.runPatterns(); return { type: 'end' }; }
    return this._enter(nx);
  }
  choose(i) {
    const o = this.pendingChoice.options[i];
    this.choices.push({ prompt: this.pendingChoice.prompt, label: o.label });
    if (o.run) o.run(this);
    this.queue = this.queue.concat(o.lines || []); this.pendingChoice = null; this.choiceDone = true;
    this.nextOverride = o.next || null;
  }
  /* 作者側パターン: プレイヤー(僕)の記録に照らして、読者側にだけ＊を付ける */
  runPatterns() {
    const b = this.boku, y = this.yomi, F = this.fired;
    const once = (k, fn) => { if (!F.has(k)) { F.add(k); fn(); } };
    const mark = (act, reading) => once('m:' + act, () => { y.invent('act:' + act); y.observe('act:' + act, reading); });
    if (this.has('きらいと言った') && b.ents.get('母の涙')) once('P1', () => {
      y.invent('母の涙'); y.observe('母の涙', '子の拒絶に、母が傷ついた'); mark('きらいと言った', '子の拒絶'); });
    if (this.has('犬になることを受けた')) mark('犬になることを受けた', '物語が動いた');
    if (this.has('犬になることを断った')) mark('犬になることを断った', '何も起きなかったことが、あとで効く');
    if (this.has('そんなにと答えた')) mark('そんなにと答えた', '誤読の種');
    if (this.has('ううんと答えた')) mark('ううんと答えた', '行き違いがほどけはじめる');
    if (this.has('黙った')) mark('黙った', '宙づりのまま進む');
    if (this.has('花を渡した')) once('P2', () => {
      y.recede('母の涙', '泣き止んだ(去ったが残る)'); y.invent('act:花を渡した');
      y.observe('act:花を渡した', '母に向かった事実'); y.observe('母の涙', '何かを受け取って、止まった');
      y.invent('記:母の涙が止まった理由'); y.observe('記:母の涙が止まった理由', '僕が母に向かったから'); });
    if (this.has('もう一回頼んだ')) mark('もう一回頼んだ', '魔法が本当かを、確かめにいった');
    if (this.has('頼まなかった')) mark('頼まなかった', '確かめないまま、終えた');
    if (this.has('花を見送った')) once('P2b', () => y.observe('母の涙', '止まらないまま。誰も受け取らなかった'));
    if (y.ents.has('母の涙')) y.attend('母の涙');   // 作者は母の涙から目を離さない
  }
  state() {
    const dump = s => [...s.ents.values()].map(e => ({ name: e.name, phase: e.phase, meaning: e.meaning,
      absence: e.absence, kind: e.kind, last: e.history.length ? e.history[e.history.length - 1].note : '' }));
    return { boku: dump(this.boku), yomi: dump(this.yomi) };
  }
  readings(store, name) { const e = store.ents.get(name); return e ? e.history.filter(h => h.op === 'P1+S1').map(h => h.note) : []; }
  review() {
    const b = this.boku, y = this.yomi;
    const bes = [...b.ents.values()];
    const meaningless = bes.filter(e => e.kind === 'record' && e.meaning === MEAN.NONE &&
      !(y.ents.get(e.name) && y.ents.get(e.name).meaning !== MEAN.NONE)).map(e => e.name.replace(/^(act:|記:)/, ''));
    const shared = [...b.ents.keys()].filter(n => y.ents.has(n) && this.readings(b, n).length && this.readings(y, n).length);
    return {
      route: this.choices, scenes: this.visited.map(v => v.title),
      onlyReader: bes.filter(e => e.meaning === MEAN.NONE && e.kind === 'record' && y.ents.get(e.name) && y.ents.get(e.name).meaning !== MEAN.NONE)
        .map(e => ({ name: e.name.replace(/^(act:|記:)/, ''), reading: this.readings(y, e.name).slice(-1)[0] })),
      readingPairs: shared.map(n => ({ name: n, boku: this.readings(b, n), yomi: this.readings(y, n) })),
      receded: bes.filter(e => e.phase === '○').map(e => e.name),
      unresolved: b.unresolved().map(([n, srcs]) => ({ name: n, sources: srcs.map(([s, [p]]) => `${s} → ${p}`) })),
      sealed: bes.filter(e => e.phase === '⊘').map(e => e.name),
      open: bes.filter(e => e.phase === '◫' && e.kind !== 'question').map(e => e.name),
      meaningless
    };
  }
  exportPrompt() {
    const r = this.review(), b = this.boku;
    const ents = [...b.ents.values()].filter(e => !e.name.startsWith('act:') && !e.name.startsWith('記:') && e.kind !== 'question');
    const tag = e => `${e.phase} ${e.name}${e.meaning === MEAN.SIG ? ' ＊' : e.meaning === MEAN.DIL ? ' ？' : ''}${e.absence !== ABS.NONE ? ` [${e.absence}]` : ''}`;
    return [
      'あなたは短編小説の書き手です。以下の状態表を正本とし、これと矛盾しないように、物語の続き(翌々日の場面)を400字ほどで書いてください。',
      '語り手は「僕」(小学生)。一人称、ひらがな多めの口語で、起きたことを自分なりに解釈して語ります。',
      '', '【記号】', '● いま存在する / ○ 去ったが痕跡は残る / ◫ まだ現れていない・決まっていない / ⊘ 僕には存在しない(語り手は知らない)',
      '≟ 決着していない事柄 / ＊ 意味が付いたもの', '',
      '【規則】',
      '1. ○のものを、そのまま登場させない。戻すなら「似ているが別のもの」として戻す。',
      '2. ≟は、あなたが決着させない。語り手も決めきれないまま語る。',
      '3. 「意味なしの記録」を伏線にしない。思い出すとしても、ただの出来事として触れるだけにする。',
      '4. ⊘は、語り手に見えない。語り手の知識として書かない。',
      '', '【現在の状態】', ...ents.map(tag),
      '', '【決着していないこと(≟)】', ...(r.unresolved.length ? r.unresolved.map(u => `- ${u.name}: ${u.sources.join(' / ')}`) : ['- なし']),
      '', '【意味が付いたもの】', ...r.readingPairs.map(p => `- ${p.name}  僕の読み: ${p.boku.join(' → ')}  /  作者の読み: ${p.yomi.join(' → ')}`),
      '', '【僕には意味がなく、作者側だけが意味を認めたもの】', ...(r.onlyReader.length ? r.onlyReader.map(o => `- ${o.name}: ${o.reading}`) : ['- なし']),
      '', '【意味なしの記録(伏線にしない)】', ...(r.meaningless.length ? r.meaningless.map(n => `- ${n}`) : ['- なし']),
      '', '【プレイヤーの選択】', ...r.route.map(c => `- ${c.prompt} → ${c.label}`)
    ].join('\n');
  }
}
if (typeof module !== 'undefined') module.exports = { Game, Store, TMError };
