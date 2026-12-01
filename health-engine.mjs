export const fold = x => String(x??"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
export const validPoint = r => typeof r.lat==="number" && Number.isFinite(r.lat) && r.lat>=-19 && r.lat<=1 && typeof r.lng==="number" && Number.isFinite(r.lng) && r.lng>=-82 && r.lng<=-68;
export function registryReady(s){return s?.schema_version===1 && s.status==="validated" && typeof s.snapshot_date==="string" && /^\d{4}-\d{2}-\d{2}$/.test(s.snapshot_date) && /^[a-f0-9]{64}$/.test(s.raw_sha256??"") && Array.isArray(s.records) && s.records.length>=1000 && s.records.length===s.quality?.records && new Set(s.records.map(r=>r.id)).size===s.records.length && s.records.every(r=>typeof r.id==="string"&&r.id&&typeof r.name==="string"&&r.name&&typeof r.department==="string"&&r.department);}
export function filterRecords(records,filters={}){const q=fold(filters.search);return records.filter(r=>["department","province","district","state","facility_type","category"].every(k=>!filters[k]||r[k]===filters[k])&&(!q||fold(r.name+" "+r.id).includes(q)));}
export function breakdown(records,key="department"){const groups=new Map();for(const r of records){const k=r[key]||"No informado";const g=groups.get(k)||{name:k,count:0,mapped:0};g.count++;if(validPoint(r))g.mapped++;groups.set(k,g);}return [...groups.values()].sort((a,b)=>b.count-a.count||a.name.localeCompare(b.name,"es"));}
export function stats(records){return {records:records.length,mapped:records.filter(validPoint).length,active:records.filter(r=>fold(r.state)==="activo").length,unknown:records.filter(r=>!r.state).length};}
const safeCell=v=>{let s=String(v??"");if(/^[\s]*[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};
export function csv(records,metadata){const columns=["id","name","department","province","district","ubigeo","category","classification","facility_type","institution","state","address","hours","lat","lng"];return [columns.concat(["snapshot_date","source","raw_sha256"]).join(","),...records.map(r=>columns.map(k=>safeCell(r[k])).concat([safeCell(metadata.snapshot_date),safeCell(metadata.source),safeCell(metadata.raw_sha256)]).join(","))].join("\r\n");}
function number(x,label,integer=false,min=0,max=Number.MAX_SAFE_INTEGER){if(x===""||x==null||typeof x==="boolean")throw Error(label+": dato requerido");const n=Number(x);if(!Number.isFinite(n)||n<min||n>max||(integer&&!Number.isSafeInteger(n)))throw Error(label+": valor inválido");return n;}
export function compareScenario(input){const target=number(input.target,"Población",true,1),baseline=number(input.baseline,"Atendidos",true,0,target),gap=target-baseline;function calculate(prefix){const slots=number(input[prefix+"_slots"],"Cupos",true),util=number(input[prefix+"_util"],"Utilización",false,0,100),cost=number(input[prefix+"_cost"],"Costo");const at=u=>Math.min(gap,Math.floor(slots*u/100));const additional=at(util);return {slots,util,cost,additional,coverage:(baseline+additional)/target*100,costPer:additional?cost/additional:null,low:at(Math.max(0,util-10)),high:at(Math.min(100,util+10))};}return {kind:"hypothetical_user_inputs",target,baseline,gap,scope:String(input.scope??"").slice(0,160),baselineCoverage:baseline/target*100,a:calculate("a"),b:calculate("b")};}

export function personnelReady(s) {
  return s?.schema_version === 1 &&
    s.status === "validated" &&
    typeof s.snapshot_date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s.snapshot_date) && typeof s.registry_snapshot_date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s.registry_snapshot_date) &&
    /^[a-f0-9]{64}$/.test(s.raw_sha256 ?? "") &&
    /^[a-f0-9]{64}$/.test(s.csv_sha256 ?? "") &&
    Array.isArray(s.records) && s.records.length >= 8000 &&
    s.records.length === s.quality?.linked_facilities &&
    s.quality?.source_rows >= 100000 && s.quality?.matched_row_rate >= 0.99 &&
    s.quality?.departments === 25 && s.quality?.profession_categories > 0 &&
    Array.isArray(s.unmatched) && s.unmatched.length === s.quality?.unlinked_facilities &&
    new Set(s.records.map(r => r.id)).size === s.records.length &&
    s.records.every(r => typeof r.id === "string" && /^[0-9]+$/.test(r.id) &&
      r.profession_counts && typeof r.profession_counts === "object" &&
      Object.entries(r.profession_counts).every(([k,v]) => typeof k === "string" && k.length > 0 && Number.isSafeInteger(v) && v >= 0));
}
export function professionList(s) {
  return [...new Set((s?.records ?? []).flatMap(r => Object.keys(r.profession_counts ?? {})))].sort((a,b) => a.localeCompare(b,"es"));
}
export function professionValue(row, profession="") {
  const counts = row?.profession_counts ?? {};
  if (profession) return Number.isSafeInteger(counts[profession]) ? counts[profession] : 0;
  return Object.values(counts).reduce((sum,n) => sum + (Number.isSafeInteger(n) && n > 0 ? n : 0),0);
}

export function endesAnemiaReady(s) {
  return s?.schema_version === 1 &&
    s.status === "validated" &&
    s.geographic_level === "department" &&
    Array.isArray(s.years) && s.years.join(",") === "2021,2022,2023,2024,2025" &&
    Array.isArray(s.units) && s.units.length === 27 &&
    new Set(s.units.map(r => r.ubigeo)).size === s.units.length &&
    s.units.every(r => typeof r.ubigeo === "string" && /^[0-9]{2}(M|R)?$/.test(r.ubigeo) &&
      typeof r.name === "string" && Array.isArray(r.years) && r.years.length === 5 &&
      r.years.every(v => Number.isFinite(v) && v >= 0 && v <= 100) &&
      Number.isFinite(r.ci95_lower) && Number.isFinite(r.ci95_upper) &&
      r.ci95_lower >= 0 && r.ci95_upper <= 100 && r.ci95_lower <= r.ci95_upper &&
      Number.isFinite(r.cv) && r.cv >= 0 && Number.isSafeInteger(r.n_unweighted) && r.n_unweighted > 0);
}
export function endesAnemiaValue(snapshot, ubigeo, year) {
  if (!endesAnemiaReady(snapshot) || !snapshot.years.includes(Number(year))) return null;
  const row = snapshot.units.find(r => r.ubigeo === String(ubigeo));
  if (!row) return null;
  const index = snapshot.years.indexOf(Number(year));
  return { ...row, year: Number(year), value: row.years[index],
    ci95_lower: Number(year) === 2025 ? row.ci95_lower : null,
    ci95_upper: Number(year) === 2025 ? row.ci95_upper : null,
    cv: Number(year) === 2025 ? row.cv : null,
    n_unweighted: Number(year) === 2025 ? row.n_unweighted : null };
}
export function endesAnemiaCsv(snapshot, year, ubigeos = null) {
  if (!endesAnemiaReady(snapshot) || !snapshot.years.includes(Number(year))) throw Error("ENDES anemia: año inválido");
  const columns = ["ubigeo","territory","indicator","method","year","estimate_percent","ci95_lower","ci95_upper","cv_percent","n_unweighted","source","license","geographic_level"];
  const units = ubigeos ? snapshot.units.filter(r => ubigeos.includes(r.ubigeo)) : snapshot.units;
  return [columns.join(","), ...units.map(r => {
    const v = endesAnemiaValue(snapshot, r.ubigeo, year);
    return [r.ubigeo,r.name,snapshot.indicator,snapshot.method,year,v.value,v.ci95_lower??"",v.ci95_upper??"",v.cv??"",v.n_unweighted??"",snapshot.source_url,snapshot.license,snapshot.geographic_level].map(safeCell).join(",");
  })].join("\r\n");
}

export function endesNutritionReady(s) {
  return s?.schema_version === 1 &&
    s.status === "validated" &&
    s.geographic_level === "department" &&
    /^[a-f0-9]{64}$/.test(s.source_pdf_sha256 || "") && Number.isSafeInteger(s.source_pdf_bytes) && s.source_pdf_bytes > 100000 &&
    Array.isArray(s.years) && s.years.join(",") === "2021,2022,2023,2024,2025" &&
    Array.isArray(s.units) && s.units.length === 27 &&
    new Set(s.units.map(r => r.ubigeo)).size === s.units.length &&
    s.units.every(r => typeof r.ubigeo === "string" && /^[0-9]{2}(M|R)?$/.test(r.ubigeo) &&
      typeof r.name === "string" && Array.isArray(r.years) && r.years.length === 5 &&
      r.years.every(v => Number.isFinite(v) && v >= 0 && v <= 100) &&
      Number.isFinite(r.ci95_lower) && Number.isFinite(r.ci95_upper) &&
      r.ci95_lower >= 0 && r.ci95_upper <= 100 && r.ci95_lower <= r.ci95_upper &&
      Number.isFinite(r.cv) && r.cv >= 0 && Number.isSafeInteger(r.n_unweighted) && r.n_unweighted > 0 &&
      Array.isArray(r.referential_years) && r.referential_years.every(y => s.years.includes(y)));
}
export function endesNutritionValue(snapshot, ubigeo, year) {
  if (!endesNutritionReady(snapshot) || !snapshot.years.includes(Number(year))) return null;
  const row = snapshot.units.find(r => r.ubigeo === String(ubigeo));
  if (!row) return null;
  const index = snapshot.years.indexOf(Number(year));
  return { ...row, year: Number(year), value: row.years[index],
    referential: row.referential_years.includes(Number(year)),
    ci95_lower: Number(year) === 2025 ? row.ci95_lower : null,
    ci95_upper: Number(year) === 2025 ? row.ci95_upper : null,
    cv: Number(year) === 2025 ? row.cv : null,
    n_unweighted: Number(year) === 2025 ? row.n_unweighted : null };
}
export function endesNutritionCsv(snapshot, year, ubigeos = null) {
  if (!endesNutritionReady(snapshot) || !snapshot.years.includes(Number(year))) throw Error("ENDES nutrition: año inválido");
  const columns = ["ubigeo","territory","indicator","method","year","estimate_percent","referential_estimate","ci95_lower","ci95_upper","cv_percent","n_unweighted","source","license","geographic_level"];
  const units = ubigeos ? snapshot.units.filter(r => ubigeos.includes(r.ubigeo)) : snapshot.units;
  return [columns.join(","), ...units.map(r => {
    const v = endesNutritionValue(snapshot, r.ubigeo, year);
    return [r.ubigeo,r.name,snapshot.indicator,snapshot.method,year,v.value,v.referential,snapshot.source_url,snapshot.license,snapshot.geographic_level]
      .flatMap((x,i) => i===6 ? [x, v.ci95_lower??"",v.ci95_upper??"",v.cv??"",v.n_unweighted??""] : [x])
      .map(safeCell).join(",");
  })].join("\r\n");
}

export function maternalReady(s) {
  const expected = ["prenatal_first", "prenatal_6plus", "institutional_birth"];
  return s?.schema_version === 1 && s.status === "validated" &&
    Array.isArray(s.years) && s.years.join(",") === "2021,2022,2023,2024,2025" &&
    expected.every(key => {
      const metric = s.indicators?.[key];
      return metric && typeof metric.label === "string" && typeof metric.definition === "string" &&
        metric.unit === "percent" && Array.isArray(metric.units) && metric.units.length === 27 &&
        new Set(metric.units.map(row => row.ubigeo)).size === metric.units.length &&
        metric.units.every(row => typeof row.ubigeo === "string" && /^[0-9]{2}(M|R)?$/.test(row.ubigeo) &&
          typeof row.name === "string" && Array.isArray(row.years) && row.years.length === 5 &&
          row.years.every(value => Number.isFinite(value) && value >= 0 && value <= 100) &&
          Number.isFinite(row.ci95_lower) && Number.isFinite(row.ci95_upper) &&
          row.ci95_lower >= 0 && row.ci95_upper <= 100 && row.ci95_lower <= row.ci95_upper &&
          Number.isFinite(row.cv) && row.cv >= 0 && Number.isSafeInteger(row.n_unweighted) && row.n_unweighted > 0);
    });
}
export function maternalValue(snapshot, indicator, ubigeo, year) {
  if (!maternalReady(snapshot) || !snapshot.years.includes(Number(year))) return null;
  const metric = snapshot.indicators[indicator];
  if (!metric) return null;
  const row = metric.units.find(unit => unit.ubigeo === String(ubigeo));
  if (!row) return null;
  return { ...row, indicator, year: Number(year), value: row.years[snapshot.years.indexOf(Number(year))],
    ci95_lower: Number(year) === 2025 ? row.ci95_lower : null,
    ci95_upper: Number(year) === 2025 ? row.ci95_upper : null,
    cv: Number(year) === 2025 ? row.cv : null,
    n_unweighted: Number(year) === 2025 ? row.n_unweighted : null };
}
export function maternalCsv(snapshot, indicator, year, ubigeos = null) {
  if (!maternalReady(snapshot) || !snapshot.years.includes(Number(year)) || !snapshot.indicators[indicator]) throw Error("ENDES materno: selección inválida");
  const metric = snapshot.indicators[indicator];
  const columns = ["ubigeo","territory","indicator","definition","year","estimate_percent","ci95_lower","ci95_upper","cv_percent","n_unweighted","source","license","geographic_level","source_table"];
  const units = ubigeos ? metric.units.filter(row => ubigeos.includes(row.ubigeo)) : metric.units;
  return [columns.join(","), ...units.map(row => {
    const value = maternalValue(snapshot, indicator, row.ubigeo, year);
    return [row.ubigeo,row.name,metric.label,metric.definition,year,value.value,value.ci95_lower??"",value.ci95_upper??"",value.cv??"",value.n_unweighted??"",snapshot.source_url,snapshot.license,row.geographic_level??"department_domain",metric.table].map(safeCell).join(",");
  })].join("\r\n");
}

function median(values) {
  const sorted = [...values].sort((a,b)=>a-b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid-1] + sorted[mid]) / 2;
}
export function endesCrossJoin(anemia, maternal, maternalIndicator, year) {
  const y = Number(year);
  if (!endesAnemiaReady(anemia) || !maternalReady(maternal) ||
      !anemia.years.includes(y) || !maternal.years.includes(y) ||
      !maternal.indicators[maternalIndicator]) throw Error("Cruce ENDES: selección o fuente inválida");
  // Perú is a national estimate; Lima has two ENDES domains and no single department estimate.
  const candidates = anemia.units.filter(row => /^[0-9]{2}$/.test(row.ubigeo) && row.ubigeo !== "00" && row.ubigeo !== "15")
    .map(a => {
      const m = maternal.indicators[maternalIndicator].units.find(row => row.ubigeo === a.ubigeo);
      if (!m) return null;
      const av = endesAnemiaValue(anemia,a.ubigeo,y), mv = maternalValue(maternal,maternalIndicator,m.ubigeo,y);
      if (!av || !mv) return null;
      return {ubigeo:a.ubigeo,territory:a.name,anemia:av.value,maternal:mv.value};
    }).filter(Boolean);
  if (candidates.length < 20) throw Error("Cruce ENDES: cobertura departamental insuficiente");
  const anemiaMedian = median(candidates.map(row=>row.anemia));
  const maternalMedian = median(candidates.map(row=>row.maternal));
  const rows = candidates.map(row => {
    const anemiaHigh = row.anemia > anemiaMedian;
    const maternalLow = row.maternal < maternalMedian;
    const group = anemiaHigh && maternalLow ? "both"
      : anemiaHigh ? "anemia" : maternalLow ? "maternal" : "neither";
    return {...row, anemiaHigh, maternalLow, group};
  });
  return {year:y,maternalIndicator,anemiaMedian,maternalMedian,geographicLevel:"department",unitCount:rows.length,rows};
}
export function endesCrossCsv(anemia, maternal, maternalIndicator, result) {
  const expected = endesCrossJoin(anemia,maternal,maternalIndicator,result?.year);
  if (!result || expected.unitCount !== result.unitCount || expected.anemiaMedian !== result.anemiaMedian ||
      expected.maternalMedian !== result.maternalMedian) throw Error("Cruce ENDES: resultado no coincide con las fuentes");
  const columns=["ubigeo","territory","year","anemia_indicator","anemia_percent","anemia_median_percent","maternal_indicator","maternal_percent","maternal_median_percent","descriptive_group","source_level","anemia_source","maternal_source","classification_method","limitations"];
  return [columns.join(","),...expected.rows.map(row=>[
    row.ubigeo,row.territory,result.year,anemia.indicator,row.anemia,result.anemiaMedian,
    maternal.indicators[maternalIndicator].label,row.maternal,result.maternalMedian,row.group,
    "department",anemia.source_url,maternal.source_url,
    "Departmental medians for the selected year; anemia high means value > median; maternal low means value < median.",
    "Descriptive survey comparison; not a policy threshold, causal effect, clinical outcome, or provincial/district estimate. Lima Metropolitana and Lima resto excluded from polygons."
  ].map(safeCell).join(","))].join("\r\n");
}

