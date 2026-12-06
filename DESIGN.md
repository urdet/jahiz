---
name: JAHIZ web workspace
description: Emerald and ivory operational workspace for coordinators and administrators
colors:
  emerald-deep: "#003F2F"
  primary: "#126343"
  canvas: "#F5F5F0"
  surface: "#FFFFFF"
  gold: "#EBC342"
  ink: "#18241E"
  muted: "#657167"
  border: "#E4E7DF"
  critical: "#A62D30"
  critical-surface: "#FCECEE"
  soft-green: "#EDF3EE"
  warning-surface: "#FAEFDC"
  warning-ink: "#805C20"
  mobile-primary: "#12332F"
  mobile-gold: "#C58B2B"
  mobile-canvas: "#F7F0E3"
  mobile-surface: "#FFFFFF"
  mobile-ink: "#12332F"
  mobile-border: "#EADFC9"
  mobile-muted: "#71827B"
  mobile-good: "#2D8051"
  mobile-danger: "#B42318"
typography:
  headline:
    fontFamily: "Cairo, sans-serif"
    fontSize: "32px"
    fontWeight: 750
    lineHeight: 1.25
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Cairo, sans-serif"
    fontSize: "18px"
    fontWeight: 650
    lineHeight: 1.4
  body:
    fontFamily: "JahizTajawal, Tajawal, Cairo, sans-serif"
    fontSize: "14px"
    lineHeight: 1.65
  label:
    fontFamily: "JahizTajawal, Tajawal, Cairo, sans-serif"
    fontSize: "13px"
    fontWeight: 600
  metric:
    fontFamily: "JahizTajawal, Tajawal, Cairo, sans-serif"
    fontSize: "33px"
  mobile-body:
    fontFamily: "Cairo"
    fontSize: "17sp"
    fontWeight: 400
    lineHeight: 1.65
  mobile-title:
    fontFamily: "Tajawal"
    fontSize: "34sp"
    fontWeight: 800
    lineHeight: 1.35
  mobile-action:
    fontFamily: "Tajawal"
    fontSize: "26sp"
    fontWeight: 800
    lineHeight: 1.35
  mobile-secondary-action:
    fontFamily: "Tajawal"
    fontSize: "20sp"
    fontWeight: 800
  mobile-navigation:
    fontFamily: "Tajawal"
    fontSize: "14sp"
    fontWeight: 800
rounded:
  control: "10px"
  metric: "16px"
  action-card: "18px"
  panel: "20px"
  feature: "22px"
  mobile-panel: "22dp"
  mobile-action: "14dp"
  mobile-input: "12dp"
spacing:
  compact: "12px"
  card-gap: "16px"
  section-gap: "23px"
  panel-inset: "24px"
  desktop-gutter: "34px"
  mobile-panel-inset: "18dp"
  mobile-gutter: "20dp"
  mobile-gap: "14dp"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.control}"
    padding: "10px 16px"
    height: "42px"
  button-primary-hover:
    backgroundColor: "{colors.emerald-deep}"
  button-outline:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    rounded: "{rounded.control}"
    padding: "10px 16px"
  button-danger:
    backgroundColor: "{colors.critical}"
    textColor: "{colors.surface}"
    rounded: "{rounded.control}"
  panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
  welcome-card:
    backgroundColor: "{colors.emerald-deep}"
    textColor: "{colors.surface}"
    rounded: "{rounded.feature}"
    padding: "25px 29px"
  mobile-button-primary:
    backgroundColor: "{colors.mobile-gold}"
    textColor: "{colors.mobile-ink}"
    typography: "{typography.mobile-action}"
    rounded: "{rounded.mobile-action}"
    height: "60dp"
  mobile-button-secondary:
    textColor: "{colors.mobile-primary}"
    typography: "{typography.mobile-secondary-action}"
    height: "56dp"
  mobile-panel:
    backgroundColor: "{colors.mobile-surface}"
    textColor: "{colors.mobile-ink}"
    rounded: "{rounded.mobile-panel}"
    padding: "18dp"
  mobile-input:
    backgroundColor: "{colors.mobile-surface}"
    textColor: "{colors.mobile-ink}"
    rounded: "{rounded.mobile-input}"
    padding: "14dp 16dp"
  mobile-navigation:
    backgroundColor: "{colors.mobile-surface}"
    typography: "{typography.mobile-navigation}"
---

> Current web authority: [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md), implemented 2026-12-05. Web tokens above are current; historical web prose below is superseded where conflicting. Mobile tokens/context are preserved.


> Historical design context. For the proposed new web direction, use [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md), dated 2026-12-04. Its palette, Cairo/Tajawal typography and horizontal-navigation direction supersede conflicting web settings here. Existing styles and mobile design remain unchanged in Phase 1.


# Design System: JAHIZ web workspace

## Overview

The user-approved reference identity is an emerald and ivory operational workspace. This document captures the implemented coordinator and administrator web application in `web/src/styles.css`, in Operate mode. Warm surfaces, deep green navigation, restrained gold accents and rounded white cards support everyday supervision and clear action.

