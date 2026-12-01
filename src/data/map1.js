// Map 1: The Corporate Office — layout, content and script.
// All coordinates are world pixels. Room 1 is 0..1800 x 0..1400.

export const T = 30; // outer wall thickness

export const ROOMS = {
  main:  { key: 'main',  name: 'Cubicle Floor', short: 'FLOOR',    x: 0,     y: 0,     w: 1800, h: 1400, floor: 0x2b2f36, line: 0x323741 },
  north: { key: 'north', name: 'Server Room',   short: 'SERVERS',  x: 500,   y: -1000, w: 800,  h: 1000, floor: 0x171e2a, line: 0x1e2736 },
  east:  { key: 'east',  name: 'Breakroom',     short: 'BREAK',    x: 1800,  y: 300,   w: 1100, h: 800,  floor: 0x3b3229, line: 0x44392e },
  west:  { key: 'west',  name: 'Security Hub',  short: 'SECURITY', x: -1100, y: 300,   w: 1100, h: 800,  floor: 0x1f2627, line: 0x273031 },
};
export const ROOM_LIST = Object.values(ROOMS);
export const WORLD = { x: -1120, y: -1020, w: 4040, h: 2440 };

export function buildSolids() {
  const solids = [];
  const S = (x, y, w, h, type, bullets = true) => solids.push({ x, y, w, h, type, bullets });
  const hW = (x1, x2, y) => S(x1 - T / 2, y - T / 2, x2 - x1 + T, T, 'wall');
  const vW = (x, y1, y2) => S(x - T / 2, y1 - T / 2, T, y2 - y1 + T, 'wall');

  // Room 1 shell (door gaps: north x 820-980, east/west y 620-780)
  hW(0, 820, 0); hW(980, 1800, 0); hW(0, 1800, 1400);
  vW(0, 0, 620); vW(0, 780, 1400);
  vW(1800, 0, 620); vW(1800, 780, 1400);
  // North, East, West shells
  vW(500, -1000, 0); vW(1300, -1000, 0); hW(500, 1300, -1000);
  hW(1800, 2900, 300); hW(1800, 2900, 1100); vW(2900, 300, 1100);
  hW(-1100, 0, 300); hW(-1100, 0, 1100); vW(-1100, 300, 1100);

  // Room 1: cubicle clusters (cubicle walls stop bullets, desks don't)
  for (const cx of [260, 620, 1180, 1540]) for (const cy of [270, 640, 1010]) {
    S(cx - 130, cy - 6, 260, 12, 'cubicle');
    S(cx - 6, cy - 100, 12, 200, 'cubicle');
    S(cx - 130, cy - 45, 12, 90, 'cubicle');
    S(cx + 118, cy - 45, 12, 90, 'cubicle');
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
      S(sx < 0 ? cx - 104 : cx + 22, sy < 0 ? cy - 44 : cy + 10, 82, 34, 'desk', false);
    }
  }
  S(860, 420, 80, 44, 'printer');
  S(875, 830, 50, 50, 'plant', false);
  S(40, 40, 60, 60, 'plant', false); S(1700, 40, 60, 60, 'plant', false);

  // North: server racks
  for (const rx of [560, 700, 1050, 1190]) { S(rx, -920, 50, 360, 'rack'); S(rx, -470, 50, 360, 'rack'); }
  S(850, -760, 100, 170, 'rack');
  S(850, -380, 100, 120, 'rack');

  // East: breakroom
  for (const tx of [1990, 2300]) for (const ty of [430, 880]) S(tx, ty, 140, 80, 'table', false);
  S(2560, 330, 320, 52, 'counter');
  S(2830, 560, 52, 90, 'vending'); S(2830, 680, 52, 90, 'vending');
  S(2540, 1000, 220, 60, 'couch', false);

  // West: security hub
  S(-640, 668, 80, 64, 'terminal');
  S(-1010, 370, 150, 44, 'console'); S(-1010, 990, 150, 44, 'console');
  S(-340, 370, 150, 44, 'console');  S(-340, 990, 150, 44, 'console');
  for (const [px, py] of [[-880, 540], [-880, 820], [-360, 540], [-360, 820]]) S(px, py, 44, 44, 'pillar');
  return solids;
}

export const DOORS = [
  { id: 'N', to: 'north', label: 'SERVER ROOM',  x: 820,  y: -15, w: 160, h: 30,  need: 'clear', sx: 900,  sy: 70,  ang: -Math.PI / 2 },
  { id: 'E', to: 'east',  label: 'BREAKROOM',    x: 1785, y: 620, w: 30,  h: 160, need: 'clear', sx: 1720, sy: 700, ang: 0 },
  { id: 'W', to: 'west',  label: 'SECURITY HUB', x: -15,  y: 620, w: 30,  h: 160, need: 'key',   sx: 80,   sy: 700, ang: Math.PI },
];

export const TERMINAL = { x: -600, y: 700, r: 115, need: 25 };   // need = seconds the uplink takes (a horde attacks meanwhile)
export const HACK_SPAWNS = [[-1040, 350], [-1040, 1050], [-600, 345], [-600, 1055], [-90, 350], [-90, 1050]];
// Hordes: a firefight-style timer. Zombies keep coming (awake, at most `max` of them at once) until it runs out.
//   points: where they come in (else any free spot in `room` at least minD from you)
export const HORDES = {
  alarm: { room: 'north', time: 20, every: [1.3, 1.9], max: 7, runner: 0.25, minD: 380, title: 'ALARM TRIPPED', sub: 'Hold out until it resets', bar: 'ALARM' },
  hack:  { room: 'west', time: TERMINAL.need, every: [1.0, 1.5], max: 9, runner: 0.3, points: HACK_SPAWNS, title: 'HACKING TERMINAL', sub: 'Hold out until the uplink finishes!', bar: 'TERMINAL UPLINK' },
};
export const PLAYER_START = { x: 900, y: 1260 };
export const PAR_TIME = 240; // seconds, for the third star

