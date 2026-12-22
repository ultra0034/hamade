/* Static preview of the admin (GitHub Pages): nothing is saved. PDF text is read in the browser with pdf.js. */
(()=>{
const base=document.currentScript.dataset.base,V='4.10.38',CDN='https://cdn.jsdelivr.net/npm/pdfjs-dist@'+V+'/',real=fetch.bind(window);
const reply=(o,status=200)=>new Response(JSON.stringify(o),{status,headers:{'Content-Type':'application/json'}});
async function pdfText(buf){
  const lib=await import(CDN+'legacy/build/pdf.min.mjs');lib.GlobalWorkerOptions.workerSrc=CDN+'legacy/build/pdf.worker.min.mjs';
  const doc=await lib.getDocument({data:buf,cMapUrl:CDN+'cmaps/',cMapPacked:true}).promise,pages=[];
  for(let n=1;n<=doc.numPages;n++){
    const {items}=await (await doc.getPage(n)).getTextContent(),rows=[''];
    for(const i of items){rows[rows.length-1]+=i.str;if(i.hasEOL)rows.push('')}
    const r=rows.map(x=>x.trim()),w=Math.max(...r.map(x=>x.length));let out='';
    for(const x of r)out+=x+(w>=20&&x.length>=w*.85&&!/[。．.：:」）]$/.test(x)?(/[\x00-\x7f]$/.test(x)?' ':''):'\n');
    pages.push(out.replace(/\n{3,}/g,'\n\n').trim());
  }
  return pages.filter(Boolean).join('\n\n');
}
window.fetch=async(url,o={})=>{
  if(url==='/admin/upload'){
    const f=o.body,pdf=f.type==='application/pdf',ok=pdf||/^image\/(jpeg|png|webp|gif)$/.test(f.type)||f.type==='video/mp4';
    if(!ok)return reply({error:'PDF, JPG, PNG, WebP, GIF, MP4만 올릴 수 있습니다.'},415);
    const r={url:URL.createObjectURL(f),type:pdf?'file':f.type==='video/mp4'?'video':'image'};
    if(pdf)try{r.text=await pdfText(await f.arrayBuffer())}catch(e){return reply({error:'PDF를 읽지 못했습니다. 인터넷 연결이나 파일을 확인하세요.'},422)}
    return reply(r);
  }
  if(url==='/admin/extract')try{
    const u=o.body.startsWith('/')?base+o.body:o.body;return reply({text:await pdfText(await (await real(u)).arrayBuffer())});
  }catch(e){return reply({error:'이 PDF에서는 텍스트를 가져올 수 없습니다.'},422)}
  if(url==='/admin/preview')return reply({html:'<p>체험판에서는 미리보기가 동작하지 않습니다. “사이트에서 보기”로 현재 화면을 확인하세요.</p>'});
  return real(url,o);
};
const bar=document.createElement('p');bar.className='demo-bar';bar.setAttribute('role','status');
const note=t=>{bar.textContent=t;bar.classList.remove('hit');void bar.offsetWidth;bar.classList.add('hit')};
bar.textContent='체험판입니다. 자유롭게 눌러보세요. 저장은 되지 않습니다.';document.querySelector('main').prepend(bar);
/* pictures typed as site paths need the preview folder in front */
const fix=r=>r.querySelectorAll&&[r,...r.querySelectorAll('img,a')].forEach(x=>{const k=x.tagName==='IMG'?'src':x.tagName==='A'?'href':'',v=k&&x.getAttribute(k);if(v&&/^\/static\//.test(v))x.setAttribute(k,base+v)});
new MutationObserver(m=>m.forEach(x=>x.addedNodes.forEach(fix))).observe(document.body,{childList:true,subtree:true});
document.addEventListener('submit',e=>{
  e.preventDefault();const q=e.target.querySelector('[name=q]');
  if(!q){e.stopImmediatePropagation();note('체험판이라 저장되지 않습니다. 실제 서버에서는 저장 즉시 사이트에 반영됩니다.');scrollTo({top:0,behavior:'smooth'});return}
  document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q.value.trim().toLowerCase()));
},true);
document.addEventListener('click',e=>{const a=e.target.closest('a[href="#"]');if(a){e.preventDefault();note('체험판에서는 한국어 화면만 볼 수 있습니다.')}});
})();
