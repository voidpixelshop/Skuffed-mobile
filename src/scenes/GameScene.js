import Phaser from 'phaser';
import {
  ROOMS, ROOM_LIST, T, buildSolids, DOORS, TERMINAL, HACK_SPAWNS, PLAYER_START, PAR_TIME,
  SPAWN_PLAN, PICKUPS, PRIYA, STORY_FILES, BARKS, HORDES,
} from '../data/map1.js';
import { FlowField } from '../systems/nav.js';
import { collideCircle, pointBlocksBullet, lineClear, clamp, rand, TAU } from '../systems/physics.js';
import { input, releaseAll } from '../systems/input.js';
import { WEAPONS, SCATTER_KILLS, ZTYPES, MAP_BONUS, DEATH_KEEP, PRIYA_HACK_BONUS, AGGRO, FOLLOWER } from '../systems/balance.js';
import { loadSave, updateSave } from '../systems/save.js';
import { sfx, loop, stopAllLoops, music } from '../systems/sfx.js';
import { PLAYER_SPRITE, PLAYER_WALK, FACING_OFFSET, ZOMBIE_SPRITE, zombieLooks, SURFACES, PRIYA_SPRITE, PICKUP_ART, MOVE_DIRS, PLAYER_MOVE } from '../data/assets.js';

// which of the 8 move sets to play: where you step (moveAng) compared to where you face (aim), clockwise = right
const moveDir = (moveAng, aim) => MOVE_DIRS[((Math.round(Phaser.Math.Angle.Wrap(moveAng - aim) / (Math.PI / 4)) % 8) + 8) % 8];
const countFrames = (scene, key) => { let n = 0; while (scene.textures.exists(`${key}_${n}`)) n++; return n; };

const SPEED = 265;
const MAP_ID = 'map1';

export default class GameScene extends Phaser.Scene {
  constructor() { super('Game'); }

  // ------------------------------------------------------------------ setup
  create() {
    this.saveData = loadSave();
    this.baseSolids = buildSolids();
    this.doors = DOORS.map((d) => ({ ...d, open: false }));
    this.nav = new FlowField();
    this.rebuildSolids();

    this.p = { x: PLAYER_START.x, y: PLAYER_START.y, r: 16, hp: 100, maxHp: 100, angle: -Math.PI / 2,
      weapon: 'pistol', fireCd: 0, rapid: 0, inv: 0, flash: 0, room: 'main' };
    this.G = {
      visited: new Set(['main']), spawned: {}, mainCleared: false, keycard: false,
      hack: { progress: 0, started: false, done: false, spawnT: 0, doneT: 0 },
      kills: 0, scrap: 0, time: 0, scatterDropped: false, files: [], priya: 'hiding',
      revived: false, barked: {}, ended: false,
      horde: null,   // the running horde timer (HORDES), if any
      spareGun: false, followerArmed: false,   // a 'sidearm' pickup arms the follower (Map 2 on)
    };
    this.zombies = [];
    this.bullets = [];
    this.decals = [];
    this.elapsed = 0;

    this.drawStatic();
    this.decalG = this.add.graphics().setDepth(1);
    this.dynG = this.add.graphics().setDepth(2);
    this.fxG = this.add.graphics().setDepth(8);
    this.fogG = this.add.graphics().setDepth(9);
    this.makeDoorSigns();
    this.makeFogLabels();

    // rendered zombie looks (only those whose frames loaded); corpses left after a death fall
    this.zLooks = {};
    for (const [type, looks] of Object.entries(zombieLooks())) this.zLooks[type] = looks.filter((l) => this.textures.exists(`zs_${l.id}_walk_0`));
    this.corpses = [];

    // pickups, story files, Priya
    this.pickups = [];
    for (const p of PICKUPS) this.addPickup(p.type, p.x, p.y);
    for (const f of STORY_FILES) this.addPickup('file', f.x, f.y, f);
    this.priya = { x: PRIYA.x, y: PRIYA.y, r: 13, angle: Math.PI / 2, moveAng: Math.PI / 2, bestD: Infinity, stuckT: 0, fireCd: 0, flash: 0,
      hp: FOLLOWER.hp, maxHp: FOLLOWER.hp, inv: 0, turnT: 0 };
    // Priya: rendered frames if public/assets/sprites/priya_*.png exist, else the drawn sprite
    const nFr = (a) => { let n = 0; while (this.textures.exists(`priya_${a}_${n}`)) n++; return n; };
    this.priyaFrames = { idle: nFr('idle'), walk: nFr('walk'), armedIdle: nFr('armed_idle'), armed: Object.fromEntries(MOVE_DIRS.map((d) => [d, nFr('armed_' + d)])) };
    this.priyaSpr = this.add.image(PRIYA.x, PRIYA.y, this.priyaFrames.idle ? 'priya_idle_0' : 'priya').setDepth(5).setRotation(Math.PI / 2);
    if (this.priyaFrames.idle) this.priyaSpr.setScale(PRIYA_SPRITE.worldSize / this.priyaSpr.frame.width);
    this.priyaStep = 0;
    this.priyaTag = this.add.text(PRIYA.x, PRIYA.y - 34, 'HELP!', { fontFamily: 'system-ui,sans-serif', fontSize: '13px', fontStyle: 'bold', color: '#c9f7f0' })
      .setOrigin(0.5).setDepth(10).setResolution(2);

    // Rook: your top-down render if public/assets/sprites/player.png exists, else the drawn sprite
    this.hasRender = this.textures.exists('player_render');
    this.playerSpr = this.add.image(this.p.x, this.p.y, this.hasRender ? 'player_render' : 'player').setDepth(6);
    if (this.hasRender) { const f = this.playerSpr.frame; this.playerSpr.setScale(PLAYER_SPRITE.worldSize / Math.max(f.width, f.height)); }
    this.facingOffset = this.hasRender ? (FACING_OFFSET[PLAYER_SPRITE.facing] || 0) : 0;
    this.muzzle = this.hasRender ? PLAYER_SPRITE.muzzle : 24;
    this.muzzleSide = this.hasRender ? (PLAYER_SPRITE.muzzleSide || 0) : 0;   // + = to the right of the facing line (the gun hand)
    this.walkKeys = [];
    if (this.hasRender) for (let i = 0; this.textures.exists(`player_walk_${i}`); i++) this.walkKeys.push(`player_walk_${i}`);
    // 8-way move sets (only when every direction loaded)
    this.moveFrames = Object.fromEntries(MOVE_DIRS.map((d) => [d, countFrames(this, 'player_move_' + d)]));
    this.hasMoveSet = this.hasRender && MOVE_DIRS.every((d) => this.moveFrames[d] > 0);
    this.walkPhase = 0; this.moving = 0; this.moveAng = 0; this.firing = false;
    this.stepT = 0; this.groanT = 3;

    // particles
    const burst = (tint) => this.add.particles(0, 0, 'px', {
      speed: { min: 40, max: 200 }, lifespan: { min: 250, max: 600 }, scale: { start: 1, end: 0.3 },
      alpha: { start: 1, end: 0 }, tint, emitting: false,
    }).setDepth(7);
    this.fx = { blood: burst(0x8a1e1e), spark: burst(0xd9c98a), green: burst(0x4f7a3f), cyan: burst(0x55ffff), purple: burst(0xc99cff), red: burst(0xcc2222), white: burst(0xeeeeee) };

    // camera
    this.camTarget = { x: this.p.x, y: this.p.y };
    const cam = this.cameras.main;
    cam.setBackgroundColor('#07090b');
    cam.startFollow(this.camTarget, false, 0.12, 0.12);
    this.applyZoom();
    this.scale.on('resize', this.applyZoom, this);
    this.events.once('shutdown', () => { this.scale.off('resize', this.applyZoom, this); stopAllLoops(); });

    this.keys = this.input.keyboard.addKeys('W,A,S,D,UP,DOWN,LEFT,RIGHT,SPACE');
    releaseAll();

    this.spawnRoom('main');
    this.scene.launch('Hud');
    this.mus = { state: 'music_calm', hold: 0 };
    music('music_calm');
    this.time.delayedCall(250, () => {
      this.banner('CUBICLE FLOOR', 'Kill every zombie to unlock the doors');
      this.bark('start');
      this.bark('quiet');
    });
    this.time.delayedCall(4200, () => this.banner('STAY QUIET', 'Shots fired inside a red ring wake that zombie up', 3.4));
  }

  applyZoom() {
    const { width, height } = this.scale;
    this.cameras.main.setZoom(clamp(Math.min(width, height) / 620, 0.55, 1.35));
  }

