import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const html=readFileSync("index.html","utf8");
test("map is the primary route and presents the question-first evidence path",()=>{assert.match(html,/<section id="atlas" class="view">/);assert.match(html,/¿Qué evidencia existe sobre salud en tu territorio\?/);assert.match(html,/id="question-path"/);assert.match(html,/id="quick-question"/);assert.match(html,/Ver evidencia en el mapa/);assert.equal((html.match(/class="layer-option/g)||[]).length,10);});
test("unsupported thematic layers stay gated and ENDES years are available",()=>{assert.equal((html.match(/class="layer-option" disabled aria-disabled="true"/g)||[]).length,2);assert.match(html,/id="accessibility-layer"[^>]*aria-pressed="false"/);assert.match(html,/id="personnel-layer"[^>]*disabled aria-disabled="true"/);for(const year of ["2021","2022","2023","2024","2025"])assert.match(html,new RegExp("<option"+(year==="2025"?" selected":"")+">"+year+"<\\/option>"));assert.match(html,/ENDES publica anemia infantil y tres indicadores maternos/);assert.match(html,/id="open-scenario"/);assert.match(html,/class="scenario-drawer"/);assert.match(html,/id="close-scenario"/);});
test("search and geographic selectors stay inside map workspace",()=>{for(const id of ["map","search","department","province","district","territory-title","territory-description","territory-source"])assert.match(html,new RegExp('id="'+id+'"'));});
test("legacy public sections and non-clinical disclosure remain reachable",()=>{for(const path of ["#atencion","#fuentes","No es un portal gubernamental"])assert.ok(html.includes(path));});


test("ENDES crossing is a map-linked analysis with transparent controls and Lima caveat",()=>{for(const id of ["open-cross","cross-controls","cross-maternal-indicator","cross-year","cross-panel","cross-chart","cross-rows"])assert.match(html,new RegExp('id="'+id+'"'));assert.match(html,/medianas simples/i);assert.match(html,/Lima Metropolitana y Lima resto/);});

test("MEF investment layer is enabled with its declared scope and safeguards",()=>{assert.match(html,/id="investment-layer" class="layer-option" data-layer="investment"/);for(const id of ["investment-controls","investment-indicator","investment-panel","investment-metrics","investment-rows","investment-legend"])assert.match(html,new RegExp('id="'+id+'"'));assert.match(html,/Corte financiero 2026/);assert.match(html,/no estuvo disponible en el corte/);});
