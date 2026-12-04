---
name: LYASKOVSKY
description: Contemporary Tech Editorial for a business software engineering studio
colors:
  paper: "#ffffff"
  white: "#ffffff"
  tint: "#edf6fc"
  ivory: "#f5f8fc"
  ink: "#18242f"
  muted: "#5a6c79"
  line: "#dae5ed"
  dark: "#f6faff"
  dark-line: "#d7e3ec"
  accent: "#0872c7"
  accent-strong: "#0865b1"
  accent-light: "#e5f3ff"
  text-light: "#18242f"
  dark-muted: "#5a6c79"
typography:
  display:
    fontFamily: "Onest, Manrope, Arial, sans-serif"
    fontSize: "clamp(52px, 5.1vw, 79px)"
    fontWeight: 600
    lineHeight: 1.055
    letterSpacing: "-0.04em"
  headline:
    fontFamily: "Onest, Manrope, Arial, sans-serif"
    fontSize: "clamp(43px, 4.4vw, 64px)"
    fontWeight: 600
    lineHeight: 1.12
    letterSpacing: "-0.038em"
  body:
    fontFamily: "Onest, Manrope, Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.75
  label:
    fontFamily: "Onest, Manrope, Arial, sans-serif"
    fontSize: "12px"
    fontWeight: 700
rounded:
  square: "0px"
  pill: "999px"
spacing:
  sm: "8px"
  md: "16px"
  lg: "32px"
  section: "clamp(90px, 9vw, 138px)"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.white}"
    rounded: "{rounded.pill}"
    padding: "15px 22px 15px 25px"
  button-primary-hover:
    backgroundColor: "#075da4"
    textColor: "{colors.white}"
    rounded: "{rounded.pill}"
  button-outline:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "15px 22px"
---

# Design System: LYASKOVSKY

## Overview

**Creative North Star: "Contemporary Tech Editorial"**

LYASKOVSKY uses the language of a technically literate editorial design studio to discuss engineering services. Clear offers, functional schematics and business outcomes carry the visual weight. The whole site is light-themed: white hero, white header and footer, with restrained off-white and ice-blue fields between sections. The colorful 3D hero model sits over a very subtle cool halo, never a dark card.

The wordmark and monogram were refreshed for the light interface. The recognizable original L silhouette is retained but sharpened: a flat tech-blue main L, a pale blue internal stroke, graphite outlined letters and a matching blue full stop. All logo paths are native vectors, not generated raster typography; the original gold version stays in the asset folder for rollback. Interactive accents use the same sober tech blue. The hero render is deliberately restrained pearl-silver, with two powder-blue cards, a faint blue data-cylinder glow and a tiny champagne status indicator. The architecture is read through real connected physical components, not saturated color.

**Key Characteristics:**
- Strong Cyrillic headlines, readable copy, asymmetric editorial grids and a bright first-screen silhouette.
- Clear service names and concise explanations replace decorative numbering and jargon labels.
- Alternating white, off-white and pale ice-blue surfaces with purposeful section contrast.
- Rules and spatial grouping instead of decorative card stacks; one pale-blue “Примеры решений” area compares two plainly labelled conceptual scenarios.
- One dominant CTA per decision point.

## Colors

### Primary
- **Graphite Ink:** the headline, main controls and primary text on light surfaces.
- **Cool Paper:** a supporting editorial surface; the opening is white.

### Secondary
- **Tech Blue:** `#0872c7` on primary buttons; `#0865b1` for accessible accent text on white.
- **Ice Blue:** `#e5f3ff` for subtle light fields and hover states.

### Neutral
- **Open White:** services and the combined engineering/process section.
- **Ice Blue Tint:** the portfolio, About and contact sections.
- **Quiet Neutral:** the About chapter, with a faint cool tint.
- **Quiet Line:** thin rules for typographic lists and table-like structures.
- **Pale Cool Contrast:** solutions and contact remain light, distinct from their white neighbors. The two examples use an editorial divider, not decorative mockup cards.
- **Subdued Copy:** supporting body text, always checked for legibility.

**The Rare Accent Rule.** Blue calls attention to actions, relevant technology and a few labels. Avoid large saturated blocks that compete with project evidence. The logo uses the same blue sparingly in its symbol and terminal dot.

