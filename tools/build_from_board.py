#!/usr/bin/env python3
"""Build the standalone website copy of the FRND Live ad clips board.

Source: /home/claude/board2 (the Claude artifact page).
Output: /home/claude/frnd-live-clips (a plain static site for GitHub Pages).
The artifact page is not changed. Re-run after the board page changes.
"""
import os, shutil, sys

SRC = "/home/claude/board2"
OUT = "/home/claude/frnd-live-clips"

t = open(os.path.join(SRC, "index.html"), encoding="utf-8").read()


def rep(old, new, count=1):
    global t
    n = t.count(old)
    if n != count:
        sys.exit(f"patch anchor found {n} times, expected {count}: {old[:80]!r}")
    t = t.replace(old, new)


# ---------- head ----------
rep("<title>FRND Live ad clips</title>",
    '<title>FRND Live ad clips</title>\n<meta name="robots" content="noindex,nofollow">')
rep("#work{position:fixed;left:-9999px;top:0;width:320px}",
    "#work{position:fixed;left:-9999px;top:0;width:320px}\n"
    "#pfb,#pfbs,.c .fb{display:none!important}\n"
    ".set{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:14px 0 0!important;font-size:14px}\n"
    ".set .btn{min-height:44px;padding:0 16px}\n"
    ".sp{position:relative;background:var(--card);color:var(--ink);border-radius:18px;max-width:520px;width:100%;padding:20px}\n"
    ".sp h2{font-size:28px;margin:0 50px 8px 0}.sp p{margin:8px 0;font-size:15px}\n"
    ".sp label{display:block;font-weight:700;font-size:14px;margin:14px 0 6px}\n"
    ".sp input{width:100%;border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:10px;min-height:48px;padding:0 12px;font-size:16px}\n"
    ".sp .pa{margin-top:16px}")

# ---------- visible text ----------
rep("<p>Give a FRND live recording. Claude finds the ad-worthy moments and cuts 30–40 s clips by category.</p>",
    "<p>Give a FRND live recording. It finds the ad-worthy moments and cuts 30–40 s clips by category, right in this browser tab. The video never leaves your computer. Every clip must pass the brand check before it can be downloaded.</p>")
rep('<p class="lab">Paste a Drive link <span>· then get clips in this tab, or leave it in the queue</span></p>',
    '<p class="lab">Paste a Drive link <span>· then download the recording and add the file</span></p>')
rep('<div class="msg" id="msg" role="status"></div>',
    '<div class="msg" id="msg" role="status"></div>\n'
    '  <p class="set"><span id="mode"></span><button class="btn ghost" type="button" id="setb">Settings</button></p>')
rep("<section class=\"box\"><div class=\"bh\">Your recordings</div><ul class=\"mine\" id=\"mine\"><li class=\"empty\">Links and videos you add show up here.</li></ul></section>",
    "<section class=\"box\"><div class=\"bh\">Your recordings</div><ul class=\"mine\" id=\"mine\"><li class=\"empty\">Links and videos you add show up here.</li></ul></section>")
rep('<div class="toast" id="toast"></div>',
    '<div class="ov" id="sov" role="dialog" aria-modal="true" aria-label="Settings"><div class="sp">\n'
    '  <h2>Settings</h2>\n'
    '  <p>With a Claude API key, Claude looks at the video and picks moments that follow the FRND brand rules. Without a key, moments are picked by sound only (laughter, singing, lively talk) and you check the brand rules yourself.</p>\n'
    '  <label for="skey">Claude API key</label><input id="skey" type="password" autocomplete="off" spellcheck="false" placeholder="sk-ant-…">\n'
    '  <label for="smodel">Claude model</label><input id="smodel" type="text" autocomplete="off" spellcheck="false">\n'
    '  <p class="sub">The key is kept only in this browser and is sent only to Claude (api.anthropic.com). Each person adds it once on their own computer.</p>\n'
    '  <div class="pa"><button class="btn y" type="button" id="ssave">Save</button><button class="btn ghost" type="button" id="sclear">Remove key</button></div>\n'
    '  <button class="x" type="button" id="sx" aria-label="Close">×</button>\n'
    '</div></div>\n'
    '<div class="toast" id="toast"></div>')

