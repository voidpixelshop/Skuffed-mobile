// What the game will load from public/assets when the files are there.
// Anything missing falls back to the code-drawn art and synth sounds.
import files from 'virtual:asset-manifest';

export const ASSET_BASE = 'assets/';
export const hasAsset = (rel) => files.includes(rel);

const AUDIO_EXT = ['ogg', 'mp3', 'm4a', 'wav'];
const IMAGE_EXT = ['png', 'webp', 'jpg', 'jpeg'];
const VIDEO_EXT = ['mp4', 'webm'];

// Sound slots. Drop  public/assets/audio/<key>.ogg|mp3|m4a|wav  in, or several
// takes as <key>_1.ogg, <key>_2.ogg … and one is picked at random each time.
//   synth: built-in fallback blip (null = silent until a file is added)
//   vary:  random pitch spread in cents, so repeats don't sound identical
export const SOUNDS = {
  pistol:        { synth: 'pistol',  volume: 0.55, vary: 120, desc: 'Pistol shot' },
  scatter:       { synth: 'scatter', volume: 0.65, vary: 80,  desc: 'Scatter Shot blast' },
  hit:           { synth: 'hit',     volume: 0.4,  vary: 200, desc: 'Bullet hitting a zombie' },
  die:           { synth: 'die',     volume: 0.55, vary: 150, desc: 'Walker or runner dies' },
  brute_die:     { synth: 'die',     volume: 0.7,  vary: 80,  desc: 'Brute dies' },
  hurt:          { synth: 'hurt',    volume: 0.6,  vary: 100, desc: 'Rook takes damage' },
  footstep:      { synth: null,      volume: 0.25, vary: 150, desc: 'Rook footstep (plays every few steps)' },
  groan:         { synth: null,      volume: 0.5,  vary: 200, desc: 'Zombie groan near the player' },
  pickup:        { synth: 'pickup',  volume: 0.6,  vary: 0,   desc: 'Generic pickup' },
  weapon_pickup: { synth: 'pickup',  volume: 0.7,  vary: 0,   desc: 'Picking up the Scatter Shot' },
  powerup:       { synth: 'pickup',  volume: 0.7,  vary: 0,   desc: 'Rapid Fire / Health Pack' },
  keycard:       { synth: 'pickup',  volume: 0.7,  vary: 0,   desc: 'Keycard picked up' },
  door:          { synth: 'door',    volume: 0.7,  vary: 0,   desc: 'Doors unlocking' },
  radio:         { synth: 'radio',   volume: 0.5,  vary: 0,   desc: 'Radio squelch before a bark' },
  page:          { synth: 'page',    volume: 0.6,  vary: 50,  desc: 'Story file opened / cutscene panel turn' },
  hack_loop:     { synth: null,      volume: 0.45, vary: 0,   desc: 'Terminal uplink hum (loops while hacking)', loop: true },
  win:           { synth: 'win',     volume: 0.8,  vary: 0,   desc: 'Access granted' },
  revive:        { synth: 'win',     volume: 0.8,  vary: 0,   desc: 'Revived after the ad' },
  ui:            { synth: null,      volume: 0.5,  vary: 0,   desc: 'Button press' },
  reward:        { synth: 'pickup',  volume: 0.7,  vary: 0,   desc: '2x scrap granted' },
  ambience:      { synth: null,      volume: 0.35, vary: 0,   desc: 'Office ambience bed (loops in game)', loop: true },
  music_cutscene: { synth: null,     volume: 0.5,  vary: 0,   desc: 'Menu, intro and outro music (CUTSCENE MUSIC)', loop: true },
  music_calm:    { synth: null,      volume: 0.4,  vary: 0,   desc: 'Exploring, no zombies close (NOCOMBAT)', loop: true },
  music_combat:  { synth: null,      volume: 0.45, vary: 0,   desc: 'Zombies close by (COMBAT)', loop: true },
  music_boss:    { synth: null,      volume: 0.5,  vary: 0,   desc: 'A brute nearby, or the terminal hack hold-out (BOSSFIGHT)', loop: true },
  music_win:     { synth: null,      volume: 0.5,  vary: 0,   desc: 'Map Complete sting' },
};