  rebuildSolids() {
    this.solids = this.baseSolids.slice();
    for (const d of this.doors) if (!d.open) this.solids.push({ x: d.x, y: d.y, w: d.w, h: d.h, type: 'door', bullets: true });
    this.nav.rebuild(this.solids);
  }

  hud() { return this.scene.get('Hud'); }
  banner(text, sub, t) { this.hud()?.banner?.(text, sub, t); }
  bark(key, once = true) {
    if (once && this.G.barked[key]) return;
    this.G.barked[key] = true;
    this.hud()?.bark?.(BARKS[key]);
  }

  // ------------------------------------------------------------------ world drawing
  // A tiled texture from public/assets/textures (see SURFACES), or null when that file isn't there.
  surface(name, x, y, w, h, depth) {
    if (!this.textures.exists('tex_' + name)) return null;
    const c = SURFACES[name];
    return this.add.tileSprite(x, y, w, h, 'tex_' + name).setOrigin(0).setDepth(depth).setTileScale(c.scale).setTint(c.tint ?? 0xffffff);
  }

  drawStatic() {
    const textured = ROOM_LIST.map((r) => !!this.surface('floor_' + r.key, r.x, r.y, r.w, r.h, 0));
    const g = this.add.graphics().setDepth(0);
    ROOM_LIST.forEach((r, i) => {
      if (textured[i]) return;
      g.fillStyle(r.floor).fillRect(r.x, r.y, r.w, r.h);
      g.lineStyle(2, r.line);
      const step = r.key === 'north' ? 50 : 80;
      for (let x = r.x; x <= r.x + r.w; x += step) g.lineBetween(x, r.y, x, r.y + r.h);
      for (let y = r.y; y <= r.y + r.h; y += step) g.lineBetween(r.x, y, r.x + r.w, y);
    });
    g.fillStyle(textured[0] ? 0x000000 : 0x462828, textured[0] ? 0.18 : 0.25).fillRect(760, 30, 280, 1340).fillRect(30, 640, 1740, 120);
    const top = this.add.graphics().setDepth(4); // furniture sits above decals and pickups
    for (const s of this.baseSolids) this.drawSolid(top, s, !!this.surface(s.type, s.x, s.y, s.w, s.h, 3.9));
  }

  // textured: a tiled surface already covers the shape, so skip its flat base colour
  drawSolid(g, s, textured = false) {
    const { x, y, w, h } = s;
    switch (s.type) {
      case 'wall':
        if (!textured) g.fillStyle(0x50565f).fillRect(x, y, w, h);
        g.fillStyle(0x656c77).fillRect(x, y, w, 5);
        g.lineStyle(2, 0x2a2e34).strokeRect(x, y, w, h); break;
      case 'cubicle':
        g.fillStyle(0x6c7a8c).fillRect(x, y, w, h);
        g.fillStyle(0x8894a6).fillRect(x, y, w, 3);
        g.lineStyle(1.5, 0x3e4652).strokeRect(x, y, w, h); break;
      case 'desk': {
        if (!textured) g.fillStyle(0x7a5b3a).fillRect(x, y, w, h);
        g.lineStyle(2, 0x4e3a24).strokeRect(x, y, w, h);
        const mx = x + w / 2 - 14, my = y + 4;
        g.fillStyle(0x1a1d22).fillRect(mx, my, 28, 8);
        g.fillStyle(0x2b4c66).fillRect(mx + 2, my + 1, 24, 5);
        g.fillStyle(0xc9c9c0).fillRect(mx + 4, my + 16, 20, 6);
        g.fillStyle(0xe8e2d0).fillRect(x + 6, y + 10, 10, 13);
        break; }
      case 'printer':
        g.fillStyle(0xc7c9cc).fillRect(x, y, w, h);
        g.fillStyle(0x8b8f96).fillRect(x + 8, y + 8, w - 16, 10);
        g.fillStyle(0x4caf50).fillRect(x + w - 12, y + h - 10, 5, 5); break;
      case 'plant':
        g.fillStyle(0x6b4a2e).fillCircle(x + w / 2, y + h / 2, w * 0.32);
        g.fillStyle(0x2f6b33);
        for (let i = 0; i < 6; i++) { const a = (i / 6) * TAU + 0.3; g.fillCircle(x + w / 2 + Math.cos(a) * w * 0.22, y + h / 2 + Math.sin(a) * h * 0.22, w * 0.13); }
        break;
      case 'rack':
        g.fillStyle(0x0d1118).fillRect(x, y, w, h);
        g.lineStyle(2, 0x2f3a4c).strokeRect(x, y, w, h);
        for (let yy = y + 10; yy < y + h - 6; yy += 14) g.fillStyle(0x1b2230).fillRect(x + 4, yy, w - 8, 10);
        break;
      case 'table':
        if (!textured) g.fillStyle(0xb8b2a6).fillRect(x, y, w, h);
        g.lineStyle(2, 0x7b766d).strokeRect(x, y, w, h);
        g.fillStyle(0xe9e4d8).fillCircle(x + 30, y + 30, 9);
        g.fillStyle(0x8b3d2f).fillCircle(x + w - 35, y + h - 28, 7);
        g.fillStyle(0x3c4048);
        for (const cx of [x + 30, x + w - 30]) { g.fillRect(cx - 12, y - 20, 24, 14); g.fillRect(cx - 12, y + h + 6, 24, 14); }
        break;
      case 'counter':
        if (!textured) g.fillStyle(0x5c646e).fillRect(x, y, w, h);
        g.fillStyle(0x8f99a3).fillRect(x, y + h - 10, w, 10);
        g.fillStyle(0xd8d8d8).fillRect(x + 40, y + 10, 50, 26);
        g.fillStyle(0x222222).fillRect(x + 46, y + 14, 30, 18);
        g.fillStyle(0xdddddd).fillRect(x + 160, y + 12, 26, 26);
        g.fillStyle(0x3a2416).fillCircle(x + 173, y + 25, 8); break;
      case 'vending':
        g.fillStyle(0x9a2230).fillRect(x, y, w, h);
        g.fillStyle(0x20262e).fillRect(x + 6, y + 8, w - 14, h - 16);
        [0xf5c542, 0x4fc3f7, 0x81c784, 0xff8a65, 0xce93d8].forEach((c, i) => g.fillStyle(c).fillRect(x + 10, y + 12 + i * 14, w - 22, 8));
        break;
      case 'couch':
        g.fillStyle(0x3b4f6b).fillRect(x, y, w, h);
        g.fillStyle(0x4b6488).fillRect(x + 10, y + 8, w / 2 - 14, h - 22).fillRect(x + w / 2 + 4, y + 8, w / 2 - 14, h - 22); break;
      case 'terminal':
        g.fillStyle(0x262c34).fillRect(x, y, w, h);
        g.lineStyle(3, 0x5a6270).strokeRect(x, y, w, h);
        g.fillStyle(0x99aaaa); for (let i = 0; i < 6; i++) g.fillRect(x + 10 + i * 10, y + 44, 7, 6);
        break;
      case 'console':
        g.fillStyle(0x2a3038).fillRect(x, y, w, h);
        for (let i = 0; i < 3; i++) g.fillStyle(0x1e4f3a).fillRect(x + 10 + i * 46, y + 8, 36, 22); break;
      case 'pillar':
        if (!textured) g.fillStyle(0x4a4f57).fillRect(x, y, w, h);
        if (textured) g.lineStyle(2, 0x2a2e34).strokeRect(x, y, w, h);
        else g.fillStyle(0x5c626b).fillRect(x + 4, y + 4, w - 8, h - 8);
        break;
    }
  }