# ---------- stand-ins for the Claude page services ----------
SHIM = r"""<script>
/* Standalone website: stand-ins for the services the Claude artifact page gets from Claude. */
(function(){
  if(window.claude)return;
  const ls={get:k=>{try{return localStorage.getItem(k)||''}catch(e){return''}},set:(k,v)=>{try{v?localStorage.setItem(k,v):localStorage.removeItem(k)}catch(e){}}};
  const DEFAULT_MODEL='claude-sonnet-5-5';
  function memDb(){const data=new Map(),subs=new Set();
    const snap=p=>({id:p.split('/').pop(),exists:data.has(p),data:()=>data.get(p)});
    const docsOf=(c,f)=>[...data.keys()].filter(p=>p.startsWith(c+'/')&&p.slice(c.length+1).indexOf('/')<0).map(snap).filter(d=>!f||d.data()[f[0]]===f[2]);
    const fire=()=>{for(const s of [...subs])try{s()}catch(e){}};
    const doc=p=>({set:async v=>{data.set(p,{...v});fire()},update:async v=>{if(!data.has(p))throw new Error('missing');data.set(p,{...data.get(p),...v});fire()},delete:async()=>{data.delete(p);fire()},get:async()=>snap(p),
      onSnapshot:cb=>{const f=()=>cb(snap(p));subs.add(f);f();return()=>subs.delete(f)}});
    const col=(c,f)=>({doc:id=>doc(c+'/'+id),where:(a,op,b)=>col(c,[a,op,b]),get:async()=>({docs:docsOf(c,f)}),
      onSnapshot:cb=>{const g=()=>cb({docs:docsOf(c,f)});subs.add(g);g();return()=>subs.delete(g)}});
    return{doc,collection:c=>col(c)}}
  const b64=b=>new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>res(String(r.result).split(',')[1]);r.onerror=()=>rej(new Error('Could not read an image'));r.readAsDataURL(b)});
  function fail(msg,code){const e=new Error(msg);e.code=code;return e}
  /* Claude through the API, with the key this browser holds. Returns null when there is no key. */
  window.frndSample=function(){const key=ls.get('frnd_claude_key');if(!key)return null;const model=ls.get('frnd_claude_model')||DEFAULT_MODEL;
    return{limits:async()=>({images:{maxCount:20}}),
      json:async(prompt,opt)=>{const images=(opt&&opt.images)||[],content=[];
        for(const im of images)content.push({type:'image',source:{type:'base64',media_type:im.type||'image/jpeg',data:await b64(im)}});
        content.push({type:'text',text:prompt});
        let r;try{r=await fetch('https://api.anthropic.com/v1/messages',{method:'POST',headers:{'content-type':'application/json','x-api-key':key,'anthropic-version':'2023-06-01','anthropic-dangerous-direct-browser-access':'true'},body:JSON.stringify({model,max_tokens:4000,messages:[{role:'user',content}]})})}
        catch(e){throw fail('Could not reach Claude. Check the internet connection and try again.','network')}
        const j=await r.json().catch(()=>null);
        if(!r.ok)throw fail(r.status===401?'The Claude key was not accepted. Check it in Settings.':r.status===404?'Claude did not recognise the model name in Settings.':((j&&j.error&&j.error.message)||('Claude answered with an error ('+r.status+').')),r.status>=500||r.status===429?'upstream_error':'api');
        const text=((j&&j.content)||[]).filter(x=>x.type==='text').map(x=>x.text).join('');const m=text.match(/\{[\s\S]*\}/);
        try{return JSON.parse(m?m[0]:text)}catch(e){throw fail('Claude did not answer in the expected format.','invalid_json')}}}};
  let uid=ls.get('frnd_uid');if(!uid){uid='w_'+Math.random().toString(36).slice(2,12);ls.set('frnd_uid',uid)}
  const db=memDb();
  window.claude={use:async name=>{
    if(name==='user')return{id:async()=>uid};
    if(name==='db')return db;
    if(name==='downloads')return{save:async({filename,data})=>{const a=document.createElement('a'),u=URL.createObjectURL(data);a.href=u;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),60000)}};
    if(name==='sample')return window.frndSample();
    throw new Error('not available on this site')}};
  window.frndSettings={ls,DEFAULT_MODEL};
  window.FRND_STRICT_REVIEW=true; /* no clip can be downloaded before a person has done the brand check */
})();
</script>
<script src="ff/ffmpeg.js"></script>"""
rep('<script src="ff/ffmpeg.js"></script>', SHIM)

