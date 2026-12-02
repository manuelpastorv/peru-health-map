## Direction contract

THESIS: Peru Health Map helps a resident answer a common question quickly: what health evidence is recorded for this territory, by which source, and with what limits? The question, territory and map lead the page; evidence context stays beside the result.

OWN-WORLD: Use warm paper, dark blue ink, atlas blue for actions and a restrained terracotta question rail. Newsreader gives the title and establishment names an editorial voice; familiar system sans-serif keeps controls and source metadata legible. Rules, aligned columns and native controls create structure. Map layers retain the colors and meanings of their own legends.

STORY: Choose a health question and territory, read the mapped evidence and its counts, then inspect its source, date, scope and limitation. Supporting layers and the establishment register follow. A registration record is not a claim that a service is currently operating. Missing evidence is visibly unavailable, never shown as zero.

FIRST VIEWPORT: The 390 × 844 mobile capture shows the question and territory controls, source/date/limit summary and counts before the map begins at y=534. At 320px, the map begins at y=652 without horizontal overflow. At desktop, the map is the dominant surface beside the territory evidence summary. The first viewport prioritizes the common task and makes the next action obvious; full source detail remains available through the page.

FORM: The implemented route is question → territory → evidence. The default question is “Establecimientos de salud”; the existing validated layer and territory selector drive the result. The summary keeps the source and limitations close to the map; native expandable rows reveal establishment details without turning the register into a long wall of cards.

FINISH: PHA-040 uses actual app screenshots in `docs/evidence/PHA-040/`, a local Newsreader font with its OFL license, and a verified small-screen reading order. The map, data sources, published legends, filters, exports and caveats remain governed by the existing product contract.
