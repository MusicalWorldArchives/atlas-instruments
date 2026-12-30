const $=id=>document.getElementById(id),sans=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const calme=matchMedia('(prefers-reduced-motion: reduce)').matches,duree=ms=>calme?0:ms;
const el=(t,o={},...enfants)=>{const e=Object.assign(document.createElement(t),o);e.append(...enfants);return e};
const CDN='https://cdn.jsdelivr.net/npm/',IMG=CDN+'three-globe@2.31.0/example/img/';
const FAMILLES={'Cordes':/corde|luth|cithare|harpe|lyre|vièle|string|lute|zither|harp|fiddle|chordophone/i,'Vents':/vent|flûte|cornemuse|cor\b|cors|trompe|anche|hautbois|flute|bagpipe|horn|trumpet|reed|oboe|pipe|clarinet|bois|cuivre|aérophone/i,
 'Percussions':/percussion|tambour|idiophone|membranophone|drum|cloche|gong|rattle|bell|hochet|lamellophone|guimbarde/i,'Claviers':/clavier|keyboard|orgue|organ|piano|clavi/i};
let apercus=new Map(),basculer,tout=[],limite=48,globe,formes=[],points=[],survol,choisi='',comptes,noms,precedent,resultats=[],nuit=false,tourne=!calme;

function image(f){if(!f.i)return el('span',{className:'sansimg',textContent:f.n[0]});
 const i=el('img',{src:f.i,alt:'',loading:'lazy'});
 i.onerror=()=>{if(f.g&&i.src!==f.g)i.src=f.g;else i.replaceWith(el('span',{className:'sansimg',textContent:f.n[0]}))};return i}
function carte(f,k){const a=el('a',{href:`instruments/${f.s}/index.html`,className:'carte'},image(f),el('strong',{textContent:f.n}),el('small',{textContent:[f.n2.join(', '),f.r].filter(Boolean).join(' · ')}));
 a.style.setProperty('--d',`${(k%16)*45}ms`);
 if(!calme){a.onpointermove=e=>{const r=a.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height;a.style.transform=`perspective(700px) rotateY(${(x-.5)*16}deg) rotateX(${(.5-y)*16}deg) scale(1.04)`;a.style.setProperty('--x',x*100+'%');a.style.setProperty('--y',y*100+'%')};a.onpointerleave=()=>a.style.transform=''}
 return a}
const photosDabord=(a,b)=>!!b.i-!!a.i||a.n.localeCompare(b.n,'fr');

/* Catalogue */
function montrer(){const c=$('pays').value,fam=FAMILLES[$('famille').value],q=sans($('q').value.trim());
 const l=resultats=tout.filter(f=>(!c||f.c.includes(c))&&(!fam||fam.test(f.t))&&(!$('son').checked||f.a)&&(!$('photo').checked||f.i)&&(!q||f.cherche.includes(q))).sort($('tri').value==='az'?(a,b)=>a.n.localeCompare(b.n,'fr'):$('tri').value==='za'?(a,b)=>b.n.localeCompare(a.n,'fr'):photosDabord);
 $('titre').textContent=`${l.length} instrument${l.length>1?'s':''}${c?' : '+noms.get(c):''}`;
 $('grille').replaceChildren(...l.slice(0,limite).map(carte));
 if(!l.length)$('grille').textContent='Aucune fiche pour ces critères. Essayez d’effacer les filtres.';
 $('plus').hidden=l.length<=limite}
function vue(cat){$('catalogue').hidden=!cat;$('scene').hidden=cat;document.body.classList.toggle('mode-catalogue',cat);
 $('vueCatalogue').ariaPressed=cat;$('vueGlobe').ariaPressed=!cat;curseur();
 const v=$(cat?'catalogue':'scene');v.classList.remove('arrive');void v.offsetWidth;v.classList.add('arrive');
 history.replaceState(null,'',cat?'#catalogue':choisi?'?pays='+choisi:location.pathname);
 if(cat){montrer();globe?.pauseAnimation()}else if(globe){globe.resumeAnimation();taille()}}

