import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const html=readFileSync("index.html","utf8");
test("map is the primary route and presents all target layers",()=>{assert.match(html,/<section id="atlas" class="view">/);assert.match(html,/La salud del Perú, territorio por territorio/);assert.equal((html.match(/class="layer-option/g)||[]).length,10);});
test("unsupported thematic layers and historical years remain unavailable",()=>{assert.equal((html.match(/class="layer-option" disabled aria-disabled="true"/g)||[]).length,7);assert.match(html,/id="personnel-layer"[^>]*disabled aria-disabled="true"/);assert.equal((html.match(/type="button" disabled>20(?:20|22|24|26)/g)||[]).length,4);assert.match(html,/El personal de consulta externa tiene un único corte/);assert.match(html,/id="open-scenario"/);assert.match(html,/class="scenario-drawer"/);assert.match(html,/id="close-scenario"/);});
test("search and geographic selectors stay inside map workspace",()=>{for(const id of ["map","search","department","province","district","territory-title","territory-description","territory-source"])assert.match(html,new RegExp('id="'+id+'"'));});
test("legacy public sections and non-clinical disclosure remain reachable",()=>{for(const path of ["#atencion","#fuentes","No es un portal gubernamental"])assert.ok(html.includes(path));});