## Typography

**Display Font:** Onest with Manrope/Arial fallbacks.

**Body Font:** Onest with Manrope/Arial fallbacks.

**Character:** clear, wide enough for Cyrillic, contemporary rather than sci-fi. The desktop hero uses the display role; section titles step down visibly, then service headings and explanatory body text.

**The Plain Claim Rule.** Headlines say what is developed or what problem is solved, never relying on decorative technology jargon.

## Brand assets

- `dist/assets/lyaskovsky-logo-v3.svg`: production horizontal mark; graphite vector wordmark plus blue L and dot, optimized for light backgrounds.
- `dist/assets/lyaskovsky-logo-v3.png`: transparent 1900px raster export for sharing.
- `dist/assets/lyaskovsky-mark-v3.svg`: standalone icon.
- `dist/assets/lyaskovsky-mark-v3.png`: transparent 512px mark for avatars and profiles.
- `dist/assets/favicon-v3.png`: transparent 64px favicon fallback.
- `dist/assets/lyaskovsky-logo.svg`: previous champagne-gold lockup retained as an unmodified backup, not used by the live light-themed page.

Do not typeset the wordmark with a runtime font, add gradients/glows or stretch the lockup out of proportion. Preserve the horizontal padding and the blue L silhouette.

## Layout

The outer container is capped at 1420px with responsive side padding. The first viewport uses a content-dominant white asymmetric split; the ink headline, blue AI phrase and primary CTA are on the left, an unframed physical system model on the right. The hero ends directly into the services chapter, without duplicated category labels or image metadata. The catalogue is four concise unnumbered rows, each with one understandable business deliverable.

The “Примеры решений” chapter sits directly after services on a pale ice-blue surface. It has exactly two concise, purely conceptual product scenarios, “Корпоративная система” and “AI-помощник,” in an editorial two-column comparison, with explicit disclosure that neither is a shipped LYASKOVSKY client project. Decorative “01 / topic” labels and repetitive tag strings were removed. An older professional-experience example and its mockups remain in the asset folder but are not shown, as the owner requested these two product examples instead. The three-step “Как мы работаем” section presents actions without leading counters. About retains real team photos and a brief description. A distinct, compact white “Разработка на субподряде” chapter addresses IT agencies and integrators, offering backend/API, web and AI modules with realistic handoff/NDA terms. Contact offers equal-height pill actions for Telegram and telephone, a direct email link and a short name/email/task form on a white panel. Seven chapters total: offer, services, examples, process, team, subcontracting, contact.

At 900px the hero, combined process and contact become one column. At 650px the two solution examples and service rows stack, preserving reading order. The team photo stagger returns to a flat line on narrow screens. All core information is immediately visible without tabs.

## Elevation & Depth

Flat by default: page hierarchy comes from contrast, thin dividers and spacing, not artificial shadows. The solutions list is typographic and contains no generated screenshots. Physical depth otherwise lives inside the photography-like 3D assets only.

The production hero 3D image is `dist/assets/lyaskovsky-system-subtle.png` with a genuinely transparent WebP equivalent. It was edited with built-in ImageGen on 2026-11-30 from the original silver `lyaskovsky-system-light.png`, preserving the composition (application monitor, data stack, AI unit and connected cables). The output is 85–90% neutral metallic silver / off-white / graphite, with a few powder-blue interface states, faint blue data-cylinder illumination and one tiny warm brass status light. The previous vivid `lyaskovsky-system-color.png` and original `lyaskovsky-system-light.png` remain in the repository for reversible design choices. No customer data or genuine product UI is depicted. The final asset remains independently replaceable. The architecture chapter now uses a distinct generated 3D cutaway, `dist/assets/architecture-layers-v3.png` (built-in ImageGen, 2026-11-30), with a true-alpha WebP alternative. Its three connected physical levels encode interface, middle API/business logic routing, and lower data cartridges, with satin pearl metal, restrained graphite and tiny ice-blue status indicators. Generation prompt requested an isometric museum-grade industrial object with physically connected strata, no desktop monitor, cylindrical database icon, artificial HUD, words, or logo. The previous `architecture-diagram-v2.png/.webp` pair is retained for rollback. The scene represents a conceptual analogy, not a literal client implementation. The About section uses three actual employee photos supplied by the Site owner. Softly desaturated 3:4 crops create one portrait series. Provisional names and roles are fictional mockup copy and MUST be replaced before external presentation; a visible caption makes their status clear.