  makeDoorSigns() {
    for (const d of this.doors) {
      d.signBg = this.add.graphics().setDepth(10);
      d.signName = this.add.text(d.sx, d.sy - 8, d.label, { fontFamily: 'system-ui,sans-serif', fontSize: '15px', fontStyle: 'bold', color: '#e8efe8' }).setOrigin(0.5).setDepth(11).setResolution(2);
      d.signState = this.add.text(d.sx, d.sy + 10, '', { fontFamily: 'system-ui,sans-serif', fontSize: '12px', fontStyle: 'bold', color: '#ff5a5a' }).setOrigin(0.5).setDepth(11).setResolution(2);
    }
    this.refreshDoorSigns();
  }
  doorState(d) {
    if (d.open) return 'open';
    return d.need === 'key' && this.G.mainCleared && !this.G.keycard ? 'key' : 'locked';
  }
  refreshDoorSigns() {
    for (const d of this.doors) {
      const st = this.doorState(d);
      const col = st === 'open' ? 0x5fff9a : st === 'key' ? 0xf2c94c : 0xff5a5a;
      d.signState.setText(st === 'open' ? 'OPEN' : st === 'key' ? 'KEYCARD REQ.' : 'LOCKED').setColor('#' + col.toString(16).padStart(6, '0'));
      const tw = Math.max(d.signName.width, 90) + 30;
      d.signBg.clear().fillStyle(0x000000, 0.6).fillRoundedRect(d.sx - tw / 2, d.sy - 24, tw, 48, 8)
        .lineStyle(2, col).strokeRoundedRect(d.sx - tw / 2, d.sy - 24, tw, 48, 8);
    }
  }
  makeFogLabels() {
    this.fogLabels = {};
    for (const r of ROOM_LIST) {
      this.fogLabels[r.key] = this.add.text(r.x + r.w / 2, r.y + r.h / 2, r.name.toUpperCase(), { fontFamily: 'system-ui,sans-serif', fontSize: '40px', fontStyle: 'bold', color: '#c8d2c8' })
        .setOrigin(0.5).setAlpha(0.18).setDepth(10).setVisible(!this.G.visited.has(r.key));
    }
    this.drawFog();
  }
  drawFog() {
    this.fogG.clear();
    for (const r of ROOM_LIST) {
      const hidden = !this.G.visited.has(r.key);
      this.fogLabels[r.key].setVisible(hidden);
      if (hidden) this.fogG.fillStyle(0x040608, 0.8).fillRect(r.x + T / 2, r.y + T / 2, r.w - T, r.h - T);
    }
  }

  // ------------------------------------------------------------------ entities
  addPickup(type, x, y, file = null) {
    const tints = { keycard: 0x50ffff, health: 0xff5a5a, rapid: 0xffaa28, scatter: 0xc88cff, file: 0xffe08a, sidearm: 0x7fe3d6 };
    const labels = { keycard: 'SECURITY KEYCARD', health: 'HEALTH PACK', rapid: 'RAPID FIRE', scatter: 'SCATTER SHOT', file: file ? file.kind : '', sidearm: 'SPARE GUN' };
    const p = { type, x, y, r: 22, taken: false, file };
    p.glow = this.add.image(x, y, 'glow').setTint(tints[type]).setBlendMode(Phaser.BlendModes.ADD).setDepth(3).setAlpha(0.8);
    const art = this.textures.exists('pkimg_' + type);
    p.spr = this.add.image(x, y, art ? 'pkimg_' + type : (this.textures.exists('pk_' + type) ? 'pk_' + type : 'pk_scatter')).setDepth(3);
    if (art) p.spr.setScale(PICKUP_ART.width[type] / p.spr.frame.width);
    p.label = this.add.text(x, y + 34, labels[type], { fontFamily: 'system-ui,sans-serif', fontSize: '11px', fontStyle: 'bold', color: '#' + tints[type].toString(16).padStart(6, '0') })
      .setOrigin(0.5).setDepth(3).setResolution(2);
    p.phase = Math.random() * TAU;
    this.pickups.push(p);
    return p;
  }
  removePickup(p) { p.taken = true; p.glow.destroy(); p.spr.destroy(); p.label.destroy(); }

  freeCellsIn(key, minDist) {
    const r = ROOMS[key], out = [], nav = this.nav;
    for (let c = 0; c < nav.blocked.length; c++) {
      if (nav.blocked[c]) continue;
      const { x, y } = nav.cellCenter(c);
      if (x < r.x + 50 || x > r.x + r.w - 50 || y < r.y + 50 || y > r.y + r.h - 50) continue;
      if (Math.hypot(x - this.p.x, y - this.p.y) < minDist) continue;
      out.push([x, y]);
    }
    return Phaser.Utils.Array.Shuffle(out);
  }
  addZombie(type, x, y, room, delay = 0, awake = false) {
    const t = ZTYPES[type];
    const z = { type, x, y, r: t.r, hp: t.hp, maxHp: t.hp, speed: rand(t.speed[0], t.speed[1]), dmg: t.dmg, room,
      awake, zone: AGGRO.zone[room] ?? AGGRO.other, home: { x, y }, wx: x, wy: y, wT: rand(0.5, 3),
      spawnT: 0.7 + delay, hitCd: 0, flash: 0, face: rand(0, TAU), wob: rand(0, TAU), los: false, losT: 0, dusted: false };
    const looks = this.zLooks[type];
    z.look = looks && looks.length ? Phaser.Utils.Array.GetRandom(looks) : null;
    z.spr = this.add.image(x, y, z.look ? `zs_${z.look.id}_walk_0` : 'z_' + type).setDepth(5).setVisible(false);
    z.base = z.look ? (ZOMBIE_SPRITE.worldSize * ZOMBIE_SPRITE.types[type].scale) / z.spr.frame.width : 1;
    z.step = rand(0, 1);
    this.zombies.push(z);
  }
  spawnRoom(key) {
    if (this.G.spawned[key]) return;
    this.G.spawned[key] = true;
    const plan = SPAWN_PLAN[key], cells = this.freeCellsIn(key, plan.minD);
    let n = 0;
    for (const type of ['walker', 'runner', 'brute']) for (let i = 0; i < plan[type]; i++) {
      const c = cells[n++ % cells.length];
      this.addZombie(type, c[0] + rand(-8, 8), c[1] + rand(-8, 8), key, key === 'main' ? rand(0, 2.2) : rand(0, 0.8));
    }
  }

  // a dormant zombie starts hunting you; nearby dormant ones hear its groan and follow
  wake(z, chain = true) {
    if (z.awake || z.hp <= 0) return;
    z.awake = true;
    if (z.spawnT <= 0) this.floatText(z.x, z.y - 30, '!', '#ff5a5a');
    if (chain) for (const o of this.zombies) if (!o.awake && Math.hypot(o.x - z.x, o.y - z.y) < AGGRO.chain) this.wake(o, false);
  }
  // a gunshot at (x, y): wakes every dormant zombie whose zone it is inside
  noise(x, y, mult = 1) {
    for (const z of this.zombies) if (!z.awake && Math.hypot(z.x - x, z.y - y) < z.zone * mult) this.wake(z);
  }

  // ------------------------------------------------------------------ hordes (firefight-style timers)
  startHorde(key) {
    const h = HORDES[key];
    this.G.horde = { key, t: 0, spawnT: 0.6, ...h };
    for (const z of this.zombies) if (z.room === h.room) this.wake(z, false);
    this.banner(h.title, h.sub, 2.6);
    loop('hack_loop');
  }
  // returns true when it finished this frame
  updateHorde(dt) {
    const H = this.G.horde;
    if (!H) return false;
    const helper = H.key === 'hack' && this.G.priya === 'following' && Math.hypot(this.priya.x - TERMINAL.x, this.priya.y - TERMINAL.y) < 240;
    if (helper) this.bark('hackPriya');
    H.t += dt * (helper ? PRIYA_HACK_BONUS : 1);
    H.helper = helper;
    H.spawnT -= dt;
    if (H.spawnT <= 0) {
      H.spawnT = rand(H.every[0], H.every[1]);
      if (this.zombies.filter((z) => z.horde).length < H.max) {
        const pt = H.points ? Phaser.Utils.Array.GetRandom(H.points) : this.freeCellsIn(H.room, H.minD)[0];
        if (pt) {
          this.addZombie(Math.random() < H.runner ? 'runner' : 'walker', pt[0] + rand(-20, 20), pt[1] + rand(-10, 10), H.room, 0, true);
          this.zombies[this.zombies.length - 1].horde = true;
        }
      }
    }
    if (H.t < H.time) return false;
    this.G.horde = null;
    loop('hack_loop', false);
    for (const z of this.zombies) z.horde = false;
    return true;
  }

  floatText(x, y, text, color = '#ffd65a') {
    const t = this.add.text(x, y, text, { fontFamily: 'system-ui,sans-serif', fontSize: '14px', fontStyle: 'bold', color, stroke: '#000', strokeThickness: 3 })
      .setOrigin(0.5).setDepth(12).setResolution(2);
    this.tweens.add({ targets: t, y: y - 40, alpha: 0, duration: 1000, onComplete: () => t.destroy() });
  }
  addDecal(x, y, r) {
    this.decals.push({ x, y, r: r * rand(1.1, 1.8), a: rand(0.3, 0.55) });
    if (this.decals.length > 160) { this.decals.shift(); this.decalG.clear(); for (const d of this.decals) this.paintDecal(d); }
    else this.paintDecal(this.decals[this.decals.length - 1]);
  }
  paintDecal(d) {
    this.decalG.fillStyle(0x5a0c0c, d.a).fillEllipse(d.x, d.y, d.r * 2, d.r * 1.4).fillCircle(d.x + d.r * 0.9, d.y + d.r * 0.3, d.r * 0.3);
  }

