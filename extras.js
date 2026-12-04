/* FRND Live ad clips, standalone site only.
   1. Reads the words spoken in each clip with free, open speech models that run in the browser:
      - Hindi / Hinglish: Oriserve Whisper-Hindi2Hinglish-Swift (Apache-2.0), through transformers.js
      - Tamil, Telugu, Kannada, Malayalam: AI4Bharat IndicConformer (MIT; ONNX export by OpenVoiceOS,
        re-packed here with 8-bit MatMul weights so browsers can run it), through onnxruntime-web
      - English: OpenAI Whisper base (MIT), through transformers.js
   2. Screens the words against the FRND brand rules (political references are held back outright).
   - What a clip is about: multilingual-e5-small (MIT), through transformers.js, compared with example lines per format
   3. Reads a recording straight from a Google Drive link (Google sign-in) or another direct link. */
const TJS = 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1';
const ORT = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/';
const HF = 'https://huggingface.co/';
const ls = { get: k => { try { return localStorage.getItem(k) || '' } catch (e) { return '' } }, set: (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k) } catch (e) { } } };
const fmt = s => { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0') };

export const LANGS = {
  hi: { label: 'Hindi / Hinglish', kind: 'whisper', model: 'Hirecentive-D3l/Whisper-Hindi2Hinglish-Swift-ONNX', language: 'hindi', size: '100 MB' },
  ta: { label: 'Tamil', kind: 'indic', dir: 'stt/ta/', parts: 2, size: '190 MB' },
  te: { label: 'Telugu', kind: 'indic', dir: 'stt/te/', parts: 2, size: '190 MB' },
  kn: { label: 'Kannada', kind: 'indic', dir: 'stt/kn/', parts: 2, size: '190 MB' },
  ml: { label: 'Malayalam', kind: 'indic', dir: 'stt/ml/', parts: 2, size: '190 MB' },
  en: { label: 'English', kind: 'whisper', model: 'onnx-community/whisper-base', language: 'english', size: '80 MB' },
  none: { label: 'Other language (words are not read)', kind: 'none' },
};
/* 'auto' (the default): the site listens to the recording and decides the language itself */
export const lang = () => (LANGS[ls.get('frnd_lang')] ? ls.get('frnd_lang') : 'auto');
const NAMES = { hi: 'Hindi / Hinglish', ur: 'Urdu', en: 'English', ta: 'Tamil', te: 'Telugu', kn: 'Kannada', ml: 'Malayalam', bn: 'Bengali', mr: 'Marathi', gu: 'Gujarati', pa: 'Punjabi', or: 'Odia', as: 'Assamese', ne: 'Nepali', sd: 'Sindhi', sa: 'Sanskrit', si: 'Sinhala', ar: 'Arabic', fa: 'Persian', id: 'Indonesian', ms: 'Malay', tl: 'Tagalog', th: 'Thai', vi: 'Vietnamese', zh: 'Chinese', ja: 'Japanese', ko: 'Korean', es: 'Spanish', pt: 'Portuguese', fr: 'French', de: 'German', ru: 'Russian', tr: 'Turkish', it: 'Italian', sw: 'Swahili', bo: 'Tibetan' };
const WNAME = { hi: 'hindi', ur: 'urdu', en: 'english', bn: 'bengali', mr: 'marathi', gu: 'gujarati', pa: 'punjabi', as: 'assamese', ne: 'nepali', sd: 'sindhi', sa: 'sanskrit', si: 'sinhala', ar: 'arabic', fa: 'persian', id: 'indonesian', ms: 'malay', tl: 'tagalog', th: 'thai', vi: 'vietnamese', zh: 'chinese', ja: 'japanese', ko: 'korean', es: 'spanish', pt: 'portuguese', fr: 'french', de: 'german', ru: 'russian', tr: 'turkish', it: 'italian', sw: 'swahili', bo: 'tibetan' };
/* any language without its own reader is read with general multilingual Whisper */
const generic = code => ({ label: NAMES[code] || code.toUpperCase(), kind: 'whisper', model: 'onnx-community/whisper-small', language: WNAME[code] || code, size: '250 MB', generic: true });
const spec = code => LANGS[code] || generic(code);

/* ---------- which language is spoken: Whisper's own language detector (multilingual, 99 languages) ---------- */
let lidP = null;
function lid(onProg) {
  lidP = lidP || (async () => {
    const { AutoProcessor, WhisperForConditionalGeneration, Tensor } = await import(TJS);
    const id = 'onnx-community/whisper-small', seen = {};
    const prog = p => { if (p && p.status === 'progress' && p.total) { seen[p.file] = [p.loaded, p.total]; let a = 0, b = 0; for (const k in seen) { a += seen[k][0]; b += seen[k][1] } onProg && onProg(a, b) } };
    const [proc, model] = await Promise.all([AutoProcessor.from_pretrained(id), WhisperForConditionalGeneration.from_pretrained(id, { dtype: 'q8', device: 'wasm', progress_callback: prog })]);
    const map = model.generation_config.lang_to_id, sot = model.generation_config.decoder_start_token_id || 50258;
    const langs = Object.entries(map).map(([k, v]) => [k.replace(/[<|>]/g, ''), v]);
    /* returns {code: probability} for one stretch of sound (the first 30 s of it are used) */
    const f = async pcm => {
      const inp = await proc(pcm.length > 480000 ? pcm.subarray(0, 480000) : pcm);
      const out = await model({ input_features: inp.input_features, decoder_input_ids: new Tensor('int64', BigInt64Array.from([BigInt(sot)]), [1, 1]) });
      const lg = out.logits, V = lg.dims[lg.dims.length - 1], d = lg.data, off = d.length - V; let mx = -1e9;
      for (const [, v] of langs) mx = Math.max(mx, d[off + v]);
      let sum = 0; const pr = {}; for (const [k, v] of langs) { pr[k] = Math.exp(d[off + v] - mx); sum += pr[k] } for (const k in pr) pr[k] /= sum; return pr;
    };
    f.dispose = () => { try { model.dispose() } catch (e) { } };
    return f;
  })().catch(e => { lidP = null; throw e });
  return lidP;
}
/* average over a few stretches, then decide. FRND lives are mostly Hindi with English mixed in, and
   Whisper often hears Hindi as Urdu, so those count as Hindi unless English is overwhelming. */
const INDIA = new Set(['hi', 'en', 'ta', 'te', 'kn', 'ml', 'bn', 'mr', 'gu', 'pa', 'as', 'ne', 'sd']);
export function decide(list) {
  const avg = {}; for (const pr of list) for (const k in pr) avg[k] = (avg[k] || 0) + pr[k] / list.length;
  const hi = (avg.hi || 0) + (avg.ur || 0) + (avg.sa || 0), en = avg.en || 0; const m = { ...avg, hi }; delete m.ur; delete m.sa;
  if (en > hi && en < .8 && hi >= .12) m.en = 0;
  /* FRND is an Indian app: a language from elsewhere has to be heard clearly to win */
  for (const k in m) if (!INDIA.has(k)) m[k] *= .15;
  let code = 'hi', top = -1; for (const k in m) if (m[k] > top) { top = m[k]; code = k }
  return { code, p: top, avg };
}
export async function detect(pcms, onProg) { const f = await lid(onProg), list = []; try { for (const p of pcms) if (p && p.length > 16000) list.push(await f(p)) } finally { f.dispose(); lidP = null } if (!list.length) throw new Error('no sound'); return decide(list) }

/* ---------- speech readers ---------- */
const engines = {};
async function whisperEngine(L, onProg) {
  const { pipeline } = await import(TJS);
  const seen = {};
  const asr = await pipeline('automatic-speech-recognition', L.model, { dtype: 'q8', device: 'wasm', progress_callback: p => { if (p && p.status === 'progress' && p.total) { seen[p.file] = [p.loaded, p.total]; let a = 0, b = 0; for (const k in seen) { a += seen[k][0]; b += seen[k][1] } onProg && onProg(a, b) } } });
  return async pcm => { const o = await asr(pcm, { language: L.language, task: 'transcribe', chunk_length_s: 30, stride_length_s: 5, no_repeat_ngram_size: 4 }); return String((o && o.text) || '') };
}
async function cached(url, onProg) {
  let cache = null; try { cache = await caches.open('frnd-speech-v1'); const hit = await cache.match(url); if (hit) return await hit.arrayBuffer() } catch (e) { }
  const r = await fetch(url); if (!r.ok) throw new Error('Could not download the speech reader (' + r.status + ').');
  const total = +r.headers.get('content-length') || 0, rd = r.body.getReader(), parts = []; let got = 0;
  for (; ;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; onProg && onProg(got, total) }
  const blob = new Blob(parts); try { if (cache) await cache.put(url, new Response(blob)) } catch (e) { }
  return await blob.arrayBuffer();
}
let ortP = null, fbP = null;
/* NeMo-style log-mel features, the same maths as the onnx-asr reference (25 ms window, 10 ms hop, 80 mels). */
const NF = 512, WIN = 400, HOP = 160;
const win = new Float32Array(NF); for (let n = 0; n < WIN; n++)win[n + (NF - WIN) / 2] = 0.5 - 0.5 * Math.cos(2 * Math.PI * n / (WIN - 1));
const rev = new Uint16Array(NF); for (let i = 0; i < NF; i++) { let r = 0; for (let b = 0; b < 9; b++)r |= ((i >> b) & 1) << (8 - b); rev[i] = r }
const cosT = new Float64Array(NF / 2), sinT = new Float64Array(NF / 2); for (let i = 0; i < NF / 2; i++) { cosT[i] = Math.cos(2 * Math.PI * i / NF); sinT[i] = Math.sin(2 * Math.PI * i / NF) }
function fft(re, im) {
  for (let i = 0; i < NF; i++) { const j = rev[i]; if (j > i) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t } }
  for (let size = 2; size <= NF; size <<= 1) { const half = size >> 1, step = NF / size;
    for (let i = 0; i < NF; i += size)for (let k = 0; k < half; k++) { const c = cosT[k * step], s = -sinT[k * step], a = i + k, b = a + half, tr = re[b] * c - im[b] * s, ti = re[b] * s + im[b] * c; re[b] = re[a] - tr; im[b] = im[a] - ti; re[a] += tr; im[a] += ti } }
}
function nemoFeatures(x, fb) {
  const N = x.length, T = Math.floor(N / HOP) + 1, L = Math.floor(N / HOP), M = 80, B = NF / 2 + 1;
  const pre = new Float32Array(N); pre[0] = x[0]; for (let i = 1; i < N; i++)pre[i] = x[i] - 0.97 * x[i - 1];
  const out = new Float32Array(M * T), re = new Float64Array(NF), im = new Float64Array(NF), pw = new Float64Array(B);
  for (let t = 0; t < T; t++) {
    const s0 = t * HOP - NF / 2;
    for (let k = 0; k < NF; k++) { const i = s0 + k; re[k] = (i >= 0 && i < N ? pre[i] : 0) * win[k]; im[k] = 0 }
    fft(re, im); for (let b = 0; b < B; b++)pw[b] = re[b] * re[b] + im[b] * im[b];
    for (let m = 0; m < M; m++) { let a = 0; for (let b = 0; b < B; b++)a += pw[b] * fb[b * M + m]; out[m * T + t] = Math.log(a + 5.960464477539063e-8) }
  }
  for (let m = 0; m < M; m++) { let mean = 0; for (let t = 0; t < L; t++)mean += out[m * T + t]; mean /= L; let v = 0; for (let t = 0; t < L; t++) { const d = out[m * T + t] - mean; v += d * d } const sd = Math.sqrt(v / Math.max(1, L - 1)) + 1e-5;
    for (let t = 0; t < T; t++)out[m * T + t] = t < L ? (out[m * T + t] - mean) / sd : 0 }
  return { data: out, T, L };
}
async function indicEngine(L, onProg) {
  ortP = ortP || import(ORT + 'ort.wasm.min.mjs').then(m => { const ort = m.default || m; ort.env.wasm.wasmPaths = ORT; ort.env.wasm.numThreads = 1; return ort });
  fbP = fbP || fetch(new URL('stt/nemo80.bin', document.baseURI)).then(r => { if (!r.ok) throw new Error('missing filter table'); return r.arrayBuffer() }).then(b => new Float32Array(b));
  const base = new URL(L.dir, document.baseURI).href, got = new Array(L.parts).fill(0), each = 93e6;
  const [ort, fb, vocabTxt, ...chunks] = await Promise.all([ortP, fbP, fetch(base + 'vocab.txt').then(r => { if (!r.ok) throw new Error('vocab'); return r.text() }),
    ...got.map((_, i) => cached(base + 'model.web.onnx.part' + i, a => { got[i] = a; onProg && onProg(got.reduce((x, y) => x + y, 0), each * L.parts) }))]);
  const model = new Uint8Array(chunks.reduce((n, c) => n + c.byteLength, 0)); { let o = 0; for (const c of chunks) { model.set(new Uint8Array(c), o); o += c.byteLength } }
  const vocab = []; let blank = -1; for (const line of vocabTxt.split('\n')) { const i = line.lastIndexOf(' '); if (i < 0) continue; const tok = line.slice(0, i), id = +line.slice(i + 1); vocab[id] = tok; if (tok === '<blk>') blank = id }
  if (blank < 0) blank = vocab.length - 1;
  const sess = await ort.InferenceSession.create(model, { executionProviders: ['wasm'], graphOptimizationLevel: 'all' });
  return async pcm => {
    let text = '';
    for (let o = 0; o < pcm.length; o += 16000 * 40) { /* 40 s at a time keeps memory small */
      const part = pcm.subarray(o, Math.min(pcm.length, o + 16000 * 40)); if (part.length < 4000) break;
      const f = nemoFeatures(part, fb);
      const res = await sess.run({ audio_signal: new ort.Tensor('float32', f.data, [1, 80, f.T]), length: new ort.Tensor('int64', BigInt64Array.from([BigInt(f.L)]), [1]) });
      const lp = res.logprobs, V = lp.dims[2], n = Math.min(lp.dims[1], Math.floor((f.L - 1) / 4) + 1), d = lp.data; let prev = blank;
      for (let t = 0; t < n; t++) { let best = 0, bv = -Infinity; for (let v = 0; v < V; v++) { const q = d[t * V + v]; if (q > bv) { bv = q; best = v } } if (best !== blank && best !== prev) text += vocab[best] || ''; prev = best }
      text += '▁';
    }
    return text.replace(/▁/g, ' ').replace(/\s+/g, ' ').trim();
  };
}
export function engine(code, onProg) {
  const L = spec(code); if (!L || L.kind === 'none') return Promise.resolve(null);
  if (!engines[code]) engines[code] = (L.kind === 'indic' ? indicEngine(L, onProg) : whisperEngine(L, onProg)).catch(e => { delete engines[code]; throw e });
  return engines[code];
}