# ---------- page logic ----------
rep("const STEPS=['Reading video','Finding moments','Choosing exact cuts','Cutting clips','Saving for the team'];",
    "const STEPS=['Reading video','Finding moments','Choosing exact cuts','Cutting clips','Ready to download'];")
rep("if(!dlr){toast('Downloads work when the page is opened on claude.ai');return}",
    "if(!dlr){toast('Could not start the download in this browser.');return}")
rep("$('#msg').textContent='Link added. Choose below: get the clips now, or leave it in the queue.';",
    "$('#msg').textContent='Link added. Download the recording, then add the file below.';")
rep("$('#msg').textContent='Open this page on claude.ai, signed in, to send a link.';",
    "$('#msg').textContent='Could not add the link in this browser.';")
rep("catch(err){$('#msg').textContent='Could not send the link: you may only have view access to this page.'}",
    "catch(err){$('#msg').textContent='Could not add the link.'}")

# self-serve card: no queue on a plain website
a = t.index('<div class="opt"><h3>Or leave it in the queue</h3>')
b = t.index("</div></div></div>`}", a)
t = (t[:a] + '<div class="opt"><h3>Changed your mind?</h3><p class="sub">Remove this recording from your list.</p>'
     '<p style="margin-top:12px"><button class="btn ghost" data-cancel="${esc(q.key)}">Remove</button></p>' + t[b:])
rep("<h3>Get the clips now · about 5–10 min</h3>", "<h3>Get the clips · about 5–10 min</h3>")

# results header: clips live only in this tab
rep("<div>${esc(q.summary||'')}</div>${saving}</div>",
    "<div>${esc(q.summary||'')}</div>${saving}${st==='Done'?'<div class=\"warn\">These clips are only in this tab. Download the ones you need before you close or reload it.</div>':''}</div>")

# moment picking: Claude when a key is saved, otherwise by sound
rep("if(!sample){$('#msg').textContent='This needs the page opened on claude.ai, signed in, so Claude can look at the video.';return}",
    "sample=window.frndSample?window.frndSample():sample;")
rep("const lim=await sample.limits().catch(()=>null);",
    "let clips,held=[];\n    if(sample){const lim=await sample.limits().catch(()=>null);")
rep("chk();let clips=p2.flatMap(", "chk();clips=p2.flatMap(")
rep("const held=p2.flatMap(", "held=p2.flatMap(")
rep("if(!clips.length)throw new Error('No clip passed the brand rules in this recording.');",
    "if(!clips.length)throw new Error('No clip passed the brand rules in this recording.');\n"
    "    }else{if(!per||!per.heard)throw new Error('Could not listen to the sound of this video, so no moments were found. Add a Claude key in Settings to pick with Claude.');\n"
    "      stage(2,'Finding moments by sound (laughter, singing, lively talk)…',70);\n"
    "      clips=soundPicks(per,dur);if(!clips.length)throw new Error('No lively moments were heard in this recording.');\n"
    "      save({summary:soundProfile(per).replace(/^Sound profile[^:]*:\\s*/,'Sound: ').replace(/ \\(from a sound classifier[^)]*\\)/,'')+' Picked by sound only: watch each clip and check the brand rules before using it.'});\n"
    "      stage(3,'Choosing the cuts…',50)}")
