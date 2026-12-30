// Terre réaliste : reflets sur l'océan, soleil à sa position réelle, villes la nuit, nuages.
// Les classes three.js sont reprises des objets créés par globe.gl.
function habillerTerre(globe,base,calme){
 let mesh;globe.scene().traverse(o=>{if(!mesh&&o.isMesh&&o.material===globe.globeMaterial())mesh=o});
 const mat=globe.globeMaterial();if(!mesh||!mat.map?.image)return false;
 const Texture=mat.map.constructor,charger=(url,fait)=>{const i=new Image();i.crossOrigin='anonymous';i.onload=()=>{const t=new Texture(i);t.needsUpdate=true;fait(t)};i.src=url};
 let soleil,ambiante;globe.scene().traverse(o=>{if(o.isDirectionalLight)soleil=o;if(o.isAmbientLight)ambiante=o});
 let reel=true;const force=soleil?.intensity||1,douce=ambiante?.intensity||1;
 function eclairer(){if(!soleil)return;const d=new Date(),h=d.getUTCHours()+d.getUTCMinutes()/60;
  const jour=(d-Date.UTC(d.getUTCFullYear(),0,0))/864e5,lat=-23.44*Math.cos(2*Math.PI*(jour+10)/365),lng=(12-h)*15;
  const p=globe.getCoords(lat,lng,4);soleil.position.set(p.x,p.y,p.z);
  soleil.intensity=reel?force*1.25:force*.35;if(ambiante)ambiante.intensity=reel?douce*.55:douce*1.15;
  mat.emissiveIntensity=reel?1:0}
 charger(base+'earth-water.png',t=>{mat.specularMap=t;mat.specular?.set('#2d4a6b');mat.shininess=22;mat.needsUpdate=true});
 charger(base+'earth-night.jpg',t=>{t.colorSpace=mat.map.colorSpace;mat.emissiveMap=t;mat.emissive.set('#ffffff');
  mat.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>',
   `#include <emissivemap_fragment>
   #if NUM_DIR_LIGHTS > 0
   totalEmissiveRadiance *= 1.0 - smoothstep(-0.18, 0.22, dot(normal, directionalLights[0].direction));
   #endif`)};
  mat.needsUpdate=true;eclairer()});
 // nuages dessinés par calcul (bruit sur la sphère, donc sans couture)
 const L=1024,H=512,c=document.createElement('canvas');c.width=L;c.height=H;const g=c.getContext('2d'),px=g.createImageData(L,H);
 const alea=(x,y,z)=>{const n=Math.sin(x*127.1+y*311.7+z*74.7)*43758.5453;return n-Math.floor(n)},mix=(a,b,t)=>a+(b-a)*t,doux=t=>t*t*(3-2*t);
 const bruit=(x,y,z)=>{const i=Math.floor(x),j=Math.floor(y),k=Math.floor(z),u=doux(x-i),v=doux(y-j),w=doux(z-k),n=(a,b,c)=>alea(i+a,j+b,k+c);
  return mix(mix(mix(n(0,0,0),n(1,0,0),u),mix(n(0,1,0),n(1,1,0),u),v),mix(mix(n(0,0,1),n(1,0,1),u),mix(n(0,1,1),n(1,1,1),u),v),w)};
 let ligne=0;
 function dessiner(){const fin=Math.min(H,ligne+16);
  for(;ligne<fin;ligne++){const la=(ligne/H-.5)*Math.PI;for(let col=0;col<L;col++){const lo=col/L*2*Math.PI,x=Math.cos(la)*Math.cos(lo),y=Math.sin(la),z=Math.cos(la)*Math.sin(lo);
   let v=0,a=.5,f=3;const t=bruit(x*2,y*2,z*2)*1.6;for(let o=0;o<5;o++){v+=a*bruit(x*f+t,y*f*2.2+t,z*f+t);a*=.5;f*=2.1}
   const k=(ligne*L+col)*4;px.data[k]=px.data[k+1]=px.data[k+2]=255;px.data[k+3]=Math.max(0,Math.min(1,(v-.5)*3.2))*215}}
  if(ligne<H)return setTimeout(dessiner,0);
  g.putImageData(px,0,0);const tex=new Texture(c);tex.colorSpace=mat.map.colorSpace;tex.needsUpdate=true;
  const m=new mat.constructor({map:tex,transparent:true,opacity:0,depthWrite:false});
  const nuages=new mesh.constructor(mesh.geometry,m);nuages.scale.setScalar(1.012);nuages.raycast=()=>{};mesh.parent.add(nuages);
  const t0=performance.now();(function tourner(t){m.opacity=Math.min(.75,(t-t0)/2500);if(!calme){nuages.rotation.y+=.00012;requestAnimationFrame(tourner)}else m.opacity=.75})(t0)}
 setTimeout(dessiner,1200);
 eclairer();setInterval(eclairer,60000);
 return ()=>{reel=!reel;eclairer();return reel}}