/* ---------- reading Indian scripts in Latin letters (rough, for matching names and for people who cannot read the script) ---------- */
const CONS = { 0x15: 'k', 0x16: 'kh', 0x17: 'g', 0x18: 'gh', 0x19: 'ng', 0x1A: 'ch', 0x1B: 'chh', 0x1C: 'j', 0x1D: 'jh', 0x1E: 'ny', 0x1F: 't', 0x20: 'th', 0x21: 'd', 0x22: 'dh', 0x23: 'n', 0x24: 't', 0x25: 'th', 0x26: 'd', 0x27: 'dh', 0x28: 'n', 0x29: 'n', 0x2A: 'p', 0x2B: 'ph', 0x2C: 'b', 0x2D: 'bh', 0x2E: 'm', 0x2F: 'y', 0x30: 'r', 0x31: 'r', 0x32: 'l', 0x33: 'l', 0x34: 'zh', 0x35: 'v', 0x36: 'sh', 0x37: 'sh', 0x38: 's', 0x39: 'h' };
const VOW = { 0x05: 'a', 0x06: 'aa', 0x07: 'i', 0x08: 'ii', 0x09: 'u', 0x0A: 'uu', 0x0B: 'ri', 0x0E: 'e', 0x0F: 'e', 0x10: 'ai', 0x12: 'o', 0x13: 'o', 0x14: 'au' };
const MATRA = { 0x3E: 'aa', 0x3F: 'i', 0x40: 'ii', 0x41: 'u', 0x42: 'uu', 0x43: 'ri', 0x46: 'e', 0x47: 'e', 0x48: 'ai', 0x4A: 'o', 0x4B: 'o', 0x4C: 'au' };
const CHILLU = { 0x0D7A: 'n', 0x0D7B: 'n', 0x0D7C: 'r', 0x0D7D: 'l', 0x0D7E: 'l', 0x0D7F: 'k' };
export function romanize(text) {
  let out = '', pend = false, deva = false;
  const flush = keep => { if (pend && keep) out += 'a'; pend = false };
  for (const ch of String(text)) {
    const cp = ch.codePointAt(0);
    if (CHILLU[cp]) { flush(true); out += CHILLU[cp]; continue }
    if (cp < 0x0900 || cp > 0x0D7F) { flush(!deva); out += ch; continue } /* Hindi drops the last "a" of a word */
    const o = (cp - 0x0900) % 0x80; deva = cp < 0x0980;
    if (CONS[o]) { flush(true); out += CONS[o]; pend = true }
    else if (MATRA[o]) { pend = false; out += MATRA[o] }
    else if (o === 0x4D) { pend = false }
    else if (VOW[o]) { flush(true); out += VOW[o] }
    else if (o === 0x01 || o === 0x02) { flush(true); out += 'n' }
    else if (o === 0x03) { flush(true); out += 'h' }
    else { flush(true) }
  }
  flush(!deva); return out;
}

