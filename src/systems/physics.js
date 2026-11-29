// Circle-vs-rectangle pushes and bullet checks against solid rectangles.
export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const rand = (a, b) => a + Math.random() * (b - a);
export const TAU = Math.PI * 2;

export function collideCircle(e, solids) {
  for (const s of solids) {
    if (e.x + e.r < s.x || e.x - e.r > s.x + s.w || e.y + e.r < s.y || e.y - e.r > s.y + s.h) continue;
    const cx = clamp(e.x, s.x, s.x + s.w), cy = clamp(e.y, s.y, s.y + s.h);
    const dx = e.x - cx, dy = e.y - cy, d2 = dx * dx + dy * dy;
    if (d2 >= e.r * e.r) continue;
    if (d2 > 1e-6) {
      const d = Math.sqrt(d2), p = e.r - d; e.x += (dx / d) * p; e.y += (dy / d) * p;
    } else {
      const l = e.x - s.x, r = s.x + s.w - e.x, t = e.y - s.y, b = s.y + s.h - e.y, m = Math.min(l, r, t, b);
      if (m === l) e.x = s.x - e.r; else if (m === r) e.x = s.x + s.w + e.r; else if (m === t) e.y = s.y - e.r; else e.y = s.y + s.h + e.r;
    }
  }
}

export function pointBlocksBullet(x, y, solids) {
  for (const s of solids) if (s.bullets && x > s.x && x < s.x + s.w && y > s.y && y < s.y + s.h) return true;
  return false;
}

export function lineClear(x1, y1, x2, y2, pad, solids) {
  const dist = Math.hypot(x2 - x1, y2 - y1), steps = Math.max(1, Math.ceil(dist / 18));
  for (let i = 1; i < steps; i++) {
    const x = x1 + ((x2 - x1) * i) / steps, y = y1 + ((y2 - y1) * i) / steps;
    for (const s of solids) if (x > s.x - pad && x < s.x + s.w + pad && y > s.y - pad && y < s.y + s.h + pad) return false;
  }
  return true;
}
