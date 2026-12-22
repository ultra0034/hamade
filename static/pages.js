(()=>{
const b=document.getElementById('menuBtn'),m=document.getElementById('mobNav');
const set=o=>{m.hidden=!o;b.setAttribute('aria-expanded',o);document.body.style.overflow=o?'hidden':''};
b.onclick=()=>set(m.hidden);
addEventListener('keydown',e=>{if(e.key==='Escape'&&!m.hidden){set(false);b.focus()}});
matchMedia('(min-width:1025px)').addEventListener('change',e=>e.matches&&set(false));
const g=document.getElementById('gallery');
g&&g.querySelectorAll('.thumbs button').forEach(t=>t.onclick=()=>{
  const i=g.querySelector('.pd-main img');i.src=t.dataset.src;i.alt=t.querySelector('img').alt;
  g.querySelectorAll('.thumbs button').forEach(x=>x.toggleAttribute('aria-current',x===t));
});
})();
