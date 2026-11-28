// ===== boot: every table is built here, once, before the first paint. Nothing below runs again on zoom, pan, hover, select or resize. =====
const BOOT_MS={};
{const t0=performance.now();INFO=buildGeom();BOOT_MS.geom=Math.round(performance.now()-t0);
 const t1=performance.now();buildLayouts();BOOT_MS.layout=Math.round(performance.now()-t1);
 const t2=performance.now();for(const band of BAND_IDS){const t=performance.now();ROUTES.product??={};ROUTES.product[band]=computeRoutes('product',band);placeLabels('product',band,ROUTES.product[band]);if(typeof indexRoutes==='function')indexRoutes('product',band);BOOT_MS[band]=Math.round(performance.now()-t)}BOOT_MS.routes=Math.round(performance.now()-t2);
 initPaint();bindUi();
 const hashScene=(location.hash.match(/scene=([\w-]+)/)||[])[1];
 const cam=hashScene&&SCENES[hashScene]?SCENES[hashScene]():fitCamera();
 VIEW.camera={...cam};VIEW.band=bandOf(cam.scale);paintBand(VIEW.band,true);applyCamera();
 window.addEventListener('hashchange',()=>{const n=(location.hash.match(/scene=([\w-]+)/)||[])[1];if(n)window.__board.scene(n)});
 settled().then(()=>_readyRes())}