  killZombie(z) {
    const t = ZTYPES[z.type];
    this.G.kills++; this.G.scrap += t.scrap;
    this.floatText(z.x, z.y - 18, `+${t.scrap} scrap`);
    this.fx.blood.explode(16, z.x, z.y); this.fx.green.explode(6, z.x, z.y);
    this.addDecal(z.x, z.y, z.r); sfx(z.type === 'brute' || z.type === 'boss' ? 'brute_die' : 'die');
    if (z.type === 'brute') this.cameras.main.shake(160, 0.006);
    if (z.type === 'boss') { this.cameras.main.shake(300, 0.012); this.banner('SHE\'S AT PEACE', `+${t.scrap} scrap`, 2.6); }
    this.dropCorpse(z);
    if (!this.G.scatterDropped && this.G.kills >= SCATTER_KILLS) {
      this.G.scatterDropped = true;
      this.addPickup('scatter', z.x, z.y);
      this.banner('WEAPON DROP!', 'A zombie dropped a Scatter Shot. Grab it', 2.6);
    }
  }

  // ------------------------------------------------------------------ loop
  update(_, deltaMs) {
    if (this.G.ended) return;
    const dt = Math.min(0.033, deltaMs / 1000);
    this.elapsed += dt; this.G.time += dt;
    const p = this.p, G = this.G, K = this.keys;

    // movement
    let mx = 0, my = 0;
    if (!input.locked) {
      if (K.W.isDown || K.UP.isDown) my -= 1;
      if (K.S.isDown || K.DOWN.isDown) my += 1;
      if (K.A.isDown || K.LEFT.isDown) mx -= 1;
      if (K.D.isDown || K.RIGHT.isDown) mx += 1;
      const l = Math.hypot(mx, my); if (l > 1) { mx /= l; my /= l; }
      if (input.left.id !== null) { mx += input.left.dx; my += input.left.dy; }
    }
    const ml = Math.hypot(mx, my); if (ml > 1) { mx /= ml; my /= ml; }
    p.x += mx * SPEED * dt; p.y += my * SPEED * dt;
    collideCircle(p, this.solids); collideCircle(p, this.solids);
    // walk cycle: the phase runs with how hard you push the stick; a footstep every half cycle
    this.moving = ml > 0.2 ? Math.min(1, ml) : 0;
    if (this.moving) this.moveAng = Math.atan2(my, mx);
    if (this.moving) {
      const before = this.walkPhase;
      this.walkPhase = (this.walkPhase + dt * this.moving / PLAYER_WALK.cycle) % 1;
      if (Math.floor(before * 2) !== Math.floor(this.walkPhase * 2)) sfx('footstep');
    } else this.walkPhase = 0;

    // aim + fire
    let firing = false;
    if (input.right.id !== null && input.right.mag > 0.22) {
      p.angle = Math.atan2(input.right.dy, input.right.dx); firing = true;
    } else if (input.mouse.active && !input.isTouch) {
      const w = this.cameras.main.getWorldPoint(input.mouse.x, input.mouse.y);
      p.angle = Math.atan2(w.y - p.y, w.x - p.x); firing = input.mouse.down;
    } else if (ml > 0.1) p.angle = Math.atan2(my, mx);
    if (K.SPACE.isDown) firing = true;
    if (input.locked) firing = false;
    this.firing = firing;

    p.fireCd -= dt; p.flash -= dt; p.inv -= dt;
    if (p.rapid > 0) p.rapid -= dt;
    if (firing && p.fireCd <= 0) this.fire();

    this.trackRoom();
    this.updateBullets(dt);
    this.nav.target(p.x, p.y);
    if (this.updateZombies(dt)) return; // died
    this.updatePriya(dt);
    this.checkMainCleared();
    this.updatePickups();
    this.updateMusic(dt);
    const hordeKey = G.horde?.key;
    if (this.updateHorde(dt) && hordeKey === 'alarm') this.banner('ALARM RESET', 'Finish off the stragglers', 2.4);
    if (this.updateHack(dt)) return; // finished

    if (p.hp < 30 && p.hp > 0) this.bark('lowhp');
    this.groanT -= dt;
    if (this.groanT <= 0) {
      this.groanT = rand(2.5, 5);
      let near = 600;
      for (const z of this.zombies) if (z.spawnT <= 0) near = Math.min(near, Math.hypot(z.x - p.x, z.y - p.y));
      if (near < 600) sfx('groan', 1 - near / 700);
    }

    // camera leads a little toward the aim
    const lead = firing ? 50 : 20;
    this.camTarget.x = p.x + Math.cos(p.angle) * lead;
    this.camTarget.y = p.y + Math.sin(p.angle) * lead;

    this.render(dt);
  }

  // where the rifle's muzzle is: [along the facing line, to its right] - lower and closer in while walking
  gunTip() {
    if (this.hasRender && this.moving && this.hasMoveSet) return [PLAYER_MOVE.muzzle, PLAYER_MOVE.muzzleSide];
    if (this.hasRender && this.moving && this.walkKeys.length) return [PLAYER_WALK.muzzle, PLAYER_WALK.muzzleSide];
    return [this.muzzle, this.muzzleSide];
  }

  fire() {
    const p = this.p, wp = WEAPONS[p.weapon], rapid = p.rapid > 0;
    p.fireCd = wp.cd * (rapid ? 0.4 : 1);
    const ca = Math.cos(p.angle), sa = Math.sin(p.angle), [mu, ms] = this.gunTip();
    const gx = p.x + ca * mu - sa * ms, gy = p.y + sa * mu + ca * ms;
    for (let i = 0; i < wp.pellets; i++) {
      const a = p.angle + (wp.pellets > 1 ? -wp.spread + (2 * wp.spread * i) / (wp.pellets - 1) + rand(-0.04, 0.04) : rand(-wp.spread, wp.spread));
      const sp = wp.speed * rand(0.92, 1.05);
      this.bullets.push({ x: gx, y: gy, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: wp.life * rand(0.9, 1.1), dmg: wp.dmg, kb: wp.kb, rapid, pellet: wp.pellets > 1 });
    }
    if (wp.pellets > 1) this.cameras.main.shake(70, 0.003);
    p.flash = wp.pellets > 1 ? 0.08 : 0.05;
    sfx(p.weapon === 'scatter' ? 'scatter' : 'pistol');
    this.noise(p.x, p.y, AGGRO.noise[p.weapon] ?? 1);
  }

  trackRoom() {
    const p = this.p;
    let rk = null;
    for (const r of ROOM_LIST) if (p.x > r.x + T / 2 && p.x < r.x + r.w - T / 2 && p.y > r.y + T / 2 && p.y < r.y + r.h - T / 2) { rk = r.key; break; }
    if (!rk || rk === p.room) return;
    p.room = rk;
    if (this.G.visited.has(rk)) return;
    this.G.visited.add(rk);
    this.drawFog();
    this.spawnRoom(rk);
    const sub = { north: 'Find the Security Keycard', east: 'Grab supplies: health and rapid fire', west: 'Start the terminal uplink, then hold out' }[rk] || '';
    this.banner(ROOMS[rk].name.toUpperCase(), sub);
  }

  updateBullets(dt) {
    for (const b of this.bullets) {
      for (let i = 0; i < 3 && b.life > 0; i++) {
        b.x += (b.vx * dt) / 3; b.y += (b.vy * dt) / 3;
        if (pointBlocksBullet(b.x, b.y, this.solids)) { b.life = 0; this.fx.spark.explode(4, b.x, b.y); break; }
        for (const z of this.zombies) {
          if (z.hp <= 0 || z.spawnT > 0.35) continue;
          const dx = b.x - z.x, dy = b.y - z.y;
          if (dx * dx + dy * dy < (z.r + 4) * (z.r + 4)) {
            z.hp -= b.dmg; z.flash = 0.08; b.life = 0; this.wake(z);
            const kb = z.type === 'brute' || z.type === 'boss' ? b.kb * 0.3 : b.kb, bs = Math.hypot(b.vx, b.vy) || 1;
            z.x += (b.vx / bs) * kb; z.y += (b.vy / bs) * kb;
            this.fx.blood.explode(5, b.x, b.y); sfx('hit');
            if (z.hp <= 0) this.killZombie(z);
            break;
          }
        }
      }
      b.life -= dt;
    }
    this.bullets = this.bullets.filter((b) => b.life > 0);
  }

