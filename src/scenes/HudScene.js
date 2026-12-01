import Phaser from 'phaser';
import { ROOM_LIST, WORLD, TERMINAL, STORY_FILES } from '../data/map1.js';
import { input, moveStick, STICK_R } from '../systems/input.js';
import { WEAPONS, SCATTER_KILLS } from '../systems/balance.js';
import { initAudio, sfx } from '../systems/sfx.js';
import { clamp, TAU } from '../systems/physics.js';
import { makeFaceBox } from '../systems/facebox.js';
import { speakTime } from '../systems/talk.js';

const FONT = 'system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
const PORTRAIT = { MAYA: 0x5fd0ff, PRIYA: 0x7fe3d6, ROOK: 0x9fe36b, VALE: 0xff6b6b };

export default class HudScene extends Phaser.Scene {
  constructor() { super('Hud'); }

  txt(x, y, size, color = '#e8efe8', bold = true) {
    return this.add.text(x, y, '', { fontFamily: FONT, fontSize: size + 'px', fontStyle: bold ? 'bold' : 'normal', color })
      .setResolution(Math.min(window.devicePixelRatio || 1, 2));
  }

  create() {
    this.gs = this.scene.get('Game');
    this.g = this.add.graphics();
    this.time0 = 0;

    // HP box
    this.tHp = this.txt(0, 0, 12); this.tHp.setText('HP');
    this.tScrap = this.txt(0, 0, 13, '#ffd65a');
    this.tKills = this.txt(0, 0, 13, '#c8d2c6').setOrigin(1, 0);
    this.tWeapon = this.txt(0, 0, 12);
    this.tUpgrade = this.txt(0, 0, 12, '#8f9c8c').setOrigin(1, 0);
    this.pills = [this.txt(0, 0, 12), this.txt(0, 0, 12), this.txt(0, 0, 12), this.txt(0, 0, 12)];
    this.tObj = this.txt(0, 0, 14, '#f2f5ef').setOrigin(0, 0.5);
    this.tObjIcon = this.txt(0, 0, 14, '#ffd65a').setOrigin(0, 0.5).setText('◆');
    this.tArrow = this.txt(0, 0, 11, '#ffd65a').setOrigin(0.5).setStroke('#000', 3);
    this.tHack = this.txt(0, 0, 12, '#bfefff').setOrigin(0.5);
    this.tBanner = this.txt(0, 0, 40, '#9fe36b').setOrigin(0.5).setStroke('#000', 6);
    this.tBannerSub = this.txt(0, 0, 15, '#e8efe8').setOrigin(0.5).setStroke('#000', 4);
    this.mmLabels = ROOM_LIST.map((r) => ({ r, t: this.txt(0, 0, 8).setOrigin(0.5) }));
    this.tLegend = ['open', 'locked', 'key'].map((w) => this.txt(0, 0, 9, '#cbd5c8', false).setText(w));
    this.stickLabels = [this.txt(0, 0, 11).setOrigin(0.5).setText('MOVE'), this.txt(0, 0, 11).setOrigin(0.5).setText('AIM / FIRE')];
    this.tBarkWho = this.txt(0, 0, 12, '#5fd0ff');
    this.tBarkText = this.txt(0, 0, 14, '#eef3ee', false);
    this.tBarkInit = this.txt(0, 0, 18, '#0b0e10').setOrigin(0.5);
    this.face = makeFaceBox(this);

    this.bannerState = { t: 0, max: 1 };
    this.barkQueue = []; this.barkCur = null;

    this.setupInput();
    this.reader = null;
  }

  // ------------------------------------------------------------------ input
  setupInput() {
    this.input.addPointer(2);
    this.input.mouse?.disableContextMenu();
    if (this.sys.game.device.input.touch) input.isTouch = true;
    const W = () => this.scale.width;
    this.input.on('pointerdown', (p) => {
      initAudio();
      if (input.locked) return;
      if (p.wasTouch) {
        input.isTouch = true; input.mouse.active = false;
        const s = p.x < W() / 2 ? input.left : input.right;
        if (s.id !== null) return;
        s.id = p.id; s.ox = p.x; s.oy = p.y; moveStick(s, p.x, p.y);
      } else {
        input.isTouch = false; input.mouse.active = true;
        input.mouse.x = p.x; input.mouse.y = p.y;
        if (p.leftButtonDown()) input.mouse.down = true;
      }
    });
    this.input.on('pointermove', (p) => {
      if (p.wasTouch) {
        for (const s of [input.left, input.right]) if (s.id === p.id) moveStick(s, p.x, p.y);
      } else { input.mouse.active = true; input.mouse.x = p.x; input.mouse.y = p.y; }
    });
    const up = (p) => {
      if (p.wasTouch) { for (const s of [input.left, input.right]) if (s.id === p.id) { s.id = null; s.dx = s.dy = s.mag = 0; } }
      else input.mouse.down = false;
    };
    this.input.on('pointerup', up);
    this.input.on('pointerupoutside', up);
  }

