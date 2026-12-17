// NYU off-campus directory (LEAD LIST ONLY: name, address, pin) read in the shared scrape Chrome, 3 s between pages; stops at any bot check
require('/Users/elijahwangchen/FML_rebuild/aggregator/shared_browser');
const { chromium } = require('playwright'); const fs=require('fs');
const hoods={nyu:'campus-New+York+University_ncn2ycn',downtown:'neighborhood-Manhattan|Downtown_3ddlq2e',midtown:'neighborhood-Manhattan|Midtown_xkqe1tq',brooklyn:'neighborhood-Brooklyn_4rzfc6h',hoboken:'neighborhood-New+Jersey|Hoboken_ce9vpwe',jc:'neighborhood-New+Jersey|Jersey+City_971s4e4'};
const only=process.argv[2].split(','), max=+process.argv[3];
(async()=>{const b=await chromium.launch(); const c=await b.newContext(); const p=await c.newPage();
 const dec=s=>s.replace(/&q;/g,'"').replace(/&s;/g,"'").replace(/&l;/g,'<').replace(/&g;/g,'>').replace(/&a;/g,'&');
 for(const k of only){ await p.goto('https://offcampushousing.nyu.edu/housing/'+hoods[k],{waitUntil:'domcontentloaded',timeout:60000}); await p.waitForTimeout(5000);
  let tot=max; for(let n=1;n<=Math.min(tot,max);n++){
   const r=await p.evaluate(async u=>{const x=await fetch(u);return [x.status,await x.text()]},'/housing/'+hoods[k]+(n>1?'/page-'+n:''));
   if(r[0]!==200||/captcha|access denied|just a moment/i.test(r[1].slice(0,4000))){console.log('STOP',k,n,r[0],r[1].slice(0,200));break}
   const m=r[1].match(/<script id="ocp-state"[^>]*>([\s\S]*?)<\/script>/); if(!m){console.log('nostate',k,n,r[1].length);break}
   const t=dec(m[1]); const rows=[]; const rx=/"geography":\{"streetAddress":"([^"]*)","cityName":"([^"]*)","stateCode":"([^"]*)","zipCode":"([^"]*)","latitude":([-\d.]+),"longitude":([-\d.]+)/g; let q; while((q=rx.exec(t))){const rest=t.slice(q.index,q.index+40000); const e=rest.slice(50).search(/"geography":\{"streetAddress"/); const seg=e>0?rest.slice(0,e+50):rest; const nm=seg.match(/"(?:propertyName|listingName|name|title)":"(?!New York University)([^"]*)"/); rows.push([nm&&nm[1],q[1],q[2],q[4],+q[5],+q[6],/"isSublet":true/.test(seg),(seg.match(/"unitCount":(\d+)/)||[])[1]||null])} fs.appendFileSync('cache/ocp_rows.jsonl',rows.map(x=>JSON.stringify([k,n,...x])).join('\n')+'\n'); if(n===1)fs.writeFileSync('cache/ocp_sample.txt',t.slice(t.indexOf('placards'),t.indexOf('placards')+20000));
   const tp=t.match(/totalPages\\?"\s*:\s*(\d+)/); if(tp)tot=+tp[1]; console.log(k,n,tot,t.length); await p.waitForTimeout(3000);
  }} await b.close()})();
