import fs from 'node:fs';
import path from 'node:path';
import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';

// Lists every file under public/assets so the game can load whatever has been
// dropped in (sounds, sprites, cutscene renders) without code changes.
function assetManifest() {
  const dir = path.resolve('public/assets');
  const ID = '\0asset-manifest';
  const list = () => {
    const out = [];
    const walk = (d) => {
      if (!fs.existsSync(d)) return;
      for (const f of fs.readdirSync(d, { withFileTypes: true })) {
        const p = path.join(d, f.name);
        if (f.isDirectory()) walk(p);
        else if (!f.name.startsWith('.') && (!/\.(md|txt|json5?)$/i.test(f.name) || /talk[\\/][^\\/]+\.json$/i.test(p))) out.push(path.relative(dir, p).split(path.sep).join('/'));   // talk/*.json = talking-face sheet layouts
      }
    };
    walk(dir);
    return out.sort();
  };
  return {
    name: 'asset-manifest',
    resolveId: (id) => (id === 'virtual:asset-manifest' ? ID : null),
    load: (id) => (id === ID ? `export default ${JSON.stringify(list())};` : null),
    configureServer(server) {
      server.watcher.add(dir);
      server.watcher.on('all', (_, file) => {
        if (!file.startsWith(dir)) return;
        const mod = server.moduleGraph.getModuleById(ID);
        if (mod) server.moduleGraph.invalidateModule(mod);
        server.ws.send({ type: 'full-reload' });
      });
    },
  };
}

// The game code is one self-contained dist/index.html; anything in
// public/assets is copied beside it into dist/assets.
export default defineConfig({
  base: './',
  plugins: [assetManifest(), viteSingleFile()],
  build: { target: 'es2020', chunkSizeWarningLimit: 4000 },
});
