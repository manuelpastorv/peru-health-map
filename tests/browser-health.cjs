const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const {spawn}=require("node:child_process");
const fs=require("node:fs");
async function localMapAssets(page){await page.route("https://unpkg.com/**",r=>{const u=new URL(r.request().url()),p=u.pathname.replace(/^\/leaflet@1\.9\.4/,"/leaflet").replace(/^\/leaflet\.markercluster@1\.5\.3/,"/leaflet.markercluster");return r.fulfill({path:"node_modules"+p});});await page.route("https://*.tile.openstreetmap.org/**",r=>r.fulfill({status:204}));const names=["AMAZONAS","ANCASH","APURIMAC","AREQUIPA","AYACUCHO","CAJAMARCA","CALLAO","CUSCO","HUANCAVELICA","HUANUCO","ICA","JUNIN","LA LIBERTAD","LAMBAYEQUE","LIMA","LORETO","MADRE DE DIOS","MOQUEGUA","PASCO","PIURA","PUNO","SAN MARTIN","TACNA","TUMBES","UCAYALI"];const features=names.map((name,i)=>{const x=-80+(i%5)*2.2,y=-2-Math.floor(i/5)*2;return {type:"Feature",properties:{IDDPTO:String(i+1).padStart(2,"0"),NOMBDEP:name},geometry:{type:"Polygon",coordinates:[[[x,y],[x+1,y],[x+1,y+1],[x,y+1],[x,y]]]}};});await page.route("https://geo.serfor.gob.pe/**",r=>r.fulfill({json:{type:"FeatureCollection",features}}));}
(async()=>{
 const server=spawn("python3",["-m","http.server","8765","--bind","127.0.0.1"],{stdio:"ignore"});
 let browser;
 try{
  for(let i=0;i<40;i++){try{if((await fetch("http://127.0.0.1:8765/")).ok)break;}catch{}await new Promise(r=>setTimeout(r,250));}
  browser=await chromium.launch({headless:true});
  for(const viewport of [{width:1366,height:900},{width:390,height:844}]){
   const page=await browser.newPage({viewport});
   await localMapAssets(page);
   const errors=[];page.on("pageerror",e=>errors.push(e.message));
   await page.route("**/data/registry.json",r=>r.fulfill({json:{schema_version:1,status:"unavailable",records:[]}}));
   await page.goto("http://127.0.0.1:8765/",{waitUntil:"domcontentloaded"});
   try{await page.locator("#map.leaflet-container").waitFor({timeout:8000});}catch(error){throw Error("Map init failed; pageerrors="+JSON.stringify(errors)+"; map="+JSON.stringify(await page.locator("#map").evaluate(e=>({className:e.className,rect:e.getBoundingClientRect().toJSON(),hidden:e.closest("#atlas")?.hidden})))+"; note="+await page.locator("#map-note").innerText()+"; cause="+error.message);}await page.waitForFunction(()=>document.getElementById("map-note").textContent.includes("152"));
   assert.equal(await page.locator("#map").isVisible(),true);assert.match(await page.locator("#map-dataset").innerText(),/ILUSTRATIVA/);
   await page.goto("http://127.0.0.1:8765/#inicio");await page.locator("#context-metrics .metric").first().waitFor();
   assert.equal(await page.locator("#context-metrics .metric").count(),4);
   await page.locator("nav a[href='#atencion']").click();
   await page.selectOption("#insurance","sis");assert.match(await page.locator("#care-steps").innerText(),/SIS/);
   await page.locator("nav a[href='#atlas']").click();
   await page.waitForFunction(()=>document.getElementById("atlas-status").textContent.includes("no disponible"));await page.locator("#atlas-fallback").waitFor();assert.match(await page.locator("#atlas-status").innerText(),/no disponible/);
   assert.equal(await page.locator("#atlas-content").isVisible(),true);assert.equal(await page.locator("#export").isVisible(),false);assert.equal(await page.locator("#map").isVisible(),true);
   assert.equal(await page.locator(".layer-option").count(),10);await page.waitForFunction(()=>!document.getElementById("anemia-layer").disabled);await page.waitForFunction(()=>!document.getElementById("maternal-layer").disabled);assert.equal(await page.locator(".layer-option:disabled").count(),5);assert.match(await page.locator(".layer-option").nth(1).innerText(),/Sin red de rutas y método de viaje validados/);await page.locator("#anemia-layer").click();await page.waitForFunction(()=>document.getElementById("anemia-panel").hidden===false);assert.match(await page.locator("#anemia-layer-state").innerText(),/ENDES 2021–2025/);assert.match(await page.locator("#anemia-metrics").innerText(),/34[.,]9%/);await page.selectOption("#anemia-year-main","2021");assert.match(await page.locator("#anemia-metrics").innerText(),/28[.,]4%/);assert.match(await page.locator("#map-note").innerText(),/ENDES · 2021/);const [endDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);assert.match(endDownload.suggestedFilename(),/endes-anemia-2021[.]csv/);await page.locator("#maternal-layer").click();await page.waitForFunction(()=>document.getElementById("maternal-panel").hidden===false);assert.match(await page.locator("#maternal-layer-state").innerText(),/3 indicadores/);assert.match(await page.locator("#maternal-metrics").innerText(),/81,7%|81.7%/);await page.selectOption("#maternal-indicator-main","prenatal_6plus");assert.match(await page.locator("#maternal-metrics").innerText(),/90%/);await page.selectOption("#maternal-year-main","2021");assert.match(await page.locator("#maternal-metrics").innerText(),/84,5%|84.5%/);const [maternalDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);assert.match(maternalDownload.suggestedFilename(),/endes-salud-materna-prenatal_6plus-2021[.]csv/);await page.waitForFunction(()=>!document.getElementById("open-cross").disabled);await page.locator("#open-cross").click();await page.waitForFunction(()=>document.getElementById("cross-panel").hidden===false);await page.waitForFunction(()=>document.querySelectorAll("#map svg path").length>=25);assert.equal(await page.locator("#cross-rows tr").count(),24);assert.ok(await page.locator("#map svg path").evaluateAll(paths=>new Set(paths.map(p=>getComputedStyle(p).fill)).size>=2));assert.match(await page.locator("#cross-definition").innerText(),/anemia infantil/i);assert.match(await page.locator("#cross-method").innerText(),/medianas simples/);await page.selectOption("#cross-year","2021");assert.match(await page.locator("#map-note").innerText(),/Cruce ENDES · 2021/);const [crossDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);assert.match(crossDownload.suggestedFilename(),/cruce-endes-anemia-salud-materna-2021[.]csv/);await page.waitForFunction(()=>!document.getElementById("investment-layer").disabled);assert.match(await page.locator("#investment-layer-state").innerText(),/25 departamentos/);await page.locator("#investment-layer").click();await page.waitForFunction(()=>document.getElementById("investment-panel").hidden===false);await page.waitForFunction(()=>document.querySelectorAll("#map svg path").length>=25);assert.equal(await page.locator("#investment-rows tr").count(),25);assert.match(await page.locator("#investment-note").innerText(),/7.?883 de 7.?888/);assert.match(await page.locator("#map-note").innerText(),/MEF · función SALUD · 2026/);await page.selectOption("#investment-indicator","pim_sum");assert.match(await page.locator("#investment-definition").innerText(),/PIM 2026/);const huancavelica=await page.locator("#department option").evaluateAll(os=>os.find(o=>o.textContent.trim().toLocaleUpperCase("es-PE")==="HUANCAVELICA")?.value);assert.ok(huancavelica);await page.selectOption("#department",huancavelica);assert.equal(await page.locator("#investment-rows tr").count(),1);assert.match(await page.locator("#investment-rows").innerText(),/HUANCAVELICA/);await page.selectOption("#department","");const [investmentDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);assert.equal(investmentDownload.suggestedFilename(),"inversion-salud-mef-2026.csv");const [visualDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#export-visual").click()]);assert.match(visualDownload.suggestedFilename(),/peru-health-map-peru-investment-2026[.]svg/);const visual=await require("node:fs/promises").readFile(await visualDownload.path(),"utf8");assert.match(visual,/<svg[^>]+viewBox/);assert.match(visual,/cdf6eaff83e892ee/);assert.match(visual,/Lectura descriptiva/);await page.locator("#facilities-layer").click();await page.locator("#open-scenario").click();assert.equal(await page.locator("#laboratorio").isVisible(),true);
   const values={target:"1000",baseline:"400",a_slots:"1000",a_util:"70",a_cost:"10000",b_slots:"300",b_util:"50",b_cost:"2000"};
   for(const [name,value] of Object.entries(values))await page.locator('input[name="'+name+'"]').fill(value);
   await page.locator("#scenario-form button[type=submit]").click();await page.locator("#scenario-result").waitFor();
   assert.match(await page.locator("#scenario-metrics").innerText(),/600/);
   const [download]=await Promise.all([page.waitForEvent("download"),page.locator("#scenario-export").click()]);assert.equal(download.suggestedFilename(),"escenario-materno-infantil.json");
   await page.locator("#clear-scenario").click();assert.equal(await page.locator("#scenario-result").isVisible(),false);await page.locator("#close-scenario").click();assert.equal(await page.locator("#map").isVisible(),true);
   await page.locator("nav a[href='#fuentes']").click();assert.equal(await page.locator("#source-list article").count(),16);assert.match(await page.locator("#source-list").innerText(),/ENAPRES 2024 · manual rural/);assert.match(await page.locator("#source-list").innerText(),/Red vial nacional/i);assert.match(await page.locator("#source-list").innerText(),/REUNIS enlaza tableros SISMED/);assert.match(await page.locator("#source-list").innerText(),/no existencias actuales/);
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);
   assert.deepEqual(errors,[]);
   await page.close();
  }
  // Exercise the atlas without pretending this fixture is official. Intercept only in browser test.
  const page=await browser.newPage();await localMapAssets(page);
  const rows=Array.from({length:1000},(_,i)=>({id:String(i+1),name:"Fixture "+i,department:i<500?"LIMA":"PUNO",province:"PRUEBA",district:"PRUEBA",state:"ACTIVO",category:"I-3",lat:-12.1+(i%10)/100,lng:-77.1+(i%10)/100}));
  await page.route("**/data/registry.json",r=>r.fulfill({json:{schema_version:1,status:"validated",snapshot_date:"2026-11-30",publisher:"TEST ONLY",raw_sha256:"a".repeat(64),quality:{records:1000},records:rows}}));
  await page.goto("http://127.0.0.1:8765/#atlas");await page.locator("#atlas-content").waitFor();await page.locator("#map.leaflet-container").waitFor();await page.waitForFunction(()=>document.getElementById("map-note").textContent.replace(/[^0-9]/g,"").startsWith("1000"));await page.selectOption("#department","PUNO");assert.match(await page.locator("#result-count").innerText(),/500/);assert.equal(await page.locator("#territory-title").innerText(),"PUNO");await page.locator("#search").fill("Fixture 999");assert.match(await page.locator("#result-count").innerText(),/1 de 1/);await page.close();
  if(fs.existsSync("data/personnel.json.gz")){
   const page=await browser.newPage({viewport:{width:390,height:844}});await localMapAssets(page);
   const errors=[];page.on("pageerror",e=>errors.push(e.message));
   await page.goto("http://127.0.0.1:8765/#atlas",{waitUntil:"domcontentloaded"});
   await page.waitForFunction(()=>{const b=document.getElementById("personnel-layer");return b&&!b.disabled;},{timeout:30000});await page.waitForFunction(()=>!document.getElementById("anemia-layer").disabled);
   assert.match(await page.locator("#personnel-layer-state").innerText(),/HISMINSA/);
   await page.locator("#personnel-layer").click();
   await page.waitForFunction(()=>document.getElementById("map-note").textContent.includes("puntos para"));
   assert.equal(await page.locator("#personnel-controls").isVisible(),true);
   assert.match(await page.locator("#territory-description").innerText(),/no muestra vacantes/);
   assert.match(await page.locator("#personnel-source-note").innerText(),/no cruzaron con RENIPRESS/);
   const profession=await page.locator("#profession option").nth(1).getAttribute("value");
   await page.selectOption("#profession",profession);
   assert.match(await page.locator("#territory-source").innerText(),/HISMINSA/);
   const [download]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);
   assert.match(download.suggestedFilename(),/^personal-consulta-externa-2026-11-03[.]csv$/);
   assert.deepEqual(errors,[]);
   await page.close();
  }
  console.log("Browser checks: desktop, mobile, official-unavailable, test-only atlas, and official personnel and MEF investment layers passed.");
 }finally{if(browser)await browser.close();server.kill();}
})().catch(e=>{console.error(e);process.exitCode=1;});