  // ------------------------------------------------------------------ API used by the game
  banner(text, sub = '', t = 2.6) {
    this.tBanner.setText(text); this.tBannerSub.setText(sub);
    this.bannerState = { t, max: t };
  }
  bark(line) {
    if (!line) return;
    this.barkQueue.push(line);
  }

  showFile(file, onClose) {
    const W = this.scale.width, H = this.scale.height;
    const c = this.add.container(0, 0).setDepth(50);
    const dim = this.add.rectangle(0, 0, W, H, 0x000000, 0.72).setOrigin(0).setInteractive();
    const pw = Math.min(420, W - 32), x0 = (W - pw) / 2;
    const body = this.add.text(x0 + 22, 0, file.body, { fontFamily: '"Courier New",ui-monospace,monospace', fontSize: '15px', color: '#2b2b2b', wordWrap: { width: pw - 44 }, lineSpacing: 4 })
      .setResolution(2);
    const ph = body.height + 160, y0 = Math.max(16, (H - ph) / 2);
    body.setY(y0 + 78);
    const paper = this.add.graphics();
    paper.fillStyle(0xf3ecd8).fillRoundedRect(x0, y0, pw, ph, 6);
    paper.fillStyle(0xc0392b).fillRect(x0, y0, pw, 6);
    const kind = this.add.text(x0 + 22, y0 + 20, `${file.kind} · FOUND ${this.gs.G.files.length}/${STORY_FILES.length}`, { fontFamily: FONT, fontSize: '11px', fontStyle: 'bold', color: '#a33' }).setResolution(2);
    const title = this.add.text(x0 + 22, y0 + 38, file.title, { fontFamily: FONT, fontSize: '20px', fontStyle: 'bold', color: '#1d1d1d', wordWrap: { width: pw - 44 } }).setResolution(2);
    const by = y0 + ph - 62;
    const btn = this.add.rectangle(W / 2, by + 22, 200, 44, 0x9fe36b).setInteractive({ useHandCursor: true });
    const bl = this.add.text(W / 2, by + 22, 'BACK TO THE FIGHT', { fontFamily: FONT, fontSize: '14px', fontStyle: 'bold', color: '#0c130a' }).setOrigin(0.5).setResolution(2);
    c.add([dim, paper, kind, title, body, btn, bl]);
    sfx('page');
    btn.on('pointerup', () => { c.destroy(); onClose(); });
    this.reader = c;
  }