  // returns true when the player died this frame
  updateZombies(dt) {
    const p = this.p;
    for (const z of this.zombies) {
      if (z.hp <= 0) continue;
      if (z.spawnT > 0) {
        z.spawnT -= dt;
        const s = clamp(1 - z.spawnT / 0.7, 0, 1);
        z.spr.setVisible(z.spawnT < 0.7).setScale(s * z.base).setAlpha(0.3 + 0.7 * s);
        if (z.spawnT < 0.7 && !z.dusted) { z.dusted = true; this.fx.white.explode(6, z.x, z.y); }
        continue;
      }
      z.hitCd -= dt; z.flash -= dt; z.wob += dt * 6;
      const dxp = p.x - z.x, dyp = p.y - z.y, dp = Math.hypot(dxp, dyp);
      if (!z.awake) {   // dormant: shuffle about near where it rose until something wakes it
        if (dp < Math.max(70, z.zone * AGGRO.touch)) { this.wake(z); continue; }
        z.wT -= dt;
        if (z.wT <= 0) { z.wT = rand(2, 4.5); const a = rand(0, TAU), r = rand(0, 70); z.wx = z.home.x + Math.cos(a) * r; z.wy = z.home.y + Math.sin(a) * r; }
        const wx = z.wx - z.x, wy = z.wy - z.y, wd = Math.hypot(wx, wy);
        if (wd > 6) {
          z.x += (wx / wd) * z.speed * AGGRO.wanderSpeed * dt; z.y += (wy / wd) * z.speed * AGGRO.wanderSpeed * dt;
          z.face += Phaser.Math.Angle.Wrap(Math.atan2(wy, wx) - z.face) * Math.min(1, dt * 3);
        }
        continue;
      }
      z.losT -= dt;
      if (z.losT <= 0) { z.losT = rand(0.15, 0.3); z.los = dp < 320 && lineClear(z.x, z.y, p.x, p.y, z.r - 2, this.solids); }
      let tx = p.x, ty = p.y;
      if (!z.los && dp > 50) { const w = this.nav.step(z.x, z.y); if (w) { tx = w.x; ty = w.y; } }
      const pr = this.priya;
      if (this.G.priya === 'following') {   // the follower is fair game when she is the closer one
        const dq = Math.hypot(pr.x - z.x, pr.y - z.y);
        if (dq < dp && dq < FOLLOWER.hunted && lineClear(z.x, z.y, pr.x, pr.y, z.r - 2, this.solids)) { tx = pr.x; ty = pr.y; }
        if (dq < z.r + pr.r + 3 && z.hitCd <= 0 && pr.inv <= 0) this.hurtFollower(z);
      }
      const dx = tx - z.x, dy = ty - z.y, d = Math.hypot(dx, dy) || 1;
      z.x += (dx / d) * z.speed * dt; z.y += (dy / d) * z.speed * dt;
      const diff = Phaser.Math.Angle.Wrap(Math.atan2(dyp, dxp) - z.face);
      z.face += diff * Math.min(1, dt * 8);
      if (dp < z.r + p.r + 3 && z.hitCd <= 0 && p.inv <= 0) {
        p.hp -= z.dmg; z.hitCd = 0.9; p.inv = 0.35;
        this.cameras.main.shake(140, 0.008);
        this.fx.red.explode(10, p.x, p.y);
        this.floatText(p.x, p.y - 26, '-' + z.dmg, '#ff6b6b');
        sfx('hurt');
        if (p.hp <= 0) { p.hp = 0; this.onDeath(); return true; }
      }
    }
    // separation
    const zs = this.zombies;
    for (let i = 0; i < zs.length; i++) {
      const a = zs[i]; if (a.spawnT > 0 || a.hp <= 0) continue;
      for (let j = i + 1; j < zs.length; j++) {
        const b = zs[j]; if (b.spawnT > 0 || b.hp <= 0) continue;
        const dx = b.x - a.x, dy = b.y - a.y, rr = a.r + b.r, d2 = dx * dx + dy * dy;
        if (d2 < rr * rr && d2 > 1e-4) {
          const d = Math.sqrt(d2), q = (rr - d) / 2, nx = dx / d, ny = dy / d;
          a.x -= nx * q; a.y -= ny * q; b.x += nx * q; b.y += ny * q;
        }
      }
      const dx = a.x - p.x, dy = a.y - p.y, rr = a.r + p.r, d2 = dx * dx + dy * dy;
      if (d2 < rr * rr && d2 > 1e-4) { const d = Math.sqrt(d2); a.x += (dx / d) * (rr - d); a.y += (dy / d) * (rr - d); }
    }
    if (this.G.priya === 'following') for (const a of zs) {
      if (a.spawnT > 0 || a.hp <= 0) continue;
      const pr = this.priya, dx = a.x - pr.x, dy = a.y - pr.y, rr = a.r + pr.r, d2 = dx * dx + dy * dy;
      if (d2 < rr * rr && d2 > 1e-4) { const d = Math.sqrt(d2); a.x += (dx / d) * (rr - d); a.y += (dy / d) * (rr - d); }
    }
    for (const z of zs) if (z.spawnT <= 0 && z.hp > 0) collideCircle(z, this.solids);
    this.zombies = zs.filter((z) => z.hp > 0);
    return false;
  }

  hurtFollower(z) {
    const pr = this.priya;
    pr.hp -= z.dmg; z.hitCd = 0.9; pr.inv = 0.35;
    this.fx.red.explode(8, pr.x, pr.y);
    this.floatText(pr.x, pr.y - 26, '-' + z.dmg, '#ff9b9b');
    sfx('hurt', 0.6);
    if (pr.hp <= pr.maxHp * 0.5 && pr.hp > 0) this.bark('priyaHurt');
    if (pr.hp > 0) return;
    pr.hp = 0;
    this.G.priya = 'turning'; pr.turnT = FOLLOWER.turnTime;
    this.priyaTag.setText('PRIYA').setColor('#ff6b6b');
    this.fx.blood.explode(24, pr.x, pr.y); this.addDecal(pr.x, pr.y, 18);
    this.bark('priyaDown');
    this.banner('PRIYA IS DOWN', 'She is turning…', 2.2);
  }
  // she rises as the boss zombie
  turnFollower() {
    const pr = this.priya, G = this.G;
    G.priya = 'turned'; G.followerArmed = false;
    this.priyaSpr.setVisible(false); this.priyaTag.setVisible(false);
    this.addZombie('boss', pr.x, pr.y, 'boss', 0, true);
    const z = this.zombies[this.zombies.length - 1];
    z.spawnT = 0.7; z.boss = true;
    this.fx.red.explode(30, pr.x, pr.y);
    this.cameras.main.shake(260, 0.01);
    sfx('brute_die', 0.8);
    this.banner('PRIYA HAS TURNED', 'Put her down', 2.8);
  }

