---
name: Peru Health Map
description: An editorial public-health atlas for reading territorial evidence in Peru.
colors:
  atlas-blue: "#164c62"
  terracotta: "#b64b32"
  focus-deep: "#9b3b24"
  paper: "#f4f2eb"
  paper-white: "#fffefa"
  ink: "#182d3b"
  muted-ink: "#465e68"
  rule: "#cbd6d7"
  pale-green: "#e6efed"
  map-ground: "#e3e9e6"
  control-stroke: "#9eafb5"
  selected-row: "#e4ece8"
typography:
  display:
    fontFamily: "Newsreader, Georgia, serif"
    fontSize: "clamp(32px, 8vw, 52px)"
    fontWeight: 550
    lineHeight: 1.02
    letterSpacing: "-0.035em"
  body:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
  functional-small:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: "11px"
    fontWeight: 450
    lineHeight: 1.35
rounded:
  none: "0px"
  control: "2px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "13px"
  lg: "18px"
  shell: "28px"
components:
  button-primary:
    backgroundColor: "{colors.atlas-blue}"
    textColor: "{colors.paper-white}"
    rounded: "{rounded.control}"
    padding: "10px 16px"
    height: "44px"
  select-native:
    backgroundColor: "{colors.paper-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "7px 8px"
    height: "44px"
---

# Design System: Peru Health Map

## Overview

**Creative North Star: "Una lectura clara y reproducible de evidencia pública por territorio"**

The atlas pairs a quiet paper ground and editorial serif headings with familiar sans-serif controls. A direct question form leads into a large map and a compact evidence record; lines, column placement, and typographic hierarchy organize the page instead of a stack of identical cards.

The editorial voice gives the map a distinct identity while keeping source metadata and limits readable. The map's data colors retain their own legends. On phones, the territory summary and counts appear before the map; long establishment records stay compact until a person opens a row.

**Key Characteristics:**
- Newsreader headings and establishment names are served from the project; controls and supporting text use the system sans-serif stack.
- Warm paper, ink, atlas blue, and terracotta frame the existing cartographic data colors.
- Fine rules and dense, expandable rows replace repeated rounded cards in the atlas.

## Colors

The interface uses warm paper and dark ink as its base, atlas blue for navigation and actions, and terracotta for the question rail and keyboard focus.

### Primary
- **Atlas Blue**: Main action, map links, metrics, and active navigation.
- **Terracotta**: Question-form rail and evidence emphasis.
- **Deep Focus Terracotta**: Visible keyboard focus outline.

### Neutral
- **Warm Paper**: Page ground.
- **Soft White Paper**: Navigation, controls, and evidence surfaces.
- **Blue Black Ink**: Main text and headings.
- **Muted Ink**: Source, location, and supporting text.
- **Pale Rule**: Fine dividers between editorial regions and rows.
- **Map Ground**: Neutral base beneath geographic tiles.
- **Control Stroke**: Select and input outlines.
- **Pale Selection**: Selected map layer row.
- **Soft Green Paper**: Header navigation hover and selected evidence states.

### Named Rules
**The Map Keeps Its Legend Rule.** Interface colors frame the map; data marks continue to use their documented layer colors and meanings.

## Typography

**Display Font:** Newsreader, loaded from the local `assets/fonts/Newsreader-Variable.ttf` file, with Georgia and serif fallbacks.
**Body Font:** System UI sans-serif (`system-ui`, with native platform fallbacks).
**Label/Mono Font:** System UI sans-serif; numbers use tabular figures where the interface compares counts.

**Character:** Newsreader adds an editorial, geographic character to the atlas title, panel headings, wordmark, and establishment names. System sans-serif remains on fields, navigation, result metadata, and long-form explanation so those controls keep familiar proportions.

### Hierarchy
- **Display** (550, 34–52px desktop and 32–39px mobile, 1.02 line-height): The atlas title and main evidence heading.
- **Headline** (550, 24–27px, 1.15 line-height): Territory summary, results heading, and sidebar panel headings.
- **Title** (600, 18–19px, 1.15 line-height): Expandable establishment names.
- **Body** (400, 14–16px, 1.4–1.5 line-height): Explanations, source limits, and facility details.
- **Label** (600–700, 12–14px): Question and territory labels, navigation, and map metadata.
- **Compact metadata** (450, 11–12px, 1.25–1.4 line-height): Secondary layer status, counts, location lines, and small source details. 11px is the smallest size used in the current atlas.

### Named Rules
**The Eleven Pixel Floor Rule.** Do not reduce atlas text below the existing 11px compact-metadata size; keep essential directions and controls at their larger observed sizes.

