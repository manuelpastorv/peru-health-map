import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {registryReady,filterRecords,breakdown,stats,validPoint,csv,compareScenario,personnelReady,professionList,professionValue,endesAnemiaReady,endesAnemiaValue,endesAnemiaCsv,endesNutritionReady,endesNutritionValue,endesNutritionCsv,maternalReady,maternalValue,maternalCsv,endesCrossJoin,endesCrossCsv,investmentReady,investmentValue,investmentCsv,hospitalBedsReady,hospitalBedValue,hospitalBedsCsv} from "../health-engine.mjs";
const input={target:"1000",baseline:"400",a_slots:"1000",a_util:"70",a_cost:"10000",b_slots:"300",b_util:"50",b_cost:"2000"};
test("scenario clamps to unmet population and preserves sensitivity",()=>{const x=compareScenario(input);assert.equal(x.gap,600);assert.equal(x.a.additional,600);assert.equal(x.a.coverage,100);assert.equal(x.b.additional,150);assert.equal(x.b.low,120);assert.equal(x.b.high,180);});
test("missing, invalid, or impossible assumptions are rejected",()=>{for(const v of [{target:""},{baseline:"1001"},{a_util:"101"},{a_slots:"2.5"},{b_cost:"-1"}])assert.throws(()=>compareScenario({...input,...v}));});
test("zero increment does not divide by zero",()=>{assert.equal(compareScenario({...input,baseline:"1000"}).a.costPer,null);});
const rows=[{id:"01",name:"Clínica A",department:"LIMA",province:"LIMA",district:"LINCE",state:"ACTIVO",category:"I-3",lat:-12.1,lng:-77.1},{id:"02",name:"Puesto B",department:"PUNO",state:"",lat:null,lng:null}];
test("filters accent-insensitive search and preserves unmapped records",()=>{assert.equal(filterRecords(rows,{search:"clinica"}).length,1);assert.equal(filterRecords(rows,{department:"PUNO"}).length,1);assert.deepEqual(stats(rows),{records:2,mapped:1,active:1,unknown:1});assert.equal(validPoint(rows[1]),false);assert.equal(breakdown(rows).reduce((a,b)=>a+b.count,0),2);});
test("unavailable and fabricated incomplete registry never activate",()=>{assert.equal(registryReady({schema_version:1,status:"unavailable",records:[]}),false);assert.equal(registryReady({schema_version:1,status:"validated",records:rows}),false);});
test("CSV formula injection is neutralized and lineage included",()=>{const x=csv([{...rows[0],name:"=1+1"}],{snapshot_date:"2026-11-30",source:"https://example.org",raw_sha256:"abc"});assert.match(x,/"'=1\+1"/);assert.match(x,/raw_sha256/);assert.match(x,/2026-11-30/);});
test("no broken internal paths or removed legacy tools",()=>{const html=readFileSync("index.html","utf8");for(const p of ["portal.css","portal.mjs","health-engine.mjs","demo.html","tools/serviceflow/index.html","tools/budget-lab/index.html","tools/credito-claro/index.html"])assert.ok(readFileSync(p).length);assert.match(html,/No es un portal gubernamental/);});

test("personnel snapshot validates provenance, match quality, and aggregate shape",()=>{
 const records=Array.from({length:8000},(_,i)=>({id:String(i+1).padStart(8,"0"),profession_counts:{"MEDICO GENERAL":i===0?3:1}}));
 const data={schema_version:1,status:"validated",snapshot_date:"2026-11-03",registry_snapshot_date:"2026-11-30",raw_sha256:"a".repeat(64),csv_sha256:"b".repeat(64),quality:{source_rows:230067,matched_row_rate:.999122,departments:25,profession_categories:59,linked_facilities:8000,unlinked_facilities:1},records,unmatched:[{}]};
 assert.equal(personnelReady(data),true);
 assert.deepEqual(professionList(data),["MEDICO GENERAL"]);
 assert.equal(professionValue(records[0]),3);
 assert.equal(professionValue(records[0],"MEDICO GENERAL"),3);
 assert.equal(professionValue(records[0],"OBSTETRA"),0);
 assert.equal(personnelReady({...data,raw_sha256:"bad"}),false);
 assert.equal(personnelReady({...data,quality:{...data.quality,matched_row_rate:.9}}),false);
 assert.equal(personnelReady({...data,records:[...records,{...records[0]}]}),false);
});