/* Globe */
const couleur=d=>d.id===choisi?'rgba(255,196,84,.75)':d===survol&&comptes.has(d.id)?'rgba(120,220,255,.6)':comptes.has(d.id)?`rgba(255,160,60,${.08+Math.min(.34,Math.log10(comptes.get(d.id)+1)/6)})`:'rgba(0,0,0,0)';
function peindre(){globe?.polygonAltitude(d=>d.id===choisi?.07:d===survol?.04:.006).polygonCapColor(couleur)}
function centre(id){const fixe={'250':[2.5,46.5],'840':[-98,39],'643':[60,58],'528':[5.3,52.2],'554':[173,-41]}[id];if(fixe)return fixe;
 const p=points.find(p=>p.id===id);return p&&[p.lng,p.lat]}
let decalage=[0,0],anim;
function placerPanneau(){if(!globe)return;const b=$('globe'),w=b.clientWidth,h=b.clientHeight;
 const but=!choisi?(innerWidth>800?[-w*.17,0]:[0,h*.14]):innerWidth>800?[210,0]:[0,h*.24],de=decalage,t0=performance.now();cancelAnimationFrame(anim);
 const pas=t=>{const x=calme?1:Math.min(1,(t-t0)/700),k=1-(1-x)**3;decalage=[0,1].map(i=>de[i]+(but[i]-de[i])*k);
  globe.camera().setViewOffset(w,h,decalage[0],decalage[1],w,h);if(x<1)anim=requestAnimationFrame(pas)};pas(t0)}
function choisir(id){
 if(!comptes.has(id))return;choisi=id;vue(false);$('pays').value=id;
 const l=tout.filter(f=>f.c.includes(id)).sort(photosDabord);
 $('ptitre').textContent=noms.get(id);$('pnombre').textContent=`${l.length} instrument${l.length>1?'s':''}`;
 $('pliste').replaceChildren(...l.slice(0,40).map(carte));$('pliste').scrollTop=0;
 $('ptout').textContent=l.length>40?`Voir les ${l.length} dans le catalogue`:'Voir dans le catalogue';
 const p=$('panneau');p.classList.remove('ouvert');void p.offsetWidth;p.classList.add('ouvert');$('intro').classList.add('parti');
 history.replaceState(null,'','?pays='+id);
 const c=centre(id);if(!globe||!c)return placerPanneau();
 const [lng,lat]=c;globe.controls().autoRotate=false;placerPanneau();peindre();
 globe.pointOfView({lat,lng,altitude:1.55},duree(1700));
 if(!calme){globe.ringsData([{lat,lng}]);setTimeout(ambiance,4500);
  if(precedent)globe.arcsData([{startLat:precedent[1],startLng:precedent[0],endLat:lat,endLng:lng}]);
  }
 precedent=c}
function fermer(){choisi='';$('pays').value='';$('panneau').classList.remove('ouvert');$('intro').classList.remove('parti');history.replaceState(null,'',location.pathname);
 if(globe){placerPanneau();peindre();globe.controls().autoRotate=tourne;ambiance()}}
function taille(){const b=$('globe');if(globe&&b.clientWidth){globe.width(b.clientWidth).height(b.clientHeight);placerPanneau()}}