  updatePriya(dt) {
    const pr = this.priya, p = this.p, G = this.G;
    pr.inv -= dt;
    if (G.priya === 'turned') return;
    if (G.priya === 'turning') {   // lying where she fell, twitching red
      pr.turnT -= dt;
      this.priyaSpr.setTint(Math.floor(this.elapsed * 8) % 2 ? 0xff5050 : 0xffffff).setPosition(pr.x, pr.y).setRotation(pr.angle + Math.sin(this.elapsed * 30) * 0.05);
      this.priyaTag.setPosition(pr.x, pr.y - 30).setAlpha(0.6 + 0.4 * Math.sin(this.elapsed * 10));
      if (pr.turnT <= 0) this.turnFollower();
      return;
    }
    if (G.priya === 'hiding') {
      if (Math.hypot(p.x - pr.x, p.y - pr.y) < 110) {
        G.priya = 'following';
        this.priyaTag.setText('PRIYA').setColor('#7fe3d6');
        this.bark('priya', true);
        this.fx.cyan.explode(14, pr.x, pr.y); sfx('pickup');
        if (G.spareGun) this.time.delayedCall(1200, () => this.armFollower());
      }
    } else if (G.priya === 'following') {
      const d = Math.hypot(p.x - pr.x, p.y - pr.y);
      // safety net: if she stops closing the gap for 3s, she catches up off-screen
      if (d < pr.bestD - 8 || d < 120) { pr.bestD = d; pr.stuckT = 0; } else pr.stuckT += dt;
      if (pr.stuckT > 3) {
        const spot = this.nav.openNear(p.x - Math.cos(p.angle) * 70, p.y - Math.sin(p.angle) * 70);
        if (spot) { pr.x = spot.x; pr.y = spot.y; this.fx.cyan.explode(10, pr.x, pr.y); }
        pr.stuckT = 0; pr.bestD = Infinity;
      }
      if (d > 64) {
        const w = this.nav.step(pr.x, pr.y);
        const los = d < 200 && lineClear(pr.x, pr.y, p.x, p.y, pr.r - 2, this.solids);
        const tx = los || !w ? p.x : w.x, ty = los || !w ? p.y : w.y;
        const dx = tx - pr.x, dy = ty - pr.y, dd = Math.hypot(dx, dy) || 1, sp = d > 400 ? 340 : 250;
        pr.x += (dx / dd) * sp * dt; pr.y += (dy / dd) * sp * dt;
        pr.moveAng = Math.atan2(dy, dx);
        if (!G.followerArmed) pr.angle = pr.moveAng;
        collideCircle(pr, this.solids);
      }
      if (G.followerArmed) this.followerShoot(dt, d);
    }
    const PF = this.priyaFrames, moved = Math.hypot(pr.x - (pr.lx ?? pr.x), pr.y - (pr.ly ?? pr.y));
    pr.lx = pr.x; pr.ly = pr.y;
    const armedDir = G.followerArmed && moved > 0.5 ? moveDir(pr.moveAng, pr.angle) : null;
    if (armedDir && PF.armed[armedDir]) {   // armed: 8-way steps while she aims with you
      this.priyaStep = (this.priyaStep + Math.min(moved, 20) / PRIYA_SPRITE.stride) % 1;
      this.priyaSpr.setTexture(`priya_armed_${armedDir}_${Math.floor(this.priyaStep * PF.armed[armedDir]) % PF.armed[armedDir]}`);
    } else if (G.followerArmed && PF.armedIdle && moved <= 0.5) {
      this.priyaSpr.setTexture('priya_armed_idle_0');
    } else if (PF.walk && moved > 0.5) {
      this.priyaStep = (this.priyaStep + Math.min(moved, 20) / PRIYA_SPRITE.stride) % 1;
      this.priyaSpr.setTexture(`priya_walk_${Math.floor(this.priyaStep * PF.walk) % PF.walk}`);
    } else if (PF.idle) this.priyaSpr.setTexture(`priya_idle_${Math.floor(this.elapsed * PRIYA_SPRITE.idleFps) % PF.idle}`);
    if (PF.idle) this.priyaSpr.setScale(PRIYA_SPRITE.worldSize / this.priyaSpr.frame.width);   // armed frames are 512 px, the rest 384
    this.priyaSpr.setPosition(pr.x, pr.y).setRotation(pr.angle);
    this.priyaTag.setPosition(pr.x, pr.y - 30);
    if (G.priya === 'hiding') this.priyaTag.setAlpha(0.6 + 0.4 * Math.sin(this.elapsed * 6));
    else this.priyaTag.setAlpha(0.8);
  }

  // hand the spare gun to the follower: from now on she shoots wherever you shoot
  armFollower() {
    const G = this.G;
    if (G.followerArmed) return;
    G.followerArmed = true; G.spareGun = false;
    this.priyaTag.setText('PRIYA ▸ ARMED');
    this.fx.cyan.explode(18, this.priya.x, this.priya.y); sfx('weapon_pickup');
    this.banner('PRIYA IS ARMED', 'She fires the same way you do', 3);
    this.bark('priyaArmed');
  }

  // armed follower: while you fire she turns to your aim and fires that way from where she stands
  followerShoot(dt, distToPlayer) {
    const pr = this.priya, p = this.p, wp = WEAPONS.follower;
    pr.fireCd -= dt; pr.flash -= dt;
    if (this.firing) pr.angle = p.angle;
    else if (Math.hypot(pr.x - (pr.lx ?? pr.x), pr.y - (pr.ly ?? pr.y)) > 0.5) pr.angle = pr.moveAng;
    if (!this.firing || pr.fireCd > 0 || distToPlayer > 700) return;
    pr.fireCd = wp.cd * rand(0.9, 1.15);
    const ca = Math.cos(pr.angle), sa = Math.sin(pr.angle), mu = PRIYA_SPRITE.muzzle, ms = PRIYA_SPRITE.muzzleSide;
    const gx = pr.x + ca * mu - sa * ms, gy = pr.y + sa * mu + ca * ms;
    if (pointBlocksBullet(gx, gy, this.solids)) return;   // muzzle inside a wall
    const a = pr.angle + rand(-wp.spread, wp.spread), sp = wp.speed * rand(0.92, 1.05);
    this.bullets.push({ x: gx, y: gy, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: wp.life, dmg: wp.dmg, kb: wp.kb, rapid: false, pellet: false, ally: true });
    pr.flash = 0.05;
    sfx('pistol', 0.6);
    this.noise(pr.x, pr.y, AGGRO.noise.follower);
  }

  checkMainCleared() {
    const G = this.G;
    if (G.mainCleared || !G.spawned.main || this.zombies.some((z) => z.room === 'main')) return;
    G.mainCleared = true;
    for (const d of this.doors) if (d.need === 'clear') d.open = true;
    this.rebuildSolids(); this.refreshDoorSigns(); sfx('door');
    this.banner('FLOOR CLEARED', 'North and East doors unlocked. West needs a Keycard', 3.4);
    this.bark('cleared');
  }

  updatePickups() {
    const p = this.p;
    for (const k of this.pickups) {
      if (k.taken) continue;
      const bob = Math.sin(this.elapsed * 3 + k.phase) * 3;
      k.spr.setY(k.y + bob);
      k.glow.setScale(0.8 + 0.12 * Math.sin(this.elapsed * 4 + k.phase));
      if (Math.hypot(k.x - p.x, k.y - p.y) >= k.r + p.r) continue;
      const prNear = this.G.priya === 'following' && Math.hypot(this.priya.x - p.x, this.priya.y - p.y) < FOLLOWER.healRange;
      if (k.type === 'health' && p.hp >= p.maxHp && !(prNear && this.priya.hp < this.priya.maxHp)) continue;
      this.removePickup(k); sfx({ keycard: 'keycard', scatter: 'weapon_pickup', rapid: 'powerup', health: 'powerup' }[k.type] || 'pickup');
      const fxKey = { keycard: 'cyan', health: 'red', scatter: 'purple', file: 'spark', rapid: 'spark', sidearm: 'cyan' }[k.type];
      this.fx[fxKey].explode(22, k.x, k.y);
      if (k.type === 'keycard') {
        this.G.keycard = true;
        this.doors.find((d) => d.id === 'W').open = true;
        this.rebuildSolids(); this.refreshDoorSigns();
        this.time.delayedCall(300, () => sfx('door'));
        this.banner('KEYCARD ACQUIRED', 'Security Hub (West) unlocked', 3.2);
        this.bark('keycard');
        if (!this.G.horde) this.time.delayedCall(1200, () => { if (!this.G.ended && !this.G.horde) { this.startHorde('alarm'); this.bark('alarm'); } });
      } else if (k.type === 'health') {
        const h = Math.min(50, p.maxHp - p.hp); p.hp += h;
        this.floatText(k.x, k.y - 20, `+${h} HP`, '#7dff8a');
        if (prNear) { const pr = this.priya, hq = Math.min(50, pr.maxHp - pr.hp); pr.hp += hq; if (hq) this.floatText(pr.x, pr.y - 26, `+${hq}`, '#7fe3d6'); }
        this.banner('HEALTH PACK', `+${h} HP`, 1.8);
      } else if (k.type === 'rapid') {
        p.rapid = 15; this.banner('RAPID FIRE!', '15 seconds of pure office rage', 2);
      } else if (k.type === 'scatter') {
        p.weapon = 'scatter'; p.fireCd = 0;
        this.banner('SCATTER SHOT', 'Fires 6 pellets in a wide cone. Get close: short range, huge damage', 4);
        this.bark('scatter');
      } else if (k.type === 'sidearm') {
        if (this.G.priya === 'following') this.armFollower();
        else { this.G.spareGun = true; this.banner('SPARE GUN', 'Find a survivor to hand it to', 3); }
      } else if (k.type === 'file') {
        this.G.files.push(k.file.id);
        this.openFile(k.file);
      }
    }
  }

  openFile(file) {
    releaseAll(); input.locked = true;
    this.scene.pause();
    this.hud().showFile(file, () => {
      input.locked = false;
      this.scene.resume();
      this.bark('file');
    });
  }