test("ENDES anemia source data validates 25 departments plus separate Lima domains",()=>{
 const d=JSON.parse(readFileSync("data/anemia_endes.json","utf8"));
 assert.equal(endesAnemiaReady(d),true);
 assert.equal(d.units.length,27);
 assert.equal(endesAnemiaValue(d,"00",2025).value,34.9);
 assert.equal(endesAnemiaValue(d,"09",2025).value,38.6);
 assert.equal(endesAnemiaValue(d,"09",2025).ci95_lower,32.0);
 assert.equal(endesAnemiaValue(d,"09",2024).ci95_lower,null);
 const scoped=endesAnemiaCsv(d,2025,["09"]);
 assert.equal(scoped.split("\r\n").length,2);
 assert.match(scoped,/Huancavelica/);
 assert.equal(endesAnemiaValue(d,"15M",2025).name,"Lima Metropolitana");
 assert.equal(endesAnemiaValue(d,"15R",2025).name,"Departamento de Lima (excluye Lima Metropolitana)");
 assert.equal(endesAnemiaValue(d,"15",2025),null);
 assert.equal(endesAnemiaReady({...d,units:d.units.slice(1)}),false);
});
test("ENDES export records source and leaves earlier-year uncertainty blank",()=>{
 const d=JSON.parse(readFileSync("data/anemia_endes.json","utf8"));
 const csv=endesAnemiaCsv(d,2024);
 assert.match(csv,/source,license,geographic_level/);
 assert.match(csv,/https:\/\/proyectos\.inei\.gob\.pe/);
 assert.match(csv,/15M/);
 assert.equal(csv.split("\r\n").length,28);
 assert.equal(endesAnemiaValue(d,"09",2024).ci95_lower,null);
});

test("ENDES chronic malnutrition validates official district domains and precision flags",()=>{
 const d=JSON.parse(readFileSync("data/desnutricion_endes.json","utf8"));
 assert.equal(endesNutritionReady(d),true);
 assert.equal(d.units.length,27);
 assert.equal(endesNutritionValue(d,"00",2025).value,12.1);
 assert.equal(endesNutritionValue(d,"09",2025).value,20.3);
 assert.equal(endesNutritionValue(d,"09",2025).ci95_lower,15.9);
 assert.equal(endesNutritionValue(d,"09",2024).ci95_lower,null);
 assert.equal(endesNutritionValue(d,"04",2025).referential,true);
 assert.equal(endesNutritionValue(d,"01",2025).referential,false);
 assert.equal(endesNutritionValue(d,"15M",2025).name,"Lima Metropolitana");
 assert.equal(endesNutritionValue(d,"15R",2025).name,"Departamento de Lima (excluye Lima Metropolitana)");
 assert.equal(endesNutritionValue(d,"15",2025),null);
 const csv=endesNutritionCsv(d,2025,["09"]);
 assert.match(csv,/referential_estimate/);
 assert.match(csv,/desnutrición crónica/);
 assert.match(csv,/15\.9/);
 assert.equal(endesNutritionReady({...d,units:d.units.slice(1)}),false);
 assert.equal(endesNutritionReady({...d,units:d.units.map((u,i)=>i?u:{...u,referential_years:[2030]})}),false);
 assert.equal(endesNutritionReady({...d,source_pdf_sha256:"bad"}),false);
});

test("ENDES maternal indicators validate 27 domains and return only published 2025 precision",()=>{
 const d=JSON.parse(readFileSync("data/salud_materna_endes.json","utf8"));
 assert.equal(maternalReady(d),true);
 for(const key of ["prenatal_first","prenatal_6plus","institutional_birth"])assert.equal(d.indicators[key].units.length,27);
 assert.equal(maternalValue(d,"prenatal_6plus","09",2025).value,92.5);
 assert.equal(maternalValue(d,"prenatal_6plus","09",2025).ci95_lower,90.5);
 assert.equal(maternalValue(d,"prenatal_6plus","09",2024).ci95_lower,null);
 assert.equal(maternalValue(d,"institutional_birth","15",2025),null);
 assert.equal(maternalValue(d,"institutional_birth","15M",2025).value,99.0);
 assert.equal(maternalReady({...d,indicators:{...d.indicators,prenatal_first:{...d.indicators.prenatal_first,units:d.indicators.prenatal_first.units.slice(1)}}}),false);
 const output=maternalCsv(d,"institutional_birth",2025,["09"]);
 assert.equal(output.split(/\r\n/).length,2);
 assert.match(output,/Huancavelica/);
 assert.match(output,/27A/);
});

