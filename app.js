const $=id=>document.getElementById(id),sans=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const calme=matchMedia('(prefers-reduced-motion: reduce)').matches;
let tout=[],limite=48,formes=[],chemin,g,zoom;
const el=(t,o={})=>Object.assign(document.createElement(t),o);
function montrer(){const c=$('pays').value,q=sans($('q').value);
 const l=tout.filter(f=>(!c||f.c.includes(c))&&(!$('son').checked||f.a)&&sans(`${f.n} ${f.r} ${f.t} ${f.p}`).includes(q));
 $('titre').textContent=`${l.length} instrument${l.length>1?'s':''}`;
 $('grille').replaceChildren(...l.slice(0,limite).map((f,k)=>{const a=el('a',{href:`instruments/${f.s}/index.html`,className:'carte'});a.style.animationDelay=`${(k%12)*50}ms`;
  a.append(f.i?el('img',{src:f.i,alt:'',loading:'lazy'}):el('span',{className:'sansimg',textContent:f.n[0]}),el('strong',{textContent:f.n}),el('small',{textContent:[f.p,f.r].filter(Boolean).join(', ')}));return a}));
 if(!l.length)$('grille').textContent='Aucune fiche pour ces critères. Élargissez la recherche.';
 $('plus').hidden=l.length<=limite;g?.selectAll('path').classed('choisi',d=>d.id===c)}
function viser(id){const f=formes.find(d=>d.id===id);let t=d3.zoomIdentity;
 if(f){const[[a,b],[c,d]]=chemin.bounds(id==='250'?{type:'MultiPoint',coordinates:[[-5,42],[8,51]]}:f),k=Math.max(1,Math.min(8,.5/Math.max((c-a)/960,(d-b)/500)));t=t.translate(480,250).scale(k).translate(-(a+c)/2,-(b+d)/2)}
 d3.select('#carte').transition().duration(calme?0:1100).call(zoom.transform,t)}
function choisir(id){$('pays').value=id;limite=48;montrer();if(zoom)viser(id)}
d3.json('index.json').then(async l=>{tout=l;const paires=l.flatMap(f=>f.c.map((c,k)=>[c,f.n2[k]])),n=d3.rollup(paires,v=>v.length,d=>d[0]),noms=new Map(paires);
 $('total').textContent=`${l.length} fiches, ${n.size} pays. Cliquez sur un pays.`;
 $('pays').append(new Option('Tous les pays',''),...[...noms].sort((a,b)=>a[1].localeCompare(b[1],'fr')).map(([c,p])=>new Option(`${p} (${n.get(c)})`,c)));
 $('q').oninput=$('son').onchange=()=>{limite=48;montrer()};$('pays').onchange=e=>choisir(e.target.value);$('plus').onclick=()=>{limite+=48;montrer()};
 montrer();
 const w=await d3.json('https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json');formes=topojson.feature(w,w.objects.countries).features;
 chemin=d3.geoPath(d3.geoNaturalEarth1().fitSize([960,500],{type:'Sphere'}));g=d3.select('#carte').append('g');
 zoom=d3.zoom().scaleExtent([1,20]).on('zoom',e=>g.attr('transform',e.transform));d3.select('#carte').call(zoom);
 g.selectAll('path').data(formes).join('path').attr('d',chemin).attr('class',d=>n.has(d.id)?'plein':'').on('click',(e,d)=>{if(n.has(d.id))choisir(d.id)}).append('title').text(d=>n.has(d.id)?`${noms.get(d.id)} : ${n.get(d.id)}`:'Pas encore de fiche');
 const c=new URLSearchParams(location.search).get('pays');if(c)choisir(c)
}).catch(()=>$('titre').textContent='Chargement impossible. Utilisez un serveur web, pas un double-clic sur le fichier.');
