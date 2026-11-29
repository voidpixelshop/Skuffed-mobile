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
export const PLAYER_WALK = { prefix: 'sprites/player_walk_', cycle: 0.68, muzzle: 27, muzzleSide: 12 };   // the walk carries the rifle lower and closer
export const walkFrames = () => files.filter((f) => f.startsWith(PLAYER_WALK.prefix) && /\.(png|webp)$/.test(f)).sort();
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