  // ------------------------------------------------------------------ draw
  update(_, dms) {
    const gs = this.gs;
    if (!gs || !gs.p) return;
    const dt = Math.min(0.05, dms / 1000);
    this.time0 += dt;
    const W = this.scale.width, H = this.scale.height, g = this.g.clear();
    const p = gs.p, G = gs.G, pad = 12, top = 12, t = this.time0;

    // vignette & damage
    g.fillStyle(0x000000, 0.0);
    if (p.inv > 0 && p.hp > 0) g.fillStyle(0xc80000, Math.min(0.25, p.inv * 0.5)).fillRect(0, 0, W, H);
    if (p.hp < 30) g.fillStyle(0xa00000, 0.12 + 0.08 * Math.sin(t * 6)).fillRect(0, 0, W, H);

    // HP box
    g.fillStyle(0x000000, 0.55).fillRoundedRect(pad, top, 180, 76, 10);
    this.tHp.setPosition(pad + 10, top + 8);
    g.fillStyle(0x2a1414).fillRoundedRect(pad + 32, top + 8, 136, 14, 5);
    const frac = clamp(p.hp / p.maxHp, 0, 1);
    if (frac > 0) g.fillStyle(p.hp > 50 ? 0x5fd66a : p.hp > 25 ? 0xf2c94c : 0xe74c3c).fillRoundedRect(pad + 32, top + 8, Math.max(10, 136 * frac), 14, 5);
    this.tScrap.setPosition(pad + 10, top + 29).setText(`⚙ ${G.scrap} scrap`);
    this.tKills.setPosition(pad + 170, top + 29).setText(`☠ ${G.kills}`);
    this.tWeapon.setPosition(pad + 10, top + 52).setText('▸ ' + WEAPONS[p.weapon].name).setColor(p.weapon === 'scatter' ? '#c9a2ff' : '#cfd8cc');
    this.tUpgrade.setPosition(pad + 170, top + 52).setText(p.weapon === 'pistol' ? `upgrade ${Math.min(G.kills, SCATTER_KILLS)}/${SCATTER_KILLS}` : '');

    // status pills
    const pills = [];
    if (G.keycard) pills.push(['▣ KEYCARD', '#66ffff']);
    if (p.rapid > 0) pills.push([`⚡ RAPID FIRE ${Math.ceil(p.rapid)}s`, '#ffab2e']);
    if (G.priya === 'following') pills.push([`♥ PRIYA ${Math.ceil(this.gs.priya.hp)}%`, this.gs.priya.hp > 50 ? '#7fe3d6' : this.gs.priya.hp > 25 ? '#ffc04a' : '#ff6b6b']);
    else if (G.priya === 'turning' || G.priya === 'turned') pills.push(['✖ PRIYA TURNED', '#ff6b6b']);
    if (G.files.length) pills.push([`✉ FILES ${G.files.length}/${STORY_FILES.length}`, '#ffe08a']);
    let y2 = top + 82;
    this.pills.forEach((tx, i) => {
      const pl = pills[i];
      if (!pl) { tx.setVisible(false); return; }
      tx.setVisible(true).setText(pl[0]).setColor(pl[1]).setPosition(pad + 10, y2 + 6);
      g.fillStyle(0x000000, 0.55).fillRoundedRect(pad, y2, tx.width + 20, 24, 8);
      y2 += 30;
    });

    // minimap
    const mw = W < 420 ? 128 : 160, sc = mw / WORLD.w, mh = WORLD.h * sc, mx = W - mw - 12, my = 12;
    const X = (x) => mx + (x - WORLD.x) * sc, Y = (y) => my + (y - WORLD.y) * sc;
    g.fillStyle(0x000000, 0.6).fillRoundedRect(mx - 6, my - 6, mw + 12, mh + 26, 8);
    for (const { r, t: lab } of this.mmLabels) {
      const v = G.visited.has(r.key), cur = p.room === r.key;
      g.fillStyle(v ? (cur ? 0x78c878 : 0x96a0aa) : 0x3c4146, v ? 0.45 : 0.45).fillRect(X(r.x), Y(r.y), r.w * sc, r.h * sc);
      g.lineStyle(1, cur ? 0x9fe36b : 0xc8d2c8, cur ? 1 : 0.5).strokeRect(X(r.x), Y(r.y), r.w * sc, r.h * sc);
      lab.setText(v ? r.short : '?').setPosition(X(r.x + r.w / 2), Y(r.y + r.h / 2) + (r.key === 'main' ? 14 : 0)).setAlpha(v ? 0.9 : 0.5);
    }
    for (const z of gs.zombies) if (G.visited.has(z.room) && z.spawnT <= 0) g.fillStyle(0xff4a4a).fillRect(X(z.x) - 1, Y(z.y) - 1, 2, 2);
    for (const d of gs.doors) {
      const st = gs.doorState(d);
      g.fillStyle(st === 'open' ? 0x4cff8a : st === 'key' ? 0xf2c94c : 0xff4a4a).fillRect(X(d.x + d.w / 2) - 4, Y(d.y + d.h / 2) - 4, 8, 8);
    }
    if (G.priya === 'hiding' && G.visited.has('north')) g.fillStyle(0x7fe3d6).fillCircle(X(gs.priya.x), Y(gs.priya.y), 2.5);
    const o = gs.objective();
    if (o.x !== null && !o.minor && Math.floor(t * 3) % 2 === 0) this.star(g, X(o.x), Y(o.y), 6, 2.5, 0xffd65a);
    g.fillStyle(0xffffff).fillCircle(X(p.x), Y(p.y), 3);
    g.lineStyle(1.5, 0xffffff).lineBetween(X(p.x), Y(p.y), X(p.x) + Math.cos(p.angle) * 8, Y(p.y) + Math.sin(p.angle) * 8);
    let lx = mx;
    [0x4cff8a, 0xff4a4a, 0xf2c94c].forEach((c, i) => {
      g.fillStyle(c).fillRect(lx, my + mh + 7, 6, 6);
      this.tLegend[i].setPosition(lx + 9, my + mh + 4);
      lx += 9 + this.tLegend[i].width + 12;
    });

    // objective box
    const narrow = W < 640;
    const mmBottom = my + mh + 30;
    const oy = narrow ? Math.max(y2 + 4, mmBottom) : top;
    const maxW = narrow ? W - 24 : W - 2 * (mw + 40) - 200;
    let text = o.text;
    this.tObj.setText(text);
    while (this.tObj.width > maxW - 30 && text.length > 10) { text = text.slice(0, -2); this.tObj.setText(text.trim() + '…'); }
    const tw = this.tObj.width + 34, ox = narrow ? pad : W / 2 - tw / 2;
    g.fillStyle(0x000000, 0.6).fillRoundedRect(ox, oy, tw, 30, 9);
    g.lineStyle(1.5, 0xffd65a, 0.6).strokeRoundedRect(ox, oy, tw, 30, 9);
    this.tObjIcon.setPosition(ox + 10, oy + 15);
    this.tObj.setPosition(ox + 24, oy + 15.5);

    this.drawArrow(g, o, W, H, t);

    // hack bar
    const H_ = G.horde;   // horde timer bar (alarm / terminal uplink)
    this.hackTop = null;
    if (H_) {
      const between = W - 2 * 175 >= 240;
      const bw = between ? Math.min(320, W - 350) : Math.min(320, W - 60), bx = W / 2 - bw / 2;
      const by = input.isTouch ? (between ? H - 50 : H - 230) : H - 60;
      g.fillStyle(0x000000, 0.65).fillRoundedRect(bx - 8, by - 26, bw + 16, 48, 10);
      this.hackTop = by - 26;
      g.fillStyle(0x112233).fillRect(bx, by, bw, 12).fillStyle(H_.key === 'hack' ? 0x5fffb0 : 0xff5a5a).fillRect(bx, by, bw * Math.min(1, H_.t / H_.time), 12);
      this.tHack.setVisible(true).setPosition(W / 2, by - 12).setText(`${H_.bar} · HOLD OUT ${Math.ceil(H_.time - H_.t)}s${H_.helper ? '  ·  PRIYA +25%' : ''}`);
    } else this.tHack.setVisible(false);

    // banner
    const B = this.bannerState;
    if (B.t > 0) {
      B.t -= dt;
      const a = clamp(Math.min(B.t, B.max - B.t) * 3, 0, 1);
      this.tBanner.setVisible(true).setAlpha(a).setPosition(W / 2, H * 0.33).setFontSize(Math.round(clamp(W / 14, 24, 46)));
      this.tBannerSub.setVisible(true).setAlpha(a).setPosition(W / 2, H * 0.33 + 36);
    } else { this.tBanner.setVisible(false); this.tBannerSub.setVisible(false); }

    this.drawBark(g, W, H, dt);
    this.drawSticks(g, W, H);
  }

