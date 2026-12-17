// node netcap.js url [regex] : opens the page in the shared scrape Chrome (own tab, closed after), prints JSON/XHR responses
const pw=require(require('child_process').execSync('npm root -g').toString().trim()+'/playwright');
(async()=>{const b=await pw.chromium.connectOverCDP('http://127.0.0.1:9335');const p=await b.contexts()[0].newPage();const rx=process.argv[3]?new RegExp(process.argv[3]):/./;
p.on('response',async r=>{const t=r.request().resourceType(); if((t==='xhr'||t==='fetch')&&rx.test(r.url())){let s='';try{s=(await r.text())}catch(e){};console.log('XHR',r.request().method(),r.url().slice(0,300),r.status(),s.length,(r.request().postData()||'').slice(0,300),'=>',s.slice(0,600).replace(/\n/g,' '),'\n')}});
await p.goto(process.argv[2],{waitUntil:'networkidle',timeout:60000}).catch(e=>console.log(e.message.slice(0,200)));
await p.waitForTimeout(3000);const t=await p.innerText('body').catch(()=>'' );console.log('TEXT',p.url(),t.length,t.slice(0,+process.argv[4]||1800));await p.close();process.exit(0)})()
