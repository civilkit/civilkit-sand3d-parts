// node hub_worker.mjs <wasm> <in dir> <out dir> <report.jsonl> [shard] [shards]
// For every .ckpart in <in dir> (shard k of n by file order): resolve Sand3D edge names (feature._pick) against the real body, rebuild with the
// clean-up retries (booleanFailed -> autoFuzzy, cutNoEffect -> drop the feature), and when the result has no errors write the cleaned part to <out dir>
// with body names keyed '@body:<lowest face name>' (from doc.bodyNames by feature id). One JSON line per part goes to the report.
import { readFileSync, readdirSync, writeFileSync, mkdirSync, appendFileSync } from 'node:fs';
const [W, IN, OUT, REPORT, SHARD = '0', SHARDS = '1'] = process.argv.slice(2);
mkdirSync(OUT, { recursive: true });
const mod = await WebAssembly.compile(readFileSync(W));
const dec = new TextDecoder(), enc = new TextEncoder();
function mk() {
  const env = { ck_now: () => performance.now(), ck_unix_ms: () => Date.now(), ck_panic: () => {} };
  const inst = new WebAssembly.Instance(mod, { env }).exports;
  const raw = (msg) => {
    const body = enc.encode(JSON.stringify({ id: 1, msg })); const ptr = inst.ck_alloc(body.length);
    new Uint8Array(inst.memory.buffer, ptr, body.length).set(body);
    const len = inst.ck_request(ptr, body.length); const out = inst.ck_reply();
    const frame = new Uint8Array(inst.memory.buffer.slice(out, out + len));
    const L = new DataView(frame.buffer).getUint32(0, true);
    return { json: JSON.parse(dec.decode(frame.slice(4, 4 + L))), frame, B: (4 + L + 7) & ~7 };
  };
  return raw;
}
const near = (a, b) => Math.abs(a - b) < 1e-4;
const errs = (res) => (res.errors ?? []).map((e) => (Array.isArray(e) ? { id: e[0], code: e[1]?.code } : { id: e.feature ?? e.id, code: e.code }));

function resolvePicks(part) {
  for (let i = 0; i < part.features.length; i++) {
    const ft = part.features[i];
    if (!ft._pick) continue;
    const raw = mk();
    const r = raw({ type: 'regen', tag: 'main', part: { ...part, features: part.features.slice(0, i) } }).json; const res = r.result ?? r;
    const box = res.body?.box;
    const q = raw({ type: 'resolve', tag: 'main', descriptions: [{ kind: 'edge' }] }).json;
    let items = q.result?.results?.[0]?.matches ?? [];
    if (ft._body) items = items.filter((e) => e.faces.some((n) => n.startsWith(ft._body + '.')));
    if (!box || !items.length) { ft._drop = true; continue; }
    const zmax = ft._body ? Math.max(...items.map((e) => e.mid[2])) : box.max[2], zmin = ft._body ? Math.min(...items.map((e) => e.mid[2])) : box.min[2];
    const picks = [];
    for (const nm of ft._pick) for (const e of items) {
      const hole = e.faces.some((n) => /\.S\.h\d/.test(n));
      let ok = false;
      if (nm === 'hole') ok = hole;
      else if (hole) ok = false;
      else if (nm === 'top') ok = near(e.mid[2], zmax) && (e.curve !== 'line' || !/z/.test(e.dir ?? ''));
      else if (nm === 'bottom') ok = near(e.mid[2], zmin) && (e.curve !== 'line' || !/z/.test(e.dir ?? ''));
      else if (nm === 'side') ok = e.curve === 'line' && /z/.test(e.dir ?? '');
      else if (nm === 'sharp') ok = e.faces.length === 2 && e.faces[0] !== e.faces[1];
      if (ok) picks.push(e);
    }
    const seen = new Set(); const uniq = picks.filter((e) => !seen.has(e.name) && seen.add(e.name));
    const kEdges = uniq.map((e) => {
      let faces = e.ref.faces;
      if (ft.chamferType === 'distances') { const c = faces.findIndex((n) => /\.C\d/.test(n)); if (c > 0) faces = [faces[c], ...faces.filter((_, k) => k !== c)]; }
      return { faces, at: e.ref.at };
    });
    const tryIt = (edges, face) => {
      if (!edges.length) return false;
      const cand = { ...ft, edges }; if (face) cand.face = face; delete cand._pick; delete cand._naive; delete cand._naive_face; delete cand._body;
      const rr = mk()({ type: 'regen', tag: 'main', part: { ...part, features: [...part.features.slice(0, i), cand] } }).json;
      return !((rr.result ?? rr).errors ?? []).length;
    };
    const kface = ft.chamferType === 'distances' && ft._pick[0] !== 'side' && kEdges.length ? kEdges[0].faces[0] : undefined;
    let use = null;
    if (tryIt(kEdges, kface)) use = [kEdges, kface];
    else if (ft._naive?.length && tryIt(ft._naive, ft._naive_face)) use = [ft._naive, ft._naive_face];
    else if (ft.chamferType === 'distances' && kEdges.length) {
      const mean = `=sqrt((${ft.distance.slice(1)})*(${ft.distance2.slice(1)}))`;
      const cand = { ...ft, chamferType: 'equal', distance: mean, edges: kEdges }; delete cand.distance2; delete cand._pick; delete cand._naive; delete cand._naive_face;
      const rr = mk()({ type: 'regen', tag: 'main', part: { ...part, features: [...part.features.slice(0, i), cand] } }).json;
      if (!((rr.result ?? rr).errors ?? []).length) { Object.assign(ft, { chamferType: 'equal', distance: mean }); delete ft.distance2; use = [kEdges, undefined]; part._approx = (part._approx ?? 0) + 1; }
    }
    if (!use) { ft._drop = true; part._dropped = (part._dropped ?? 0) + 1; continue; }
    ft.edges = use[0]; if (use[1]) ft.face = use[1];
  }
  part.features = part.features.filter((x) => !x._drop).map((x) => { const y = { ...x }; delete y._pick; delete y._drop; delete y._naive; delete y._naive_face; delete y._body; return y; });
}

