const { chromium } = require('playwright'); const fs=require('fs');
const OUT=process.argv[2]; const PAD=24;
// spec: id, page, secs (indices or [a,b] range), optional custom
const SPECS=[
 ['ACC-01','',[0]],['ACC-02','',[1]],['ACC-03','',[2]],['ACC-04','',[3]],['ACC-05','',[4]],['ACC-06','',[5]],['ACC-07','',[6]],['ACC-08','',[7]],
 ['YOG-01','le-yoga/',[0]],['YOG-02','le-yoga/',[1]],['YOG-03','le-yoga/',[2]],['YOG-04','le-yoga/',[3]],['YOG-05','le-yoga/',[4],'faq'],['YOG-06','le-yoga/',[5]],
 ['COU-01','les-cours/',[0]],['COU-02','les-cours/',[1]],['COU-03','les-cours/',[2]],['COU-04','les-cours/',[3]],
 ['ASS-01','association/',[0]],['ASS-02','association/',[1]],['ASS-03','association/',[2]],['ASS-04','association/',[3]],['ASS-05','association/',[4]],['ASS-06','association/',[5]],
 ['EVT-01','evenements/',[0]],['EVT-02','evenements/',[1]],
 ['INF-01','infos-pratiques/',[0]],['INF-02','infos-pratiques/',[1]],['INF-03','infos-pratiques/',[2]],['INF-04','infos-pratiques/',[3],'faq'],['INF-05','infos-pratiques/',[4]],
 ['CON-01','contact/',[0]],['CON-02','contact/',[1]],['CON-03','contact/',[2]],
 ['LEG-01','mentions-legales/',[0,1]],['LEG-02','mentions-legales/',[2,4]],['LEG-03','mentions-legales/',[5,6]],['LEG-04','mentions-legales/',[7,9]],['LEG-05','mentions-legales/',[10,11]],
 ['CNF-01','politique-de-confidentialite/',[0,1]],['CNF-02','politique-de-confidentialite/',[2,3]],['CNF-03','politique-de-confidentialite/',[4,5]],['CNF-04','politique-de-confidentialite/',[6,7]],['CNF-05','politique-de-confidentialite/',[8,9]],['CNF-06','politique-de-confidentialite/',[10,11]],['CNF-07','politique-de-confidentialite/',[12,13]],['CNF-08','politique-de-confidentialite/',[14,15]],
 ['FIC-01','cours/yoga-pour-tous/',[0]],['FIC-02','cours/yoga-pour-tous/',[1]],['FIC-03','cours/yoga-pour-tous/',[2]],
 ['EVE-PAGE','stage-respirer-sancrer/',[0]],['ACT-PAGE','bienvenue-nouveau-site/',[0]],
];
const PAGES=['','le-yoga/','les-cours/','association/','evenements/','infos-pratiques/','contact/','mentions-legales/','politique-de-confidentialite/','cours/yoga-pour-tous/','cours/yoga-doux/','cours/yoga-debutants/','cours/respiration-relaxation/','cours/yoga-pratique-reguliere/','stage-respirer-sancrer/','bienvenue-nouveau-site/'];
const MAPIDS={ '':['ACC-01','ACC-02','ACC-03','ACC-04','ACC-05','ACC-06','ACC-07','ACC-08'],'le-yoga/':['YOG-01','YOG-02','YOG-03','YOG-04','YOG-05','YOG-06'],'les-cours/':['COU-01','COU-02','COU-03','COU-04'],'association/':['ASS-01','ASS-02','ASS-03','ASS-04','ASS-05','ASS-06'],'evenements/':['EVT-01','EVT-02'],'infos-pratiques/':['INF-01','INF-02','INF-03','INF-04','INF-05'],'contact/':['CON-01','CON-02','CON-03'] };
(async()=>{
 const b=await chromium.launch();
 const ctx=await b.newContext({viewport:{width:1280,height:900},deviceScaleFactor:1.5});
 const p=await ctx.newPage();
 const byPage={}; SPECS.forEach(s=>(byPage[s[1]]=byPage[s[1]]||[]).push(s));
 for(const [url,specs] of Object.entries(byPage)){
  await p.goto('http://localhost:8888/'+url,{waitUntil:'networkidle'});
  await p.addStyleTag({content:'html{scroll-behavior:auto!important}'});
  // open FAQ details so answers are visible in screenshots
  await p.evaluate(()=>document.querySelectorAll('details').forEach(d=>d.open=true));
  for(const [id,,secs] of specs){
    const box=await p.evaluate(([a,b2])=>{
      const main=document.querySelector('main'); const list=[]; const ec=main.querySelector('.entry-content');
      [...main.children].forEach(k=>{ if(k===ec){[...k.children].forEach(c=>list.push(c))} else list.push(k)});
      const first=list[a], last=list[b2===undefined?a:b2];
      const r1=first.getBoundingClientRect(), r2=last.getBoundingClientRect();
      return {y:r1.top+scrollY, h:(r2.bottom+scrollY)-(r1.top+scrollY)};
    },[secs[0],secs[1]]);
    const full=secs.length===2; // range => crop to content width, no padding top issues
    const y=Math.max(0,box.y-(full?12:PAD)), h=box.h+(full?24:PAD*2);
    await p.screenshot({path:`${OUT}/${id}.jpg`,type:'jpeg',quality:86,fullPage:true,clip:{x:0,y,width:1280,height:h}});
  }
 }
 // page maps with overlays
 for(const [url,ids] of Object.entries(MAPIDS)){
  await p.goto('http://localhost:8888/'+url,{waitUntil:'networkidle'});
  await p.evaluate(()=>document.querySelectorAll('details').forEach(d=>d.open=true));
  const key=url===''?'ACC':ids[0].slice(0,3);
  await p.evaluate((ids)=>{
    const main=document.querySelector('main'); const list=[]; const ec=main.querySelector('.entry-content');
    [...main.children].forEach(k=>{ if(k===ec){[...k.children].forEach(c=>list.push(c))} else list.push(k)});
    ids.forEach((id,i)=>{const r=list[i].getBoundingClientRect(); const d=document.createElement('div'); d.textContent=id;
      d.style.cssText=`position:absolute;left:12px;top:${r.top+scrollY+10}px;background:#A65A36;color:#fff;font:700 22px Figtree,Arial;padding:6px 14px;border-radius:6px;z-index:99999;box-shadow:0 2px 6px rgba(0,0,0,.3)`;
      document.body.appendChild(d); list[i].style.outline='3px dashed #A65A36'; list[i].style.outlineOffset='-3px';});
  },ids);
  await p.screenshot({path:`${OUT}/MAP-${key}.jpg`,type:'jpeg',quality:70,fullPage:true});
 }
 // header / footer / banner / 404
 await p.goto('http://localhost:8888/',{waitUntil:'networkidle'});
 const el=async(sel,name,pad=0)=>{const bx=await p.evaluate((s)=>{const e=document.querySelector(s);const r=e.getBoundingClientRect();return {y:r.top+scrollY,h:r.height}},sel);await p.screenshot({path:`${OUT}/${name}.jpg`,type:'jpeg',quality:88,fullPage:true,clip:{x:0,y:bx.y,width:1280,height:bx.h}})};
 await el('header','HDR-01'); 
 const top=await p.evaluate(()=>{const e=document.querySelector('header');const prev=e.previousElementSibling;return prev?{h:prev.getBoundingClientRect().height,t:prev.className}:null});console.log('prev of header',top);
 await el('footer','FTR-ALL');
 const fb=await p.evaluate(()=>{const f=document.querySelector('footer');const cols=[...f.querySelectorAll(':scope .wp-block-column')].map(c=>{const r=c.getBoundingClientRect();return {x:r.left,y:r.top+scrollY,w:r.width,h:r.height}});const bt=f.querySelector('.yev-footer-bottom').getBoundingClientRect();return {cols,bt:{y:bt.top+scrollY,h:bt.height}}});
 ['FTR-01','FTR-02','FTR-03'].forEach(()=>{});
 for(let i=0;i<3;i++){const c=fb.cols[i];await p.screenshot({path:`${OUT}/FTR-0${i+1}.jpg`,type:'jpeg',quality:88,fullPage:true,clip:{x:Math.max(0,c.x-40),y:c.y-40,width:Math.min(1280-Math.max(0,c.x-40),c.w+80),height:c.h+60}})}
 await p.screenshot({path:`${OUT}/FTR-04.jpg`,type:'jpeg',quality:88,fullPage:true,clip:{x:0,y:fb.bt.y-20,width:1280,height:fb.bt.h+60}});
 const bn=await p.evaluate(()=>{const e=[...document.body.children].find(c=>/Site en préparation/.test(c.innerText||''));const r=e.getBoundingClientRect();return {y:r.top+scrollY,h:r.height,tag:e.tagName+'.'+e.className}});console.log('banner',bn);
 await p.screenshot({path:`${OUT}/GEN-06.jpg`,type:'jpeg',quality:88,clip:{x:0,y:0,width:1280,height:bn.h+130}});
 await p.goto('http://localhost:8888/cette-page-nexiste-pas/',{waitUntil:'networkidle'});
 await p.screenshot({path:`${OUT}/GEN-05.jpg`,type:'jpeg',quality:86,fullPage:true});
 await b.close();
})();