export const SPAWN_PLAN = {
  main:  { walker: 9, runner: 2, brute: 1, minD: 480 },
  north: { walker: 7, runner: 5, brute: 0, minD: 260 },
  east:  { walker: 6, runner: 4, brute: 1, minD: 300 },
  west:  { walker: 4, runner: 2, brute: 0, minD: 300 },
};

export const PICKUPS = [
  { type: 'keycard', x: 655,  y: -740 },
  { type: 'health',  x: 2720, y: 460 },
  { type: 'rapid',   x: 2150, y: 700 },
];

export const PRIYA = { x: 900, y: -905 };

export const STORY_FILES = [
  { id: 'm1f1', x: 1400, y: 825, kind: 'MEMO', title: 'Mandatory Overtime',
    body: 'All staff must stay on site tonight for the LAZARUS wellness screening.\n\nFree flu shots in the breakroom. Attendance is tracked by badge.\n\n— Human Resources' },
  { id: 'm1f2', x: 2650, y: 945, kind: 'EMAIL', title: 'Re: the coffee tastes off',
    body: 'From: K. Duarte\nTo: Facilities\n\nEveryone who had the "wellness" coffee went home sick at noon. Then they came back.\n\nThey are sitting at their desks. They won\'t answer me.' },
  { id: 'm1f3', x: -1000, y: 700, kind: 'VOICEMAIL', title: 'V. Vale, 1:58 AM',
    body: '"Phase 3 is live. If the Hub terminal comes online, wipe it.\n\nNobody leaves this building until the numbers are in."' },
];

// Maya's radio lines (and Priya's). `who` picks the portrait.
export const BARKS = {
  start:      { who: 'MAYA',  gesture: 'point', text: "Clear the floor. The door locks won't release while they're moving." },
  quiet:      { who: 'MAYA',  gesture: 'talk', text: "They're dormant until something wakes them. Shoot near one and the whole pack comes running." },
  alarm:      { who: 'MAYA',  gesture: 'angry', text: "You tripped the server alarm. Hold that room, it resets in twenty seconds!" },
  scatter:    { who: 'MAYA',  gesture: 'talk', text: 'Facilities kept that for rodent control. Get close and let it spread.' },
  cleared:    { who: 'MAYA',  gesture: 'point', text: 'Doors are open. Someone badged into the Server Room an hour ago and never left.' },
  priya:      { who: 'PRIYA', gesture: 'talk', text: "The keycard's in the rack aisle. Please, get me out of here. I'll follow you." },
  keycard:    { who: 'MAYA',  gesture: 'nod', text: "Clearance level 4. That's your way into the Hub, west side." },
  hack:       { who: 'MAYA',  gesture: 'angry', text: 'The uplink is loud and every one of them can hear it. Hold that zone.' },
  priyaHurt:  { who: 'PRIYA', gesture: 'shake', text: "I'm hit! Rook, get them off me!" },
  priyaDown:  { who: 'MAYA',  gesture: 'shake', text: "Priya's down... Rook, she's turning. Don't let her get close." },
  hackPriya:  { who: 'PRIYA', gesture: 'nod', text: 'Let me patch in. I can speed that uplink up.' },
  priyaArmed: { who: 'PRIYA', gesture: 'shrug', text: "I've never fired one of these. Aim where you want them and I'll shoot there too." },
  lowhp:      { who: 'MAYA',  gesture: 'shake', text: "Rook, you're bleeding out. There's a med kit in the breakroom." },
  file:       { who: 'MAYA',  gesture: 'nod', text: "Hang on to that. Anything Vale wrote down, I want to read." },
};

// Comic-panel cutscenes. `art` names a drawing in CutsceneScene.
export const CUTSCENES = {
  intro: {
    name: 'Overtime',
    panels: [
      { art: 'tower',   who: '',      text: 'Vale Dynamics HQ. 2:14 AM. Quarterly results are due at nine.' },
      { art: 'desk',    who: 'MAYA',  gesture: 'talk', text: 'Rook, lockdown just hit every floor. You seeing this?' },
      { art: 'monitor', who: 'ROOK',  gesture: 'shrug', text: 'They clocked out hours ago.' },
      { art: 'badge',   who: 'MAYA',  gesture: 'point', text: 'Get to the Security Hub. That terminal can open the building.' },
      { art: 'title',   who: '',      text: 'MAP 1: THE CORPORATE OFFICE' },
    ],
  },
  outro: {
    name: 'Exit Interview',
    panels: [
      { art: 'terminal', who: '',     text: 'PROJECT LAZARUS. PHASE 3: WORKFORCE CONTINUITY.' },
      { art: 'vale',     who: 'VALE', gesture: 'angry', text: 'Death is only a gap in productivity. We closed it.' },
      { art: 'city',     who: 'MAYA', gesture: 'shake', text: "This isn't a leak, Rook. It's a rollout." },
      { art: 'stairs',   who: 'ROOK', gesture: 'nod', text: 'Next stop, the garage.' },
    ],
  },
};