export function investmentReady(s) {
  const covered = s?.coverage?.mapped_project_rows;
  const units = s?.units;
  return s?.schema_version === 1 && s.status === "validated" &&
    Number.isInteger(s.period) && s.period >= 2000 &&
    /^[a-f0-9]{64}$/.test(s.source_sha256 ?? "") &&
    typeof s.source_url === "string" && s.source_url.startsWith("https://") &&
    Array.isArray(units) && units.length === 25 &&
    new Set(units.map(u => u.ubigeo)).size === 25 &&
    units.every(u => /^[0-9]{2}$/.test(u.ubigeo) &&
      typeof u.department === "string" && Number.isInteger(u.projects) && u.projects > 0 &&
      u.pim_rows === u.projects && u.devengado_rows === u.projects &&
      Number.isFinite(Number(u.pim_sum)) && Number(u.pim_sum) >= 0 &&
      Number.isFinite(Number(u.devengado_sum)) && Number(u.devengado_sum) >= 0) &&
    Number.isInteger(covered) && covered === units.reduce((sum, u) => sum + u.projects, 0) &&
    s.coverage.health_project_rows >= covered &&
    s.financial_fields?.pim === "PIM_ANIO_ACTUAL" &&
    s.financial_fields?.devengado === "DEV_ANIO_ACTUAL" &&
    Array.isArray(s.limitations) && s.limitations.length >= 4;
}
export function investmentValue(unit, indicator) {
  if (!unit || !["projects", "pim_sum", "devengado_sum"].includes(indicator)) return null;
  const value = indicator === "projects" ? unit.projects : Number(unit[indicator]);
  return Number.isFinite(value) && value >= 0 ? value : null;
}
export function investmentCsv(snapshot, ubigeos = null) {
  if (!investmentReady(snapshot)) throw Error("MEF: instantánea territorial no validada");
  const selected = ubigeos === null ? snapshot.units : snapshot.units.filter(unit => new Set(ubigeos).has(unit.ubigeo));
  const columns = ["ubigeo", "department", "period", "project_count", "pim_s", "devengado_s", "pim_source_field", "devengado_source_field", "source_last_modified", "retrieved_at", "source_url", "source_sha256", "license", "geography_rule", "indicator_rule", "dictionary_available", "limitations"];
  return [columns.join(","), ...selected.map(unit => [
    unit.ubigeo, unit.department, snapshot.period, unit.projects, unit.pim_sum, unit.devengado_sum,
    snapshot.financial_fields.pim, snapshot.financial_fields.devengado, snapshot.source_last_modified,
    snapshot.retrieved_at, snapshot.source_url, snapshot.source_sha256, snapshot.license,
    snapshot.geography_rule, snapshot.indicator_rule, snapshot.dictionary_availability.available,
    snapshot.limitations.join(" ")
  ].map(safeCell).join(","))].join("\r\n");
}
\nexport function hospitalBedsReady(data) {
  const years = Array.from({length: 11}, (_, i) => String(2012 + i));
  const expected = Array.from({length: 25}, (_, i) => String(i + 1).padStart(2, "0"));
  const units = data?.territories;
  if (data?.schema_version !== 1 || data.status !== "validated" ||
      data.publisher !== "Instituto Nacional de Estadística e Informática (INEI)" ||
      !Array.isArray(units) || units.length !== 25 ||
      JSON.stringify(units.map(unit => unit.ubigeo).sort()) !== JSON.stringify(expected) ||
      !/^[a-f0-9]{64}$/.test(data?.source_sha256?.xlsx || "") ||
      !/^[a-f0-9]{64}$/.test(data?.source_sha256?.pdf || "") ||
      !data.national_total || years.some(year => !Number.isInteger(data.national_total[year]))) return false;
  if (!units.every(unit => typeof unit.department === "string" && years.every(year =>
      Number.isInteger(unit.values?.[year]) && unit.values[year] > 0))) return false;
  return years.every(year =>
    units.reduce((sum, unit) => sum + unit.values[year], 0) === data.national_total[year]);
}
export function hospitalBedValue(data, ubigeo, year) {
  if (!hospitalBedsReady(data) || !/^(0[1-9]|1[0-9]|2[0-5])$/.test(String(ubigeo)) ||
      !/^(201[2-9]|202[0-2])$/.test(String(year))) return null;
  const unit = data.territories.find(item => item.ubigeo === String(ubigeo));
  const value = unit?.values?.[String(year)];
  return Number.isInteger(value) && value > 0 ? value : null;
}
export function hospitalBedsCsv(data, ubigeos = null) {
  if (!hospitalBedsReady(data)) throw Error("INEI: serie de camas hospitalarias no validada");
  const selected = ubigeos === null ? data.territories :
    data.territories.filter(unit => new Set(ubigeos).has(unit.ubigeo));
  const columns = ["ubigeo_departamento", "departamento", "año", "camas_hospitalarias_registradas", "fuente", "serie_fuente", "sha256_xlsx", "sha256_pdf", "nota_metodologica"];
  const rows = selected.flatMap(unit => Object.entries(unit.values).map(([year, value]) => [
    unit.ubigeo, unit.department, year, value, data.publisher, data.dataset,
    data.source_sha256.xlsx, data.source_sha256.pdf, data.value_rule
  ].map(safeCell).join(",")));
  return [columns.join(","), ...rows].join("\r\n");
}
