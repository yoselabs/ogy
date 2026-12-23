// ===== icon set of lab 29C (CARD-SPEC section 6): 16-unit viewBox, 1.5 stroke, no fill, one glyph per kind / actor nature / interface form =====
// Dots are zero-length strokes (round caps), so nothing is filled. Effect icons (plus, pen, bin, send, arrow, back) are not kinds.
const ICON={
 goal:'<circle cx="8" cy="8" r="6"/><circle cx="8" cy="8" r="3"/><path d="M8 8h.01"/>',
 cap:'<path d="M9.3 1.5L3.6 9h4l-.8 5.5L12.5 7h-4z"/>',
 call:'<rect x="1.5" y="2.5" width="4.4" height="3.6" rx=".9"/><rect x="10.1" y="9.9" width="4.4" height="3.6" rx=".9"/><path d="M5.9 4.3h3v7.4h1.2"/>',
 table:'<rect x="2" y="3" width="12" height="10" rx="1.5"/><path d="M2 6.5h12M6.5 6.5V13"/>',
 person:'<circle cx="8" cy="5" r="2.6"/><path d="M3 14c0-3 2.2-5 5-5s5 2 5 5"/>',
 star:'<path d="M8 3l1.4 3.6L13 8l-3.6 1.4L8 13l-1.4-3.6L3 8l3.6-1.4z"/>',
 server:'<rect x="2.5" y="2.5" width="11" height="4.5" rx="1"/><rect x="2.5" y="9" width="11" height="4.5" rx="1"/><path d="M5 4.75h.01M5 11.25h.01"/>',
 web:'<rect x="2" y="3" width="12" height="10" rx="1.5"/><path d="M2 6h12"/>',
 cli:'<rect x="2" y="3" width="12" height="10" rx="1.5"/><path d="M4.5 7l2 1.6-2 1.6M8 11h3.5"/>',
 http:'<path d="M6 2.5c-1.5 0-2 .6-2 2v1.5c0 1-.7 2-1.5 2 .8 0 1.5 1 1.5 2v1.5c0 1.4.5 2 2 2M10 2.5c1.5 0 2 .6 2 2v1.5c0 1 .7 2 1.5 2-.8 0-1.5 1-1.5 2v1.5c0 1.4-.5 2-2 2"/>',
 mcp:'<path d="M10.5 2.5a3.2 3.2 0 0 0-3 4.3L2.7 11.6a1.3 1.3 0 0 0 1.8 1.8l4.8-4.8a3.2 3.2 0 0 0 4.2-3.1l-2 2-1.8-.4-.4-1.8z"/>',
 library:'<path d="M2.5 3h3v10h-3zM6.5 3h3v10h-3zM11 4.2l2.7.7-2.2 8.4-2.7-.7z"/>',
 file:'<path d="M4 1.5h5.5L13 5v9.5H4z"/><path d="M6 8.5h5M6 11h5"/>',
 mail:'<rect x="2" y="3.5" width="12" height="9" rx="1.2"/><path d="M2.5 4.5L8 9l5.5-4.5"/>',
 code:'<path d="M5.5 4.5L2 8l3.5 3.5M10.5 4.5L14 8l-3.5 3.5M9 3l-2 10"/>',
 plug:'<path d="M6 2v4M10 2v4M4.5 6h7v2.5a3.5 3.5 0 0 1-7 0zM8 12v2.5"/>',
 sliders:'<path d="M2 5h1.7M7.3 5H14M2 11h6.7M12.3 11H14"/><circle cx="5.5" cy="5" r="1.8"/><circle cx="10.5" cy="11" r="1.8"/>',
 shield:'<path d="M8 1.8l5 1.8v4.2c0 3-2.2 5.2-5 6.4-2.8-1.2-5-3.4-5-6.4V3.6z"/><path d="M5.8 8l1.7 1.7L10.4 6.5"/>',
 bullets:'<path d="M2.5 4h.01M2.5 8h.01M2.5 12h.01M6 4h8M6 8h8M6 12h8"/>',
 hash:'<path d="M5.5 2l-1 12M11.5 2l-1 12M2.5 6h11.5M2 10h11.5"/>',
 question:'<path d="M5.8 5.6a2.3 2.3 0 1 1 3.4 2c-.8.5-1.2 1-1.2 1.9M8 12.6h.01"/>',
 compass:'<circle cx="8" cy="8" r="6"/><path d="M10.5 5.5L9 9l-3.5 1.5L7 7z"/>',
 gear:'<circle cx="8" cy="8" r="2.5"/><path d="M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2M3.4 3.4l1.4 1.4M11.2 11.2l1.4 1.4M12.6 3.4l-1.4 1.4M4.8 11.2l-1.4 1.4"/>',
 fork:'<path d="M8 14V8.5M8 8.5C8 6 4 6 4 2.5M8 8.5c0-2.5 4-2.5 4-6"/>',
 btn:'<rect x="2" y="5" width="12" height="6" rx="3"/><path d="M6 8h4"/>',
 timer:'<circle cx="8" cy="8.5" r="5"/><path d="M8 5.5v3l2 1.2M6.5 1.5h3"/>',
 ok:'<circle cx="8" cy="8" r="6"/><path d="M5 8.2l2.2 2.2L11 6"/>',
 no:'<circle cx="8" cy="8" r="6"/><path d="M5.8 5.8l4.4 4.4M10.2 5.8l-4.4 4.4"/>',
 arrow:'<path d="M2.5 8h10M9 4.5L12.5 8 9 11.5"/>',
 // not kinds: effects, relations, gaps
 plus:'<path d="M8 3v10M3 8h10"/>',pen:'<path d="M3 13l.7-3L11 2.7 13.3 5 6 12.3z"/>',bin:'<path d="M3.5 4.5h9M6 4.5V3h4v1.5M4.5 4.5l.6 9h5.8l.6-9"/>',send:'<path d="M2 8l12-5.5-4.5 11-2-4.5z"/>',back:'<path d="M13.5 8h-10M7 4.5L3.5 8 7 11.5"/>',warn:'<path d="M8 2L14.5 13.5h-13zM8 6.5v3M8 11.6h.01"/>',start:'<circle cx="8" cy="8" r="3.4"/>'};
const ic=(n,x,y,s=12,col)=>n?`<svg x="${x}" y="${y}" width="${s}" height="${s}" viewBox="0 0 16 16" class="ic" data-ic="${n}" ${col?`style="color:${col}"`:''}>${ICON[n]||''}</svg>`:'';
const FORMIC={web:'web',cli:'cli',http:'http',mcp:'mcp',library:'library',file:'file',message:'mail'};
