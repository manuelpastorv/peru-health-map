#!/usr/bin/env node
// PHA-018: download the official aggregate report for provenance and checksum only.
const fs = require("node:fs");
const crypto = require("node:crypto");

const source = "https://proyectos.inei.gob.pe/endes/2025/ppr/Informe_Indicadores_de_Resultados_de_los_Programas_Presupuestales_ENDES_2025.pdf";
const output = "candidate/inei_endes_2025_ppr.pdf";
const auditOutput = "candidate/pha018_source_audit.json";

(async () => {
  fs.mkdirSync("candidate", { recursive: true });
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 90000);
  try {
    const response = await fetch(source, { redirect: "follow", signal: controller.signal });
    if (!response.ok) throw new Error("Official report returned HTTP " + response.status);
    const bytes = Buffer.from(await response.arrayBuffer());
    if (bytes.length < 100000 || bytes.length > 50000000) throw new Error("Official PDF size outside expected bounds: " + bytes.length);
    if (bytes.subarray(0, 5).toString("ascii") !== "%PDF-") throw new Error("Official report response is not a PDF");
    const sha256 = crypto.createHash("sha256").update(bytes).digest("hex");
    fs.writeFileSync(output, bytes);
    const report = {
      contract: "PHA-018",
      source_url: source,
      final_url: response.url,
      retrieved_at_utc: new Date().toISOString(),
      http_status: response.status,
      content_type: response.headers.get("content-type"),
      bytes: bytes.length,
      sha256,
      pdf_header: bytes.subarray(0, 12).toString("ascii"),
      decision: "official source artifact; data remains aggregate and is not re-parsed from PDF in this step"
    };
    fs.writeFileSync(auditOutput, JSON.stringify(report, null, 2) + "\n");
    console.log("PHA018_SOURCE_AUDIT=" + JSON.stringify(report));
  } finally {
    clearTimeout(timer);
  }
})().catch(error => {
  console.error(JSON.stringify({ contract: "PHA-018", error: String(error.message || error) }));
  process.exitCode = 1;
});