  star(g, x, y, R, r, col) {
    const pts = [];
    for (let i = 0; i < 10; i++) { const rr = i % 2 ? r : R, a = -Math.PI / 2 + (i * Math.PI) / 5; pts.push({ x: x + Math.cos(a) * rr, y: y + Math.sin(a) * rr }); }
    g.fillStyle(col).fillPoints(pts, true);
  }

  drawArrow(g, o, W, H, t) {
    this.tArrow.setVisible(false);
    if (o.x === null) return;
    const cam = this.gs.cameras.main, sx = (o.x - cam.worldView.x) * cam.zoom, sy = (o.y - cam.worldView.y) * cam.zoom;
    const m = 46, col = o.minor ? 0xff6e6e : 0xffd65a;
    const on = sx > m && sx < W - m && sy > m + 60 && sy < H - m;
    if (on) {
      if (o.minor) return;
      const bob = Math.sin(t * 5) * 5;
      g.fillStyle(col).fillTriangle(sx, sy - 34 + bob, sx - 10, sy - 50 + bob, sx + 10, sy - 50 + bob);
      return;
    }
    const ang = Math.atan2(sy - H / 2, sx - W / 2), hw = W / 2 - m, hh = H / 2 - m - 20;
    const k = Math.min(hw / Math.abs(Math.cos(ang) || 1e-6), hh / Math.abs(Math.sin(ang) || 1e-6));
    const ex = W / 2 + Math.cos(ang) * k, ey = H / 2 + 10 + Math.sin(ang) * k;
    g.fillStyle(0x000000, 0.55).fillCircle(ex, ey, 22);
    const c = Math.cos(ang), s = Math.sin(ang);
    const P = (fx, fy) => ({ x: ex + fx * c - fy * s, y: ey + fx * s + fy * c });
    g.fillStyle(col).fillPoints([P(18, 0), P(-8, -11), P(-3, 0), P(-8, 11)], true);
    if (!o.minor) {
      const dist = Math.round(Math.hypot(o.x - this.gs.p.x, o.y - this.gs.p.y) / 40);
      this.tArrow.setVisible(true).setText(`${o.label} ${dist}m`)
        .setPosition(clamp(ex - c * 40, 50, W - 50), clamp(ey - s * 36, 40, H - 20));
    }
  }

