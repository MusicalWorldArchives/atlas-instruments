const calme=matchMedia('(prefers-reduced-motion: reduce)').matches;
const obs=new IntersectionObserver(l=>l.forEach(e=>{if(e.isIntersecting){e.target.classList.add('vu');obs.unobserve(e.target)}}),{threshold:.05});
document.querySelectorAll('.reveler').forEach(s=>obs.observe(s));
const b=document.querySelector('.zoom'),d=document.getElementById('loupe');
if(b){b.onclick=()=>{d.firstElementChild.src=b.firstElementChild.src;d.showModal()};d.onclick=()=>d.close();
 if(!calme){b.onpointermove=e=>{const r=b.getBoundingClientRect();b.style.transform=`perspective(900px) rotateY(${((e.clientX-r.left)/r.width-.5)*12}deg) rotateX(${(.5-(e.clientY-r.top)/r.height)*12}deg)`};b.onpointerleave=()=>b.style.transform=''}}
document.querySelectorAll('.carte img').forEach(i=>i.onerror=()=>i.replaceWith(Object.assign(document.createElement('span'),{className:'sansimg',textContent:'♪'})));
const barre=document.getElementById('avance');
if(barre){const maj=()=>barre.style.scale=`${scrollY/Math.max(1,document.body.scrollHeight-innerHeight)} 1`;addEventListener('scroll',maj,{passive:true});maj()}
addEventListener('keydown',e=>{if(d?.open)return;const a=document.querySelector(e.key==='ArrowLeft'?'.fleche.prec':e.key==='ArrowRight'?'.fleche.suiv':null);if(a)location.href=a.href});
