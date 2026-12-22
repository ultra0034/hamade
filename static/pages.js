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

/* looping diagrams: inline them so they can pause off screen, on click, and for reduced motion */
{
  const still=matchMedia('(prefers-reduced-motion:reduce)').matches,ja=document.documentElement.lang==='ja';
  const io=new IntersectionObserver(es=>es.forEach(async({target:t,isIntersecting:on})=>{
    if(t.tagName==='IMG'){
      if(!on)return;io.unobserve(t);
      const r=await fetch(t.src).catch(()=>0);if(!r||!r.ok)return;
      const svg=new DOMParser().parseFromString(await r.text(),'image/svg+xml').documentElement;if(svg.tagName!=='svg')return;
      const b=document.createElement('button');b.type='button';b.className='anim';b.append(document.importNode(svg,true));t.replaceWith(b);
      const s=b.firstChild,play=v=>{b.dataset.on=v?1:'';v?s.unpauseAnimations():s.pauseAnimations();b.setAttribute('aria-label',(t.alt||svg.getAttribute('aria-label')||'')+(ja?(v?'（停止する）':'（再生する）'):(v?' (pause)':' (play)')))};
      b.onclick=()=>{b.hold=!!b.dataset.on;play(!b.dataset.on)};b.play=play;b.hold=still;if(still)s.setCurrentTime(1.2);play(!still);io.observe(b);
    }else if(!t.hold)t.play(on);
  }),{rootMargin:'120px'});
  document.querySelectorAll('img[src*="/static/anim/"]').forEach(i=>io.observe(i));
}
