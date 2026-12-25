// Draws the street, the elevated train and the bodega on a 1000 x 520 canvas.
// The game changes the plain values in `S`; draw() only reads them.
const Scene = (() => {
  const W = 1000, H = 520;
  const canvas = document.getElementById('scene'), g = canvas.getContext('2d');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const S = { place: 'crossing', walk: false, pan: 0, step: 0, cars: { left: null, right: null }, turner: null,
              traffic: 1, crowd: 1, clutter: 1, noise: null, noiseX: 1.3, queue: 0, paid: false, breath: false, ring: null };
  let t = 0;

  const rect = (x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x, y, w, h); };
  const round = (x, y, w, h, r, c) => { g.fillStyle = c; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
  const disc = (x, y, r, c) => { g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
  const poly = (c, ...p) => { g.fillStyle = c; g.beginPath(); p.forEach(([x, y]) => g.lineTo(x, y)); g.closePath(); g.fill(); };
  const stroke = (c, w, ...p) => { g.strokeStyle = c; g.lineWidth = w; g.lineCap = g.lineJoin = 'round'; g.beginPath(); p.forEach(([x, y]) => g.lineTo(x, y)); g.stroke(); };
  const at = (x, y, s, f) => { g.save(); g.translate(x, y); g.scale(s, s); f(); g.restore(); };
  const text = (s, x, y, size, c) => { g.fillStyle = c; g.font = `700 ${size}px Atkinson, Verdana, sans-serif`; g.textAlign = 'center'; g.fillText(s, x, y); };

  const BRICK = ['#a8644f', '#b98a6a', '#8f5a4c', '#c2a184', '#9c6f5c'];
  const COATS = ['#4d7f8c', '#c9a24a', '#7a6a93', '#5d8a63', '#b27a68', '#5a6b80'];
  const SKIN = ['#8a5a3c', '#d9a782', '#6b4530', '#c58c63', '#eac3a2'];

  // feet at (x, y)
  function person(x, y, s, i, bag) {
    at(x, y, s, () => {
      rect(-14, -34, 11, 34, '#34454a'); rect(3, -34, 11, 34, '#34454a');
      round(-20, -100, 40, 72, 16, COATS[i % 6]);
      disc(0, -116, 17, SKIN[i % 5]);
      g.fillStyle = ['#2b221d', '#5a3b22', '#1d1d22'][i % 3];
      g.beginPath(); g.arc(0, -120, 18, Math.PI, 0); g.fill();
      if (bag) round(16, -62, 18, 24, 3, '#d8c9a8');
    });
  }

  function taxi(x, y, s, dir, c = '#e8b93f') {
    at(x, y, s, () => {
      g.scale(dir, 1);
      poly(c, [-92, -14], [-92, -46], [-62, -52], [-38, -80], [30, -80], [58, -50], [92, -42], [94, -14]);
      poly('#dbe7e6', [-52, -52], [-34, -74], [-6, -74], [-6, -52]); poly('#dbe7e6', [2, -52], [2, -74], [26, -74], [46, -52]);
      rect(-92, -30, 186, 5, 'rgba(0,0,0,.14)');
      if (c === '#e8b93f') round(-14, -91, 24, 11, 3, '#f7f3e4');
      for (const wx of [-54, 54]) { disc(wx, -14, 18, '#252d2f'); disc(wx, -14, 8, '#9aa5a5'); }
    });
  }

  function carFront(x, y, s, c) {
    at(x, y, s, () => {
      g.fillStyle = 'rgba(20,35,35,.25)'; g.beginPath(); g.ellipse(0, 0, 70, 9, 0, 0, 7); g.fill();
      rect(-56, -22, 20, 22, '#252d2f'); rect(36, -22, 20, 22, '#252d2f');
      poly(c, [-44, -58], [-32, -94], [32, -94], [44, -58]); round(-62, -60, 124, 48, 10, c);
      poly('#dbe7e6', [-36, -60], [-27, -87], [27, -87], [36, -60]);
      disc(-46, -40, 9, '#fbf6dc'); disc(46, -40, 9, '#fbf6dc'); round(-26, -40, 52, 14, 4, '#3b4749');
      round(-18, -21, 36, 9, 2, '#f7f3e4');
    });
  }

  function bike(x, y, s, dir) {
    at(x, y, s, () => {
      g.scale(dir, 1); g.lineWidth = 5; g.strokeStyle = '#252d2f';
      for (const wx of [-32, 32]) { g.beginPath(); g.arc(wx, -22, 21, 0, 7); g.stroke(); }
      stroke('#2b7a6f', 6, [-32, -22], [-8, -54], [22, -54], [32, -22]); stroke('#2b7a6f', 6, [-8, -54], [2, -22], [22, -54]);
      stroke('#34454a', 11, [-10, -66], [8, -46], [2, -24]); stroke(COATS[2], 20, [-10, -72], [8, -104]); stroke(COATS[2], 9, [6, -98], [26, -66]);
      disc(14, -126, 14, SKIN[1]); g.fillStyle = '#efbd45'; g.beginPath(); g.arc(14, -129, 16, Math.PI, 0); g.fill();
    });
  }

  function signal(x, y, s) {
    at(x, y, s, () => {
      rect(-6, 40, 12, 118, '#4b5d5b');
      round(-56, -56, 112, 112, 10, '#d9a62f'); round(-46, -46, 92, 92, 5, '#161d1f');
      if (S.walk) {
        const c = '#f5f8f6', q = (w, ...p) => stroke(c, w, ...p.map(([a, b]) => [a * 80 - 40, b * 80 - 40]));
        disc(3, -30, 7, c); q(12, [.52, .29], [.49, .54]); q(6, [.53, .27], [.66, .42], [.78, .46]); q(6, [.48, .28], [.35, .4], [.3, .53]);
        q(7, [.5, .55], [.62, .72], [.68, .91]); q(7, [.48, .55], [.42, .74], [.28, .9]);
      } else {
        const c = '#ee5a3c', q = (...p) => stroke(c, 7.5, ...p.map(([a, b]) => [a * 80 - 40, b * 80 - 40]));
        q([.33, .2], [.33, .6]); q([.45, .11], [.45, .6]); q([.57, .13], [.57, .6]); q([.68, .23], [.68, .6]); q([.86, .44], [.66, .68]);
        poly(c, [-17, 0], [18, 0], [18, 16], [11, 26], [11, 34], [-10, 34], [-10, 26], [-17, 16]);
      }
    });
  }

  function building(x, w, top, base, i, shop) {
    rect(x, top, w, base - top, BRICK[i % 5]); rect(x - 4, top - 8, w + 8, 12, '#6d5046');
    const cols = Math.floor(w / 46), gap = w / cols, floor = shop ? base - 118 : base - 12;
    for (let y = top + 20; y + 40 < floor; y += 62) for (let c = 0; c < cols; c++) {
      rect(x + c * gap + gap / 2 - 13, y, 26, 38, '#dfe8e4'); rect(x + c * gap + gap / 2 - 13, y + 17, 26, 3, '#8d9d9a');
      if (S.clutter > 1 && (c * 7 + y + i) % 3 < 1) rect(x + c * gap + gap / 2 - 15, y + 30, 30, 11, S.clutter > 2 ? COATS[(c + i) % 6] : '#b7c2be');
    }
    if (S.clutter > 0 && !shop) { stroke('#3d4b49', 3, [x + w - 34, top + 24], [x + w - 34, base - 70]); for (let y = top + 62; y < base - 60; y += 62) stroke('#3d4b49', 3, [x + w - 60, y], [x + w - 6, y], [x + w - 30, y + 50]); }
    if (shop) {
      rect(x + 8, base - 84, w - 16, 84, '#e4ebe5'); rect(x + w / 2 - 20, base - 74, 40, 74, '#47605c');
      const n = 8, sw = w / n; for (let k = 0; k < n; k++) poly(k % 2 ? '#f0ead8' : shop[1], [x + k * sw, base - 92], [x + (k + 1) * sw, base - 92], [x + (k + 1) * sw, base - 66], [x + k * sw, base - 66]);
      if (S.clutter > 0) { rect(x + 8, base - 118, w - 16, 26, '#47605c'); text(shop[0], x + w / 2, base - 98, 19, '#f7f3e4'); }
      if (S.clutter > 1) for (let k = 0; k < 6; k++) disc(x + 20 + k * 14, base - 10, 8, ['#d8913d', '#c9b13f', '#6f9a58'][k % 3]);
      if (S.clutter > 2) { rect(x + 14, base - 58, 30, 22, '#4d7f8c'); rect(x + w - 46, base - 58, 32, 26, '#c9a24a'); }
    }
  }

  const sky = () => { rect(0, 0, W, H, '#c5d9dc'); if (S.clutter > 0) for (const [x, y] of [[180, 60], [720, 42]]) { disc(x, y, 22, '#dde9e9'); disc(x + 26, y - 8, 28, '#dde9e9'); disc(x + 56, y, 20, '#dde9e9'); } };

  function tree(x, y, s) { at(x, y, s, () => { rect(-6, -90, 12, 90, '#6d5544'); disc(-22, -110, 34, '#6e9268'); disc(22, -112, 36, '#64885f'); disc(0, -140, 36, '#789c70'); }); }

  function ahead() {
    sky();
    const z = 1 + S.step * 1.1;
    g.save(); g.translate(500, 268); g.scale(z, z); g.translate(-500, -268);
    building(-60, 210, 60, 268, 0); building(156, 190, 104, 268, 1, ['BAKERY', '#4d7f8c']); building(352, 160, 30, 268, 2);
    building(518, 250, 92, 268, 3, ['BODEGA', '#5d8a63']); building(774, 280, 52, 268, 4);
    rect(-100, 268, 1200, 36, '#c4c6bf'); rect(-100, 304, 1200, 6, '#969b95');
    if (S.clutter > 0) { tree(108, 292, .9); tree(886, 292, 1); }
    for (let i = 0; i < S.crowd * 2; i++) {
      const dir = i % 2 ? 1 : -1, x = ((i * 211 + 90 + dir * t * 22) % 1160 + 1160) % 1160 - 80;
      person(x, 298 + (i % 3) * 2, .5, i, i % 3 === 0);
    }
    rect(-100, 310, 1200, 160, '#737c7c');
    // crosswalk, then waiting cars behind the stop lines
    for (let i = 0; i < 8; i++) { const a = 376 + i * 32, b = 268 + i * 60; poly('#e6e8e1', [a, 312], [a + 18, 312], [b + 34, 470], [b, 470]); }
    rect(350, 312, 6, 72, '#e6e8e1'); rect(756, 392, 6, 78, '#e6e8e1');
    for (const c of lanes.slice(0, S.traffic)) taxi(c.dir > 0 ? c.x : W - c.x, c.dir > 0 ? 372 : 452, c.dir > 0 ? .82 : 1.02, c.dir, c.color);
    signal(768, 170, .82);
    if (S.turner) { const k = S.turner.k, f = S.turner.kind === 'bike' ? bike : taxi; f(1130 - k * 340, 462, S.turner.kind === 'bike' ? 1.25 : 1.12, -1); }
    g.restore();
    if (S.step < .35) { const y = 470 + S.step * 400; rect(0, y, W, 12, '#969b95'); rect(0, y + 12, W, H, '#c4c6bf'); stroke('#a9ada6', 3, [330, y + 14], [250, 540]); stroke('#a9ada6', 3, [670, y + 14], [750, 540]); round(420, y + 14, 160, 16, 4, '#d3b257'); }
  }

  // Cars on the street ahead. x runs along each car's own direction of travel.
  const STOP = { 1: 268, '-1': 132 };
  const lanes = [{ dir: 1, x: -200, color: '#e8b93f' }, { dir: -1, x: -500, color: '#8d6f80' }, { dir: 1, x: -650, color: '#7d95a0' }];
  function drive(dt) {
    for (const dir of [1, -1]) {
      let line = STOP[dir];
      for (const c of lanes.filter(c => c.dir === dir).sort((a, b) => b.x - a.x)) {
        const mustStop = S.walk && c.x <= line;
        c.x = mustStop ? Math.min(line, calm.matches ? line : c.x + 130 * dt * speed) : c.x + (calm.matches ? 0 : 130 * dt * speed);
        if (mustStop) line -= 205;
        if (c.x > 1250) c.x = Math.min(-250, ...lanes.filter(o => o.dir === dir).map(o => o.x - 260));
      }
    }
  }

  // The street receding to one side. The road's vanishing point is at (500, 214).
  function side(which) {
    sky();
    rect(0, 214, W, H, '#c4c6bf');
    const m = which === 'left' ? 1 : -1, X = x => 500 + (x - 500) * m;
    for (const s of [-1, 1]) for (let i = 0; i < 5; i++) { // building fronts shrinking into the distance
      const d0 = 1 / (1 + i * .75), d1 = 1 / (1 + (i + 1) * .75), a = 500 + s * 560 * d0, b = 500 + s * 560 * d1;
      const h0 = 210 * d0 * 1.5, h1 = 210 * d1 * 1.5;
      poly(BRICK[(i + (s > 0 ? 2 : 0)) % 5], [a, 214 - h0], [b, 214 - h1], [b, 214 + 90 * d1], [a, 214 + 90 * d0]);
      for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
        const u = (c + .3) / 3, v = (c + .7) / 3, xa = a + (b - a) * u, xb = a + (b - a) * v, ha = h0 + (h1 - h0) * u, hb = h0 + (h1 - h0) * v;
        poly('#dfe8e4', [xa, 214 - ha * (.88 - r * .3)], [xb, 214 - hb * (.88 - r * .3)], [xb, 214 - hb * (.72 - r * .3)], [xa, 214 - ha * (.72 - r * .3)]);
      }
    }
    poly('#c4c6bf', [500, 214], [-400, 540], [1400, 540]); poly('#737c7c', [494, 214], [506, 214], [900, 540], [100, 540]);
    for (let i = 0; i < 6; i++) { const y0 = 214 + 326 * ((i + .2) / 6) ** 2, y1 = 214 + 326 * ((i + .7) / 6) ** 2; poly('#d8c06a', [499, y0], [501, y0], [500 + (y1 - 214) * .02, y1], [500 - (y1 - 214) * .02, y1]); }
    // parked cars and trees on the far curb
    for (let i = 4; i > 0; i--) { const d = 1 / (1 + i * .8), y = 214 + 300 * d; if (S.clutter > 0) tree(X(500 + 560 * d), y, 1.6 * d); carFront(X(500 + 340 * d), y, 1.35 * d, ['#8a9aa0', '#8d6f80', '#6c8790', '#a99a80'][i % 4]); }
    for (let i = 0; i < S.crowd * 2; i++) { const d = 1 / (1.5 + i * .55), y = 214 + 300 * d; person(X(500 - 590 * d), y, 1.35 * d, i + 1); }
    poly('#e6e8e1', [X(330), 478], [X(494), 478], [X(494), 490], [X(318), 490]); // stop line
    const c = S.cars[which];
    if (c) { const d = 1 / (1 + (1 - c.k) * 6), y = 214 + 262 * d; carFront(X(500 - 105 * d), y, 1.9 * d, '#e8b93f'); }
  }

  function noise() {
    sky();
    building(-40, 220, 60, 330, 1); building(186, 230, 110, 330, 0, ['LAUNDROMAT', '#4d7f8c']); building(422, 190, 70, 330, 3); building(618, 220, 116, 330, 4, ['PIZZA', '#a8644f']); building(844, 220, 58, 330, 2);
    rect(0, 330, W, 60, '#c4c6bf'); rect(0, 390, W, 8, '#969b95'); rect(0, 398, W, 122, '#737c7c'); rect(0, 454, W, 4, '#d8c06a');
    const x = S.noiseX * W;
    if (S.noise === 'train') for (let i = 0; i < 3; i++) { const cx = x + i * 440; round(cx, 36, 430, 78, 10, '#b9c2c2'); rect(cx, 88, 430, 7, '#7e8c8d'); for (let k = 0; k < 7; k++) round(cx + 20 + k * 59, 50, 40, 30, 5, '#3f5054'); }
    // the elevated tracks
    rect(0, 112, W, 30, '#3f6a61'); rect(0, 118, W, 5, '#315750'); for (let k = 0; k < 26; k++) stroke('#315750', 4, [k * 40, 142], [k * 40 + 20, 126], [k * 40 + 40, 142]);
    for (const px of [120, 480, 860]) { rect(px, 142, 26, 250, '#3f6a61'); rect(px + 9, 142, 8, 250, '#315750'); }
    for (let i = 0; i < S.crowd * 2; i++) person(250 + i * 128, 384, .85, i + 2);
    if (S.noise === 'truck') at(x, 446, 1, () => { round(0, -112, 210, 96, 6, '#b7493a'); round(214, -96, 86, 80, 8, '#b7493a'); round(238, -84, 52, 34, 4, '#dbe7e6'); rect(0, -62, 300, 7, '#f0ead8'); stroke('#d9dedb', 6, [12, -120], [196, -120]); text('FIRE', 104, -76, 26, '#f0ead8'); for (const w of [50, 160, 254]) { disc(w, -14, 22, '#252d2f'); disc(w, -14, 9, '#9aa5a5'); } });
    if (S.noise === 'dog') {
      at(700, 384, 1.1, () => { round(-46, -52, 78, 30, 14, '#8b6242'); for (const l of [-38, -22, 10, 22]) rect(l, -28, 9, 28, '#8b6242'); round(20, -80, 40, 32, 12, '#8b6242'); round(48, -66, 24, 15, 7, '#a47a56'); poly('#6d4a30', [24, -78], [16, -56], [34, -62]); disc(46, -70, 3, '#1d1d22'); disc(70, -62, 4, '#1d1d22'); });
      for (let k = 0; k < 12; k++) rect(590 + k * 19, 300, 5, 88, '#4b5d5b'); rect(586, 308, 220, 5, '#4b5d5b'); rect(586, 370, 220, 5, '#4b5d5b');
    }
    if (S.breath) breath();
  }

  function breath() {
    g.fillStyle = 'rgba(22,56,51,.55)'; g.fillRect(0, 0, W, H);
    const k = calm.matches ? .6 : .5 - .5 * Math.cos(t * Math.PI / 4); // 4 seconds in, 4 out
    disc(500, 236, 160, 'rgba(214,228,223,.35)'); disc(500, 236, 60 + 100 * k, '#8fbfb5');
    text(calm.matches ? 'Slow breath' : (t % 8 < 4 ? 'Breathe in' : 'Breathe out'), 500, 246, 30, '#17302c');
  }

  function bodega() {
    rect(0, 0, W, H, '#dcd6c4'); rect(0, 400, W, 120, '#b9ab93');
    if (S.clutter > 0) for (let r = 0; r < 7; r++) for (let c = 0; c < 26; c++) if ((r + c) % 2) rect(c * 40, 400 + r * 20, 40, 20, '#c7baa3');
    for (let y = 70; y < 330; y += 74) { // shelves
      rect(40, y + 54, 560, 8, '#8a6a4c');
      for (let k = 0; k < 6 + S.clutter * 6; k++) { const w = 560 / (6 + S.clutter * 6), h = 26 + (k * 13 + y) % 24; round(44 + k * w, y + 54 - h, w * .74, h, 3, S.clutter ? ['#5d8a63', '#c9a24a', '#4d7f8c', '#b27a68', '#e4ddc8', '#7a6a93'][(k * 5 + y) % 6] : '#b8b09a'); }
    }
    if (S.clutter > 0) { round(660, 40, 290, 70, 6, '#3f6a61'); text('COFFEE   $2', 805, 85, 28, '#f7f3e4'); }
    person(860, 372, 1.35, 3); // cashier
    rect(690, 300, 310, 150, '#8a6a4c'); rect(676, 288, 324, 16, '#6d5240'); round(900, 238, 74, 50, 6, '#47605c'); rect(910, 246, 54, 26, '#cfe0da');
    if (S.clutter > 0) at(742, 288, 1, () => { round(-34, -26, 62, 26, 13, '#d08e4a'); disc(24, -32, 15, '#d08e4a'); poly('#d08e4a', [12, -40], [14, -56], [24, -46]); poly('#d08e4a', [26, -46], [36, -55], [37, -38]); stroke('#d08e4a', 8, [-32, -10], [-48, -4], [-44, 12]); disc(20, -34, 2, '#1d1d22'); disc(30, -34, 2, '#1d1d22'); });
    if (S.paid) { round(812, 250, 34, 40, 4, '#efbd45'); disc(829, 270, 9, '#b27a68'); }
    for (let i = S.queue - 1; i >= 0; i--) person(618 - i * 118, 462, 1.35, i + 1, true);
    if (S.ring === 'end') { g.setLineDash([12, 10]); g.strokeStyle = '#1f4a44'; g.lineWidth = 6; g.beginPath(); g.ellipse(618 - S.queue * 118, 464, 50, 17, 0, 0, 7); g.stroke(); g.setLineDash([]); }
    if (S.me != null) person(S.me, 470, 1.05, 7, !S.paid);
  }

  const near = (a, b) => Math.abs(a - b) < 1;
  function draw() {
    const w = canvas.clientWidth * Math.min(devicePixelRatio || 1, 2);
    if (!w) return;
    if (canvas.width !== Math.round(w)) { canvas.width = Math.round(w); canvas.height = Math.round(w * H / W); }
    g.setTransform(canvas.width / W, 0, 0, canvas.width / W, 0, 0); g.clearRect(0, 0, W, H);
    if (S.place === 'noise') noise();
    else if (S.place === 'line') bodega();
    else for (const [pos, f] of [[-1, () => side('left')], [0, ahead], [1, () => side('right')]]) if (near(pos, S.pan)) {
      g.save(); g.translate((pos - S.pan) * W, 0); g.beginPath(); g.rect(0, 0, W, H); g.clip(); f(); g.restore();
    }
    if (S.ring === 'signal' && S.place === 'crossing' && S.pan === 0) { g.strokeStyle = '#f0c04c'; g.lineWidth = 7; g.beginPath(); g.arc(768, 170, 74, 0, 7); g.stroke(); }
  }

  // Move S.<key> (or obj.<key>) to a value. Jumps straight there under reduced motion.
  const moves = new Set();
  function move(obj, key, to, seconds) {
    if (calm.matches || seconds <= 0) { obj[key] = to; return new Promise(r => setTimeout(r, 60)); }
    return new Promise(done => moves.add({ obj, key, from: obj[key], to, seconds, k: 0, done }));
  }
  let last = 0, speed = 1;
  function frame(now) {
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    if (!calm.matches) t += dt * (S.breath ? 1 : speed);
    for (const m of moves) {
      m.k = Math.min(1, m.k + dt / m.seconds);
      m.obj[m.key] = m.from + (m.to - m.from) * (m.k * m.k * (3 - 2 * m.k));
      if (m.k === 1) { moves.delete(m); m.done(); }
    }
    drive(dt); draw(); requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  return { S, move, stopAll: () => moves.clear(), restartClock: () => { t = 0; }, set speed(v) { speed = v; } };
})();