/* ---------- brand screen on the words ---------- */
const norm = w => w.toLowerCase().replace(/aa/g, 'a').replace(/ee|ii/g, 'i').replace(/oo|uu/g, 'u').replace(/w/g, 'v').replace(/(.)\1+/g, '$1');
const HARD = ['bjp', 'bhajpa', 'congress', 'kangres', 'aam aadmi party', 'tmc', 'trinamool', 'dmk', 'aiadmk', 'admk', 'tdp', 'ysrcp', 'brs', 'trs', 'jds', 'janata dal', 'cpm', 'cpim', 'ldf', 'udf', 'shivsena', 'shiv sena', 'samajwadi', 'bsp', 'rjd', 'jdu', 'ncp', 'rss', 'aimim', 'lok sabha', 'vidhan sabha', 'rajya sabha',
  'modi', 'rahul gandhi', 'sonia gandhi', 'priyanka gandhi', 'kejriwal', 'amit shah', 'adityanath', 'mamata banerjee', 'mamta banerjee', 'stalin', 'jayalalitha', 'karunanidhi', 'palaniswami', 'annamalai', 'chandrababu', 'jagan mohan', 'revanth reddy', 'kcr', 'ktr', 'siddaramaiah', 'yediyurappa', 'kumaraswamy', 'pinarayi', 'nitish kumar', 'lalu yadav', 'tejashwi', 'akhilesh', 'mayawati', 'owaisi', 'thackeray', 'fadnavis', 'manmohan', 'trump', 'biden', 'putin', 'imran khan',
  'election', 'elections', 'chunav', 'votebank', 'prime minister', 'chief minister', 'pradhan mantri', 'pradhanmantri', 'mukhyamantri', 'rajniti', 'rajneeti', 'politics', 'political', 'politician', 'parliament', 'sansad', 'vidhayak', 'mla', 'hindutva', 'article 370', 'caa', 'nrc', 'aarakshan'];
