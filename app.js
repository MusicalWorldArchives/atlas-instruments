const $=id=>document.getElementById(id),sans=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const calme=matchMedia('(prefers-reduced-motion: reduce)').matches;
let tout=[],limite=48,globe,formes=[],survol,comptes,noms;
const el=(t,o={})=>Object.assign(document.createElement(t),o);
function montrer(){const c=$('pays').value,q=sans($('q').value);
 const l=tout.filter(f=>(!c||f.c.includes(c))&&(!$('son').checked||f.a)&&(!$('photo').checked||f.i)&&sans(`${f.n} ${f.r} ${f.t} ${f.p}`).includes(q)).sort((a,b)=>!!b.i-!!a.i);
 $('titre').textContent=(c?noms.get(c)+' : ':'')+`${l.length} instrument${l.length>1?'s':''}`;
 $('grille').replaceChildren(...l.slice(0,limite).map((f,k)=>{const a=el('a',{href:`instruments/${f.s}/index.html`,className:'carte'});a.style.animationDelay=`${(k%12)*60}ms`;
  a.append(f.i?el('img',{src:f.i,alt:'',loading:'lazy'}):el('span',{className:'sansimg',textContent:f.n[0]}),el('strong',{textContent:f.n}),el('small',{textContent:[f.p,f.r].filter(Boolean).join(', ')}));
  if(!calme){a.onpointermove=e=>{const r=a.getBoundingClientRect();a.style.transform=`perspective(700px) rotateY(${((e.clientX-r.left)/r.width-.5)*14}deg) rotateX(${(.5-(e.clientY-r.top)/r.height)*14}deg) scale(1.03)`};a.onpointerleave=()=>a.style.transform=''}
  return a}));
 if(!l.length)$('grille').textContent='Aucune fiche pour ces critères. Élargissez la recherche.';
 $('plus').hidden=l.length<=limite}
function peindre(){const c=$('pays').value;
 globe.polygonAltitude(d=>d===survol||d.id===c?.06:.008)
 .polygonCapColor(d=>d.id===c?'rgba(255,196,84,.85)':d===survol&&comptes.has(d.id)?'rgba(255,196,84,.65)':comptes.has(d.id)?'rgba(255,170,50,.28)':'rgba(0,0,0,0)')}
function choisir(id){$('pays').value=id;limite=48;montrer();if(!globe)return;peindre();
 const f=formes.find(d=>d.id===id);globe.controls().autoRotate=!id&&!calme;
 if(f){const[lng,lat]={'250':[2.5,46.5],'840':[-98,39]}[id]||d3.geoCentroid(f);globe.pointOfView({lat,lng,altitude:1.5},calme?0:1800)}}
async function monde(){
 const w=await d3.json('https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-110m.json');formes=topojson.feature(w,w.objects.countries).features;
 const img='https://cdn.jsdelivr.net/npm/three-globe@2.31.0/example/img/',boite=$('globe');
 globe=Globe()(boite).width(boite.clientWidth).height(boite.clientHeight).globeImageUrl(img+'earth-blue-marble.jpg').bumpImageUrl(img+'earth-topology.png').backgroundImageUrl(img+'night-sky.png')
  .atmosphereColor('#7db8ff').atmosphereAltitude(.22).polygonsData(formes).polygonSideColor(()=>'rgba(255,170,50,.15)').polygonStrokeColor(()=>'rgba(255,255,255,.3)').polygonsTransitionDuration(350)
  .polygonLabel(d=>comptes.has(d.id)?`<div class="bulle">${noms.get(d.id)} : ${comptes.get(d.id)}</div>`:'')
  .onPolygonHover(d=>{survol=d;boite.style.cursor=d&&comptes.has(d.id)?'pointer':'grab';peindre()})
  .onPolygonClick(d=>{if(comptes.has(d.id)){choisir(d.id);setTimeout(()=>$('catalogue').scrollIntoView({behavior:calme?'auto':'smooth'}),calme?0:1900)}});
 const c=globe.controls();c.autoRotate=!calme;c.autoRotateSpeed=.45;c.enableZoom=false;
 globe.pointOfView({lat:25,lng:10,altitude:2.1});peindre();
 addEventListener('resize',()=>globe.width(boite.clientWidth).height(boite.clientHeight))}
d3.json('index.json').then(async l=>{tout=l;const paires=l.flatMap(f=>f.c.map((c,k)=>[c,f.n2[k]]));comptes=d3.rollup(paires,v=>v.length,d=>d[0]);noms=new Map(paires);
 $('total').textContent=`${l.length} instruments, ${comptes.size-(comptes.has('000')?1:0)} pays. Faites tourner le globe et touchez un pays.`;
 $('pays').append(new Option('Tous les pays',''),...[...noms].sort((a,b)=>a[1].localeCompare(b[1],'fr')).map(([c,p])=>new Option(`${p} (${comptes.get(c)})`,c)));
 $('q').oninput=$('son').onchange=$('photo').onchange=()=>{limite=48;montrer()};$('pays').onchange=e=>choisir(e.target.value);$('plus').onclick=()=>{limite+=48;montrer()};
 montrer();
 try{await monde()}catch(e){$('total').textContent='Le globe 3D ne peut pas s’afficher sur cet appareil. Utilisez la liste des pays.'}
 const c=new URLSearchParams(location.search).get('pays');if(c)choisir(c)
}).catch(()=>$('titre').textContent='Chargement impossible. Rechargez la page.');
