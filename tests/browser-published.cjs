const {chromium}=require("playwright");
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  for(const viewport of [{width:1366,height:900},{width:390,height:844}]){
   const page=await browser.newPage({viewport});const errors=[];
   page.on("pageerror",e=>errors.push(e.message));
   await page.goto("https://manuelpastorv.github.io/peru-health-map/#atlas",{waitUntil:"domcontentloaded"});
   await page.locator("#map.leaflet-container").waitFor({timeout:60000});
   await page.waitForFunction(()=>document.getElementById("maternal-layer")&&!document.getElementById("maternal-layer").disabled,{timeout:60000});
   await page.waitForFunction(()=>document.getElementById("anemia-layer")&&!document.getElementById("anemia-layer").disabled,{timeout:60000});
   await page.locator("#maternal-layer").click();
   await page.waitForFunction(()=>document.getElementById("maternal-panel").hidden===false);
   await page.waitForFunction(()=>document.querySelectorAll("#map svg path").length>=25);
   assert.match(await page.locator("#maternal-layer-state").innerText(),/3 indicadores/);
   assert.match(await page.locator("#maternal-metrics").innerText(),/81,7%|81.7%/);
   await page.selectOption("#maternal-year-main","2021");
   assert.match(await page.locator("#map-note").innerText(),/2021/);
   const [download]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);
   assert.match(download.suggestedFilename(),/endes-salud-materna-prenatal_first-2021[.]csv/);
   await page.waitForFunction(()=>!document.getElementById("open-cross").disabled,{timeout:60000});
   await page.locator("#open-cross").click();
   await page.waitForFunction(()=>document.getElementById("cross-panel").hidden===false);
   assert.equal(await page.locator("#cross-rows tr").count(),24);
   await page.selectOption("#cross-year","2021");
   assert.match(await page.locator("#map-note").innerText(),/Cruce ENDES · 2021/);
   const [crossDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);
   assert.match(crossDownload.suggestedFilename(),/cruce-endes-anemia-salud-materna-2021[.]csv/);
   await page.locator("#anemia-layer").click();
   await page.waitForFunction(()=>document.getElementById("anemia-panel").hidden===false);
   await page.waitForFunction(()=>document.querySelectorAll("#map svg path").length>=25);
   assert.match(await page.locator("#anemia-metrics").innerText(),/28[.,]4%|34[.,]9%/);
   await page.waitForFunction(()=>document.getElementById("investment-layer")&&!document.getElementById("investment-layer").disabled,{timeout:60000});
   assert.match(await page.locator("#investment-layer-state").innerText(),/25 departamentos/);
   await page.locator("#investment-layer").click();
   await page.waitForFunction(()=>document.getElementById("investment-panel").hidden===false);
   await page.waitForFunction(()=>document.querySelectorAll("#map svg path").length>=25);
   assert.equal(await page.locator("#investment-rows tr").count(),25);
   assert.match(await page.locator("#investment-note").innerText(),/7883 de 7888/);
   assert.match(await page.locator("#map-note").innerText(),/MEF · función SALUD · 2026/);
   await page.selectOption("#investment-indicator","devengado_sum");
   assert.match(await page.locator("#investment-definition").innerText(),/Devengado 2026/);
   const [investmentDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#export").click()]);
   assert.equal(investmentDownload.suggestedFilename(),"inversion-salud-mef-2026.csv");const [visualDownload]=await Promise.all([page.waitForEvent("download"),page.locator("#export-visual").click()]);assert.match(visualDownload.suggestedFilename(),/peru-health-map-peru-investment-2026[.]svg/);const visual=await require("node:fs/promises").readFile(await visualDownload.path(),"utf8");assert.match(visual,/cdf6eaff83e892ee/);assert.match(visual,/MEF/);
   await page.locator("#facilities-layer").click();
   await page.locator("nav a[href=\'#fuentes\']").click();
   assert.equal(await page.locator("#source-list article").count(),16);
   assert.match(await page.locator("#source-list").innerText(),/ENAPRES 2024 · manual rural/);
   assert.match(await page.locator("#source-list").innerText(),/Red vial nacional 2022–2026-I/);
   assert.deepEqual(errors,[]);
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);
   await page.close();
  }
  console.log("Published map smoke: ENDES and MEF investment layers, live departmental geometry, time selector, CSV, desktop and mobile passed.");
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