async function monde(){
 const [gros,fin]=await Promise.all(['110m','50m'].map(r=>d3.json(`${CDN}world-atlas@2.0.2/countries-${r}.json`)));
 formes=topojson.feature(gros,gros.objects.countries).features;
 points=topojson.feature(fin,fin.objects.countries).features.filter(f=>comptes.has(f.id)).map(f=>{
  const g=f.geometry.type==='MultiPolygon'?f.geometry.coordinates.map(c=>({type:'Polygon',coordinates:c})).sort((a,b)=>d3.geoArea(b)-d3.geoArea(a))[0]:f;
  const [lng,lat]=d3.geoCentroid(g);return{id:f.id,lng,lat,n:comptes.get(f.id)}});
 const boite=$('globe'),bulle=id=>`<div class="bulle"><strong>${noms.get(id)}</strong><br>${comptes.get(id)} instrument${comptes.get(id)>1?'s':''}<span class="apercu">${(apercus.get(id)||apercus.set(id,tout.filter(f=>f.i&&f.c.includes(id)).slice(0,3).map(f=>`<img src="${encodeURI(decodeURI(f.i))}" alt="">`).join('')).get(id))}</span></div>`;
 globe=Globe()(boite).globeImageUrl(IMG+'earth-blue-marble.jpg').bumpImageUrl(IMG+'earth-topology.png').backgroundImageUrl(IMG+'night-sky.png')
  .atmosphereColor('#79b8ff').atmosphereAltitude(.24)
  .polygonsData(formes).polygonCapCurvatureResolution(8).polygonSideColor(()=>'rgba(255,170,60,.18)').polygonStrokeColor(()=>'rgba(255,255,255,.28)').polygonsTransitionDuration(duree(450))
  .polygonLabel(d=>comptes.has(d.id)?bulle(d.id):'')
  .onPolygonHover(d=>{survol=d;boite.style.cursor=d&&comptes.has(d.id)?'pointer':'grab';peindre()}).onPolygonClick(d=>choisir(d.id))
  .pointsData(points).pointAltitude(d=>.02+Math.log10(d.n+1)*.09).pointRadius(.38).pointColor(()=>'#ffd37a').pointsTransitionDuration(duree(2200)).pointLabel(d=>bulle(d.id)).onPointClick(d=>choisir(d.id))
  .onGlobeReady(()=>setTimeout(()=>{basculer=habillerTerre(globe,IMG,calme)},400))
  .ringColor(()=>t=>`rgba(255,210,120,${1-t})`).ringMaxRadius(9).ringPropagationSpeed(5).ringRepeatPeriod(600)
  .arcColor(()=>['#7fe0ff','#ffd37a']).arcStroke(.6).arcDashLength(.5).arcDashGap(1).arcDashInitialGap(1).arcDashAnimateTime(duree(1600));
 globe.renderer().setPixelRatio(Math.min(devicePixelRatio,1.5));
 const c=globe.controls();c.autoRotate=tourne;c.autoRotateSpeed=.4;c.enableDamping=true;c.dampingFactor=.08;c.minDistance=130;c.maxDistance=550;
 globe.pointOfView({lat:5,lng:-60,altitude:4},0);taille();peindre();
 globe.pointOfView({lat:25,lng:15,altitude:2.2},duree(2600));
 new ResizeObserver(taille).observe(boite)}

/* Mouvements d'ambiance */
const auHasard=l=>l[Math.floor(Math.random()*l.length)];
function ambiance(){if(!globe||calme||choisi||points.length<2)return;
 globe.ringsData([...points].sort(()=>Math.random()-.5).slice(0,6));
 globe.arcsData(Array.from({length:7},()=>{const a=auHasard(points),b=auHasard(points);return{startLat:a.lat,startLng:a.lng,endLat:b.lat,endLng:b.lng}}))}
function vedette(){const l=tout.filter(f=>f.i);if(!l.length)return;const v=$('vedette');v.classList.remove('la');
 setTimeout(()=>{const f=auHasard(l),img=image(f);v.href=`instruments/${f.s}/index.html`;v.hidden=false;
  v.replaceChildren(el('span',{className:'cadre'},img),el('small',{textContent:'À découvrir'}),el('strong',{textContent:f.n}),el('small',{textContent:f.n2.join(', ')}),el('b',{className:'minuteur'}));
  requestAnimationFrame(()=>v.classList.add('la'))},duree(450))}
function ruban(){const l=tout.filter(f=>f.i).sort(()=>Math.random()-.5).slice(0,18);if(!l.length)return;
 const piste=$('ruban').firstElementChild,rond=(f,copie)=>el('a',{href:`instruments/${f.s}/index.html`,title:f.n,tabIndex:copie?-1:0},image(f),el('span',{textContent:f.n}));
 piste.replaceChildren(...l.map(f=>rond(f)),...(calme?[]:l.map(f=>rond(f,true))))}
