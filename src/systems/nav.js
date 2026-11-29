// Grid flow field so zombies (and Priya) path around cubicles, racks and doors.
import { WORLD, ROOM_LIST } from '../data/map1.js';

export const CELL = 40;
export const COLS = Math.ceil(WORLD.w / CELL);
export const ROWS = Math.ceil(WORLD.h / CELL);
const INF = 1e9;

export class FlowField {
  constructor() {
    this.blocked = new Uint8Array(COLS * ROWS);
    this.field = new Int32Array(COLS * ROWS);
    this.queue = new Int32Array(COLS * ROWS);
    this.start = -2;
  }
  rebuild(solids) {
    const pad = 14;
    for (let cy = 0; cy < ROWS; cy++) for (let cx = 0; cx < COLS; cx++) {
      const x = WORLD.x + cx * CELL + CELL / 2, y = WORLD.y + cy * CELL + CELL / 2;
      let b = 1;
      for (const r of ROOM_LIST) if (x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h) { b = 0; break; }
      if (!b) for (const s of solids) {
        if (x > s.x - pad && x < s.x + s.w + pad && y > s.y - pad && y < s.y + s.h + pad) { b = 1; break; }
      }
      this.blocked[cy * COLS + cx] = b;
    }
    this.start = -2;
  }
  cellOf(x, y) {
    const cx = Math.floor((x - WORLD.x) / CELL), cy = Math.floor((y - WORLD.y) / CELL);
    if (cx < 0 || cy < 0 || cx >= COLS || cy >= ROWS) return -1;
    return cy * COLS + cx;
  }
  cellCenter(c) {
    return { x: WORLD.x + (c % COLS) * CELL + CELL / 2, y: WORLD.y + ((c / COLS) | 0) * CELL + CELL / 2 };
  }
  // Recompute distances from the target's cell (only when it changes).
  target(x, y) {
    const start = this.cellOf(x, y);
    if (start === this.start) return;
    this.start = start;
    const { field, queue, blocked } = this;
    field.fill(INF);
    if (start < 0) return;
    let h = 0, t = 0;
    field[start] = 0; queue[t++] = start;
    while (h < t) {
      const c = queue[h++], cx = c % COLS, cy = (c / COLS) | 0, d = field[c] + 1;
      if (cx > 0)        { const n = c - 1;    if (!blocked[n] && field[n] > d) { field[n] = d; queue[t++] = n; } }
      if (cx < COLS - 1) { const n = c + 1;    if (!blocked[n] && field[n] > d) { field[n] = d; queue[t++] = n; } }
      if (cy > 0)        { const n = c - COLS; if (!blocked[n] && field[n] > d) { field[n] = d; queue[t++] = n; } }
      if (cy < ROWS - 1) { const n = c + COLS; if (!blocked[n] && field[n] > d) { field[n] = d; queue[t++] = n; } }
    }
  }
  // Next waypoint downhill from (x, y), or null when none is better.
  step(x, y) {
    const c = this.cellOf(x, y);
    if (c < 0) return null;
    const { field, blocked } = this;
    const cx = c % COLS, cy = (c / COLS) | 0;
    let best = field[c], bi = -1;
    for (let oy = -1; oy <= 1; oy++) for (let ox = -1; ox <= 1; ox++) {
      if (!ox && !oy) continue;
      const nx = cx + ox, ny = cy + oy;
      if (nx < 0 || ny < 0 || nx >= COLS || ny >= ROWS) continue;
      const ni = ny * COLS + nx;
      if (blocked[ni]) continue;
      if (ox && oy && (blocked[cy * COLS + nx] || blocked[ny * COLS + cx])) continue;
      if (field[ni] < best) { best = field[ni]; bi = ni; }
    }
    if (bi >= 0) return this.cellCenter(bi);
    // Pressed into a wall's padding (blocked or unreachable cell): head for the
    // closest open cell nearby that does lead to the target.
    if (blocked[c] || field[c] >= INF) {
      let bestScore = INF;
      for (let r = 1; r <= 3; r++) {
        for (let oy = -r; oy <= r; oy++) for (let ox = -r; ox <= r; ox++) {
          if (Math.max(Math.abs(ox), Math.abs(oy)) !== r) continue;
          const nx = cx + ox, ny = cy + oy;
          if (nx < 0 || ny < 0 || nx >= COLS || ny >= ROWS) continue;
          const ni = ny * COLS + nx;
          if (blocked[ni] || field[ni] >= INF) continue;
          const score = field[ni] + r * 2;
          if (score < bestScore) { bestScore = score; bi = ni; }
        }
        if (bi >= 0) return this.cellCenter(bi);
      }
    }
    return null;
  }
  // Nearest open, reachable cell centre to (x, y) within `maxR` cells.
  openNear(x, y, maxR = 4) {
    const c = this.cellOf(x, y);
    if (c < 0) return null;
    const cx = c % COLS, cy = (c / COLS) | 0;
    for (let r = 0; r <= maxR; r++) for (let oy = -r; oy <= r; oy++) for (let ox = -r; ox <= r; ox++) {
      if (Math.max(Math.abs(ox), Math.abs(oy)) !== r) continue;
      const nx = cx + ox, ny = cy + oy;
      if (nx < 0 || ny < 0 || nx >= COLS || ny >= ROWS) continue;
      const ni = ny * COLS + nx;
      if (!this.blocked[ni] && this.field[ni] < INF) return this.cellCenter(ni);
    }
    return null;
  }
}
