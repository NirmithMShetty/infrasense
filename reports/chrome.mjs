// Drives a local Chrome or Edge without extra packages: takes screenshots and prints HTML to PDF.
// node chrome.mjs jobs.json     (needs Node 22 or later)
import {spawn} from "node:child_process";
import {existsSync,mkdtempSync,readFileSync,rmSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
const exe=[process.env.CHROME,"C:/Program Files/Google/Chrome/Application/chrome.exe","C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe","/usr/bin/google-chrome","/usr/bin/chromium","/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"].find(p=>p&&existsSync(p));
if(!exe)throw Error("Chrome or Edge not found; set CHROME to its path");
const wait=ms=>new Promise(r=>setTimeout(r,ms)),dir=mkdtempSync(join(tmpdir(),"infrasense-"));
const proc=spawn(exe,["--headless=new","--remote-debugging-port=0",`--user-data-dir=${dir}`,"--no-first-run","--hide-scrollbars","about:blank"],{stdio:"ignore"});
try{
  const f=join(dir,"DevToolsActivePort");for(let i=0;i<100&&!existsSync(f);i++)await wait(100);await wait(200);
  const port=readFileSync(f,"utf8").split("\n")[0],tab=(await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t=>t.type==="page");
  const ws=new WebSocket(tab.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let n=0;const open=new Map(),events=new Map();
  ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id){const p=open.get(m.id);open.delete(m.id);m.error?p[1](Error(m.error.message)):p[0](m.result)}else events.get(m.method)?.()};
  const send=(method,params={})=>new Promise((a,b)=>{open.set(++n,[a,b]);ws.send(JSON.stringify({id:n,method,params}))});
  const js=async x=>{const r=await send("Runtime.evaluate",{expression:`(async()=>{${x}})()`,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value};
  await send("Page.enable");await send("Emulation.setEmulatedMedia",{features:[{name:"prefers-color-scheme",value:"light"}]});
  for(const j of JSON.parse(readFileSync(process.argv[2],"utf8"))){
    await send("Emulation.setDeviceMetricsOverride",{width:j.width||1240,height:j.height||900,deviceScaleFactor:1,mobile:false});
    const loaded=new Promise(r=>events.set("Page.loadEventFired",r));await send("Page.navigate",{url:j.url});await loaded;
    await js("await document.fonts.ready");
    for(const s of j.steps||[]){
      if(s.js){const v=await js(s.js);if(s.save)writeFileSync(s.save,JSON.stringify(v))}
      if(s.shot){const clip=await js(`const a=document.querySelector(${JSON.stringify(s.sel)}).getBoundingClientRect();return {x:a.x+scrollX,y:a.y+scrollY,width:a.width,height:Math.min(a.height,${s.max||9999}),scale:2}`);
        writeFileSync(s.shot,Buffer.from((await send("Page.captureScreenshot",{format:"jpeg",quality:88,captureBeyondViewport:true,clip})).data,"base64"))}}
    if(j.pdf){const r=await send("Page.printToPDF",{preferCSSPageSize:true,printBackground:true,displayHeaderFooter:!!j.footer,headerTemplate:"<span></span>",footerTemplate:j.footer||"<span></span>"});writeFileSync(j.pdf,Buffer.from(r.data,"base64"))}}
  ws.close()
}finally{proc.kill();await wait(500);try{rmSync(dir,{recursive:true,force:true,maxRetries:5})}catch{}}
