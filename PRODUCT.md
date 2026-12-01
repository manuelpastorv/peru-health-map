# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- Residents and citizens who want to understand what public evidence exists for a health question in a Peruvian territory.
- Public health managers and analysts who need to inspect, compare, and reproduce territorial evidence.

## Product Purpose

Peru Health Map brings verifiable public health evidence into one static, map-first experience. Success means a person can identify what a source says about a question and territory, then reproduce the result from its source, date, method, and limits.

## Positioning

The product links territorial exploration to reproducible public sources and states when evidence is partial or unavailable. It distinguishes registered facilities, survey estimates, historical counts, modeled travel times, and hypothetical scenarios rather than presenting them as interchangeable measures of access.

## Operating Context

The site runs on GitHub Pages at its existing URL. People explore the map, choose a territory and evidence layer, read source and method notes, and may export data. The citizen service guide is a separate route from the evidence atlas. No account is needed.

## Capabilities and Constraints

- The implementation is a static HTML, CSS, and JavaScript application with public data snapshots.
- Preserve the existing map, layer capabilities, filters, exports, citizen guide, sources, simulator, historical demo, and auxiliary tools.
- Use only the validated evidence and scopes documented in the contracts and source records. A registered facility does not prove current operation or availability; survey and historical measures keep their published geographic and time bounds; scenarios remain hypothetical.
- No backend, paid service, API key, personal clinical data, diagnoses, treatment recommendations, or unsourced health claims.
- Preserve the existing GitHub Pages URL and public access.

## Evidence on Hand

The repository contains source contracts, receipts, and validated snapshots under `contracts/`, `docs/`, and `data/`. The map includes RENIPRESS, HISMINSA, ENDES, MEF, INEI hospital-bed series, and MAP Explorer evidence with their documented limitations. No user research, customer testimony, or clinical validation is recorded.

## Product Principles

- Lead with the question a person is trying to answer.
- Show the source, period, unit, and geographic scope beside the evidence.
- Treat missing or blocked evidence as unavailable, never as zero or proof of absence.
- Keep administrative records, estimates, modeled measures, and hypothetical scenarios distinct.
- Make conclusions reproducible from public sources and documented methods.

## Accessibility & Inclusion

The public map should remain usable on desktop and mobile, by keyboard, and with assistive technology. Maintain readable labels, visible focus, semantic controls, and responsive layouts.
