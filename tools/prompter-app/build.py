"""Builds the prompter web app into dist/: presets from ../edits/prompter/lines.json, manifest, service worker, icons."""
import json, os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "dist"); os.makedirs(D, exist_ok=True)
L = json.load(open(os.path.join(HERE, "..", "edits", "prompter", "lines.json")))
presets, seen = [], {}
for x in L:
    if x["video"] not in seen:
        seen[x["video"]] = {"name": f"{len(seen)+1}. {x['video']}", "cues": []}; presets.append(seen[x["video"]])
    seen[x["video"]]["cues"].append({"who": f"{x['who']}: {x['note'].split('.')[0].lower()}", "line": x["line"], "secs": x["secs"]})
html = open(os.path.join(HERE, "index.html")).read().replace("__PRESETS__", json.dumps(presets, ensure_ascii=False).replace("<", "\\u003c"))
open(os.path.join(D, "index.html"), "w").write(html)
json.dump({"name": "Skuffed Prompter", "short_name": "Prompter", "start_url": "./", "display": "fullscreen", "orientation": "portrait",
           "background_color": "#000000", "theme_color": "#000000",
           "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
          open(os.path.join(D, "manifest.json"), "w"))
open(os.path.join(D, "sw.js"), "w").write("""const C='prompter-v2';
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(['./','index.html','manifest.json','icon-192.png','icon-512.png'])).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(fetch(e.request).then(r=>{if(r.ok&&new URL(e.request.url).origin===location.origin){const k=r.clone();caches.open(C).then(c=>c.put(e.request,k))}return r}).catch(()=>caches.match(e.request)))});
""")
for s in (192, 512):
    im = Image.new("RGB", (s, s), "#000000"); d = ImageDraw.Draw(im)
    d.rounded_rectangle([s*.12, s*.2, s*.88, s*.52], radius=s*.06, fill="#ffd23f")      # the prompter strip
    for k in range(3): d.rectangle([s*.2, s*(.27+k*.075), s*(.8-k*.12), s*(.3+k*.075)], fill="#111111")  # text lines
    d.ellipse([s*.36, s*.6, s*.64, s*.88], outline="#ffffff", width=max(3, s//40)); d.ellipse([s*.42, s*.66, s*.58, s*.82], fill="#ff3b30")  # record button
    im.save(os.path.join(D, f"icon-{s}.png"))
print("built", len(presets), "presets")
