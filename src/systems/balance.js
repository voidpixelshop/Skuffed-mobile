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
};

export const MAP_BONUS = 150;          // × map number
export const DEATH_KEEP = 0.5;         // share of kill scrap kept on death
export const PRIYA_HACK_BONUS = 1.25;  // hack speed while Priya is with you (5s → 4s)
export const COLORS = {
  accent: 0x9fe36b, gold: 0xffd65a, text: 0xe8efe8, danger: 0xe35b5b, cyan: 0x5fd0ff, purple: 0xc9a2ff,
};