const HARD_NATIVE = ['चुनाव', 'राजनीति', 'प्रधानमंत्री', 'मुख्यमंत्री', 'भाजपा', 'कांग्रेस', 'मोदी', 'केजरीवाल', 'संसद', 'विधायक', 'सांसद',
  'தேர்தல்', 'அரசியல்', 'முதலமைச்சர்', 'பிரதமர்', 'மோடி', 'ஸ்டாலின்', 'திமுக', 'அதிமுக', 'பாஜக', 'காங்கிரஸ்',
  'ఎన్నికలు', 'ఎన్నికల', 'రాజకీయ', 'ముఖ్యమంత్రి', 'ప్రధాని', 'మోదీ', 'బీజేపీ', 'కాంగ్రెస్', 'టీడీపీ', 'వైసీపీ',
  'ಚುನಾವಣೆ', 'ರಾಜಕೀಯ', 'ಮುಖ್ಯಮಂತ್ರಿ', 'ಪ್ರಧಾನಿ', 'ಮೋದಿ', 'ಬಿಜೆಪಿ', 'ಕಾಂಗ್ರೆಸ್', 'ಜೆಡಿಎಸ್',
  'തിരഞ്ഞെടുപ്പ്', 'രാഷ്ട്രീയ', 'മുഖ്യമന്ത്രി', 'പ്രധാനമന്ത്രി', 'മോദി', 'ബിജെപി', 'കോൺഗ്രസ്', 'സിപിഎം', 'എൽഡിഎഫ്', 'യുഡിഎഫ്'];
const SOFT = [
  ['Possible politics or religion', ['government', 'sarkar', 'vote', 'voting', 'mantri', 'neta', 'minister', 'pakistan', 'hindu', 'muslim', 'religion', 'dharm', 'mandir', 'masjid', 'सरकार', 'नेता', 'मंत्री', 'அரசு', 'ప్రభుత్వం', 'ಸರ್ಕಾರ', 'സർക്കാർ']],
  ['Talk about men or women as a group', ['ladkiyan', 'ladkiya', 'ladkiyon', 'larkiyan', 'ladko', 'ladke', 'girls are', 'boys are', 'women are', 'men are', 'all girls', 'all boys', 'aurat', 'auraten', 'mard', 'feminist', 'feminism', 'लड़कियां', 'लड़कियों', 'लड़कों', 'औरत', 'मर्द']],
  ['Dating or looks', ['girlfriend', 'boyfriend', 'gf', 'bf', 'shaadi', 'shadi', 'marry', 'marriage', 'propose', 'love you', 'pyaar', 'pyar', 'crush', 'dating', 'kiss', 'sexy', 'beautiful', 'cute', 'pretty', 'sundar', 'khubsurat', 'khoobsurat', 'gorgeous', 'handsome', 'patao', 'शादी', 'प्यार', 'सुंदर', 'खूबसूरत']],
  ['Contact or call requests', ['instagram', 'insta', 'whatsapp', 'snapchat', 'number do', 'phone number', 'video call', 'add me', 'add karo']],
  ['Strong language', ['fuck', 'fucking', 'shit', 'bitch', 'bastard', 'chutiya', 'chutiye', 'madarchod', 'bhenchod', 'behenchod', 'gandu', 'harami', 'kamina', 'kamine', 'saala', 'sala', 'kutta', 'kutte']],
];
function finder(text) {
  const raw = String(text || ''), latin = (romanize(raw) + ' ' + raw).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const toks = latin.split(' ').filter(Boolean).map(norm), set = new Set(toks), joined = ' ' + toks.join(' ') + ' ';
  return key => /[^\x00-\x7f]/.test(key) ? raw.includes(key) : key.includes(' ') ? joined.includes(' ' + key.split(' ').map(norm).join(' ') + ' ') : set.has(norm(key));
}
export function screen(text) {
  const has = finder(text), hard = [...HARD, ...HARD_NATIVE].filter(has), soft = [];
  for (const [label, keys] of SOFT) { const hit = keys.filter(has); if (hit.length) soft.push(label + ' (' + hit.slice(0, 4).join(', ') + ')') }
  return { hard: [...new Set(hard)], soft };
}
const garbled = t => { const w = t.split(/\s+/).filter(Boolean); if (w.length < 12) return false; const c = {}; let mx = 0; for (const x of w) { c[x] = (c[x] || 0) + 1; mx = Math.max(mx, c[x]) } return mx / w.length > 0.4 };