The web identity replaces the previous charcoal web palette. The current user request rejects the previous Flutter redesign and makes the supplied eight-screen board the mobile visual authority. Its green/gold patterned headers, cream canvas, white cards and distinct screen compositions supersede the prior photo-led mobile treatment and repetitive large app bars. Web tokens remain unchanged; `mobile-*` tokens apply only to Flutter, with sp for text and dp for layout. Active mobile sources are `mobile/lib/reference_ui.dart`, `mobile/lib/reference_screens.dart` and their integration in `mobile/lib/main.dart`; `brand.dart` is no longer the active UI source. Mobile retains RTL, audio, consent and human supervision.

**Key Characteristics:**

- Deep emerald navigation and feature surfaces on an ivory canvas.
- White operational cards with quiet borders and subtle depth.
- Arabic RTL by default, with fully mirrored French and English layouts.
- Clear action hierarchy and explicit semantic alert states.

## Colors

The normative palette is in the frontmatter.

### Primary

Deep emerald anchors the sidebar, welcome card, headings and toast. Operational emerald drives routine actions, progress and links.

### Secondary

Warm gold marks selected language, selected counts and limited feature accents.

### Neutral

Ivory forms the page background and top bar; white forms cards, tables and controls. Green ink serves main copy, warm muted serves supporting text, and warm borders separate surfaces.

Critical red and its pale surface identify critical alerts, errors and destructive actions. Amber warning treatments and pale green routine states retain text labels and icons. Simulation and indicative thresholds remain explicit.

**The Semantic Status Rule.** Severity must remain understandable through a label or icon as well as color. Critical red stays reserved for its semantic role.

### Flutter mobile

Use the prefixed mobile palette sampled from the supplied board: dark green headers and text, gold primary footer actions, cream canvas and white cards. Mobile values are separate from the web palette. Red forms the stop hero and danger states with explicit text and iconography; muted green supports secondary labels and semantic green supports positive status.

## Typography

Manrope and Cairo variable fonts are hosted locally in `web/public/fonts`; retain their OFL licenses. Manrope serves French and English. Cairo takes precedence for Arabic, including Arabic fragments. Arabic removes Latin letter spacing; Arabic main headings use a generous line height (1.7).

The frontmatter records the desktop hierarchy. Main headings reduce to 28px at the intermediate layout and 26px on narrow web screens. Supporting operational text uses 11–12px; controls and navigation typically use 12–13px. Data uses tabular figures where implemented. Georgia supplies the existing logo and prominent metric accents; retain Cairo for Arabic words.

**The Locale Type Rule.** Keep Arabic legible in Cairo and French/English in Manrope, without fetching external fonts.

Flutter uses Tajawal ExtraBold for display, headings and bold labels, with Cairo regular for body copy. Reference-specific principal headings range from 30–40sp; the shared header is 34sp. Body copy is 17–20sp with 1.65 line height; bold type uses 1.35 line height. Primary action labels default to 26sp and navigation labels to 14sp. The former 24sp body rule is superseded. Match each board composition while preserving text scaling and wrapping.

## Layout

The web application is Arabic RTL by default: its fixed sidebar sits on the right. French and English use LTR and mirror the sidebar to the left. Use logical inline properties, start/end alignment and locale-aware directional icons. Isolate numbers, identifiers and mixed-script fragments when needed.

The desktop sidebar is 264px wide; the content has a matching inline-start offset, a fluid maximum width of 1660px and 34px horizontal gutters. The top bar is 76px high. The welcome region uses a roughly 2:1 split, metric cards form five columns, operational panels use a roughly 1.65:1 split, and quick actions form four columns.

At 1200px the sidebar becomes 236px and quick actions use two columns. At 1000px it becomes 218px, welcome and operational panels stack and metrics use three columns. At 700px the sidebar becomes an overlay drawer, the sidebar offset disappears, gutters reduce to 17px and metrics use two columns. Tables remain horizontally scrollable; forms and dialogs adapt to available width. These are responsive web behaviors, not instructions for Flutter mobile.

Flutter follows the eight-screen board in Arabic RTL, with screen-specific patterned headers, overlapping rounded content and a cream single-column canvas. `RefPage` caps width at 540dp with 20dp horizontal gutters; content scrolls inside a safe area while supplied footer actions and navigation sit below it. Gold primary footer actions have a 60dp minimum height; secondary outlined actions have a 56dp minimum. Navigation links programme, session, progress and Hajj. Effort and pain share one face-scale reporting screen. Avoid repeating the old generic app bar or photographic header across the flow. See `docs/mobile-redesign.md` and `docs/mobile-reference-request.md` for the current scope.

## Elevation & Depth

White cards separate from ivory through warm thin borders and subtle shadows. Default panels use `0 3px 5px #35281303, 0 8px 22px #35281304`. Quick actions gain a small upward movement and quiet shadow on hover. Dialogs use a deep emerald scrim and a stronger soft shadow to establish modal depth.

Button transitions are short (180ms). Preserve visible keyboard focus: a 3px warm-gold outline with 3px offset. Respect `prefers-reduced-motion` by removing animations and transitions.