// Returns [{ key, url }] for every take of a sound that exists on disk.
export function soundFiles(name) {
  const re = new RegExp(`^audio/${name}(_\\d+)?\\.(${AUDIO_EXT.join('|')})$`);
  const takes = files.filter((f) => re.test(f));
  // one entry per take (prefer the first extension found for each take)
  const seen = new Map();
  for (const f of takes) {
    const take = f.replace(/\.[^.]+$/, '');
    if (!seen.has(take)) seen.set(take, f);
  }
  return [...seen.values()].map((f, i) => ({ key: `${name}#${i}`, url: ASSET_BASE + f }));
}

// Rook's sprite: a top-down render of your character, transparent background.
//   worldSize: how wide the sprite is in the game world (the collision circle is 32 wide)
//   facing:    which way the character faces in the image ('right' | 'up' | 'down' | 'left')
//   muzzle:    distance from the centre to the rifle's muzzle along the facing line, in world pixels
//   muzzleSide: how far the muzzle sits to the right of that line (the gun is held on the right side)
export const PLAYER_SPRITE = { file: 'sprites/player.png', worldSize: 104, facing: 'right', muzzle: 45, muzzleSide: 18 };
// Walk cycle: sprites/player_walk_01.png, _02 ... (same size and framing as player.png), played while moving.
//   cycle: seconds for one full cycle (two steps) at full stick; footsteps land every half cycle
export const PLAYER_WALK = { prefix: 'sprites/player_walk_', cycle: 0.68, muzzle: 45, muzzleSide: 20 };
// 8-way movement while aiming: sprites/player_move_<dir>_NN.png, <dir> = where you step compared to where you aim
// (fwd, fwd_r, right, back_r, back, back_l, left, fwd_l). Rifle 8-Way Locomotion Pack 'walk *' clips on me.glb,
// tools/blender/render_walk_frames.py. Used instead of player_walk_ when present.
export const MOVE_DIRS = ['fwd', 'fwd_r', 'right', 'back_r', 'back', 'back_l', 'left', 'fwd_l'];
export const PLAYER_MOVE = { prefix: 'sprites/player_move_', muzzle: 38, muzzleSide: 14 };
export const walkFrames = () => files.filter((f) => f.startsWith(PLAYER_WALK.prefix) && /\.(png|webp)$/.test(f)).sort();
// Zombies: sprites/zombie/<type>_<look>_<walk|die>_NN.png, e.g. walker_1_walk_01.png, brute_1_die_06.png.
// Several looks per type are picked at random. Rendered facing right by tools/blender/render_zombie_frames.py
// at ortho 2.4 (= 2.4/1.497 of the player's 104 world px). `scale` makes a type bigger than a person;
// `stride` is world px travelled per walk loop (sets how fast the legs move at a zombie's speed).
export const ZOMBIE_SPRITE = {
  dir: 'sprites/zombie/', worldSize: 104 * 2.4 / 1.497, dieTime: 0.55, corpseTime: 6, fadeTime: 1.2,
  types: { walker: { scale: 1, stride: 95 }, runner: { scale: 1, stride: 140 }, brute: { scale: 1.15, stride: 95 }, boss: { scale: 1.4, stride: 150 } },
};
// { walker: [ { id: 'walker_1', walk: [files], die: [files] }, ... ], ... } for every look on disk
export function zombieLooks() {
  const out = {};
  const re = new RegExp(`^${ZOMBIE_SPRITE.dir}(\\w+?)_(\\d+)_(walk|die)_\\d+\\.(png|webp)$`);
  for (const f of [...files].sort()) {
    const m = f.match(re);
    if (!m) continue;
    const id = `${m[1]}_${m[2]}`;
    const list = (out[m[1]] ||= []);
    let look = list.find((l) => l.id === id);
    if (!look) list.push((look = { id, walk: [], die: [] }));
    look[m[3]].push(f);
  }
  for (const t in out) out[t] = out[t].filter((l) => l.walk.length);
  return out;
}
// Surfaces: textures/<name>.jpg|png|webp tiled over a room's floor (floor_<room key>) or a furniture type
// (wall, desk, table, counter, pillar). Missing files fall back to the drawn flat colours.
//   scale: texture px -> world px (0.5 = a 512 px texture repeats every 256 world px); tint: darkens for the mood
export const SURFACES = {
  floor_main:  { scale: 0.5,  tint: 0x9aa6b8 },   // carpet (greyed, tinted office blue)
  floor_north: { scale: 0.3,  tint: 0x8a96a8 },   // steel plate
  floor_east:  { scale: 0.4,  tint: 0xb8aea0 },   // checker tiles
  floor_west:  { scale: 0.5,  tint: 0x9aa0a0 },   // concrete
  wall:        { scale: 0.25, tint: 0x9aa0a8 },
  desk:        { scale: 0.25, tint: 0xc8b8a8 },
  table:       { scale: 0.3,  tint: 0xd0d0d0 },
  counter:     { scale: 0.3,  tint: 0xb8b8b8 },
  pillar:      { scale: 0.25, tint: 0xa0a0a0 },
};
export const surfaceFile = (name) => firstExisting(`textures/${name}`, IMAGE_EXT);
export const FACING_OFFSET = { right: 0, down: -Math.PI / 2, up: Math.PI / 2, left: Math.PI };