rep("function feedbackText(){",
    r"""/* no Claude key: pick windows by sound alone, following the sound guide */
function soundPicks(sec,dur){const all=sec.filter(Boolean);if(all.length<30)return[];
  const dbs=all.map(x=>x.db).sort((a,b)=>a-b),med=dbs[Math.floor(dbs.length/2)];
  const sc=t=>{const x=sec[t];if(!x)return 0;return(isLaugh(x)?6:0)+(isClap(x)?4:0)+(isSong(x)?1.5:0)+(isTalk(x)?.5:0)+Math.max(-2,Math.min(3,(x.db-med)/5))-(x.db<-45?3:0)};
  const end=Math.min(sec.length,Math.floor(dur)),L=Math.min(36,end),first=end>120?20:0,cand=[];let s=0;
  for(let t=first;t<first+L;t++)s+=sc(t);
  for(let a=first;a+L<=end;a++){if(a>first)s+=sc(a+L-1)-sc(a-1);if(s>0)cand.push({a,s})}
  cand.sort((x,y)=>y.s-x.s);const picks=[];for(const c of cand){if(picks.length>=8)break;if(picks.every(p=>Math.abs(p.a-c.a)>=75))picks.push(c)}
  const out=picks.map(p=>{let a=p.a;const win=()=>sec.slice(a,a+L).filter(Boolean);let w=win();
    const songy=w.filter(isSong).length/w.length>=.4,la0=w.findIndex(isLaugh),so0=w.findIndex((x,k)=>isSong(x)&&w[k+1]&&isSong(w[k+1])&&w[k+2]&&isSong(w[k+2]));
    /* hook first: start on the sung line, or so the laugh lands about 6 s in; never open on silence */
    if(songy&&so0>2)a+=so0-1;else if(!songy&&w.filter(isLaugh).length>=2&&la0>7)a+=la0-6;
    a=Math.max(0,Math.min(a,end-L));
    for(let k=0;k<5&&a<end-L&&sec[a]&&sec[a+1]&&(sec[a].db+sec[a+1].db)/2<-35;k++)a++;
    w=win();const pc=f=>w.filter(f).length/w.length,la=w.filter(isLaugh).length,cl=w.filter(isClap).length;
    const mean=w.reduce((q,x)=>q+x.db,0)/w.length,sd=Math.sqrt(w.reduce((q,x)=>q+(x.db-mean)**2,0)/w.length);
    const song=pc(isSong)>=.4,laugh=!song&&la>=2,firm=!song&&!laugh&&pc(isTalk)>=.75&&mean>=med+4,flat=!song&&sd<3;
    let name,cats,title,tip,strength;
    if(song){name='singing';cats=['Music'];title='Singing';strength=4;tip='A film song? Add Movies. A guest singing? Add Anyone can go live on FRND Live. Check music rights.'}
    else if(laugh){name='laugh moment';cats=['Humor','Reaction Videos'];title='Laugh moment';strength=4;tip='Check what the laugh is about: no looks compliments or "add me" requests.'}
    else if(firm){name='advice or opinion talk (one loud, steady voice)';cats=['Others'];title='Lively talk';strength=3;tip='Friendly advice about friendship, trust, family or a breakup goes under Relationship. Never use dating or gender talk.'}
    else{name='chit-chat';cats=['Others'];title='Chit-chat';strength=2;tip='Use only if there is a clear story or topic.'}
    if(cl)strength=Math.min(5,strength+1);if(flat)strength=Math.max(1,strength-1);
    return{s:a,e:a+L,cats,title,strength,hook:'',angle:'',stage:'',
      what:`Sound: ${name}${cl?', with clapping or cheering':''}. ${Math.round(100*pc(isSong))}% singing, ${Math.round(100*pc(isTalk))}% talking${la?`, laughter in ${la} s`:''}.`,
      notes:`${flat?'Host low energy. ':''}${tip} Picked by sound only, without Claude: watch it and check the brand rules before using.`}});
  return out.sort((x,y)=>y.strength-x.strength)}
function feedbackText(){""")
rep("stage(5,'Saving clips so your team can open them…',Math.round(j.clips.length*10));",
    "stage(5,'Finishing…',5);")