function curseur(){const b=document.querySelector('.onglets [aria-pressed=true]'),c=$('curseur');c.style.width=b.offsetWidth+'px';c.style.translate=b.offsetLeft+'px'}
function mouvements(){
 addEventListener('pointermove',e=>{if(calme)return;const x=e.clientX/innerWidth-.5,y=e.clientY/innerHeight-.5;
  $('etoiles').style.translate=`${x*-30}px ${y*-30}px`;$('intro').style.setProperty('--px',x*14+'px');$('intro').style.setProperty('--py',y*10+'px')},{passive:true});
 addEventListener('pointerdown',e=>{const b=e.target.closest('button');if(!b||calme)return;const r=b.getBoundingClientRect();
  const o=el('span',{className:'onde'});o.style.left=e.clientX+'px';o.style.top=e.clientY+'px';document.body.append(o);o.onanimationend=()=>o.remove()});
 new IntersectionObserver(([e])=>{if(e.isIntersecting&&!$('plus').hidden){limite+=24;ajouter()}},{rootMargin:'600px'}).observe($('plus'));
 addEventListener('resize',curseur);curseur();document.fonts?.ready.then(curseur);ruban();vedette();if(!calme)setInterval(()=>{if(!document.hidden&&!$('scene').hidden)vedette()},7000)}
/* les nouvelles cartes s'ajoutent sans reconstruire la grille */
function ajouter(){const deja=$('grille').childElementCount;$('grille').append(...resultats.slice(deja,limite).map(carte));$('plus').hidden=resultats.length<=limite}

/* Recherche avec suggestions */
function suggerer(){const q=sans($('q').value.trim()),s=$('suggestions');if(!$('catalogue').hidden){limite=48;montrer();s.hidden=true;return}
 if(q.length<2){s.hidden=true;return}
 const pays=[...noms].filter(([,n])=>sans(n).includes(q)).slice(0,4).map(([c,n])=>el('button',{onclick:()=>{s.hidden=true;$('q').value='';choisir(c)}},`${n}`,el('small',{textContent:`${comptes.get(c)} instruments`})));
 const inst=tout.filter(f=>f.cherche.includes(q)).sort((a,b)=>sans(b.n).startsWith(q)-sans(a.n).startsWith(q)||photosDabord(a,b)).slice(0,7).map(f=>el('a',{href:`instruments/${f.s}/index.html`},f.n,el('small',{textContent:f.n2.join(', ')})));
 s.replaceChildren(...pays,...inst);if(!pays.length&&!inst.length)s.textContent='Aucun résultat';s.hidden=false}

