// Runs the scenarios: shows a card, waits for an answer, gives gentle feedback.
{
  const $ = id => document.getElementById(id);
  const { S, move } = Scene;

  // ------------------------------------------------------------ settings
  const LEVELS = ['Off', 'Low', 'Medium', 'High'];
  const FIELDS = [
    ['prompts', 'Prompt style', 'How each card speaks to the child.', { question: 'Question', instruction: 'Short instruction', picture: 'Picture only' }],
    ['help', 'How much help', 'Give less help as your child learns the steps.', { show: 'Show every card', wait: 'Child picks the next step, answer shown after a pause', pick: 'Child picks the next step alone' }],
    ['sound', 'Sound', 'The train, siren and dog. They always fade in.', LEVELS],
    ['traffic', 'Traffic', 'How many cars and bikes there are.', LEVELS],
    ['crowd', 'People', 'How many people are around.', LEVELS],
    ['clutter', 'Visual detail', 'Signs, colors and small objects.', LEVELS],
    ['speed', 'Speed', 'How fast things move.', { slow: 'Slow', normal: 'Normal', fast: 'Fast' }],
    ['voice', 'Read cards aloud', '', null]
  ];
  const set = { prompts: 'question', help: 'show', sound: 0, traffic: 1, crowd: 1, clutter: 1, speed: 'slow', voice: false };
  try { // keep only values the form knows
    const saved = JSON.parse(localStorage.getItem('street-practice') || '{}');
    for (const [k, , , options] of FIELDS) if (options ? options[saved[k]] !== undefined : typeof saved[k] === 'boolean') set[k] = saved[k];
  } catch { /* storage unavailable: use the defaults */ }
  const pace = () => ({ slow: 1.5, normal: 1, fast: .7 })[set.speed];

  function apply() {
    S.traffic = +set.traffic; S.crowd = +set.crowd; S.clutter = +set.clutter; Scene.speed = 1 / pace(); Sound.level(+set.sound);
    if (!set.voice && window.speechSynthesis) speechSynthesis.cancel();
    try { localStorage.setItem('street-practice', JSON.stringify(set)); } catch { /* not saved */ }
  }

  // ------------------------------------------------------------ sound (all synthesized)
  const Sound = (() => {
    let ctx, out, level = 0, playing = null;
    function start() {
      if (!ctx) try { ctx = new AudioContext(); out = ctx.createGain(); out.gain.value = level * .07; out.connect(ctx.destination); } catch { return false; }
      ctx.resume(); return true;
    }
    function stop() { if (playing) { const p = playing; playing = null; p.gain.gain.linearRampToValueAtTime(0, ctx.currentTime + .8); setTimeout(() => p.nodes.forEach(n => n.stop()), 900); } }
    function play(kind) {
      if (!level || !start()) return;
      stop();
      const gain = ctx.createGain(), nodes = [], now = ctx.currentTime;
      gain.gain.setValueAtTime(0, now); gain.gain.linearRampToValueAtTime(1, now + 2.5); // never starts at full volume
      gain.connect(out);
      if (kind === 'truck') {
        const o = ctx.createOscillator(), l = ctx.createOscillator(), d = ctx.createGain();
        o.type = 'triangle'; o.frequency.value = 620; l.frequency.value = .22; d.gain.value = 190; l.connect(d).connect(o.frequency); o.connect(gain); nodes.push(o, l);
      } else {
        const b = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate), v = b.getChannelData(0);
        if (kind === 'dog') for (const at of [0, .35, 1.2]) for (let i = 0; i < ctx.sampleRate * .16; i++) { const s = i / ctx.sampleRate; v[Math.floor(at * ctx.sampleRate) + i] = Math.sin(6.283 * (430 - 1100 * s) * s) * Math.sin(Math.PI * s / .16) + (Math.random() - .5) * .25 * Math.sin(Math.PI * s / .16); }
        else for (let i = 0; i < v.length; i++) v[i] = (Math.random() * 2 - 1) * (.7 + .3 * Math.sin(i / ctx.sampleRate * Math.PI * 6));
        const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(); src.buffer = b; src.loop = true; f.type = 'lowpass'; f.frequency.value = kind === 'dog' ? 1800 : 260;
        const boost = ctx.createGain(); boost.gain.value = kind === 'dog' ? 1 : 3; src.connect(f).connect(boost).connect(gain); nodes.push(src);
      }
      nodes.forEach(n => n.start()); playing = { gain, nodes };
    }
    return { play, stop, level(v) { level = v; if (out) out.gain.linearRampToValueAtTime(v * .07, ctx.currentTime + .3); if (!v && playing) stop(); } };
  })();

  function say(words) {
    if (!set.voice || !window.speechSynthesis) return;
    speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(words); u.rate = .85; speechSynthesis.speak(u);
  }

  // ------------------------------------------------------------ cards and answers
  let run = 0; // changes when a scene is left, which ends anything still waiting
  const live = async (mine, promise) => { const v = await promise; if (mine !== run) throw 'left'; return v; };
  const pause = s => new Promise(r => setTimeout(r, s * 1000 * pace()));

  function showCard(card) {
    const wordless = set.prompts === 'picture';
    $('card').classList.toggle('wordless', wordless);
    $('picture').innerHTML = PICTURES(card.picture);
    const words = wordless ? '' : card[set.prompts];
    $('words').textContent = words;
    $('picture').setAttribute('role', 'img'); $('picture').setAttribute('aria-label', card.question);
    if (words) say(words);
  }
  function tell(words) { $('feedback').textContent = words; if (words) say(words); }

  // options: [{ id, label, picture, adult }]
  function choose(options, tiles) {
    return new Promise(done => {
      const box = $('answers'); box.className = tiles ? 'tiles' : ''; box.replaceChildren();
      for (const o of options) {
        const b = document.createElement('button'), bare = set.prompts === 'picture' && !o.adult;
        b.innerHTML = PICTURES(o.picture); b.dataset.id = o.id; b.classList.toggle('adult', !!o.adult); b.classList.toggle('wordless', bare);
        if (bare) b.setAttribute('aria-label', o.label); else b.append(o.label);
        b.onclick = () => { box.replaceChildren(); $('hint').hidden = true; done(o.id); };
        box.append(b);
      }
    });
  }
  const YES_NO = [{ id: 'yes', label: 'Yes', picture: 'yes' }, { id: 'no', label: 'No', picture: 'no' }];

  function scenario(key) {
    const mine = run, cards = SCENARIOS[key].cards, find = id => cards.find(c => c.id === id);
    let slips = 0;

    // With less help, the child first works out which step comes next.
    async function step(id) {
      const card = find(id);
      if (set.help !== 'show') {
        $('card').classList.remove('wordless');
        $('picture').innerHTML = PICTURES('more'); $('picture').setAttribute('aria-label', 'What is next?');
        $('words').textContent = set.prompts === 'picture' ? '' : 'What do you do next?';
        for (let first = true; ; first = false) {
          const tiles = [...cards].sort((a, b) => a.tile.localeCompare(b.tile)).map(c => ({ id: c.id, label: c.tile, picture: c.picture }));
          const picked = choose(tiles, true), reveal = () => $('answers').querySelector(`[data-id=${id}]`)?.classList.add('shown');
          const timer = set.help === 'wait' && first ? setTimeout(reveal, 6000) : 0;
          if (!first) reveal();
          $('hint').hidden = false; $('hint').onclick = () => { slips++; reveal(); };
          const got = await live(mine, picked); clearTimeout(timer);
          if (got === id) break;
          slips++; tell('Not that one yet. Look for the yellow edge.');
        }
        tell('');
      }
      showCard(card); return card;
    }
    const wait = s => live(mine, pause(s));
    const go = (obj, k, to, s) => live(mine, move(obj, k, to, s * pace()));
    const pick = o => live(mine, choose(o));
    // Ask until the answer matches. A miss is never a buzzer: just look again.
    async function ask(options, right, again, onMiss) {
      for (;;) {
        const got = await pick(options);
        if (got === right) { S.ring = null; return; }
        slips++; tell(again); onMiss?.();
      }
    }
    return { step, wait, go, pick, ask, tell, card: id => showCard(find(id)), live: p => live(mine, p), slips: () => slips };
  }

  // ------------------------------------------------------------ scenes
  const chance = [0, .4, .65, .9];

  async function crossing(x) {
    Object.assign(S, { walk: Math.random() < .3, pan: 0, step: 0, cars: { left: null, right: null }, turner: null });
    await x.step('stop');
    await x.pick([{ id: 'ok', label: 'My feet are behind the curb', picture: 'feet' }]);
    x.tell('Good stopping.'); await x.wait(1);

    await x.step('signal');
    if (!S.walk) {
      await x.ask(YES_NO, 'yes', 'Look at the yellow circle. The hand is red.', () => { S.ring = 'signal'; });
      x.tell('Yes. A red hand means wait.'); await x.wait(4);
      S.walk = true; x.tell('Something changed. Look at the signal again.'); x.card('signal');
    }
    await x.ask(YES_NO, 'no', 'Look at the yellow circle. It shows a walking person.', () => { S.ring = 'signal'; });
    x.tell('Right, it is a walking person. Now we look for cars.'); await x.wait(1.5);

    for (const side of ['left', 'right']) {
      await x.step(side); x.tell('');
      const car = Math.random() < chance[S.traffic] ? { k: 0 } : null;
      S.cars[side] = car;
      await x.go(S, 'pan', side === 'left' ? -1 : 1, 1.4);
      if (car) {
        const arriving = x.go(car, 'k', .5, 3); arriving.catch(() => {});
        await x.ask(YES_NO, 'yes', 'Look again. A yellow taxi is coming.');
        x.tell('Yes, a car is moving. We wait.');
        await arriving; await x.go(car, 'k', 1, 3); await x.wait(.6);
        x.tell('Look again.'); x.card(side);
        await x.ask(YES_NO, 'no', 'Look at the taxi. It stopped at the white line.');
        x.tell('Right, it stopped.');
      } else {
        await x.ask(YES_NO, 'no', 'Look again. No car is moving on this side.');
        x.tell('Right, no car is moving.');
      }
      await x.wait(1.2);
    }
    await x.go(S, 'pan', 0, 1.4); S.cars.left = S.cars.right = null;

    await x.step('turning'); x.tell('');
    if (Math.random() < chance[S.traffic]) {
      const t = S.turner = { kind: Math.random() < .5 ? 'bike' : 'taxi', k: 0 };
      const coming = x.go(t, 'k', 1, 3); coming.catch(() => {});
      await x.ask(YES_NO, 'yes', `Look at the road on the right. A ${t.kind} is turning.`);
      x.tell(`Yes, a ${t.kind}. We wait for it.`);
      await coming; await x.go(t, 'k', 4.6, 4); S.turner = null;
      x.tell('Look again.'); x.card('turning');
    }
    await x.ask(YES_NO, 'no', 'Look again. Nothing is turning now.');
    x.tell('Right, nothing is turning.'); await x.wait(1.2);

    await x.step('grownup'); x.tell('Tell your grown-up what you saw.');
    await x.pick([{ id: 'ok', label: 'Grown-up: tap to cross together', picture: 'together', adult: true }]);
    x.tell('Walking across together.');
    await x.go(S, 'step', 1, 5);
    return 'You reached the other side.';
  }

  async function noise(x) {
    const kinds = { train: 'Train', truck: 'Fire truck', dog: 'Dog' }, kind = Object.keys(kinds)[Math.floor(Math.random() * 3)];
    Object.assign(S, { noise: null, noiseX: kind === 'truck' ? -.4 : 1.1, breath: false });
    x.tell('A loud sound is going to start.'); await x.wait(2.5); // always warned first
    S.noise = kind; Sound.play(kind);
    if (kind !== 'dog') await x.go(S, 'noiseX', kind === 'train' ? -.1 : .3, 4);
    x.tell('');
    await x.step('notice');
    await x.pick([{ id: 'yes', label: 'Yes, it is loud', picture: 'ear' }]);
    await x.step('what');
    await x.ask(Object.entries(kinds).map(([id, label]) => ({ id, label, picture: id })), kind, { train: 'Look up at the tracks.', truck: 'Look at the road.', dog: 'Look behind the fence.' }[kind]);
    x.tell({ train: 'Yes, a train. Trains are loud when they go over.', truck: 'Yes, a fire truck. It is going to help someone.', dog: 'Yes, a dog. It is barking behind a fence.' }[kind]); await x.wait(2);
    await x.step('far');
    await x.ask(YES_NO, 'no', { train: 'The train is up on the tracks.', truck: 'The truck is in the road.', dog: 'The dog is behind the fence.' }[kind]);
    x.tell({ train: 'Right. It stays up on the tracks.', truck: 'Right. It stays in the road.', dog: 'Right. It is behind the fence.' }[kind]); await x.wait(1.5);
    for (let first = true; ; first = false) {
      if (first) await x.step('help'); else x.card('help');
      x.tell('Any of these is a good choice.');
      const how = await x.pick([{ id: 'ears', label: 'Cover my ears', picture: 'ears' }, { id: 'breath', label: 'Slow breaths', picture: 'breath' }, { id: 'headphones', label: 'Headphones', picture: 'headphones' }, { id: 'hold', label: 'Hold a hand', picture: 'together' }]);
      Sound.stop();
      if (how === 'breath') { Scene.restartClock(); S.breath = true; x.tell('Breathe with the circle.'); await x.live(new Promise(r => setTimeout(r, 16000))); S.breath = false; }
      else { x.tell({ ears: 'Hands over your ears. That makes it quieter.', headphones: 'Headphones on. That makes it quieter.', hold: 'Hold a hand. You are not alone.' }[how]); await x.wait(4); }
      if (S.noise && kind !== 'dog') { x.tell('The noise is going away.'); await x.go(S, 'noiseX', kind === 'train' ? -1.5 : 1.2, 4); }
      S.noise = null; x.tell('It is quiet now.');
      if (first) await x.step('ready'); else x.card('ready');
      if (await x.pick([{ id: 'yes', label: 'I feel ready', picture: 'yes' }, { id: 'more', label: 'I need more time', picture: 'more' }]) === 'yes') break;
    }
    return 'You found something that helps.';
  }

  async function line(x) {
    Object.assign(S, { queue: 1 + S.crowd, paid: false, me: null, ring: null });
    await x.step('end');
    await x.ask([{ id: 'front', label: 'At the counter', picture: 'snack' }, { id: 'end', label: 'Behind the last person', picture: 'line' }], 'end', 'Look for the circle on the floor, behind the last person.', () => { S.ring = 'end'; });
    S.me = -80; await x.go(S, 'me', 618 - S.queue * 118, 3);
    x.tell('You are in line.'); await x.wait(1);
    for (let first = true; S.queue > 0; first = false) {
      if (first) await x.step('front'); else x.card('front');
      await x.ask(YES_NO, 'yes', 'Look in front of you. Someone is there.');
      x.tell('Yes, so we wait.'); await x.wait(5);
      S.queue--; x.tell('The line moved. Take a step.');
      await x.go(S, 'me', 618 - S.queue * 118, 1.5); await x.wait(.8);
    }
    await x.step('turn'); x.tell('');
    await x.ask([{ id: 'yes', label: 'Yes, my turn', picture: 'snack' }, { id: 'no', label: 'No, still waiting', picture: 'person' }], 'yes', 'Look in front of you. Nobody is there now.');
    S.paid = true; x.tell('Your snack is on the counter.'); await x.wait(1.5);
    await x.step('thanks'); x.tell('Any of these is a good choice.');
    await x.pick([{ id: 'say', label: 'Say it', picture: 'talk' }, { id: 'wave', label: 'Wave', picture: 'wave' }, { id: 'nod', label: 'Nod', picture: 'yes' }]);
    x.tell('The cashier waves back.'); await x.wait(1.5);
    return 'You waited and got your snack.';
  }

  // ------------------------------------------------------------ moving between screens
  const PLAY = { crossing, noise, line };
  const LABEL = { crossing: 'A New York crosswalk with a walk signal on the far side', noise: 'A sidewalk under elevated train tracks', line: 'Inside a bodega, with a line at the counter' };
  const NEXT_HELP = { show: 'wait', wait: 'pick' };

  function leave() { run++; Scene.stopAll(); Sound.stop(); if (window.speechSynthesis) speechSynthesis.cancel(); $('hint').hidden = true; S.ring = null; S.breath = false; }
  function menu() {
    leave(); Object.assign(S, { place: 'crossing', walk: false, pan: 0, step: 0, turner: null });
    $('menu').hidden = false; $('play').hidden = true; $('home').hidden = true; tell('');
    $('scene').setAttribute('aria-label', 'A quiet New York street with a walk signal');
  }
  async function play(key) {
    leave(); const mine = run;
    S.place = key; $('menu').hidden = true; $('play').hidden = false; $('home').hidden = false; tell('');
    $('scene').setAttribute('aria-label', LABEL[key]);
    showCard({ picture: SCENARIOS[key].cards[0].picture, question: SCENARIOS[key].title, instruction: SCENARIOS[key].title }); $('answers').replaceChildren();
    try {
      const x = scenario(key), done = await PLAY[key](x);
      if (mine !== run) return;
      $('card').classList.remove('wordless'); $('picture').innerHTML = PICTURES('yes'); $('picture').setAttribute('aria-label', 'Finished'); $('words').textContent = done; tell('');
      const options = [{ id: 'again', label: 'Practice again', picture: 'more' }, { id: 'menu', label: 'Pick another', picture: 'look' }];
      if (x.slips() === 0 && NEXT_HELP[set.help]) options.push({ id: 'less', label: 'Grown-up: try less help', picture: 'together', adult: true });
      const next = await live(mine, choose(options));
      if (next === 'less') { set.help = NEXT_HELP[set.help]; form(); apply(); }
      next === 'menu' ? menu() : play(key);
    } catch (e) { if (e !== 'left') throw e; }
  }

  function form() {
    $('form').innerHTML = FIELDS.map(([k, name, note, options]) => options
      ? `<label for="set-${k}">${name}<small>${note}</small><select id="set-${k}">${Object.entries(options).map(([v, l]) => `<option value="${v}"${String(set[k]) === v ? ' selected' : ''}>${l}</option>`).join('')}</select></label>`
      : `<label class="check" for="set-${k}"><input type="checkbox" id="set-${k}"${set[k] ? ' checked' : ''}>${name}</label>`).join('');
  }
  $('form').addEventListener('change', e => { const k = e.target.id.slice(4); set[k] = e.target.type === 'checkbox' ? e.target.checked : e.target.value; apply(); });
  $('form').addEventListener('submit', e => e.preventDefault());

  function settings(open) { $('settings').hidden = !open; $('adults').setAttribute('aria-expanded', open); (open ? $('close') : $('adults')).focus(); }
  $('adults').onclick = () => settings(true); $('close').onclick = () => settings(false); $('home').onclick = menu;
  addEventListener('keydown', e => { if (e.key === 'Escape' && !$('settings').hidden) settings(false); });

  $('choices').innerHTML = Object.entries(SCENARIOS).map(([k, s]) => `<button data-key="${k}">${PICTURES({ crossing: 'hand', noise: 'ear', line: 'line' }[k])}<b>${s.title}</b><span>${s.about}</span></button>`).join('');
  $('choices').onclick = e => { const b = e.target.closest('button'); if (b) play(b.dataset.key); };
  form(); apply();
}