# settings + mode line (inside the page's script block, before the start-up code)
rep("let pickKey=null;",
    r"""function modeLine(){const has=!!(window.frndSample&&window.frndSample());$('#mode').textContent=has?'Moments are picked by Claude with the FRND brand rules. Claude reads the screen and the chat but cannot hear the words, so every clip still needs your brand check.':'Moments are picked by sound only, so every clip needs your brand check before download. Add a Claude key in Settings to let Claude pre-check the screen and chat.'}
{const S=window.frndSettings,so=$('#sov');
  const openS=()=>{$('#skey').value=S.ls.get('frnd_claude_key');$('#smodel').value=S.ls.get('frnd_claude_model')||S.DEFAULT_MODEL;so.classList.add('on');$('#skey').focus()},closeS=()=>so.classList.remove('on');
  $('#setb').addEventListener('click',openS);$('#sx').addEventListener('click',closeS);so.addEventListener('click',e=>{if(e.target===so)closeS()});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&so.classList.contains('on'))closeS()});
  $('#ssave').addEventListener('click',()=>{S.ls.set('frnd_claude_key',$('#skey').value.trim());const m=$('#smodel').value.trim();S.ls.set('frnd_claude_model',m&&m!==S.DEFAULT_MODEL?m:'');modeLine();closeS();toast('Saved in this browser.')});
  $('#sclear').addEventListener('click',()=>{S.ls.set('frnd_claude_key','');$('#skey').value='';modeLine();toast('Key removed from this browser.')});
  modeLine()}
let pickKey=null;""")

rep("Queued:'In queue'", "Queued:'Added'")
rep("j.stage=6;j.note='';rerender();", "j.stage=6;j.note='';$('#msg').textContent='';rerender();")

rep('<details class="box guide" id="guide"><summary>How clips are picked: brand rules, categories and sound guide</summary><div class="gi">',
    '<details class="box guide" id="guide"><summary>How clips are picked: brand rules, categories and sound guide</summary><div class="gi">\n'
    '    <h3>Strict check on this site</h3>\n'
    '    <ul><li>No clip can be downloaded until someone has watched it to the end with sound and ticked every brand rule.</li>'
    '<li>Any political comment or any comment about men or women as a group means the clip is rejected. Relationship advice and friendly talk are fine.</li>'
    '<li>Rejected clips are removed from the list.</li></ul>')

# ---------- write the site ----------
if os.path.isdir(OUT):
    for name in os.listdir(OUT):
        if name == ".git":
            continue
        p = os.path.join(OUT, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
else:
    os.makedirs(OUT)
for d in ("ff", "mp"):
    shutil.copytree(os.path.join(SRC, d), os.path.join(OUT, d))
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(t)
open(os.path.join(OUT, ".nojekyll"), "w").write("")
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write(
    "# FRND Live ad clips\n\n"
    "A browser tool for the FRND ad team: add a FRND Live screen recording and get 30-40 second ad clips by category.\n\n"
    "- Everything runs in the browser tab. The video is not uploaded anywhere.\n"
    "- With a Claude API key (Settings), Claude picks moments that follow the FRND brand rules. "
    "Without one, moments are picked by sound only.\n"
    "- Clips stay in the tab: download the ones you need before closing it.\n\n"
    "Built from the FRND Live ad clips board on Claude. Do not edit `index.html` by hand; it is generated.\n")
print("built", OUT)
