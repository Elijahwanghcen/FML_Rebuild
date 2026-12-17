// opens University Group property pages (own tab, closed after), clicks "Property Features" and prints the list the page shows
const pw=require(require('child_process').execSync('npm root -g').toString().trim()+'/playwright');
(async()=>{const b=await pw.chromium.connectOverCDP('http://127.0.0.1:9335');const p=await b.contexts()[0].newPage();
for(const s of process.argv.slice(2)){await p.goto('https://ugroupcu.com/property-details/'+s,{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
const before=await p.innerText('body').catch(()=>'' );await p.getByText('Property Features').locator('visible=true').first().click({timeout:8000}).catch(e=>console.log('click',e.message.slice(0,100)));await p.waitForTimeout(1500);
const t=await p.innerText('body').catch(()=>'' );const i=t.lastIndexOf('Property Features');const L=t.split('✕').slice(1).filter(x=>x.trim().startsWith('Property Features'));console.log(JSON.stringify({s,feat:(L[0]||'').split('\n').map(x=>x.trim()).filter(Boolean).slice(0,32)}));await p.waitForTimeout(2500)}
await p.close();process.exit(0)})()