/* ---------- meaning of the words: a small free multilingual model (multilingual-e5-small, MIT) compares what was said with example lines for each format ---------- */
const PROTOS = {"Relationship": ["relationship advice between friends", "talking about friendship, trust and loyalty", "advice after a breakup or heartbreak", "family problems, parents and marriage pressure", "rishton aur dosti ke baare mein salah dena", "breakup ke baad kaise move on karein, dil toot gaya", "dost ne dhokha diya, bharosa toot gaya, kya karun", "ghar wale shaadi ke liye bol rahe hain, mummy papa nahi maan rahe", "दोस्ती और रिश्तों के बारे में सलाह", "ब्रेकअप के बाद दिल टूट गया, क्या करूं", "परिवार और भरोसे की बात", "apne partner se khul ke baat karo, communication zaroori hai", "dost galat raaste pe hai to usko samjhao", "ghar mein ladai hoti hai, kya karna chahiye", "rishta nibhana, loyalty aur commitment ki baat"], "Humor": ["telling a joke, everyone laughing", "funny story, comedy and teasing", "playing a funny game with the audience, guess my age", "ek joke sunata hoon, hasi nahi ruk rahi", "mazak kar raha hoon yaar, bahut funny tha", "hahaha pet dukh gaya haste haste", "चुटकुला सुनाना और सबका हँसना", "मज़ाक और कॉमेडी", "age guess karo, galat jawab pe sab hans pade", "funny kissa sunaya, sab log hans rahe hain"], "Music": ["singing a song", "please sing a song for us, your voice is beautiful", "song lyrics being sung", "ek gaana sunao, aapki awaaz bahut achhi hai", "yeh gaana mujhe bahut pasand hai, gaane ki farmaish", "गाना गाना, गाने की फरमाइश", "आपकी आवाज़ बहुत अच्छी है एक और गाना सुनाओ", "koi purana gaana sunao, kishore kumar ya arijit", "ek line gaa do, bahut sureeli awaaz hai"], "Movies": ["talking about movies, films and actors", "movie review, favourite actor, film dialogue", "kal ek film dekhi, hero ki acting achhi thi", "aapki favourite movie kaun si hai, bollywood", "फिल्म और एक्टर के बारे में बात", "मूवी का डायलॉग और रिव्यू", "yeh web series dekhi kya, uska climax", "hero heroine ki jodi, film ka gaana"], "Shayari": ["reciting poetry, shayari and couplets", "arz kiya hai, ek sher sunata hoon, wah wah", "shayari sunao, kya baat hai, irshad", "शायरी और शेर सुनाना, वाह वाह", "कविता और ग़ज़ल", "gaur farmaiye, ek sher arz hai", "mohabbat aur dard par shayari, kya baat kya baat"], "Tarot": ["tarot card reading and astrology prediction", "your zodiac sign, horoscope and future prediction", "card nikalta hoon, aapki rashi kya hai, bhavishya", "aapki kundli mein yeh likha hai, energy positive hai", "टैरो कार्ड और राशिफल, भविष्य बताना", "कुंडली और ज्योतिष", "is hafte aapke liye card kya kehta hai, career aur paisa", "grah nakshatra aur rashifal"], "Gaming": ["playing a video game, mobile game, ludo", "game khelte hain, level, rank, squad", "bgmi free fire pubg khel rahe hain", "गेम खेलना, लूडो, रैंक", "ludo khelte hain, room code bhejo", "rank push karna hai, squad mein aa jao"], "Beauty and Grooming": ["makeup, skincare routine and hair care tips", "get ready with me, outfit and lipstick", "skin ke liye serum aur face wash lagao, makeup kaise karein", "baalon mein tel lagao, hair care routine", "मेकअप और स्किन केयर के टिप्स", "बालों और चेहरे की देखभाल", "raat ko face wash phir moisturizer, skin glow karegi", "lipstick ka shade, kajal aur foundation"], "Site showing/Marketplaces": ["showing a market, shop or place, prices of things", "room tour, showing my house or street", "yeh market hai, yahan kapde saste milte hain, kitne ka hai", "aaj main aapko apna ghar dikhati hoon, room tour", "बाज़ार और दुकान दिखाना, दाम बताना", "घर या जगह दिखाना", "yeh dukaan dekho, yeh cheez sau rupaye ki hai", "yeh mera kamra hai, yeh meri study table"], "Dance": ["dancing to a song, dance performance", "dance karke dikhao, thumka, dance steps", "नाचना, डांस करना", "is gaane pe dance karti hoon, steps dekho", "naach ke dikhao, thumka lagao"], "Others": ["hello everyone, how are you, where are you from", "greeting viewers by name and welcoming them", "kaise ho sab, kahan se ho, khana kha liya", "hi hello welcome, aap kya karte ho", "नमस्ते, कैसे हो, कहाँ से हो", "general small talk about the day, weather, sleep and food", "do baje so jaate hain, subah jaldi uthna hai", "aaj kya khaya, ghar pe kya bana", "aap kya kaam karte ho, college mein ho ya job", "network problem hai, awaaz aa rahi hai kya"]};
let embP = null;
function embedder() {
  embP = embP || (async () => { const { pipeline } = await import(TJS); const fe = await pipeline('feature-extraction', 'Xenova/multilingual-e5-small', { dtype: 'q8', device: 'wasm' });
    const emb = async a => (await fe(a.map(x => 'query: ' + x), { pooling: 'mean', normalize: true })).tolist(); const pe = {}; for (const c in PROTOS) pe[c] = await emb(PROTOS[c]); return { emb, pe } })().catch(e => { embP = null; throw e });
  return embP;
}
export async function meaning(text) {
  const { emb, pe } = await embedder(), v = (await emb([String(text).slice(0, 700)]))[0], dot = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++)s += a[i] * b[i]; return s };
  const sc = Object.keys(pe).map(c => { const d = pe[c].map(p => dot(p, v)).sort((x, y) => y - x); return [c, (d[0] + d[1]) / 2] }).sort((x, y) => y[1] - x[1]);
  return { best: sc[0][0], s1: sc[0][1], s2: sc[1][1], others: sc.find(z => z[0] === 'Others')[1] };
}