function cleanRegen(part) {
  const raw = mk();
  let res, fuzzed = 0, dropped = 0;
  for (let k = 0; k < 4; k++) {
    const r = raw({ type: 'regen', tag: 'main', part }).json; res = r.result ?? r;
    const e = errs(res);
    const bf = e.filter((x) => x.code === 'booleanFailed').map((x) => x.id);
    if (bf.length) { let ch = false; for (const ft of part.features) if (bf.includes(ft.id) && !ft.autoFuzzy) { ft.autoFuzzy = true; ch = true; } if (ch) { fuzzed += bf.length; continue; } }
    const noeff = e.filter((x) => x.code === 'cutNoEffect').map((x) => x.id);
    if (!noeff.length || noeff.length !== e.length) break;
    const sk = new Set(part.features.filter((x) => noeff.includes(x.id)).map((x) => x.sketch));
    part.features = part.features.filter((x) => !noeff.includes(x.id) && !sk.has(x.id));
    dropped += noeff.length;
  }
  return { raw, res, fuzzed, dropped };
}

function namesFor(part, raw, res) {
  const b = res.body; if (!b?.faceBody || !b.faces) return;
  const fb = b.faceBody; let arr;
  const last = raw.__last;
  return arr;
}

let files = readdirSync(IN).filter((f) => f.endsWith('.ckpart')).sort();
if (process.env.ORDER) {            // process in the dataset's row order (a JSON list of ids), so libraries complete one after another
  const pos = new Map(JSON.parse(readFileSync(process.env.ORDER, 'utf8')).map((id, i) => [id, i]));
  files.sort((a, b) => (pos.get(a.slice(0, -7)) ?? 1e12) - (pos.get(b.slice(0, -7)) ?? 1e12));
}
files = files.filter((_, i) => i % +SHARDS === +SHARD);
for (const f of files) {
  const t0 = performance.now(); const id = f.replace('.ckpart', '');
  const line = { id };
  try {
    const part = JSON.parse(readFileSync(IN + '/' + f));
    let comp = 0, compDropped = 0;
    if (part.features.some((x) => x.type === 'insertPart')) {      // an assembly: each component part is resolved and cleaned on its own first
      for (const ft of part.features) if (ft.type === 'insertPart' && ft.part) {
        resolvePicks(ft.part); const cr = cleanRegen(ft.part); compDropped += cr.dropped + (ft.part._dropped ?? 0); comp++;
        delete ft.part._dropped; delete ft.part._approx;
      }
    } else resolvePicks(part);
    const { raw, res, fuzzed, dropped } = cleanRegen(part);
    const e = errs(res);
    line.errors = e.map((x) => `${x.id}:${x.code}`);
    line.fuzzed = fuzzed; line.comps = comp; line.dropped = dropped + compDropped + (part._dropped ?? 0); line.approx = part._approx ?? 0;
    if (!e.length) {
      const m = raw({ type: 'massProps', tag: 'main' }).json.result;
      const v = raw({ type: 'validate', tag: 'main', quick: true, opts: { quick: true } }).json.result;
      line.volume = m?.volume; line.valid = v?.ok; line.box = res.body?.box ? [res.body.box.min, res.body.box.max] : null;
      // body names: '@body:<lowest face name>' -> name of the member whose feature made that face
      const rr = raw({ type: 'regen', tag: 'main', part });
      const b = (rr.json.result ?? rr.json).body;
      if (b?.faceBody && b.faces && part.bodyNames) {
        const fb = b.faceBody;
        let arr;
        if (Array.isArray(fb)) arr = fb;
        else { const T = { u32: Uint32Array, i32: Int32Array, u8: Uint8Array, u16: Uint16Array }[fb.type]; arr = Array.from(new T(rr.frame.buffer.slice(rr.B + fb.offset, rr.B + fb.offset + fb.len * T.BYTES_PER_ELEMENT))); }
        const names = b.faces.map((x) => x.id ?? x.name); const by = {};
        names.forEach((n, i) => { (by[arr[i]] ??= []).push(n); });
        const fidNames = Object.fromEntries(Object.entries(part.bodyNames).filter(([k]) => !k.startsWith('@')));
        const out = { ...fidNames };
        for (const faces of Object.values(by)) {
          const low = faces.slice().sort()[0]; const fid = low.split('.')[0];
          const owners = new Set(faces.map((n) => n.split('.')[0]).filter((x) => fidNames[x]));
          const label = (fidNames[fid] ?? fidNames[[...owners][0]] ?? 'body').split(' / ')[0];
          out['@body:' + low] = owners.size > 1 ? `${label} (${owners.size} fused solids)` : (fidNames[fid] ?? label);
        }
        part.bodyNames = out;
      }
      if (line.valid !== false) writeFileSync(OUT + '/' + f, JSON.stringify(part));
      else line.errors.push('invalid');
    }
  } catch (err) { line.errors = ['crash: ' + String(err).slice(0, 80)]; }
  line.ms = Math.round(performance.now() - t0);
  appendFileSync(REPORT, JSON.stringify(line) + '\n');
}
