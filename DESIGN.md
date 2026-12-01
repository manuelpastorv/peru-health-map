---
name: Peru Health Map
description: A public health evidence atlas for questions about places in Peru.
colors:
  primary: "#153d5b"
  evidence-focus: "#b7442d"
  neutral-bg: "#f7f8f5"
  neutral-surface: "#ffffff"
  neutral-text: "#172b3a"
  neutral-muted: "#4e626d"
  neutral-border: "#d6dfde"
  map-ground: "#edf1ef"
  control-stroke: "#aabac1"
  selection-tint: "#eaf1f3"
typography:
  headline:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: "clamp(30px, 3.5vw, 48px)"
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "-0.035em"
  body:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: "13px"
    fontWeight: 650
    lineHeight: 1.45
rounded:
  sm: "5px"
  md: "6px"
  panel: "10px"
  question: "12px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "14px"
  lg: "16px"
  xl: "24px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.neutral-surface}"
    rounded: "{rounded.md}"
    padding: "10px 18px"
    height: "48px"
  button-secondary:
    backgroundColor: "{colors.neutral-surface}"
    textColor: "{colors.primary}"
    rounded: "{rounded.md}"
    padding: "7px 12px"
  select:
    backgroundColor: "{colors.neutral-surface}"
    textColor: "{colors.neutral-text}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
    height: "48px"
---

# Design System: Peru Health Map

## Overview

**Creative North Star: "Atlas de evidencia territorial"**

Peru Health Map is a public atlas that helps residents move from a health question to evidence for a place. Its visual language uses familiar map controls, a strong question-first route, and a compact evidence record so the source, period, scope, and limit stay close to the result.

The interface treats administrative records, survey estimates, modeled travel times, historical counts, and hypothetical scenarios as different kinds of evidence. A restrained blue-and-paper palette gives the map room to carry its own data colors. Missing or blocked evidence stays visibly unavailable.

**Key Characteristics:**
- Question and territory selectors precede the map and its evidence summary.
- Source, date, scope, and limitations accompany territorial results.
- Native controls and a restrained cartographic palette keep the interface familiar and legible.

## Colors

The palette pairs deep blue controls with cool paper surfaces, clear dark text, and a small brick accent for focus and emphasis.

### Primary
- **Deep Atlas Blue**: Primary actions, links, selected states, and metric emphasis.
- **Brick Evidence Accent**: Visible keyboard focus and restrained evidence emphasis.

### Neutral
- **Cool Paper**: Main page ground.
- **White Evidence Surface**: Cards, forms, and map frame.
- **Ink Blue**: Main text and form values.
- **Muted Blue Gray**: Explanatory and source text.
- **Fine Blue Gray**: Borders and control strokes.
- **Map Mist**: Neutral map canvas behind geographic layers.
- **Pale Blue Selection**: Selected layer background.

### Named Rules
**The Legend Owns the Map Rule.** Map marks use the colors and meanings of their published legends; interface accents never imply an unrecorded health value.

## Typography

**Display Font:** System UI sans-serif (`system-ui`, with native platform fallbacks)  
**Body Font:** System UI sans-serif  
**Label/Mono Font:** System UI sans-serif; no separate mono face is used.

**Character:** Compact, familiar sans-serif text keeps controls and evidence easy to scan. Headings use weight, scale, and tight spacing rather than a separate display face.

### Hierarchy
- **Headline** (700, responsive 30–48px, 1.1 line-height): The question-first atlas title.
- **Title** (700, 22px, 1.2 line-height): Evidence summaries and panel headings.
- **Body** (400, 16px, 1.55 line-height; up to 72ch in the atlas introduction): Explanations and descriptive copy.
- **Label** (650, 13px, 1.45 line-height): Field labels, map metadata, and source details.

### Named Rules
**The Evidence Reads First Rule.** Keep source and limitation text comfortably readable; do not compress provenance to make room for decorative copy.

## Layout

The desktop atlas sits in a centered, wide shell with a two-column workspace: the map occupies the larger column and the evidence summary and supporting controls occupy the other. The question form spans above both columns. At widths up to 720px, the workspace becomes one column in this order: question and territory form, evidence summary, map, then secondary controls. At 390px and below, the form fields stack vertically. The site shell uses 24px side padding on desktop and 16px on narrow screens.

Spacing is measured in small, practical steps: 6–8px inside compact controls, 14–16px between related areas, and 24px at the outer shell. Map and evidence remain the largest content surfaces; filters and layer options follow as secondary tools.

## Elevation & Depth

The atlas is mostly flat. Full borders, white surfaces, and a slight ground shift separate regions. A low ambient shadow appears on the map frame and map markers to distinguish them from the page ground. Focus is shown with a visible outline, not elevation.

### Shadow Vocabulary
- **Map Frame** (`0 4px 18px #1736470b`): Subtle separation around the primary map surface.
- **Map Marker** (`0 1px 4px #0005`): Small lift for markers and clusters above the map.

### Named Rules
**The Border Before Shadow Rule.** Use surface color and a clear border for structure; keep shadows light and limited to the map.

## Shapes

Controls and panels use restrained, slightly rounded corners: 5–6px on fields and actions, 10px on the map frame, and 12px on the question form. Borders are complete and low contrast. The map itself remains rectangular so the geography and legend define its silhouette.

## Components

### Buttons
- **Shape:** Gently rounded corners (6px).
- **Primary:** Deep blue with white text; the question action is at least 48px tall with 10px 18px padding.
- **Hover / Focus:** Links gain a stronger underline on hover. Keyboard focus uses a 3px visible outline with a 2px offset.
- **Secondary:** White or transparent surface, blue text, and a full border; used for map utilities and exports.

### Cards / Containers
- **Corner Style:** 9–10px for map and evidence panels; the question surface uses 12px.
- **Background:** White over a cool neutral page ground.
- **Shadow Strategy:** Borders define the cards; only the map frame receives a faint shadow.
- **Border:** Full, light blue-gray border.
- **Internal Padding:** 12–16px in atlas panels; larger legacy content panels retain their own established spacing.

### Inputs / Fields
- **Style:** Native selects and text fields on white, with a full blue-gray stroke and 6px corners. The lead question selects are at least 46px tall on mobile and 48px on desktop.
- **Focus:** A 3px brick outline with a 2px offset remains visible for keyboard users.
- **Error / Disabled:** Disabled evidence layers remain visibly muted and cannot be selected.

### Navigation
- **Style:** Compact, bold text links on a white header. The active route is marked by an underline; links wrap into a vertical header arrangement on narrow screens.

### Evidence Summary
The summary names the selected territory, explains what the active source records, and keeps its source cut and limitation beside the map. Metric tiles support the source statement without replacing it.

### Map Layer Option
Numbered layer rows use a clear selected fill and a compact status line. A disabled layer retains its reason and does not imitate an active choice.

## Do's and Don'ts

### Do:
- **Do** put the question, territory, evidence summary, and map in that reading order on a phone.
- **Do** keep source, period, unit, geographic scope, and limits beside the result.
- **Do** use native, labeled controls and a visible keyboard focus outline.
- **Do** preserve the published legend when styling map values.

### Don't:
- **Don't** imply that a registered facility proves current operation or service availability.
- **Don't** use interface accent colors as unlabelled data values.
- **Don't** treat missing or blocked evidence as zero or proof of absence.
- **Don't** hide the source or limitation to make a panel shorter.
