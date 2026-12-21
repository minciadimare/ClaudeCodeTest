// Render an Atlas Desk map with the real app (headless), using a mocked artifact db/assets.
// usage: node tools/atlas_render.js MAPDIR OUTPREFIX   (MAPDIR holds land.png, paint.png, vec.json)
// Writes OUTPREFIX-preview.jpg (the app's own full-map preview) and OUTPREFIX-screen.png.
const {chromium}=require('playwright');const fs=require('fs');
const D=process.argv[2], OUTP=process.argv[3];
const blobs={'L1':fs.readFileSync(D+'/land.png'),'P1':fs.readFileSync(D+'/paint.png'),'V1':fs.readFileSync(D+'/vec.json')};
const doc={id:'mrender',name:'Veyland (render)',savedAt:Date.now(),w:2800,h:1800,scale:{v:100,u:'km'},wrap:false,link:null,thumb:'',by:'agent',land:'L1',paint:'P1',vec:'V1',preview:null,previewAt:0,landHash:'',paintHash:'',vecHash:''};
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1600,height:1000}});const errs=[];
p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(/error/.test(m.type()))errs.push(m.text())});
await p.exposeFunction('putBlob',(id,b64)=>{blobs[id]=Buffer.from(b64,'base64');});
await p.route('**/_blob/*',async r=>{const id=r.request().url().split('/').pop();const d=blobs[id];if(!d)return r.fulfill({status:404});r.fulfill({body:d});});
await p.route('https://fonts.googleapis.com/**',r=>r.continue());
await p.addInitScript(d=>{const store={'maps/mrender':d},subs=[];window.__store=store;window.__ups=[];
 const snapOf=(path)=>({id:path.split('/')[1],exists:!!store[path],data:()=>store[path],metadata:{fromCache:false}});
 const db={collection:c=>({onSnapshot:(cb)=>{subs.push(cb);setTimeout(()=>{const docs=Object.keys(store).filter(k=>k.startsWith(c+'/')).map(snapOf);cb({docs,metadata:{fromCache:false},docChanges:()=>docs.map(x=>({type:'added',doc:x}))})},50);return()=>{}}}),
  doc:path=>({get:async()=>snapOf(path),set:async v=>{store[path]=JSON.parse(JSON.stringify(v))},update:async v=>{store[path]={...store[path],...v}},delete:async()=>{delete store[path]}})};
 let n=0;const assets={upload:async blob=>{const id='up'+(++n);const buf=new Uint8Array(await blob.arrayBuffer());let s='';for(let i=0;i<buf.length;i+=32768)s+=String.fromCharCode(...buf.subarray(i,i+32768));await window.putBlob(id,btoa(s));window.__ups.push([id,blob.type,buf.length]);return {id,url:'/_blob/'+id}},delete:async id=>{}};
 window.claude={use:async n=>n==='db'?db:n==='assets'?assets:null};},doc);
const srv=require('http').createServer((q,s)=>{s.end(fs.readFileSync(__dirname+'/../atlas-desk/index.html'))}).listen(8766);
await p.goto('http://localhost:8766/');
let prev=null;for(let i=0;i<60&&!prev;i++){await p.waitForTimeout(2000);const st=await p.evaluate(()=>window.__store['maps/mrender']);if(st&&st.preview)prev=st.preview;}
console.log('uploads',JSON.stringify(await p.evaluate(()=>window.__ups)),'preview',prev);
if(prev&&blobs[prev])fs.writeFileSync(OUTP+'-preview.jpg',blobs[prev]);
await p.screenshot({path:OUTP+'-screen.png'});
console.log('errors',errs.slice(0,8));await b.close();srv.close();})();
