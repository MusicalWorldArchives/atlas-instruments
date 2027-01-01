// Liens vers les informations légales, et vers le texte de chaque licence citée.
(()=>{const PAGE='informations/';
const acces=()=>{const a=document.createElement('a');a.href=PAGE;a.className='legal';a.textContent='Mentions légales et confidentialité';return a};
const menu=document.querySelector('.mp');if(menu)menu.after(acces());
const MOTIF=/\b(CC (BY(?:-SA)?) (\d\.\d)(?: (de|fr|es|nl|pl|uk|be|br|jp|tw|kr))?|CC0|GFDL(?: 1\.2)?)(?![\w-]|\.\d)/;
const adresse=m=>m[2]?`https://creativecommons.org/licenses/${m[2].toLowerCase()}/${m[3]}/${m[4]?m[4]+'/':''}deed.fr`:m[1]==='CC0'?'https://creativecommons.org/publicdomain/zero/1.0/deed.fr':m[1]==='GFDL'?'https://www.gnu.org/licenses/fdl-1.3.html':'https://www.gnu.org/licenses/old-licenses/fdl-1.2.html';
const relier=zone=>{const w=document.createTreeWalker(zone,NodeFilter.SHOW_TEXT),l=[];
 while(w.nextNode()){const p=w.currentNode.parentElement;if(p&&!p.closest('a,button')&&p.closest('figcaption,small,.note2,.credits,.cr')&&MOTIF.test(w.currentNode.data))l.push(w.currentNode)}
 l.forEach(n=>{for(let m;(m=MOTIF.exec(n.data));){const r=n.splitText(m.index),s=r.splitText(m[0].length),a=document.createElement('a');a.href=adresse(m);a.target='_blank';a.rel='noopener license';a.textContent=m[0];r.replaceWith(a);n=s}})};
for(const id of['fiche','famille','cartel']){const z=document.getElementById(id);if(!z)continue;
 const passer=()=>{relier(z);if(id==='famille'){const c=z.querySelector('.credits');if(c&&!z.querySelector('.legal'))c.before(acces())}};
 passer();new MutationObserver(passer).observe(z,{childList:true,subtree:true})}
})();