Flutter `RefPanel` uses a white fill and warm border. Its optional elevated variant uses a soft shadow (`#180D2B24`, offset 0/5dp, blur 10dp). Do not import web hover elevation or CSS motion rules into mobile widgets.

## Shapes

Cards have generous, consistent corners: metric cards use 16px, quick actions 18px, standard panels 20px and welcome cards/dialogs 22px. Buttons and inputs use 10px corners. Status badges and the language switch use pill shapes. Thin warm borders define surfaces.

Flutter cards default to 22dp corners with reference-specific larger variants; filled actions use 14dp and inputs/outlined actions 12dp. Two overlapping square outlines form the repeating Islamic pattern, clipped to green headers. Welcome uses a gold arch and geometric Kaaba illustration; preserve the reference geometry and screen silhouettes.

## Components

### Buttons

Primary buttons are emerald with white text, darkening to deep emerald on hover. Outline buttons are white with emerald text and warm borders; ghost actions use emerald text and a pale green hover surface. Destructive buttons use critical red. The gold action inside the emerald welcome card is a contextual feature treatment. Keep visible hover, keyboard focus, pressed and disabled states.

### Cards / Containers

White panels use the shared warm border, rounded corners and subtle shadow. Standard internal padding is approximately 24px. Metric cards, preparation cards, alerts, activity rows and quick actions share the same surface family. The emerald welcome card provides the main contrasting feature surface.

### Inputs / Fields

Inputs are white, warm bordered, rounded, and at least 43px tall in the current web implementation. Labels sit above fields. Search icons and padding use logical inline positions. Preserve readable placeholders, explicit errors and keyboard focus.

### Navigation

The deep emerald sidebar uses pale green text, gold icons, and a lighter emerald selected surface with white text. Selected counts use gold pills. The compact language switch keeps its choices in a stable LTR group while workspace direction changes with locale. Narrow screens use a menu trigger, overlay drawer and scrim.

### Tables and status

Use white tables, softly tinted headers, warm row dividers and quiet hover backgrounds. Keep operational figures aligned and tabular, row actions accessible and overflow scrollable. Alert badges pair text with semantic green, amber or red treatments. Human intervention and stop decisions retain priority over secondary AI explanations. A timer reports elapsed time, never a prescribed duration; no clinical values are assumed.

### Flutter journey components and imagery

`PatternField`, `WelcomeArch`, `KaabaMark`, `RefPanel`, `RefButton`, `RefNavigation` and `DayOrbit` in `reference_ui.dart` implement the board vocabulary. `DayOrbit` defaults to 14 days and uses actual cohort weeks when supplied. The red stop hero remains visually dominant. Assessment references grip, walking, standing, chair rise and timed mobility; `POST /mobile/{pid}/assessment-draft` saves only an intake draft marked `PENDING_REVIEW`, never an authorized clinical `Assessment`. Comparison displays use actual recorded data. Any percentage describes a recorded walking goal, never clinical readiness.

The transparent flat exercise illustration is `mobile/assets/images/exercise-reference.webp`. Welcome uses the board's arch and Kaaba geometry rather than the rejected photographic treatment. The user-supplied white-background logo remains the launcher icon. Older bundled logos, photographs and exercise imagery do not define the active reference system.

## Do's and Don'ts

### Do:

- **Do** apply the emerald and ivory system to coordinator and administrator web screens.
- **Do** mirror the workspace for RTL and LTR locales with logical layout properties.
- **Do** preserve local Cairo/Manrope fonts, visible focus and reduced-motion support.
- **Do** keep critical status and simulation labels explicit.
- **Do** match the supplied eight-screen board using scoped mobile tokens, Tajawal/Cairo, RTL, audio and gold footer actions.
- **Do** preserve actual data, empty states, consent, offline/pending-send behavior and human supervision in all eight mobile flows.

### Don't:

- **Don't** reintroduce charcoal as the web canvas or navigation identity.
- **Don't** use gold as the sole indicator of critical severity.
- **Don't** propagate web card sizes or compact typography into the mobile app.
- **Don't** let decorative accents compete with intervention and stop decisions.

## Registration and cohorts update

### Public landing page reference

The supplied green/gold reference now defines the public homepage: #0B3D2E primary, #D4AF37 accent, #F9F7F1 background, #E8F3EC surfaces, #1F2937 text and #6B7280 muted text. Public headings use Tajawal Bold/ExtraBold and supporting text uses Cairo. The curved photographic hero, two angled phone frames and compact sections intentionally follow the user's reference. Coordinator, administrator and Flutter typography are unchanged by this landing-page update.

The public homepage introduces enrollment, human classification and shared cohort supervision. The current mobile request supersedes the rejected previous redesign and follows the supplied eight-screen board. All current captures in `docs/mobile-reference/*-phone.png` are Flutter widget renders at 390×820, with narrow 320×900 checks at 1.3 text scale. Responsive fixes preserve the full name, place the orbit summary below the ring at large text sizes, stack full-width language controls and display the complete stop word. The final visual review accepts the scoped implementation and responsive fixes. The phone is currently not detected by `adb`; native Android installation, capture and verification remain pending. The final USB debug APK has been built and its endpoint, fonts, logos and illustration verified. Native readiness remains unverified.