/* ---------- fitting a clip into the FRND formats from its sound, its words and what is on screen ---------- */
const CATW = {
  'Relationship': { need: 1.5, strong: ['long distance', 'patch up', 'commitment', 'loyal', 'loyalty', 'cheating', 'rishton', 'breakup', 'break up', 'relationship', 'rishta', 'rishte', 'dhokha', 'heartbreak', 'move on', 'toxic', 'bharosa', 'trust', 'dosti', 'friendship', 'loneliness', 'lonely', 'akelapan'], weak: ['ghar wale', 'ladai', 'understanding', 'samjhao', 'family', 'parivar', 'pyaar', 'pyar', 'shaadi', 'shadi', 'partner', 'feelings', 'emotional', 'support', 'advice', 'salah', 'yaari', 'mummy', 'papa', 'dil'] },
  'Movies': { need: 1.5, strong: ['movie', 'movies', 'film', 'filmy', 'cinema', 'bollywood', 'tollywood', 'kollywood', 'trailer', 'web series', 'netflix', 'hero', 'heroine', 'actor', 'actress', 'sinima', 'padam'], weak: ['picture', 'series', 'dialogue', 'scene', 'ott'] },
  'Music': { need: 2, strong: ['gaana', 'gana', 'gaane', 'song', 'songs', 'singing', 'singer', 'paatu', 'paata', 'haadu'], weak: ['sunao', 'gaao', 'music', 'awaaz', 'voice', 'sur'] },
  'Shayari': { need: 1.5, strong: ['shayari', 'shayri', 'sher', 'ghazal', 'mukarrar', 'irshad', 'kavita', 'poetry', 'poem'], weak: ['arz', 'wah'] },
  'Tarot': { need: 1.5, strong: ['card nikala', 'card nikal', 'card kehta', 'card reading', 'tarot', 'kundli', 'horoscope', 'astrology', 'jyotish', 'zodiac', 'rashi', 'numerology'], weak: ['card', 'cards', 'energy', 'prediction', 'bhavishya', 'graha'] },
  'Gaming': { need: 1.5, strong: ['room code', 'conqueror', 'bgmi', 'pubg', 'free fire', 'freefire', 'ludo', 'minecraft', 'valorant', 'gta', 'gaming', 'gamer'], weak: ['game', 'games', 'level', 'squad', 'rank', 'khelte'] },
  'Beauty and Grooming': { need: 1.5, strong: ['makeup', 'skincare', 'skin care', 'lipstick', 'facewash', 'face wash', 'serum', 'sunscreen', 'moisturizer', 'grwm', 'mehndi', 'kajal', 'foundation', 'haircare', 'hair care'], weak: ['skin', 'hair', 'glow', 'outfit', 'dress', 'shampoo', 'nails'] },
  'Site showing/Marketplaces': { need: 1.5, strong: ['market', 'bazaar', 'bazar', 'dukaan', 'dukan', 'shopping', 'mall', 'room tour', 'mela'], weak: ['shop', 'price', 'rate', 'store', 'street', 'tour', 'saree'] },
  'Dance': { need: 1.5, strong: ['dance', 'dancing', 'naach', 'nacho', 'nachna', 'thumka', 'dance steps'], weak: ['steps', 'choreography'] },
  'Humor': { need: 1.5, strong: ['joke', 'jokes', 'comedy', 'standup', 'stand up', 'roast', 'mazak', 'mazaak'], weak: ['funny', 'hasna', 'hasi', 'haha', 'hahaha'] },
  'Reaction Videos': { need: 1.5, strong: ['reaction', 'react', 'meme', 'memes'], weak: [] },
};
const TITLE = { 'Music': 'Singing', 'Humor': 'Laugh moment', 'Reaction Videos': 'Big reaction', 'Anyone can go live on FRND Live': 'Guest on stage', 'Relationship': 'Relationship talk', 'Movies': 'Movie talk', 'Shayari': 'Shayari', 'Tarot': 'Tarot or astrology', 'Gaming': 'Gaming', 'Beauty and Grooming': 'Beauty and grooming talk', 'Site showing/Marketplaces': 'Showing a place or shop', 'Dance': 'Dancing' };
const TIP = { 'Music': 'A film song? Add Movies. Check music rights.', 'Humor': 'Check what the laugh is about: no looks compliments or "add me" requests.', 'Relationship': 'Use only friendly talk or advice. Never dating or talk about what men or women are like.', 'Anyone can go live on FRND Live': 'Get the guest’s consent before use.' };
export function categorize(c) {
  const st = c.st; if (!st) return c;
  const has = finder(c.said || ''), sc = {}, heard = [], add = (k, v) => { sc[k] = (sc[k] || 0) + v };
  if (st.song >= .4) add('Music', 3); else if (st.song >= .15) add('Music', 2);
  if (st.laughS >= 2) { add('Humor', st.laughS >= 4 ? 2.5 : 2); add('Reaction Videos', 1.6) }
  if (st.clapS >= 1) add('Reaction Videos', 1.6);
  if (c.onStage) add('Anyone can go live on FRND Live', 1.8);
  for (const cat in CATW) { const w = CATW[cat], a = w.strong.filter(has), b = w.weak.filter(has), v = a.length * 1.5 + b.length * .6; if (v >= w.need) { add(cat, v); heard.push(cat + ' (' + [...a, ...b].slice(0, 3).join(', ') + ')') } }
  const m = c.sem; if (m && m.best !== 'Others' && m.s1 - m.others >= .024 && m.s1 - m.s2 >= .012 && st.song < .4) { add(m.best, 2); if (!heard.some(h => h.startsWith(m.best))) heard.push(m.best + ' (by meaning)') }
  let cats = Object.entries(sc).filter(([, v]) => v >= 1.5).sort((x, y) => y[1] - x[1]).map(([k]) => k);
  const first = cats[0];
  if (!cats.length) cats = ['Others'];
  c.cats = cats;
  c.title = first ? (first === 'Music' && st.song < .4 ? 'Singing and talk' : TITLE[first]) + (c.onStage && first !== 'Anyone can go live on FRND Live' ? ', guest on stage' : '') : (st.laughS || st.clapS ? 'Big reaction' : st.firm ? 'Lively talk' : 'Chit-chat');
  let strength = first === 'Music' || first === 'Humor' ? 4 : first ? 3 : st.firm ? 3 : 2;
  if (c.onStage && first !== 'Anyone can go live on FRND Live') strength++; if (st.clapS) strength++; if (st.flat && st.song < .15) strength--;
  c.strength = Math.max(1, Math.min(5, strength));
  c.stage = c.onStage ? 'Guests on stage' : 'Host alone';
  c.what = `Sound: ${Math.round(100 * st.song)}% singing, ${Math.round(100 * st.talk)}% talking${st.laughS ? `, laughter in ${st.laughS} s` : ''}${st.clapS ? ', clapping or cheering' : ''}. ${c.onStage ? 'Guests are on stage.' : 'Host alone on screen.'}${heard.length ? ' Words point to: ' + heard.join('; ') + '.' : ''}`;
  c.notes = `${st.flat && st.song < .15 ? 'Host low energy. ' : ''}${TIP[first] ? TIP[first] + ' ' : first ? '' : 'No format clearly fits, so it is under Others. '}Categories were set automatically from the sound, the words and the screen; change them in the review if they are wrong.`;
  return c;
}