  // returns true when the map has finished
  // calm (NOCOMBAT) / combat (COMBAT) / boss (BOSSFIGHT): goes up at once, back down after 5 s of quiet
  updateMusic(dt) {
    const p = this.p, H = this.G.hack, M = this.mus;
    let threat = (H.started && !H.done) || this.G.horde ? 2 : 0;
    for (const z of this.zombies) {
      if (threat === 2) break;
      if (z.hp <= 0 || z.spawnT > 0 || !z.awake) continue;
      const d = Math.hypot(z.x - p.x, z.y - p.y);
      if ((z.type === 'brute' || z.type === 'boss') && d < 520) threat = 2; else if (d < 430) threat = 1;
    }
    const want = ['music_calm', 'music_combat', 'music_boss'][threat], rank = { music_calm: 0, music_combat: 1, music_boss: 2 };
    if (rank[want] >= rank[M.state]) { M.state = want; M.hold = 5; }
    else if ((M.hold -= dt) <= 0) { M.state = want; M.hold = 5; }
    music(M.state);
  }

  updateHack(dt) {
    const G = this.G, H = G.hack, p = this.p;
    if (G.keycard && !H.done) {
      const inZone = Math.hypot(p.x - TERMINAL.x, p.y - TERMINAL.y) < TERMINAL.r;
      const helper = G.priya === 'following' && Math.hypot(this.priya.x - TERMINAL.x, this.priya.y - TERMINAL.y) < 240;
      // stepping into the zone starts the uplink; then it is a survival timer (the hack horde)
      if (inZone && !H.started && !G.horde) { H.started = true; this.startHorde('hack'); this.bark('hack'); }
      if (G.horde?.key === 'hack') H.progress = G.horde.t;
      else if (H.started) H.progress = TERMINAL.need;   // the horde timer ran out
      if (H.progress >= TERMINAL.need) {
        H.done = true; H.doneT = 1.6; sfx('win'); loop('hack_loop', false);
        this.banner('ACCESS GRANTED', 'Map 1 complete', 2);
        for (const z of this.zombies) { this.fx.blood.explode(8, z.x, z.y); this.addDecal(z.x, z.y, z.r); this.dropCorpse(z); }
        this.zombies = [];
        this.cameras.main.flash(300, 120, 255, 170);
      }
    }
    if (H.done) { H.doneT -= dt; if (H.doneT <= 0) { this.finishRun(); return true; } }
    return false;
  }

  // ------------------------------------------------------------------ per-frame visuals
  // A rendered zombie plays its death fall where it stood, lies there, then fades. Drawn ones just vanish.
  dropCorpse(z) {
    if (!z.look || !z.look.die.length || z.spawnT > 0) { z.spr.destroy(); return; }
    z.spr.clearTint().setAlpha(1).setScale(z.base).setDepth(2.5).setTexture(`zs_${z.look.id}_die_0`);
    this.corpses.push({ spr: z.spr, look: z.look, t: 0 });
    if (this.corpses.length > 24) this.corpses.shift().spr.destroy();
  }
  updateCorpses(dt) {
    const C = ZOMBIE_SPRITE;
    for (const c of this.corpses) {
      c.t += dt;
      const n = c.look.die.length;
      c.spr.setTexture(`zs_${c.look.id}_die_${Math.min(n - 1, Math.floor((c.t / C.dieTime) * n))}`);
      const fade = c.t - C.dieTime - C.corpseTime;
      if (fade > 0) c.spr.setAlpha(Math.max(0, 1 - fade / C.fadeTime));
    }
    this.corpses = this.corpses.filter((c) => {
      if (c.t < C.dieTime + C.corpseTime + C.fadeTime) return true;
      c.spr.destroy(); return false;
    });
  }

  render(dt) {
    const p = this.p, G = this.G, t = this.elapsed;
    if (this.hasRender && this.moving && this.hasMoveSet) {   // strafe / backpedal: pick the set for where you step vs where you aim
      const d = moveDir(this.moveAng, p.angle), n = this.moveFrames[d];
      this.playerSpr.setTexture(`player_move_${d}_${Math.floor(this.walkPhase * n) % n}`);
    } else if (this.hasRender && this.walkKeys.length) this.playerSpr.setTexture(this.moving ? this.walkKeys[Math.floor(this.walkPhase * this.walkKeys.length) % this.walkKeys.length] : 'player_render');
    if (this.hasRender) this.playerSpr.setTint(p.rapid > 0 ? 0xffc080 : 0xffffff).setRotation(p.angle + this.facingOffset);
    else this.playerSpr.setTexture(p.rapid > 0 ? 'player_rapid' : 'player').setRotation(p.angle);
    this.playerSpr.setPosition(p.x, p.y).setAlpha(p.inv > 0 && Math.floor(t * 30) % 2 ? 0.45 : 1);
    for (const z of this.zombies) {
      if (z.spawnT > 0) { z.spr.setPosition(z.x, z.y); z.lx = z.x; z.ly = z.y; continue; }
      if (z.look) {   // legs move with the distance actually covered, so a blocked zombie stops stepping
        const moved = Math.hypot(z.x - (z.lx ?? z.x), z.y - (z.ly ?? z.y));
        z.step = (z.step + Math.min(moved, 20) / ZOMBIE_SPRITE.types[z.type].stride) % 1;
        z.spr.setTexture(`zs_${z.look.id}_walk_${Math.floor(z.step * z.look.walk.length) % z.look.walk.length}`);
      }
      z.lx = z.x; z.ly = z.y;
      z.spr.setPosition(z.x, z.y).setRotation(z.face + Math.sin(z.wob) * (z.look ? 0.04 : 0.08));
      if (z.flash > 0) z.spr.setTintFill(0xffffff); else z.spr.clearTint();
    }
    this.updateCorpses(dt);

    const g = this.dynG.clear();
    // server LEDs
    for (const s of this.baseSolids) {
      if (s.type !== 'rack' || !G.visited.has('north')) continue;
      for (let yy = s.y + 10; yy < s.y + s.h - 6; yy += 14) {
        g.fillStyle(Math.sin(t * 5 + yy * 0.37 + s.x) > 0 ? 0x39ff8a : 0x155a33).fillRect(s.x + 7, yy + 3, 4, 4);
        g.fillStyle(Math.sin(t * 3.3 + yy) > 0.6 ? 0xff9b2f : 0x4a2a10).fillRect(s.x + 14, yy + 3, 4, 4);
      }
    }
    // terminal + zone
    if (G.visited.has('west') || G.keycard) {
      const pulse = 0.5 + 0.5 * Math.sin(t * 4), pr = G.hack.progress / TERMINAL.need;
      g.fillStyle(G.hack.done ? 0x5aff8c : 0x3cc8ff, G.hack.done ? 0.25 : 0.08 + pulse * 0.07).fillCircle(TERMINAL.x, TERMINAL.y, TERMINAL.r);
      g.lineStyle(3, 0x5ad2ff, 0.7);
      for (let i = 0; i < 16; i++) { const a = t * 0.6 + (i / 16) * TAU; g.beginPath(); g.arc(TERMINAL.x, TERMINAL.y, TERMINAL.r, a, a + 0.22); g.strokePath(); }
      if (pr > 0) { g.lineStyle(9, 0x5fffb0); g.beginPath(); g.arc(TERMINAL.x, TERMINAL.y, TERMINAL.r - 8, -Math.PI / 2, -Math.PI / 2 + TAU * Math.min(1, pr)); g.strokePath(); }
      g.fillStyle(G.hack.done ? 0x4cff8a : G.keycard ? 0x50c8ff : 0x33404d, G.keycard && !G.hack.done ? 0.6 + 0.4 * Math.sin(t * 6) : 1)
        .fillRect(TERMINAL.x - 30, TERMINAL.y - 22, 60, 26);
    }
    // the wake-up zone of each dormant zombie, fading in as you get near it
    for (const z of this.zombies) {
      if (z.awake || z.spawnT > 0 || z.hp <= 0) continue;
      const k = 1 - Math.max(0, Math.hypot(z.x - p.x, z.y - p.y) - z.zone) / 260;
      if (k <= 0) continue;
      g.lineStyle(2, 0xff4a4a, 0.32 * k).strokeCircle(z.x, z.y, z.zone);
      g.fillStyle(0xff4a4a, 0.035 * k).fillCircle(z.x, z.y, z.zone);
    }
    // doors
    for (const d of this.doors) {
      const st = this.doorState(d);
      if (st !== 'open') {
        g.fillStyle(st === 'key' ? 0x7a6418 : 0x6e1f1f).fillRect(d.x, d.y, d.w, d.h);
        g.fillStyle(st === 'key' ? 0xf2c94c : 0xd94141);
        const horiz = d.w > d.h;
        for (let i = 0; i < (horiz ? d.w : d.h); i += 22) horiz ? g.fillRect(d.x + i, d.y, 8, d.h) : g.fillRect(d.x, d.y + i, d.w, 8);
      } else {
        g.fillStyle(0x50ff8c, 0.14).fillRect(d.x, d.y, d.w, d.h);
        const c = { x: d.x + d.w / 2, y: d.y + d.h / 2 }, bob = Math.sin(t * 5) * 6;
        const ax = c.x - Math.cos(d.ang) * (70 + bob), ay = c.y - Math.sin(d.ang) * (70 + bob), ca = Math.cos(d.ang), sa = Math.sin(d.ang);
        g.fillStyle(0x5fff9a, 0.75).fillTriangle(ax + ca * 14, ay + sa * 14, ax - ca * 8 - sa * 12, ay - sa * 8 + ca * 12, ax - ca * 8 + sa * 12, ay - sa * 8 - ca * 12);
      }
    }

    // bullets, muzzle flash, brute HP bars
    const f = this.fxG.clear();
    for (const b of this.bullets) {
      const tl = b.pellet ? 0.012 : 0.018;
      f.lineStyle(b.pellet ? 3 : 3.5, b.rapid ? 0xffb347 : b.pellet ? 0xe2c8ff : 0xfff3a0);
      f.lineBetween(b.x, b.y, b.x - b.vx * tl, b.y - b.vy * tl);
    }
    if (p.flash > 0) {
      const ca = Math.cos(p.angle), sa = Math.sin(p.angle), [mu, ms] = this.gunTip(), side = this.hasRender ? ms : 5, mx = p.x + ca * (mu + 10) - sa * side, my = p.y + sa * (mu + 10) + ca * side;
      f.fillStyle(0xfff2a8).fillCircle(mx, my, p.weapon === 'scatter' ? 9 : 6);
    }
    const pr = this.priya;
    if (pr.flash > 0) {   // the armed follower's muzzle flash
      const ca = Math.cos(pr.angle), sa = Math.sin(pr.angle), mu = PRIYA_SPRITE.muzzle + 10, ms = PRIYA_SPRITE.muzzleSide;
      f.fillStyle(0xbff7ef).fillCircle(pr.x + ca * mu - sa * ms, pr.y + sa * mu + ca * ms, 5);
    }
    for (const z of this.zombies) if (z.type === 'boss' && z.spawnT <= 0) {   // red glow under the turned follower
      f.fillStyle(0xff2020, 0.10 + 0.06 * Math.sin(this.elapsed * 6)).fillCircle(z.x, z.y, 58);
    }
    if (this.G.priya === 'following' && pr.hp < pr.maxHp) {
      f.fillStyle(0x000000, 0.6).fillRect(pr.x - 18, pr.y - 44, 36, 4);
      f.fillStyle(pr.hp > 50 ? 0x7fe3d6 : pr.hp > 25 ? 0xffc04a : 0xff5050).fillRect(pr.x - 18, pr.y - 44, (36 * pr.hp) / pr.maxHp, 4);
    }
    for (const z of this.zombies) if ((z.type === 'brute' || z.type === 'boss') && z.hp < z.maxHp && z.spawnT <= 0) {
      f.fillStyle(0x000000, 0.6).fillRect(z.x - 20, z.y - z.r - 12, 40, 5);
      f.fillStyle(0xdd3333).fillRect(z.x - 20, z.y - z.r - 12, (40 * z.hp) / z.maxHp, 5);
    }
  }

