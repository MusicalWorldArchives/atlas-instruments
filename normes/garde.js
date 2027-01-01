// Les photos et les sons distants sont demandés sans identifiants : Wikimedia ne peut alors ni lire ni poser de cookie.
(()=>{const d=document,creer=d.createElement.bind(d),garde=e=>{if(/^(IMG|AUDIO|VIDEO)$/.test(e.tagName))e.crossOrigin='anonymous';return e};
d.createElement=(t,o)=>garde(creer(t,o));
const I=window.Image,A=window.Audio;
window.Image=function(l,h){return garde(new I(l,h))};window.Image.prototype=I.prototype;
window.Audio=function(u){const a=garde(new A());if(u!==undefined)a.src=u;return a};window.Audio.prototype=A.prototype;
// une image de fond CSS n'a pas cette option : on la télécharge sans cookie, puis on l'affiche
window.fondSansCookie=(e,u)=>{fetch(u,{credentials:'omit'}).then(r=>r.ok?r.blob():null).then(b=>{if(b&&e.isConnected)e.style.backgroundImage='url("'+URL.createObjectURL(b)+'")'}).catch(()=>{})};
})();
