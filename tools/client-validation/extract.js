const { chromium } = require('playwright'); const fs=require('fs');
const pages=JSON.parse(process.argv[2]); const out={};
(async()=>{
 const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1280,height:900}});
 for(const u of pages){
  await p.goto('http://localhost:8888/'+u,{waitUntil:'networkidle'});
  out[u]=await p.evaluate(()=>{
   const txt=e=>e.innerText.replace(/\s+\n/g,'\n').trim();
   const desc=el=>{
     const items=[];
     el.querySelectorAll('h1,h2,h3,h4,p,li,a.wp-block-button__link,.wp-block-button__link,img,input,textarea,select,button,label,summary,figcaption,blockquote,dt,dd,th,td,time,.wp-block-post-title,.wp-block-post-date').forEach(n=>{
       const tag=n.tagName.toLowerCase();
       if(tag==='img') items.push({t:'img',src:n.getAttribute('src'),alt:n.getAttribute('alt')});
       else if(['input','textarea','select'].includes(tag)) items.push({t:'field',type:n.type,name:n.name,ph:n.placeholder,req:n.required});
       else { let s=n.innerText.trim(); if(!s && n.closest('details')) s=n.textContent.trim(); if(s) items.push({t:(n.classList.contains('wp-block-button__link')?'btn':tag),cls:n.className.slice(0,40),text:s,href:n.getAttribute('href')}); }
     });
     return items;
   };
   const main=document.querySelector('main');
   const secs=[];
   const ec=main.querySelector('.entry-content');
   [...main.children].forEach(k=>{
     if(k===ec || k.classList.contains('entry-content')){ [...k.children].forEach(c=>secs.push(c)); }
     else secs.push(k);
   });
   return {title:document.title, h1:(document.querySelector('h1')||{}).innerText, sections:secs.map((s,i)=>({i,cls:s.className.slice(0,100),tag:s.tagName,h:Math.round(s.getBoundingClientRect().height),items:desc(s)})),
     header:desc(document.querySelector('header')), footer:desc(document.querySelector('footer'))};
  });
 }
 fs.writeFileSync(process.argv[3],JSON.stringify(out,null,1));
 await b.close();
})();
