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
    if(!ok)return reply({error:'PDF・JPG・PNG・WebP・GIF・MP4のみアップロードできます。'},415);
    const r={url:URL.createObjectURL(f),type:pdf?'file':f.type==='video/mp4'?'video':'image'};
    if(pdf)try{r.text=await pdfText(await f.arrayBuffer())}catch(e){return reply({error:'PDFを読み込めませんでした。通信環境またはファイルをご確認ください。'},422)}
    return reply(r);
  }
  if(url==='/admin/extract')try{
    const u=o.body.startsWith('/')?base+o.body:o.body;return reply({text:await pdfText(await (await real(u)).arrayBuffer())});
  }catch(e){return reply({error:'このPDFからテキストを取得できません。'},422)}
  if(url==='/admin/preview')return reply({html:'<p>体験版ではプレビューをご利用いただけません。「サイトで確認」から現在の画面をご覧ください。</p>'});
  return real(url,o);
};
const bar=document.createElement('p');bar.className='demo-bar';bar.setAttribute('role','status');
const note=t=>{bar.textContent=t;bar.classList.remove('hit');void bar.offsetWidth;bar.classList.add('hit')};
bar.textContent='体験版です。自由に操作できますが、内容は保存されません。';document.querySelector('main').prepend(bar);
/* pictures typed as site paths need the preview folder in front */
const fix=r=>r.querySelectorAll&&[r,...r.querySelectorAll('img,a')].forEach(x=>{const k=x.tagName==='IMG'?'src':x.tagName==='A'?'href':'',v=k&&x.getAttribute(k);if(v&&/^\/static\//.test(v))x.setAttribute(k,base+v)});
new MutationObserver(m=>m.forEach(x=>x.addedNodes.forEach(fix))).observe(document.body,{childList:true,subtree:true});
document.addEventListener('submit',e=>{
  e.preventDefault();const q=e.target.querySelector('[name=q]');
  if(!q){e.stopImmediatePropagation();note('体験版のため保存されません。本番環境では、保存するとすぐサイトに反映されます。');scrollTo({top:0,behavior:'smooth'});return}
  document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q.value.trim().toLowerCase()));
},true);
document.addEventListener('click',e=>{const a=e.target.closest('a[href="#"]');if(a){e.preventDefault();note('体験版ではこのファイルを開けません。')}});
})();