export function firstExisting(base, exts) {
  for (const e of exts) if (hasAsset(`${base}.${e}`)) return ASSET_BASE + `${base}.${e}`;
  return null;
}

// Cutscene media for panel n (1-based) of a script, e.g. intro panel 3:
//   cutscenes/intro_03.mp4|webm  (rendered shot; its own audio plays)
//   cutscenes/intro_03.png|webp|jpg  (still)
//   voice/intro_03.ogg|mp3|m4a|wav   (spoken line; the panel waits for it)
export function panelMedia(script, n) {
  const id = `${script}_${String(n).padStart(2, '0')}`;
  return {
    id,
    video: firstExisting(`cutscenes/${id}`, VIDEO_EXT),
    image: firstExisting(`cutscenes/${id}`, IMAGE_EXT),
    voice: firstExisting(`voice/${id}`, AUDIO_EXT),
  };
}

// Priya: sprites/priya_idle_NN.png (while hiding / standing) and sprites/priya_walk_NN.png (following you),
// rendered facing right at the player's scale (ortho 1.497) by tools/blender/render_zombie_frames.py.
// Armed follower (after you hand her a spare gun): sprites/priya_armed_idle_NN.png and priya_armed_<dir>_NN.png (same 8 dirs).
export const PRIYA_SPRITE = { idle: 'sprites/priya_idle_', walk: 'sprites/priya_walk_', armed: 'sprites/priya_armed_', worldSize: 104, idleFps: 2, stride: 150, muzzle: 38, muzzleSide: 14 };
export const framesOf = (prefix) => files.filter((f) => f.startsWith(prefix) && /^\d+\.(png|webp)$/.test(f.slice(prefix.length))).sort();

// Pickup pictures: pickups/<type>.png|webp (keycard, health, rapid, scatter, file) replace the drawn icons.
// `width` is how wide it is drawn in world px (height follows the picture).
export const PICKUP_ART = { width: { scatter: 70, sidearm: 70, keycard: 44, health: 44, rapid: 44, file: 44 } };
export const pickupFile = (type) => firstExisting(`pickups/${type}`, IMAGE_EXT);

// Talking faces: portraits/<speaker>.png (rook, maya, priya, vale) shown in a box beside radio barks and
// cutscene captions. Rendered by tools/blender/render_portrait.py. Missing ones fall back to a coloured initial.
// Talking sheets (waist-up, lip sync, gestures): talk/<who>.json + talk/<who>_<gesture>.png from
// tools/blender/render_talker.py. Used instead of the still portrait when present.
export const talkFiles = (who) => {
  const w = String(who).toLowerCase();
  if (!hasAsset(`talk/${w}.json`)) return null;
  return { json: ASSET_BASE + `talk/${w}.json`, sheets: Object.fromEntries(files.filter((f) => f.startsWith(`talk/${w}_`) && f.endsWith('.png') && !f.endsWith('_tmp.png')).map((f) => [f.slice(`talk/${w}_`.length, -4), ASSET_BASE + f])) };
};
export const portraitFile = (who) => firstExisting(`portraits/${String(who).toLowerCase()}`, IMAGE_EXT);
