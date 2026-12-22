// Make a linked region map with Atlas Desk's own Region tool, headless, against a mocked cloud db.
// usage: node tools/atlas_region.js PARENTDIR PARENTDOC.json CLICKX CLICKY EXTRA.json NAME OUTDIR [ZOOM]
//   PARENTDIR     land.png, paint.png, vec.json of the parent map (as in the cloud)
//   PARENTDOC     the parent's cloud doc (id, name, savedAt, scale, ...); asset ids are replaced
//   CLICKX/Y      a point inside the area; the "State lines" mode selects what the borders enclose
//   EXTRA.json    [[x, y], ...] islands to add whole, as the "Landmass" mode selects them
//   NAME          the region map's name
//   ZOOM          optional zoom (the tool's slider, within its range); default: the tool's automatic fit
// Writes OUTDIR/docs.json (every map doc the app saved to the cloud) and OUTDIR/<assetId> blobs.
const {chromium} = require('playwright'); const fs = require('fs'); const path = require('path');
const [D, DOCF, CX, CY, EXF, NAME, OUT, ZOOM] = process.argv.slice(2);
fs.mkdirSync(OUT, {recursive: true});
const blobs = {L1: fs.readFileSync(D + '/land.png'), P1: fs.readFileSync(D + '/paint.png'), V1: fs.readFileSync(D + '/vec.json')};
const doc = {...JSON.parse(fs.readFileSync(DOCF)), land: 'L1', paint: 'P1', vec: 'V1', landHash: '', paintHash: '', vecHash: '', preview: null, previewAt: 0};
const extra = JSON.parse(fs.readFileSync(EXF));
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1600, height: 1000}}); const errs = [];
  p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (/error/.test(m.type())) errs.push(m.text()); });
  await p.exposeFunction('putBlob', (id, b64) => { blobs[id] = Buffer.from(b64, 'base64'); });
  await p.route('**/_blob/*', async r => { const id = r.request().url().split('/').pop(); const d = blobs[id]; if (!d) return r.fulfill({status: 404}); r.fulfill({body: d}); });
  await p.addInitScript(d => {
    const store = {['maps/' + d.id]: d}, subs = []; window.__store = store;
    const snapOf = path => ({id: path.split('/')[1], exists: !!store[path], data: () => store[path], metadata: {fromCache: false}});
    const db = {collection: c => ({onSnapshot: cb => { subs.push(cb); setTimeout(() => { const docs = Object.keys(store).filter(k => k.startsWith(c + '/')).map(snapOf); cb({docs, metadata: {fromCache: false}, docChanges: () => docs.map(x => ({type: 'added', doc: x}))}); }, 50); return () => {}; }}),
      doc: path => ({get: async () => snapOf(path), set: async v => { store[path] = JSON.parse(JSON.stringify(v)); }, update: async v => { store[path] = {...store[path], ...v}; }, delete: async () => { delete store[path]; }})};
    let n = 0; const assets = {upload: async blob => { const id = 'up' + (++n); const buf = new Uint8Array(await blob.arrayBuffer()); let s = ''; for (let i = 0; i < buf.length; i += 32768) s += String.fromCharCode(...buf.subarray(i, i + 32768)); await window.putBlob(id, btoa(s)); return {id, url: '/_blob/' + id}; }, delete: async () => {}};
    window.claude = {use: async n => n === 'db' ? db : n === 'assets' ? assets : null};
  }, doc);
  // test hook (served copy only): expose the region functions, and let the harness capture a selection mask
  let html = fs.readFileSync(path.join(__dirname, '../atlas-desk/index.html'), 'utf8');
  const A = 'function rgMaskPending(m) {', B = 'const P_img = () => P.img.data;';
  if (!html.includes(A) || !html.includes(B)) throw new Error('Atlas source changed: update the hook');
  html = html.replace(A, A + ' if (window.__cap) { window.__cap(m); return; }')
             .replace(B, B + ' window.__app = {L, REG, get lines() { return lines; }, get MAP_ID() { return MAP_ID; }, rgState, rgLand, rgMaskPending, rgSize, toast};');
  const srv = require('http').createServer((q, s) => s.end(html)).listen(8767);
  await p.goto('http://localhost:8767/');
  for (let i = 0; i < 60; i++) { await p.waitForTimeout(1500); if (await p.evaluate(id => { const a = window.__app; return !!a && a.MAP_ID === id && a.L.b.some(v => v > 0); }, doc.id)) break; }
  await p.waitForTimeout(2000);
  const info = await p.evaluate(({cx, cy, extra, name, zoom}) => {
    const A = window.__app, toasts = [];
    let mask = null; window.__cap = m => { mask = m; };
    // 1. State lines: the area the borders enclose around the click
    A.rgState({x: cx, y: cy}); if (!mask) toasts.push('state: nothing');
    // 2. Landmass: each extra island, with the same strip of sea along its coast
    for (const [x, y] of extra) { const keep = mask; mask = null; A.rgLand({x, y}); const isl = mask; mask = keep; if (isl && mask) for (let i = 0; i < isl.length; i++) if (isl[i]) mask[i] = 1; }
    window.__cap = null;
    if (!mask) return {err: 'no area', toasts};
    A.rgMaskPending(mask);
    const P = A.REG.pend; document.getElementById('rgName').value = name;
    if (zoom) { const r = document.getElementById('rgZoom'); if (zoom > +r.max + 1e-9) return {err: 'zoom above the tool maximum ' + r.max};
      r.value = zoom; r.dispatchEvent(new Event('input')); }   // as if the slider were moved: the object zoom follows
    return {bb: P.bb, zFit: P.zFit, zMax: +document.getElementById('rgZoom').max, size: A.rgSize(), rings: P.rings.length};
  }, {cx: +CX, cy: +CY, extra, name: NAME, zoom: ZOOM ? +ZOOM : 0});
  console.log('region', JSON.stringify(info));
  if (info.err) { await b.close(); srv.close(); process.exit(1); }
  await p.evaluate(() => document.getElementById('rgCreate').click());
  // wait until the new map and the parent are both in the cloud
  let docs = null;
  for (let i = 0; i < 90; i++) { await p.waitForTimeout(2000);
    docs = await p.evaluate(() => Object.values(window.__store));
    const kid = docs.find(d => d.link && d.link.parent); const par = docs.find(d => !d.link);
    if (kid && kid.land && par && par.landHash && kid.preview) break; }
  fs.writeFileSync(OUT + '/docs.json', JSON.stringify(docs, null, 1));
  const used = new Set(); for (const d of docs) for (const k of ['land', 'paint', 'vec', 'preview']) if (d[k]) used.add(d[k]);
  for (const id of used) if (blobs[id]) fs.writeFileSync(OUT + '/' + id, blobs[id]);
  console.log('docs', docs.map(d => [d.id, d.name, d.w, d.h, d.link ? 'link' : '-', d.land, d.paint, d.vec, d.preview]));
  console.log('errors', errs.slice(0, 8)); await b.close(); srv.close();
})();
