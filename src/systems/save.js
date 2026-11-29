// Per-device progress. Every access is guarded: storage can be missing or blocked.
const KEY = 'rd_save_v1';
const DEFAULTS = { scrap: 0, introSeen: false, stars: {}, bestTime: {}, files: [], survivors: [] };

export function loadSave() {
  try {
    const raw = localStorage.getItem(KEY);
    const old = parseInt(localStorage.getItem('rd_scrap') || '0', 10) || 0; // prototype bank
    return { ...DEFAULTS, ...(raw ? JSON.parse(raw) : { scrap: old }) };
  } catch (e) { return { ...DEFAULTS }; }
}
export function writeSave(s) {
  try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* storage unavailable */ }
}
export function updateSave(fn) { const s = loadSave(); fn(s); writeSave(s); return s; }
