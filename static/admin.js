(()=>{
const csrf=document.documentElement.dataset.csrf;
const $$=(s,r=document)=>[...r.querySelectorAll(s)];
let busy=0,dirty=false;
async function api(url,body,headers={}){
  const r=await fetch(url,{method:'POST',body,headers:{'X-CSRF':csrf,...headers}});
  const j=await r.json().catch(()=>({error:'サーバーエラーが発生しました。'}));
  if(!r.ok)throw Error(j.error);return j;
}
async function upload(file){busy++;try{return await api('/admin/upload',file,{'X-Filename':encodeURIComponent(file.name)})}finally{busy--}}
const warn=(el,e)=>{el.textContent=e.message;el.classList.add('warn')};

/* PDF text: filled right after upload, always editable */
function putText(source,text){
  const note=document.querySelector(`.pdf-note[data-source="${source}"]`);if(!note)return;
  const ta=note.parentElement.querySelector('textarea');
  if(!text){note.classList.add('warn');note.textContent='このPDFから文字を取得できませんでした。スキャン画像の可能性があります。必要に応じて入力してください。';return}
  if(ta.value.trim()&&ta.value.trim()!==text.trim()&&!confirm('既存のテキストを新しいPDFの内容に置き換えますか？'))return;
  ta.value=text;note.classList.remove('warn');note.textContent='PDFからテキストを取得しました。内容をご確認ください。';
}
$$('[data-extract]').forEach(b=>b.onclick=async()=>{
  const u=document.getElementById('f-'+b.dataset.extract).value,note=b.parentElement.querySelector('.pdf-note');
  if(!u)return warn(note,Error('先にPDFを選択してください。'));
  b.disabled=true;try{putText(b.dataset.extract,(await api('/admin/extract',u)).text)}catch(e){warn(note,e)}b.disabled=false;
});
$$('.up').forEach(up=>{
  const inp=up.querySelector('input[type=text]'),drop=up.querySelector('.drop'),fi=drop.querySelector('input'),pv=up.querySelector('.pv');
  const show=()=>{pv.replaceChildren();if(!inp.value)return;
    if(up.dataset.type==='image'){const i=new Image;i.src=inp.value;i.alt='';pv.append(i)}
    else{const a=document.createElement('a');a.href=inp.value;a.target='_blank';a.textContent='現在のファイルを開く ↗';pv.append(a)}};
  const go=async f=>{if(!f)return;const p=document.createElement('p');p.className='hint';p.setAttribute('role','status');p.textContent='アップロード中…';pv.replaceChildren(p);
    try{const r=await upload(f);if(r.type!==up.dataset.type)throw Error('この欄に対応していないファイル形式です。');
      inp.value=r.url;dirty=true;show();
      if(r.type==='file'){putText(inp.name,r.text);const ti=document.getElementById('f-title');if(ti&&!ti.value)ti.value=f.name.replace(/\.pdf$/i,'').normalize('NFC')}
    }catch(e){p.className='err';p.textContent=e.message}fi.value=''};
  fi.onchange=()=>go(fi.files[0]);inp.onchange=show;show();
  drop.ondragover=e=>{e.preventDefault();drop.classList.add('over')};drop.ondragleave=()=>drop.classList.remove('over');
  drop.ondrop=e=>{e.preventDefault();drop.classList.remove('over');go(e.dataTransfer.files[0])};
});
const pick=(accept,multi)=>new Promise(r=>{const i=document.createElement('input');i.type='file';i.accept=accept;i.multiple=multi;i.onchange=()=>r([...i.files]);i.click()});
const IMG='image/jpeg,image/png,image/webp,image/gif';
const button=(t,f)=>{const b=document.createElement('button');b.type='button';b.textContent=t;b.onclick=()=>Promise.resolve(f()).catch(e=>alert(e.message));return b};
$$('[data-images]').forEach(ta=>{const tb=document.createElement('div');tb.className='tb';ta.before(tb);
  tb.append(button('画像を追加',async()=>{for(const f of await pick(IMG,true))ta.value=(ta.value.trim()+'\n'+(await upload(f)).url).trim();dirty=true}))});
$$('[data-md]').forEach(ta=>{
  const tb=document.createElement('div'),pv=document.createElement('div');tb.className='tb';pv.className='preview';pv.hidden=true;ta.before(tb);ta.after(pv);
  const ins=(a,b='',ph='')=>{const s=ta.selectionStart,x=ta.value.slice(s,ta.selectionEnd)||ph;ta.setRangeText(a+x+b,s,ta.selectionEnd,'end');ta.focus();dirty=true};
  const nl=()=>ta.selectionStart&&ta.value[ta.selectionStart-1]!=='\n'?'\n':'';
  tb.append(button('見出し',()=>ins(nl()+'## ','\n','見出し')),button('小見出し',()=>ins(nl()+'### ','\n','小見出し')),
    button('太字',()=>ins('**','**','文字')),button('リスト',()=>ins(nl()+'- ','\n','項目')),
    button('カード',()=>ins(nl()+':::cards\n### ','\n説明を入力\n### カード2\n説明\n:::\n','カード1')),
    button('数字',()=>ins(nl()+':::stats\n','\n:::\n','創業 | 1963年')),
    button('表',()=>ins(nl()+'| 項目 | 内容 |\n| --- | --- |\n| ',' | |\n','A')),button('写真＋文',async()=>{for(const f of await pick(IMG))ins(nl()+':::split\n![]('+(await upload(f)).url+')\n\n','\n:::\n','文章を入力')}),button('リンク',()=>ins('[','](https://)','リンク')),
    button('画像',async()=>{for(const f of await pick(IMG,true))ins(nl()+'!['+f.name.replace(/\.\w+$|[\[\]]/g,'')+']('+(await upload(f)).url+')\n')}),
    button('プレビュー',async()=>{if(pv.hidden)pv.innerHTML=(await api('/admin/preview',ta.value)).html;pv.hidden=!pv.hidden}));
});
document.addEventListener('input',()=>dirty=true);
document.addEventListener('click',e=>{const b=e.target.closest('[data-confirm]');if(b&&!confirm(b.dataset.confirm))e.preventDefault()});
document.addEventListener('submit',e=>{if(busy){e.preventDefault();alert('アップロード中です。完了後に保存してください。')}else dirty=false});
addEventListener('beforeunload',e=>{if(dirty&&document.querySelector('.ed'))e.preventDefault()});
})();