/* ---------- the words check, called by the page after it has chosen the clips ---------- */
export async function words({ clips, held, dur, audio, note, chk, sample, rules, cats }) {
  let code = lang(), heard = '';
  if (code === 'none') { for (const c of clips) c.flags = ['Words were not read (reading is switched off): listen to every word']; return { clips, held } }
  if (code === 'auto') {
    code = 'hi';
    try {
      note('Working out which language is spoken…');
      /* listen to the clips with the most talking first; singing tells less about the language */
      const pick = [...clips].sort((a, b) => ((b.st ? b.st.talk : .5) - (a.st ? a.st.talk : .5))).slice(0, 3), pcms = [];
      for (const c of pick) { chk(); pcms.push(await audio(Math.max(0, c.s), Math.min(30, dur - c.s))) }
      const d = await detect(pcms, (a, b) => note(`Downloading the language detector, one time only: ${b ? Math.round(100 * a / b) + '%' : Math.round(a / 1048576) + ' MB'}`)); chk();
      code = d.code; heard = (NAMES[code] || code.toUpperCase()) + (d.p < .5 ? ' (not certain)' : '');
    } catch (e) { chk(); heard = 'could not be detected, read as Hindi' }
  }
  const L = spec(code);
  let read = null;
  try { note(`Getting the ${L.label} speech reader ready…`); read = await engine(code, (a, b) => note(`Downloading the ${L.label} speech reader, one time only: ${b ? Math.round(100 * a / b) + '%' : Math.round(a / 1048576) + ' MB'}`)) }
  catch (e) { chk(); for (const c of clips) c.flags = ['Words could not be read automatically: listen to every word']; return { clips, held, lang: heard } }
  let i = 0;
  for (const c of clips) {
    chk(); i++; note(`Reading the words in clip ${i} of ${clips.length} (${L.label})…`);
    const a = Math.max(0, c.s - 1), len = Math.min(dur - a, Math.min(46, c.e - c.s + 2)); let text = '';
    try { const pcm = await audio(a, len); chk(); text = pcm && pcm.length > 8000 ? await read(pcm) : '' } catch (e) { chk(); text = '' }
    text = text.replace(/\s+/g, ' ').trim(); if (garbled(text)) text = '';
    c.said = text ? (/[\u0900-\u0D7F]/.test(text) ? text + ' [' + romanize(text) + ']' : text).slice(0, 900) : '';
    const sc = screen(text); c.flags = text ? sc.soft : ['Words could not be made out: listen to every word'];
    if (c.bySound && text.split(' ').length >= 8 && !(c.st && c.st.song >= .4)) { try { note(`Working out what clip ${i} of ${clips.length} is about…`); c.sem = await meaning(text) } catch (e) { } }
    if (sc.hard.length) { held.push({ start: fmt(c.s), end: fmt(c.e), title: c.title || 'Clip', reason: 'Held back by the words check: political reference heard (' + sc.hard.slice(0, 5).join(', ') + ').' }); c._drop = true }
  }
  clips = clips.filter(c => !c._drop);
  if (sample && clips.length) {
    chk(); note('Claude is checking what is said in each clip…');
    try {
      const r = await sample.json(`${rules}

WORDS CHECK. Below are automatic transcripts of candidate ad clips from a FRND Live recording (language: ${L.label}). The transcripts are rough and contain mistakes; read them for meaning.
Decide strictly for each clip:
- "hold" if the talk includes any political comment or any political figure or party, any comment about men or women as a group, dating, flirting or looks compliments, requests for contact details or video calls, abusive language, religion used as an argument, or anything divisive. If you cannot tell, hold.
- "keep" otherwise. Relationship advice and friendly talk about friendship, trust, family or heartbreak is allowed: keep it and file it under Relationship.
Also give "gist": one plain-English sentence of what is said; "cats": the right categories, only from this list: ${cats.join(', ')}; "new_format": 2-4 words ONLY when the clip is clearly a kind of content none of those categories covers (then put "Others" in cats), otherwise "".
Clips:
${clips.map((c, k) => `#${k + 1} [${c.title || 'Clip'}; now filed under ${(c.cats || []).join(', ') || 'Others'}]: "${c.said || '(words could not be made out)'}"`).join('\n')}
Reply with only JSON: {"checks":[{"n":1,"verdict":"keep","reason":"","gist":"","cats":["Others"],"new_format":""}]}`, { images: [] });
      for (const k of (r && Array.isArray(r.checks) ? r.checks : [])) {
        const c = clips[(+k.n || 0) - 1]; if (!c) continue;
        if (String(k.verdict).toLowerCase() === 'hold') { held.push({ start: fmt(c.s), end: fmt(c.e), title: c.title || 'Clip', reason: "Held back by Claude's words check: " + String(k.reason || 'breaks a brand rule').slice(0, 200) }); c._drop = true; continue }
        c.gist = String(k.gist || '').slice(0, 300); const cs = (Array.isArray(k.cats) ? k.cats : []).filter(x => cats.includes(x)); if (cs.length) c.cats = cs;
        const nf = String(k.new_format || '').trim().slice(0, 40); if (nf) { c.newFormat = nf; if (!c.cats.includes('Others')) c.cats = [...c.cats, 'Others'] }
      }
      clips = clips.filter(c => !c._drop);
    } catch (e) { for (const c of clips) c.flags = [...(c.flags || []), "Claude's words check did not run: listen to every word"] }
  }
  return { clips, held, lang: heard };
}

/* ---------- reading a recording straight from a link ---------- */
const driveId = u => { const m = String(u || '').match(/(?:\/d\/|[?&]id=)([A-Za-z0-9_-]{10,})/); return m ? m[1] : null };
let gsiP = null;
export function loadGoogle() { gsiP = gsiP || new Promise((res, rej) => { const s = document.createElement('script'); s.src = 'https://accounts.google.com/gsi/client'; s.onload = res; s.onerror = () => { gsiP = null; rej(new Error('Could not load Google sign-in.')) }; document.head.appendChild(s) }); return gsiP }
let token = null, tokenAt = 0;
function googleToken(cid) {
  if (token && Date.now() - tokenAt < 45 * 60000) return Promise.resolve(token);
  return new Promise((res, rej) => {
    const tc = window.google.accounts.oauth2.initTokenClient({ client_id: cid, scope: 'https://www.googleapis.com/auth/drive.readonly',
      callback: r => { if (r && r.access_token) { token = r.access_token; tokenAt = Date.now(); res(token) } else rej(new Error('Google sign-in did not finish.')) },
      error_callback: () => rej(new Error('The Google sign-in window was closed or blocked. Allow pop-ups for this site and try again.')) });
    tc.requestAccessToken();
  });
}
async function saveStream(resp, name, total, onProg) {
  const rd = resp.body.getReader(); let got = 0, w = null, fh = null; const parts = [];
  try { const root = await navigator.storage.getDirectory(); for await (const [n] of root.entries()) if (n.startsWith('frnd-rec-')) await root.removeEntry(n).catch(() => { }); fh = await root.getFileHandle('frnd-rec-' + Date.now() + '.mp4', { create: true }); w = await fh.createWritable() } catch (e) { w = null }
  for (; ;) { const { done, value } = await rd.read(); if (done) break; if (w) await w.write(value); else parts.push(value); got += value.length; onProg && onProg(got, total) }
  if (w) { await w.close(); return new File([await fh.getFile()], name, { type: 'video/mp4' }) }
  return new File(parts, name, { type: 'video/mp4' });
}
export async function getFile(link, onProg) {
  const id = /^https:\/\/(drive|docs)\.google\.com\//.test(link) ? driveId(link) : null;
  if (id) {
    const cid = ls.get('frnd_google_client');
    if (!cid) throw new Error('Reading Drive links needs the one-time Google setup: add the Google client ID in Settings. Until then, download the recording and add the file.');
    await loadGoogle(); const tk = await googleToken(cid), h = { Authorization: 'Bearer ' + tk }, base = 'https://www.googleapis.com/drive/v3/files/' + encodeURIComponent(id);
    const m = await fetch(base + '?fields=name,size,mimeType&supportsAllDrives=true', { headers: h });
    if (m.status === 404 || m.status === 403) throw new Error('Your Google account cannot open this recording. Ask the owner to share it with you.');
    if (!m.ok) throw new Error('Google Drive answered with an error (' + m.status + ').');
    const meta = await m.json(); if (meta.mimeType && !/^video\//.test(meta.mimeType)) throw new Error('This Drive link is not a video file.');
    const r = await fetch(base + '?alt=media&supportsAllDrives=true', { headers: h }); if (!r.ok) throw new Error('Google Drive would not send the file (' + r.status + ').');
    return saveStream(r, meta.name || 'recording.mp4', +meta.size || 0, onProg);
  }
  let r; try { r = await fetch(link) } catch (e) { throw new Error('That site does not let other websites read its files. Download the video and add the file instead.') }
  if (!r.ok) throw new Error('The link answered with an error (' + r.status + ').');
  const type = r.headers.get('content-type') || ''; if (!/video|octet-stream/.test(type)) throw new Error('That link is a web page, not a video file. Download the video and add the file instead.');
  let name = 'recording.mp4'; try { name = decodeURIComponent(new URL(link).pathname.split('/').pop()) || name } catch (e) { }
  return saveStream(r, name, +r.headers.get('content-length') || 0, onProg);
}

window.frndX = { LANGS, lang, engine, detect, decide, words, screen, romanize, categorize, meaning, getFile, loadGoogle };
if (ls.get('frnd_google_client')) loadGoogle().catch(() => { });