**The Two Voice Rule.** Use locally served Newsreader for editorial headings and establishment names; keep functional controls and supporting evidence in system sans-serif.

## Layout

On desktop, the centered atlas spans a wide shell. The question and territory form runs across the workspace, followed by a two-column region: the map takes the larger left column, and the evidence summary, metrics, and layer list sit on the right. Establishment results follow below as a single ruled list with details opened on demand.

At 720px and below, the order becomes question form, territory summary and metrics, map, then secondary controls and results. At 360px and below, the question and territory fields stack and the layer/filter lists become one column. The navigation remains a horizontally scrollable row. At 230px, the three summary metrics also stack. Captures at 390px, 320px, and 200% text zoom show vertical reflow rather than a multi-column desktop squeeze; larger zoom naturally requires more vertical scrolling.

The shell uses 28px side insets on wide screens, 22px below 900px, 18px below 720px, and 14px below 360px. Fine spacing ranges from 4–8px for compact controls to 13–18px between related regions.

## Elevation & Depth

The atlas surface is flat and editorial. Horizontal rules and background changes define sections; the main map has no card shadow. A soft shadow is retained only on the floating scenario drawer, where it separates the overlay from the page beneath it. Keyboard focus uses an outline rather than a shadow.

### Shadow Vocabulary
- **Scenario Drawer** (`0 12px 35px #172b2830`): Separates the fixed, scrollable scenario overlay from the atlas.

### Named Rules
**The Rule Before the Shadow Rule.** Use lines and paper changes for ordinary structure; reserve elevation for the floating scenario drawer.

## Shapes

Atlas panels and result rows are mostly square-edged. Native select controls and buttons use a 2px corner radius; the question surface is an open form marked by a narrow terracotta rail and bottom rule rather than a filled card. Establishment rows are separated by horizontal lines and open with native `details` and `summary` behavior. The map and evidence panels remain rectangular.

## Components

### Buttons
- **Shape:** Almost square corners (2px).
- **Primary:** Atlas blue with white text; the main question action is at least 44px tall with 10px 16px padding.
- **Hover / Focus:** Navigation links receive a pale-green fill on hover or when current. Keyboard focus uses a 3px deep-terracotta outline with a 3px offset.
- **Secondary:** Transparent paper surface with a full blue-gray outline and blue text.

### Cards / Containers
- **Corner Style:** Usually square; no repeated rounded-card pattern in the atlas.
- **Background:** Warm page paper, soft white header and native controls, transparent panels.
- **Shadow Strategy:** Flat atlas; see Elevation & Depth for the scenario overlay.
- **Border:** Thin rules divide the evidence summary, map frame, layer list, and result rows.
- **Internal Padding:** Compact; typically 8–13px for atlas controls and rows, with 18px for general result metrics.

### Inputs / Fields
- **Style:** Native select and search controls on soft white, with a full muted stroke and 2px corners. Main question selects are 46px tall on desktop and 44px on mobile; secondary selects are at least 43–44px tall.
- **Focus:** A 3px deep-terracotta outline with 3px offset.
- **Error / Disabled:** Native disabled layer rows retain their label and muted reason; unavailable evidence is not styled as an active result.

### Navigation
- **Style:** Bold system sans-serif links on a soft-white sticky header. Current and hovered links use a pale-green field. Below 720px, links stay in a horizontally scrollable single row.

### Territory Evidence Summary
On desktop, the transparent territory summary sits beside the map and carries its own source date, limit, and three count columns. On mobile, it moves above the map; fine rules keep the source and counts connected without turning them into a stack of cards.

### Establishment Result Row
The list shows an establishment name and location in a compact summary row. Opening the row reveals its existing registry fields, schedule, and map link. A plus/minus indicator shows the disclosure state.

## Do's and Don'ts

### Do:
- **Do** preserve the reading order: question and territory, source summary and counts, map, supporting layers, then establishment rows.
- **Do** keep the smallest atlas text at or above its observed 11px metadata size; use larger text for essential directions and controls.
- **Do** preserve Newsreader as a locally served display face and system sans-serif for functional text.
- **Do** keep source, date, scope, and limits adjacent to the territory result.
- **Do** keep native select, search, and disclosure controls, with visible keyboard focus.

### Don't:
- **Don't** turn the atlas into repeated rounded cards or add decorative badges to its first-view flow.
- **Don't** use interface accents to imply map values that are absent from the source legend.
- **Don't** make smaller text or dense layout hide source limits, result controls, or expandable record details.
- **Don't** describe a RENIPRESS record as proof of current operation or availability.