test("cross-ENDES joins exact departments, excludes national and split Lima, and exports transparent groups",()=>{
 const anemia=JSON.parse(readFileSync("data/anemia_endes.json","utf8"));
 const maternal=JSON.parse(readFileSync("data/salud_materna_endes.json","utf8"));
 const result=endesCrossJoin(anemia,maternal,"prenatal_6plus",2025);
 assert.equal(result.unitCount,24);
 assert.equal(result.rows.some(row=>row.ubigeo==="00"||row.ubigeo==="15"||row.ubigeo==="15M"||row.ubigeo==="15R"),false);
 assert.equal(result.rows.find(row=>row.ubigeo==="09").territory,"Huancavelica");
 assert.equal(result.rows.every(row=>["both","anemia","maternal","neither"].includes(row.group)),true);
 assert.throws(()=>endesCrossJoin(anemia,maternal,"missing",2025));
 const csvText=endesCrossCsv(anemia,maternal,"prenatal_6plus",result);
 assert.equal(csvText.split(/\r\n/).length,25);
 assert.match(csvText,/Departmental medians/);
 assert.match(csvText,/Lima Metropolitana and Lima resto excluded/);
});

test("MEF health investment snapshot validates UBIGEO aggregates and exports its limits",()=>{
 const d=JSON.parse(readFileSync("data/inversion_salud_mef.json","utf8"));
 assert.equal(investmentReady(d),true);
 assert.equal(d.period,2026);
 assert.equal(d.units.length,25);
 assert.equal(d.coverage.health_project_rows,7888);
 assert.equal(d.coverage.mapped_project_rows,7883);
 assert.equal(d.coverage.unmapped_project_rows,5);
 const huancavelica=d.units.find(u=>u.ubigeo==="09");
 assert.equal(huancavelica.department,"HUANCAVELICA");
 assert.equal(huancavelica.projects,299);
 assert.equal(investmentValue(huancavelica,"pim_sum"),131848314);
 assert.equal(investmentValue(huancavelica,"devengado_sum"),85658938.39);
 assert.equal(investmentValue(huancavelica,"other"),null);
 const csvText=investmentCsv(d);
 assert.equal(csvText.split(/\r\n/).length,26);
 const selectedCsv=investmentCsv(d,["09"]);
 assert.equal(selectedCsv.split(/\r\n/).length,2);
 assert.match(selectedCsv,/HUANCAVELICA/);
 assert.doesNotMatch(selectedCsv,/AMAZONAS/);
 assert.match(csvText,/PIM_ANIO_ACTUAL/);
 assert.match(csvText,/dictionary_available/);
 assert.match(csvText,/2026/);
 assert.match(csvText,/ENDES measures 2025/);
 assert.equal(investmentReady({...d,units:d.units.slice(1)}),false);
 assert.equal(investmentReady({...d,source_sha256:"bad"}),false);
});

const beds=JSON.parse(readFileSync("data/camas_hospitalarias_inei.json","utf8"));
test("INEI beds series validates all UBIGEO units, years and totals",()=>{assert.equal(hospitalBedsReady(beds),true);assert.equal(beds.territories.length,25);assert.equal(hospitalBedValue(beds,"09",2022),620);assert.equal(hospitalBedValue(beds,"09",2021),591);assert.equal(hospitalBedValue(beds,"99",2022),null);assert.equal(hospitalBedValue(beds,"09",2026),null);});
test("INEI beds CSV exports a reproducible 2012–2022 department series",()=>{const csv=hospitalBedsCsv(beds,["09"]);assert.match(csv,/ubigeo_departamento,departamento,año/);assert.ok(csv.split(/\r?\n/).some(row=>row.includes("Huancavelica")&&row.includes("2022")&&row.includes("620")));assert.equal(csv.trim().split(/\r?\n/).length,12);assert.match(csv,/sha256_xlsx/);});
test("INEI beds activation rejects a broken national total",()=>{const invalid=structuredClone(beds);invalid.national_total["2022"]+=1;assert.equal(hospitalBedsReady(invalid),false);});
