// ===== edge colours: 12 calm hues of ONE relative luminance (>= 5:1 on the board background), purple kept for calls =====
// Same luminance means the hues differ by hue only, so the board stays quiet; hues are told apart by distance in Lab (checked in qa).
const lumOf=([r,g,b])=>{const f=c=>{c/=255;return c<=.03928?c/12.92:((c+.055)/1.055)**2.4};return .2126*f(r)+.7152*f(g)+.0722*f(b)};
const hslRgb=(h,s,l)=>{const a=s*Math.min(l,1-l),f=n=>{const k=(n+h/30)%12;return l-a*Math.max(-1,Math.min(k-3,9-k,1))};return[f(0),f(8),f(4)].map(v=>Math.round(v*255))};
const hex=rgb=>'#'+rgb.map(v=>v.toString(16).padStart(2,'0')).join('');
const calmHue=(h,lum=.115,s=.78)=>{let lo=.05,hi=.7;for(let i=0;i<26;i++){const m=(lo+hi)/2;if(lumOf(hslRgb(h,s,m))>lum)hi=m;else lo=m}return hex(hslRgb(h,s,(lo+hi)/2))};
const HUES=[2,24,46,74,106,142,168,192,216,240,310,336];
const PALETTE=HUES.map(h=>calmHue(h));
const CALLCOL=calmHue(272,.1,.7);
{const defs=document.querySelector('#svg defs');defs.insertAdjacentHTML('beforeend',PALETTE.map((c,i)=>`<marker id="ar-${i}" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" orient="auto"><path d="M0,0L10,5L0,10z" fill="${c}"/></marker>`).join(''));defs.querySelector('#arp path').setAttribute('fill',CALLCOL)}