d3.json('index.json').then(async l=>{
 tout=l.map(f=>({...f,cherche:sans(`${f.n} ${f.r} ${f.t} ${f.n2.join(' ')}`)}));
 const paires=l.flatMap(f=>f.c.map((c,k)=>[c,f.n2[k]]));comptes=d3.rollup(paires,v=>v.length,d=>d[0]);noms=new Map(paires);
 const total=l.length,nbPays=comptes.size-(comptes.has('000')?1:0),t0=performance.now();
 const compter=t=>{const x=calme?1:Math.min(1,(t-t0)/1500);$('total').textContent=`${Math.round(total*x)} instruments, ${Math.round(nbPays*x)} pays. Faites tourner le globe et touchez un pays.`;if(x<1)requestAnimationFrame(compter)};requestAnimationFrame(compter);
 $('pays').append(new Option('Tous les pays',''),...[...noms].sort((a,b)=>a[1].localeCompare(b[1],'fr')).map(([c,p])=>new Option(`${p} (${comptes.get(c)})`,c)));
 $('famille').append(new Option('Toutes les familles',''),...Object.keys(FAMILLES).map(n=>new Option(n)));
 $('q').oninput=suggerer;$('q').onkeydown=e=>{if(e.key==='Enter')$('suggestions').firstElementChild?.click();if(e.key==='Escape')$('suggestions').hidden=true};
 addEventListener('click',e=>{if(!e.target.closest('.recherche'))$('suggestions').hidden=true});
 $('pastilles').append(...['',...Object.keys(FAMILLES)].map(n=>el('button',{textContent:n||'Tout',ariaPressed:!n,onclick:e=>{$('famille').value=n;for(const b of $('pastilles').children)b.ariaPressed=b===e.target;limite=48;montrer()}},el('small',{textContent:n?tout.filter(f=>FAMILLES[n].test(f.t)).length:tout.length}))));
 addEventListener('keydown',e=>{if(e.key==='/'&&!/INPUT|SELECT/.test(document.activeElement.tagName)){e.preventDefault();$('q').focus()}});
 addEventListener('scroll',()=>$('haut').classList.toggle('la',scrollY>600),{passive:true});$('haut').onclick=()=>scrollTo({top:0,behavior:calme?'auto':'smooth'});
 addEventListener('pointerdown',e=>{const i=e.target.closest('a.carte')?.querySelector('img');document.querySelectorAll('.carte img').forEach(x=>x.style.viewTransitionName='');if(i)i.style.viewTransitionName='photo'});
 for(const id of['pays','famille','son','photo','tri'])$(id).onchange=()=>{limite=48;choisi=$('pays').value;montrer()};
 $('effacer').onclick=()=>{$('pays').value=$('famille').value=$('q').value='';$('tri').value='';[...$('pastilles').children].forEach((b,k)=>b.ariaPressed=!k);$('son').checked=$('photo').checked=false;limite=48;montrer();fermer();history.replaceState(null,'','#catalogue')};
 $('plus').onclick=()=>{limite+=48;ajouter()};
 $('vueCatalogue').onclick=()=>vue(true);$('vueGlobe').onclick=()=>choisi?choisir(choisi):vue(false);
 $('ptout').onclick=()=>{$('pays').value=choisi;vue(true);scrollTo(0,0)};
 $('fermer').onclick=fermer;addEventListener('keydown',e=>{if(e.key==='Escape')fermer()});
 $('monde').onclick=()=>{fermer();globe?.pointOfView({lat:25,lng:15,altitude:2.2},duree(1400))};
 const zoom=k=>globe?.pointOfView({altitude:Math.max(.4,Math.min(4,globe.pointOfView().altitude*k))},duree(500));
 $('plusz').onclick=()=>zoom(.7);$('moinsz').onclick=()=>zoom(1.4);
 $('pause').onclick=()=>{tourne=!tourne;$('pause').textContent=tourne?'❚❚':'▶';if(globe)globe.controls().autoRotate=tourne};
 $('nuit').onclick=()=>{if(!basculer)return;const reel=basculer();$('nuit').textContent=reel?'☀':'☾';$('nuit').title=reel?'Lumière uniforme':'Lumière réelle du moment'};
 $('hasard').onclick=()=>{const ids=[...comptes.keys()].filter(c=>c!=='000'&&centre(c));choisir((ids.length?ids:[...comptes.keys()])[Math.floor(Math.random()*(ids.length||comptes.size))])};
 const demande=new URLSearchParams(location.search).get('pays'),catalogue=location.hash==='#catalogue';
 if(catalogue)vue(true);
 try{await monde()}catch(e){console.error(e);$('intro').append(el('p',{textContent:'Le globe 3D ne peut pas s’afficher sur cet appareil. Utilisez le catalogue ou la recherche.'}))}
 mouvements();setTimeout(()=>{$('chargement').classList.add('fini');ambiance()},duree(500));
 if(catalogue)globe?.pauseAnimation();else if(demande)choisir(demande)
}).catch(e=>{console.error(e);$('chargement').classList.add('fini');$('total').textContent='Chargement impossible. Rechargez la page.'});
