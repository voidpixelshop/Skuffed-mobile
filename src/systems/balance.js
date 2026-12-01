// Numbers from the design plan (Formulas section).
export const WEAPONS = {
  pistol:  { name: 'PISTOL',       cd: 0.30, pellets: 1, spread: 0.03, speed: 950, life: 0.75, dmg: 1.5, kb: 6 },
  // the follower's gun (a 'sidearm' pickup in a map hands it over): she fires where you fire
  follower: { name: 'SIDEARM',    cd: 0.42, pellets: 1, spread: 0.07, speed: 900, life: 0.7,  dmg: 1,   kb: 4 },
  scatter: { name: 'SCATTER SHOT', cd: 0.55, pellets: 6, spread: 0.30, speed: 820, life: 0.38, dmg: 1,   kb: 10 },
};
export const SCATTER_KILLS = 5;

export const ZTYPES = {
  walker: { r: 15, hp: 3,  speed: [62, 88],   dmg: 10, scrap: 5 },
  runner: { r: 13, hp: 2,  speed: [150, 175], dmg: 8,  scrap: 8 },
  brute:  { r: 24, hp: 12, speed: [48, 56],   dmg: 22, scrap: 20 },
  boss:   { r: 24, hp: 36, speed: [96, 108],  dmg: 25, scrap: 60 },   // the follower after she turns
};

// The follower: zombies hunt her too. At 0 HP she falls and rises `turnTime` s later as a boss zombie.
export const FOLLOWER = { hp: 100, turnTime: 2.4, healRange: 170, hunted: 260 };

export const MAP_BONUS = 150;          // × map number
export const DEATH_KEEP = 0.5;         // share of kill scrap kept on death
export const PRIYA_HACK_BONUS = 1.25;  // hack speed while Priya is with you (5s → 4s)
export const COLORS = {
  accent: 0x9fe36b, gold: 0xffd65a, text: 0xe8efe8, danger: 0xe35b5b, cyan: 0x5fd0ff, purple: 0xc9a2ff,
};

// Dormant zombies: each one idles (shuffling near where it rose) until something wakes it:
//   - a shot fired inside its zone (zone x the weapon's noise), by you or your follower
//   - being hit, or you walking right up to it (inside `touch` x its zone)
//   - a zombie waking within `chain` px of it (they groan)
// The Cubicle Floor's zones are small so the first fights come one or two at a time.
export const AGGRO = {
  zone: { main: 210, north: 340, east: 340, west: 340 }, other: 340,
  touch: 0.42, chain: 120, wanderSpeed: 0.25,
  noise: { pistol: 1, scatter: 1.15, follower: 0.85 },
};