  drawBark(g, W, H, dt) {
    if (!this.barkCur && this.barkQueue.length) {
      this.barkCur = { ...this.barkQueue.shift(), t: 0 };
      sfx('radio');
    }
    const b = this.barkCur;
    const vis = !!b;
    this.tBarkWho.setVisible(vis); this.tBarkText.setVisible(vis); this.tBarkInit.setVisible(false);
    if (!b) { this.face.hide(); return; }
    b.t += dt;
    const life = Math.max(4.2, speakTime(b.text) + 1.4), a = clamp(Math.min(b.t * 5, (life - b.t) * 4), 0, 1);
    if (b.t > life) { this.barkCur = null; this.face.hide(); return; }
    const hasFace = this.face.has(b.who);
    const fs = hasFace ? (W < 420 ? 96 : 120) : 0, gap = hasFace ? 8 : 0;   // the face box sits left of the chat box
    const bw = Math.min(470, W - 24 - fs - gap), bx = (W - bw - fs - gap) / 2 + fs + gap;
    const between = W - 2 * 175 >= 300;
    const col = PORTRAIT[b.who] || 0xffffff;
    const pad = hasFace ? 16 : 68;
    this.tBarkText.setText(b.text).setWordWrapWidth(bw - pad - 14).setAlpha(a);
    const bh = Math.max(fs || 64, this.tBarkText.height + 36);
    let by = input.isTouch ? (between ? H - 108 : H - 330) : H - 130;
    if (by + bh > H - 8) by = H - 8 - bh;
    if (this.hackTop !== null && by + bh > this.hackTop - 8) by = this.hackTop - 8 - bh; // keep clear of the uplink bar
    g.fillStyle(0x000000, 0.72 * a).fillRoundedRect(bx, by, bw, bh, 12);
    g.lineStyle(2, col, 0.8 * a).strokeRoundedRect(bx, by, bw, bh, 12);
    if (hasFace) {
      this.face.draw(g, b.who, bx - gap - fs, by + bh - fs, fs, col, a, b.t, b);
    } else {
      this.face.hide();
      g.fillStyle(col, a).fillCircle(bx + 34, by + bh / 2, 22);
      this.tBarkInit.setVisible(true).setText(b.who[0]).setPosition(bx + 34, by + bh / 2).setAlpha(a);
    }
    this.tBarkWho.setText(`${b.who} · RADIO`).setColor('#' + col.toString(16).padStart(6, '0')).setPosition(bx + pad, by + 10).setAlpha(a);
    this.tBarkText.setPosition(bx + pad, by + 28);
  }

  drawSticks(g, W, H) {
    const show = input.isTouch && !input.locked;
    this.stickLabels.forEach((l) => l.setVisible(false));
    if (!show) return;
    [['left', 100, 0xa0e6ff], ['right', W - 100, 0xff8c64]].forEach(([side, dx, col], i) => {
      const s = input[side], active = s.id !== null;
      const bx = active ? s.ox : dx, by = active ? s.oy : H - 120;
      const al = active ? 0.9 : 0.4;
      g.fillStyle(0xffffff, 0.08 * al).fillCircle(bx, by, STICK_R);
      g.lineStyle(3, col, 0.6 * al).strokeCircle(bx, by, STICK_R);
      g.fillStyle(col, 0.55 * al).fillCircle(bx + s.dx * STICK_R, by + s.dy * STICK_R, 28);
      if (!active) this.stickLabels[i].setVisible(true).setPosition(bx, by + STICK_R + 16).setAlpha(0.6);
    });
  }
}
