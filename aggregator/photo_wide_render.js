// Wide photo pass: opens each building's own page (and up to 4 gallery-type links of it) in a headless browser and records every image with its size, alt and page.
// node photo_wide_render.js <targets.json> <out.jsonl>   One page at a time per host, 2.5 s apart; a host that answers 403/429 or shows a bot check is left at once.
const {chromium}=require('playwright'),fs=require('fs');
const T=JSON.parse(fs.readFileSync(process.argv[2])),OUT=process.argv[3];const done=new Set(fs.existsSync(OUT)?fs.readFileSync(OUT,'utf8').trim().split('\n').filter(Boolean).map(l=>{const d=JSON.parse(l);return d.campus+'/'+d.id}):[]);
const host=u=>new URL(u).host.replace(/^www\./,'');const Q={};
for(const t of T){if(done.has(t.campus+'/'+t.id))continue;(Q[host(t.url)]??=[]).push(t)}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const BOT=/just a moment|verify you are human|attention required|access denied|captcha|unusual traffic|checking your browser/i;
const grab=()=>{const out=[],seen=new Set();const add=(u,alt,w,h,k)=>{try{u=new URL(u,location.href).href}catch{return}if(!/^https?:/.test(u)||seen.has(u))return;seen.add(u);out.push({src:u,alt:(alt||'').trim().slice(0,160),w,h,k})};
 const big=s=>{const p=s.split(/,\s+(?=\S)/).map(x=>x.trim().split(/\s+/)).map(([u,d])=>[u,parseFloat(d)||1]).sort((a,b)=>b[1]-a[1]);return p[0]&&p[0][0]};
 const chrome=e=>e.closest('footer,nav,[class*="related" i],[class*="similar" i],[class*="other-prop" i],[class*="nearby" i],[class*="testimonial" i],[class*="team" i]')?'x':'';
 for(const i of document.images){const s=i.getAttribute('srcset')||i.getAttribute('data-srcset')||'';const c=chrome(i);add(s?big(s):(i.currentSrc||i.src),i.alt||i.title,i.naturalWidth,i.naturalHeight,'img'+c);for(const a of['data-src','data-lazy-src','data-original','data-large_image','data-full'])if(i.getAttribute(a))add(i.getAttribute(a),i.alt,0,0,'lazy'+c)}
 for(const a of document.querySelectorAll('a[href]'))if(/\.(jpe?g|png|webp|avif)(\?|$)/i.test(a.href))add(a.href,a.title||a.querySelector('img')?.alt,0,0,'link'+chrome(a));
 for(const e of document.querySelectorAll('*')){const b=getComputedStyle(e).backgroundImage;if(b&&b.includes('url(')){const m=b.match(/url\(["']?([^"')]+)/);if(m&&e.clientWidth>250&&e.clientHeight>150)add(m[1],e.getAttribute('aria-label')||e.title||'',0,0,'bg'+chrome(e))}
  for(const a of['data-bg','data-background','data-background-image','data-thumb','data-image'])if(e.getAttribute&&e.getAttribute(a)&&/\.(jpe?g|png|webp)/i.test(e.getAttribute(a)))add(e.getAttribute(a),'',0,0,'data'+chrome(e))}
 const js=[...document.scripts].filter(s=>!s.src).map(s=>s.textContent).join('\n').slice(0,3e6);let m,n=0;const rx=/https?:(?:\\?\/){2}[^"'\s<>]+?\.(?:jpe?g|png|webp)/gi;while((m=rx.exec(js))&&n<150){n++;add(m[0].replace(/\\\//g,'/'),'',0,0,'js')}
 return out};
(async()=>{const b=await chromium.launch();let n=0;const hosts=Object.keys(Q);console.log(hosts.length,'hosts',Object.values(Q).flat().length,'buildings');
 async function one(ctx,t){const r={campus:t.campus,id:t.id,url:t.url,pages:[],imgs:[],status:'ok'};const p=await ctx.newPage();p.on('dialog',d=>d.dismiss().catch(()=>{}));
  const visit=async u=>{const a=await p.goto(u,{waitUntil:'domcontentloaded',timeout:35000});const c=a?a.status():0;if([401,403,429,503].includes(c))throw Error('http '+c);await p.waitForTimeout(1500);
   if(BOT.test((await p.title())+' '+(await p.evaluate(()=>document.body?document.body.innerText.slice(0,400):''))))throw Error('bot check');if(c>=400)throw Error('gone '+c);
   await p.evaluate(async()=>{for(let y=0;y<Math.min(document.body.scrollHeight,14000);y+=900){scrollTo(0,y);await new Promise(r=>setTimeout(r,180))}});await p.waitForTimeout(1200);
   const L=await p.evaluate(grab);r.pages.push(p.url());for(const x of L)r.imgs.push({...x,page:p.url()})};
  try{await visit(t.url);r.title=await p.title();
   const base=new URL(p.url()),root=base.pathname.replace(/\/+$/,'').split('/').filter(Boolean);const single=root.length<=1&&!t.shared;
   let L=await p.evaluate(()=>[...document.querySelectorAll('a[href]')].map(a=>[a.href,(a.innerText||'').trim().slice(0,40)]));
   L=L.filter(([u,x])=>{try{const v=new URL(u);return host(u)===host(t.url)&&/galler|photo|image|amenit|tour|interior|virtual/i.test(v.pathname+' '+x)&&!/\.(jpe?g|png|pdf|webp)$/i.test(v.pathname)&&v.pathname!==base.pathname&&(!t.shared||v.pathname.startsWith(base.pathname.replace(/\/+$/,'')+'/'))}catch{return false}}).map(([u])=>u.split('#')[0]);
   const g=u=>/galler|photo/i.test(u)?0:1;L=[...new Set(L)].sort((a,b)=>g(a)-g(b)).slice(0,3);
   for(const u of L){await sleep(2500);try{await visit(u)}catch(e){if(/http|bot/.test(e.message))throw e}}
  }catch(e){r.status=e.message.slice(0,80)}await p.close();return r}
 async function worker(){while(hosts.length){const h=hosts.shift();const ctx=await b.newContext({viewport:{width:1400,height:1000}});for(const t of Q[h]){const r=await Promise.race([one(ctx,t),sleep(150000).then(()=>({campus:t.campus,id:t.id,url:t.url,pages:[],imgs:[],status:'timeout'}))]);fs.appendFileSync(OUT,JSON.stringify(r)+'\n');n++;if(n%20===0)console.log(n,'done');
   if(/http 4|http 5|bot/.test(r.status)){for(const s of Q[h].slice(Q[h].indexOf(t)+1))fs.appendFileSync(OUT,JSON.stringify({campus:s.campus,id:s.id,url:s.url,pages:[],imgs:[],status:'host stopped: '+r.status})+'\n');break}await sleep(2500)}await ctx.close().catch(()=>{})}}
 await Promise.all(Array.from({length:+process.argv[4]||7},worker));await b.close();console.log('finished',n)})()
