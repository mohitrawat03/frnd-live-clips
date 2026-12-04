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
  cand.sort((x,y)=>y.s-x.s);const picks=[];for(const c of cand){if(picks.length>=8)break;if(picks.every(p=>Math.abs(p.a-c.a)>=L+6))picks.push(c)}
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
    return{s:a,e:a+L,cats,title,strength,hook:'',angle:'',stage:'',bySound:true,st:{song:pc(isSong),talk:pc(isTalk),laughS:la,clapS:cl,firm,flat},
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

# ---------- words check, languages and links (site only; the code is in site_extras/extras.js) ----------
rep('<script src="ff/ffmpeg.js"></script>\n<script>', '<script type="module" src="extras.js"></script>\n<script src="ff/ffmpeg.js"></script>\n<script>')
rep('<p class="lab">Paste a Drive link <span>· then download the recording and add the file</span></p>',
    '<p class="lab">Paste a Drive link or a video link <span>· read it directly, or download it and add the file</span></p>')
rep('placeholder="https://drive.google.com/file/d/…" aria-label="Drive link of the recording"',
    'placeholder="https://drive.google.com/file/d/… or another video link" aria-label="Link of the recording"')
rep('<p class="set"><span id="mode"></span><button class="btn ghost" type="button" id="setb">Settings</button></p>',
    '<p class="set"><label class="lg" for="lang">Language spoken in the live</label><select id="lang">'
    '<option value="hi">Hindi / Hinglish</option><option value="ta">Tamil</option><option value="te">Telugu</option><option value="kn">Kannada</option>'
    '<option value="ml">Malayalam</option><option value="en">English</option><option value="none">Other (words are not read)</option></select>'
    '<button class="btn ghost" type="button" id="setb">Settings</button></p>\n  <p class="set" style="margin-top:8px!important"><span id="mode"></span></p>')
rep(".set .btn{min-height:44px;padding:0 16px}",
    ".set .btn{min-height:44px;padding:0 16px}\n"
    ".set .lg{font-weight:700;color:#fff}.set select{min-height:44px;border-radius:10px;border:2px solid #ffffff40;background:#ffffff14;color:#fff;padding:0 10px;font-size:15px}.set select option{color:#1b1030}\n"
    ".flg{color:light-dark(#b3261e,#ff9d94);font-size:13px;font-weight:600;margin-top:4px}")
rep('<label for="smodel">Claude model</label><input id="smodel" type="text" autocomplete="off" spellcheck="false">',
    '<label for="smodel">Claude model</label><input id="smodel" type="text" autocomplete="off" spellcheck="false">\n'
    '  <label for="sgid">Google client ID, to read Drive links directly</label><input id="sgid" type="text" autocomplete="off" spellcheck="false" placeholder="1234567890-abc….apps.googleusercontent.com">\n'
    '  <p class="sub">Optional. Without it, a Drive recording is downloaded first and then added as a file.</p>')
# read the words of every chosen clip, screen them, and (with a key) let Claude check them
rep("title:c.title}));save({moments:j.moments,held});",
    "title:c.title}));save({moments:j.moments,held});\n"
    "    if(window.frndX){stage(3,'Reading the words in each clip…',clips.length*16+45);\n"
    "      const wr=await window.frndX.words({clips,held,dur,audio:(a,L)=>pcm(file,a,L),note:m=>{j.note=m;rerender()},chk,sample,rules:rules+feedbackText(),cats:CATS});chk();clips=wr.clips;held=wr.held;\n"
    "      j.moments=clips.map(c=>({start:fmt(c.s),end:fmt(c.e),cats:c.cats.length?c.cats:['Others'],title:c.title}));save({moments:j.moments,held});\n"
    "      if(!clips.length)throw new Error('Every moment was held back by the brand check on the words. Nothing to cut from this recording.')}\n"
    "    if(window.frndX&&window.frndX.categorize&&clips.some(c=>c.bySound)){j.note='Fitting each clip into the FRND formats…';rerender();\n"
    "      for(const c of clips){if(!c.bySound)continue;chk();c.onStage=await onStage(c.s,c.e);window.frndX.categorize(c)}\n"
    "      clips.sort((a,b)=>b.strength-a.strength);j.moments=clips.map(c=>({start:fmt(c.s),end:fmt(c.e),cats:c.cats.length?c.cats:['Others'],title:c.title}));save({moments:j.moments})}")
rep("async function frameCanvas(t,w){",
    "async function pcm(file,a,L){const f=await ff(),p=await mount(file);await f.exec(['-ss',String(a.toFixed(2)),'-t',String(L.toFixed(2)),'-i',p,'-vn','-ac','1','-ar','16000','-f','s16le','/w.raw']);\n"
    "  const raw=await f.readFile('/w.raw');await f.deleteFile('/w.raw');const s=new Int16Array(raw.buffer,raw.byteOffset,raw.byteLength>>1),o=new Float32Array(s.length);for(let i=0;i<s.length;i++)o[i]=s[i]/32768;return o}\n"
    "/* guest tiles sit top-right: two straight vertical borders the right distance apart, with a straight top edge between them */\n"
    "function tiles(c){const W=c.width,H=c.height,d=c.getContext('2d').getImageData(0,0,W,H).data,y0=Math.floor(H*.18),y1=Math.floor(H*.26),g=(x,y)=>{const i=(y*W+x)*4;return .299*d[i]+.587*d[i+1]+.114*d[i+2]};\n"
    "  const best=(a,b)=>{let m=0,at=0;for(let x=Math.floor(W*a);x<Math.floor(W*b);x++){let n=0;for(let y=y0;y<y1;y++)if(Math.abs(g(x+2,y)-g(x,y))>8)n++;if(n/(y1-y0)>m){m=n/(y1-y0);at=x}}return[m,at]};\n"
    "  const l=best(.73,.81),r=best(.94,.985),wd=(r[1]-l[1])/W;if(l[0]<.6||r[0]<.6||wd<.17||wd>.23)return false;\n"
    "  let top=0;for(let y=Math.floor(H*.145);y<=Math.floor(H*.18);y++){let n=0,k=0;for(let x=l[1]+4;x<r[1]-2;x++){k++;if(Math.abs(g(x,y+2)-g(x,y))>8)n++}top=Math.max(top,k?n/k:0)}return top>=.8}\n"
    "async function onStage(a,b){let hit=0;for(let k=0;k<4;k++)if(tiles(await frameCanvas(a+(b-a)*(k+.5)/4,180)))hit++;return hit>=2}\n"
    "async function frameCanvas(t,w){")
rep("notes:String(c.notes||''),local:URL.createObjectURL(blob)",
    "notes:String(c.notes||''),said:c.said||'',gist:c.gist||'',flags:c.flags||[],newFormat:c.newFormat||'',local:URL.createObjectURL(blob)")
rep("['Editing notes',c.notes]]",
    "['Editing notes',c.notes],['What is said (Claude)',c.gist],['Words heard (automatic, rough)',c.said],['Listen for',(c.flags||[]).join('; ')],['New format idea',c.newFormat]]")
rep("$('#ptags').innerHTML=(c.cats||[]).map(x=>`<span>${esc(x)}</span>`).join('');\n",
    "$('#ptags').innerHTML=(c.cats||[]).map(x=>`<span>${esc(x)}</span>`).join('')+(c.newFormat?`<span>New format idea: ${esc(c.newFormat)}</span>`:'');\n")
rep('<div class="fb" data-fb="${esc(c.id)}">',
    '${(c.flags||[]).length?`<div class="flg">Listen for: ${esc(c.flags.join(\'; \'))}</div>`:\'\'}<div class="fb" data-fb="${esc(c.id)}">')
rep("box.innerHTML=`<h3>Brand check before download</h3>",
    "box.innerHTML=`<h3>Brand check before download</h3>${(cur.flags||[]).length?`<p class=\"flg\">The words check heard things to listen for: ${esc(cur.flags.join('; '))}</p>`:''}")
# links: any https link; read it directly when possible
rep("if(!f||!/^https:\\/\\/(drive|docs)\\.google\\.com\\//.test(link)){$('#msg').textContent='That doesn’t look like a Google Drive file link.';return}",
    "const isDrive=/^https:\\/\\/(drive|docs)\\.google\\.com\\//.test(link);if(!/^https:\\/\\/\\S+$/.test(link)||(isDrive&&!f)){$('#msg').textContent='Paste the full link to the recording. It starts with https://';return}")
rep("$('#link').value='';const key=f+'__'+uid;",
    "$('#link').value='';const key=(isDrive?f:'u'+[...link].reduce((h,c)=>(h*31+c.charCodeAt(0))>>>0,7).toString(36))+'__'+uid;")
rep("{key,kind:'link',link,fileId:f,status:'Queued',", "{key,kind:'link',link,fileId:isDrive?f:'',status:'Queued',")
rep("$('#msg').textContent='Link added. Download the recording, then add the file below.';",
    "$('#msg').textContent='Link added. Choose below how to get the recording.';")
rep("function selfServe(q,st){const dl='https://drive.google.com/uc?export=download&id='+encodeURIComponent(q.fileId||fid(q.link)||'');",
    "function selfServe(q,st){const did=q.fileId||(/^https:\\/\\/(drive|docs)\\.google\\.com\\//.test(q.link)?fid(q.link):''),dl=did?'https://drive.google.com/uc?export=download&id='+encodeURIComponent(did):q.link;")
rep('<li><a class="btn y lk" href="${esc(dl)}" target="_blank" rel="noopener">Download the recording</a>',
    '<li><button class="btn y" data-fetch="${esc(q.key)}">Read this link directly</button><div class="sub">${did?\'Signs in to Google and reads the recording from Drive. Needs the one-time Google setup in Settings.\':\'Works when the site that hosts the video allows other sites to read it.\'}</div></li>\n'
    '    <li><a class="btn ghost lk" href="${esc(dl)}" target="_blank" rel="noopener">Or download the recording</a>')
rep("let pickKey=null;",
    "async function fetchLink(key,btn){const q=docOf(key);if(!q||!window.frndX||btn.disabled)return;const old=btn.textContent;btn.disabled=true;btn.textContent='Opening the link…';\n"
    "  try{const file=await window.frndX.getFile(q.link,(got,total)=>{btn.textContent=total?`Reading the recording… ${Math.round(100*got/total)}%`:`Reading the recording… ${Math.round(got/1048576)} MB`});btn.textContent=old;btn.disabled=false;runUpload(file,q)}\n"
    "  catch(e){btn.textContent=old;btn.disabled=false;const m=(e&&e.message)||'Could not read this link.';$('#msg').textContent=m;toast(m)}}\n"
    "let pickKey=null;", )
rep("if(t.dataset.stop){stop(t.dataset.stop);return}", "if(t.dataset.fetch){fetchLink(t.dataset.fetch,t);return}\n  if(t.dataset.stop){stop(t.dataset.stop);return}")
# settings: language and Google client ID
rep("$('#smodel').value=S.ls.get('frnd_claude_model')||S.DEFAULT_MODEL;", "$('#smodel').value=S.ls.get('frnd_claude_model')||S.DEFAULT_MODEL;$('#sgid').value=S.ls.get('frnd_google_client');")
rep("S.ls.set('frnd_claude_model',m&&m!==S.DEFAULT_MODEL?m:'');", "S.ls.set('frnd_claude_model',m&&m!==S.DEFAULT_MODEL?m:'');const g=$('#sgid').value.trim();S.ls.set('frnd_google_client',g);if(g&&window.frndX)window.frndX.loadGoogle().catch(()=>{});")
rep("  modeLine()}\nasync function fetchLink", "  const lg=$('#lang');lg.value=S.ls.get('frnd_lang')||'hi';if(!lg.value)lg.value='hi';lg.addEventListener('change',()=>{S.ls.set('frnd_lang',lg.value);modeLine()});\n  modeLine()}\nasync function fetchLink")
rep("has?'Moments are picked by Claude with the FRND brand rules. Claude reads the screen and the chat but cannot hear the words, so every clip still needs your brand check.':'Moments are picked by sound only, so every clip needs your brand check before download. Add a Claude key in Settings to let Claude pre-check the screen and chat.'",
    "(has?'Claude picks the moments, reads the chat and checks the words of each clip against the FRND brand rules.':'Moments are picked by sound. The words of each clip are read and screened here; political references are held back. Add a Claude key in Settings for the full Claude check.')+' Every clip still needs your own brand check before download.'")
rep('<li>Rejected clips are removed from the list.</li></ul>',
    '<li>Rejected clips are removed from the list.</li></ul>\n'
    '    <h3>Words check</h3>\n'
    '    <ul><li>The words spoken in each clip are read automatically in Hindi/Hinglish, Tamil, Telugu, Kannada, Malayalam or English. Choose the language at the top before adding a recording.</li>'
    '<li>A clip in which a political party, politician, election or politics is heard is held back automatically.</li>'
    '<li>Other risky words (talk about men or women as a group, dating or looks, contact requests, strong language) are shown under "Listen for" so the reviewer knows what to check.</li>'
    '<li>The reading is rough and can miss or mishear words. It helps the reviewer; it does not replace listening.</li>'
    '<li>Speech reading uses free open models: Whisper-Hindi2Hinglish by Oriserve, IndicConformer by AI4Bharat, and Whisper by OpenAI.</li></ul>')
rep("const isSong=x=>x.sing>.2||x.music>.45,", "const isSong=x=>x.sing>.12||x.music>.3,")
rep('<li>The two best clips also come as a 14-second short version.</li>', '<li>The two best clips also offer a 14-second version on the same card.</li>')

# Dance is a format on the site too
rep("'Tarot','Reaction Videos','Gaming','Others'];", "'Tarot','Reaction Videos','Gaming','Dance','Others'];")
rep("Reaction Videos (big reactions, laughs, chat reacting), Gaming, Others.", "Reaction Videos (big reactions, laughs, chat reacting), Gaming, Dance (the host or a guest dancing; never viewers asking the host to dance), Others.")
rep("<li><strong>Shayari, Tarot, Gaming, Beauty and Grooming, Site showing/Marketplaces, Others.</strong></li>", "<li><strong>Shayari, Tarot, Gaming, Dance, Beauty and Grooming, Site showing/Marketplaces, Others.</strong></li>")
rep('<li>The reading is rough and can miss or mishear words. It helps the reviewer; it does not replace listening.</li>',
    '<li>The words are also used to file the clip: named topics (tarot, makeup, a game, a film, shayari, dance) and the meaning of what is said (advice about friends or family, a joke, a place being shown).</li>'
    '<li>The reading is rough and can miss or mishear words. It helps the reviewer; it does not replace listening.</li>')
rep("IndicConformer by AI4Bharat, and Whisper by OpenAI.</li></ul>", "IndicConformer by AI4Bharat, Whisper by OpenAI, and multilingual-e5 by Microsoft for meaning.</li></ul>")

rep("'Clips are ready to download. Saving them for the team, keep this tab open…'", "'Finishing…'")

# links are switched off for now (Mohit, 4 Dec): only a downloaded video can be added. The link code stays, hidden.
rep("#pfb,#pfbs,.c .fb{display:none!important}", "#pfb,#pfbs,.c .fb{display:none!important}\n.lab,#form,label[for=\"sgid\"],#sgid,#sgidh{display:none!important}")
rep('<p class="sub">Optional. Without it, a Drive recording is downloaded first and then added as a file.</p>', '<p class="sub" id="sgidh">Optional. Without it, a Drive recording is downloaded first and then added as a file.</p>')
rep("<div><strong>Already have the file? About 5–10 min.</strong> Add it here (or drop it on this box).", "<div><strong>Add a downloaded recording. About 5–10 min.</strong> Choose the video file, or drop it on this box.")
rep('<li class="empty">Links and videos you add show up here.</li>', '<li class="empty">Videos you add show up here.</li>', 2)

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
EXTRAS = "/home/claude/site_extras"
shutil.copy(os.path.join(EXTRAS, "extras.js"), os.path.join(OUT, "extras.js"))
os.makedirs(os.path.join(OUT, "stt"), exist_ok=True)
shutil.copy(os.path.join(EXTRAS, "stt", "nemo80.bin"), os.path.join(OUT, "stt", "nemo80.bin"))
open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write(
    "# FRND Live ad clips\n\n"
    "A browser tool for the FRND ad team: add a FRND Live screen recording and get 30-40 second ad clips by category.\n\n"
    "- Everything runs in the browser tab. The video is not uploaded anywhere.\n"
    "- With a Claude API key (Settings), Claude picks moments that follow the FRND brand rules. "
    "Without one, moments are picked by sound only.\n"
    "- Clips stay in the tab: download the ones you need before closing it.\n\n"
    "Built from the FRND Live ad clips board on Claude. Do not edit `index.html` by hand; it is generated.\n\n"
    "## Open models used to read the words\n\n"
    "- Hindi / Hinglish: [Whisper-Hindi2Hinglish-Swift](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Swift) by Oriserve, Apache-2.0 (ONNX build: Hirecentive-D3l/Whisper-Hindi2Hinglish-Swift-ONNX), loaded from Hugging Face.\n"
    "- Tamil, Telugu, Kannada, Malayalam: [IndicConformer](https://huggingface.co/ai4bharat) by AI4Bharat, MIT (ONNX export by OpenVoiceOS). The files under `stt/<language>/` are that export with 8-bit MatMul weights, split into parts under 100 MB.\n"
    "- English: [Whisper base](https://huggingface.co/onnx-community/whisper-base) by OpenAI, MIT.\n"
    "- Meaning of the words, to file a clip under a format: [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small), MIT (ONNX build: Xenova/multilingual-e5-small).\n"
    "- Sound types: YAMNet through MediaPipe (Apache-2.0). Video cutting: ffmpeg.wasm.\n")
print("built", OUT)