## Motion

Motion reinforces content hierarchy and real process sequences, never adds a new visual layer:

- Hero headline, explanation, actions and object enter in a short staggered sequence (680–850ms), retaining legibility from the first frame.
- Native IntersectionObserver + Web Animations API plays one-shot, restrained reveals on section headings, service rows, case details, process steps, team photography, subcontracting details and the contact CTA. Nothing is hidden in CSS or waiting for a JavaScript class; unsupported browsers display every block normally.
- The two physically modelled 3D objects drift vertically by at most 4px over 8.8–9.6 seconds. The hero object has a small desktop-pointer response only; layout and content do not move. No zoom-on-scroll or perpetual text motion.
- The sticky navigation acquires a soft shadow on scroll and underlines its active section. A thin blue scroll progress indicator is informative, not a decorative loading bar.
- Only actionable controls and interactive media respond to pointer hover with subtle color, lift and scale transitions. The service index is informational rather than clickable, so its rows stay visually stable on hover. The pale contact halo shifts softly without reducing text contrast.
- Honor `prefers-reduced-motion`: skip scripted reveals and pointer motion, cancel active reveals when the preference changes, and disable smooth scrolling / decorative animations. Animate opacity and transforms; do not animate layout on scroll.

## Shapes

Pill radius on CTA buttons, the header contact control and the hero secondary button. Fine dividers establish rhythm; there is no extra contact card or simulated UI card stack.

## Components

### Buttons
- Solid tech-blue capsule with white type, right arrow, and reversible hover darkening.
- Rounded outline contact control in the header and capsule secondary hero CTA; underline-style links remain for less prominent in-page decisions.
- Visible keyboard focus rings, never an icon-only conversion action.

### Direct Contact
- Matching rounded contact actions offer Telegram at `@Andreyl912` and a direct clickable call to `+7 916 816-07-17`. The telephone action has an outline style to preserve hierarchy.
- The contact area also shows `lae345@mail.ru` as a direct `mailto:` link. On static hosting, the three-field form opens a prepared email in the visitor's default mail client and explicitly does not claim automatic delivery; the HTML mailto action remains the no-JavaScript fallback.
- When the own-hosted Go API at `/api/health` reports `ready: true`, the same form enables a separate unchecked consent box, links the published `privacy.html` and `consent.html`, and submits directly to same-origin `/api/contact`. The server is designed for later Russian VPS deployment and is disabled by default until the operator's policy is published and SMTP is configured. The handler uses strict origin and payload validation, rate limiting, a honeypot and TLS SMTP. No foreign form endpoint is used.
- The team portraits are supplied photographs; temporary employee names and role labels are shown only with an explicit visible disclosure that they are mockup placeholders and must be replaced with verified details before commercial launch.
- No external Google font request is made in this interim release. Self-hosting an appropriately licensed Onest font can restore the exact typography independently of a foreign CDN.
- Main CTAs lead to the contact choices; Telegram opens in a separate tab and the phone uses `tel:`.

### Navigation
- Restrained horizontal header; expandable text navigation on smaller screens.
- Anchors use the page's real section IDs.

### Service Index and Business Examples
- Every service is visible without tabs, counters or hover. All four have the same treatment.
- The two solutions are labelled concepts and do not imply completed client engagements, working software or measurable customer outcomes.

## Do's and Don'ts

### Do:
- **Do** lead with the service and practical benefit in the opening viewport.
- **Do** use substantial typography and thin rules to organize information.
- **Do** keep illustrative process examples explicitly identified as examples.
- **Do** use original, purposeful vector brand artwork and physically plausible 3D assets with actual conceptual meaning.

### Don't:
- **Don't** use broad gold sections, green luxury-glass treatments or glowing abstract ribbons.
- **Don't** bury core services behind tabs, dashboards or purely decorative UI.
- **Don't** fabricate case studies, client marks, numbers or an email delivery claim without backend acknowledgement.