  // ------------------------------------------------------------------ objective (read by the HUD)
  objective() {
    const G = this.G, p = this.p;
    const sc = this.pickups.find((k) => k.type === 'scatter' && !k.taken);
    if (sc) return { text: 'Pick up the Scatter Shot!', x: sc.x, y: sc.y, label: 'SCATTER SHOT' };
    if (!G.mainCleared) {
      const left = this.zombies.filter((z) => z.room === 'main');
      let best = null, bd = Infinity;
      for (const z of left) { const d = Math.hypot(z.x - p.x, z.y - p.y); if (d < bd) { bd = d; best = z; } }
      return { text: `Clear the Cubicle Floor: ${left.length} zombie${left.length === 1 ? '' : 's'} left`, x: best ? best.x : null, y: best ? best.y : null, label: 'ZOMBIE', minor: true };
    }
    if (G.horde?.key === 'alarm') return { text: `Alarm! Hold out ${Math.ceil(G.horde.time - G.horde.t)}s`, x: null, y: null };
    if (!G.keycard) {
      if (p.room !== 'north') { const d = this.doors[0]; return { text: 'Find the Security Keycard in the Server Room (North)', x: d.x + d.w / 2, y: d.y + d.h / 2, label: 'SERVER ROOM' }; }
      const k = this.pickups.find((q) => q.type === 'keycard');
      return { text: 'Grab the glowing Security Keycard', x: k.x, y: k.y, label: 'KEYCARD' };
    }
    if (!G.hack.done) {
      if (p.room !== 'west') { const d = this.doors[2]; return { text: 'Go to the Security Hub (West)', x: d.x + d.w / 2, y: d.y + d.h / 2, label: 'SECURITY HUB' }; }
      const pct = Math.floor((G.hack.progress / TERMINAL.need) * 100);
      return { text: G.hack.started ? `Uplink ${pct}%. Hold out!` : 'Step into the terminal zone to start the uplink', x: TERMINAL.x, y: TERMINAL.y, label: 'TERMINAL' };
    }
    return { text: 'ACCESS GRANTED', x: null, y: null };
  }

  // ------------------------------------------------------------------ run end
  onDeath() {
    releaseAll();
    loop('hack_loop', false);
    this.fx.blood.explode(30, this.p.x, this.p.y);
    this.scene.pause();
    const kept = Math.floor(this.G.scrap * DEATH_KEEP);
    this.scene.launch('Results', { mode: 'dead', kills: this.G.kills, scrap: this.G.scrap, kept, canRevive: !this.G.revived });
  }

  revive() {
    const p = this.p;
    this.G.revived = true;
    p.hp = p.maxHp; p.inv = 2;
    for (const z of this.zombies) if (Math.hypot(z.x - p.x, z.y - p.y) < 170) { z.hp = 0; this.fx.blood.explode(8, z.x, z.y); this.addDecal(z.x, z.y, z.r); this.dropCorpse(z); }
    this.zombies = this.zombies.filter((z) => z.hp > 0);
    this.cameras.main.flash(400, 255, 255, 255);
    sfx('revive');
    if (this.G.hack.started && !this.G.hack.done) loop('hack_loop');
    this.scene.resume();
  }

  // death without revive: bank half the kill scrap
  bankDeath() {
    const kept = Math.floor(this.G.scrap * DEATH_KEEP);
    const files = this.G.files;
    updateSave((s) => { s.scrap += kept; s.files = [...new Set([...s.files, ...files])]; });
    return kept;
  }

  finishRun() {
    const G = this.G, p = this.p;
    G.ended = true;
    releaseAll();
    const hpLeft = Math.round(p.hp);
    const earned = G.scrap + MAP_BONUS * 1 + hpLeft;
    const stars = 1 + (hpLeft >= 50 ? 1 : 0) + (G.time <= PAR_TIME ? 1 : 0);
    const rescued = G.priya === 'following' && Math.hypot(this.priya.x - p.x, this.priya.y - p.y) < 600;
    let newStars = false;
    const save = updateSave((s) => {
      s.scrap += earned;
      if ((s.stars[MAP_ID] || 0) < stars) { s.stars[MAP_ID] = stars; newStars = true; }
      if (!s.bestTime[MAP_ID] || G.time < s.bestTime[MAP_ID]) s.bestTime[MAP_ID] = Math.round(G.time);
      s.files = [...new Set([...s.files, ...G.files])];
      if (rescued && !s.survivors.includes('priya')) s.survivors.push('priya');
    });
    const summary = {
      mode: 'win', kills: G.kills, killScrap: G.scrap, bonus: MAP_BONUS, hpLeft, earned, stars, newStars,
      time: G.time, par: PAR_TIME, hp50: hpLeft >= 50, underPar: G.time <= PAR_TIME,
      files: G.files.length, filesTotal: STORY_FILES.length, rescued, bank: save.scrap,
    };
    this.scene.stop('Hud');
    this.scene.start('Cutscene', { key: 'outro', next: 'Results', nextData: summary });
  }
}
