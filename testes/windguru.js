// Usa a API verdadeira: só funciona num ambiente do Claude com a chave nos segredos de rede. Gasta 2 sítios do limite diário.
const {chromium}=require('playwright'),http=require('http'),fs=require('fs');(async()=>{const sv=http.createServer((q,r)=>{const f=__dirname+'/../'+(q.url=='/'?'index.html':q.url.slice(1).split('?')[0]);fs.existsSync(f)?r.end(fs.readFileSync(f)):(r.statusCode=404,r.end())}).listen(0);
const b=await chromium.launch(),p=await b.newPage({viewport:{width:390,height:844},timezoneId:'Europe/Lisbon'});p.on('pageerror',e=>console.log('ERR',e.message));const hosts={};p.on('response',r=>{const h=new URL(r.url()).host;if(!/localhost|fonts/.test(h))(hosts[h]??=[]).push(r.status())});
const txt=async t=>console.log(t,(await p.innerText('.cond')).replace(/\s+/g,' ').slice(0,85),'|',(await p.innerText('#src')).slice(0,170),'|',(await p.innerText('#b-when')));
await p.goto('http://localhost:'+sv.address().port+'/');await p.waitForTimeout(2500);await txt('sem chave:');console.log('pedidos externos',JSON.stringify(hosts));
await p.evaluate(()=>document.getElementById('wg').open=true);await p.fill('#wgkey','wg_teste000');await p.click('#wg-save');await p.waitForTimeout(6000);await txt('com chave, Costa da Caparica:');
await p.selectOption('#known','Fonte da Telha');await p.waitForTimeout(6000);await txt('com chave, Fonte da Telha:');console.log('pedidos externos',JSON.stringify(hosts));
console.log('largura',await p.evaluate(()=>document.documentElement.scrollWidth));await b.close();sv.close()})()
