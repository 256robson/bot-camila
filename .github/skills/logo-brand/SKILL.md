---
name: logo-brand
description: "This skill should be used when creating, redesigning, naming, or documenting a logo, brand identity, visual system, brand mark, palette, typography, or brand guidelines. Use for requests such as create a logo, build a brand identity, define the visual identity, choose brand colors, or prepare logo assets."
---

# Logo and Brand Identity

Create a coherent, usable brand system rather than an isolated decorative logo. Treat the logo as one expression of a clear product position, audience, promise, and operating context.

## Use When

- Creating a new logo or wordmark.
- Defining or revising a brand identity.
- Choosing a name, palette, typography, or visual language.
- Preparing brand guidelines or export-ready logo assets.
- Translating an approved identity into a web product or interface.

Do not use this skill for a one-off icon recolor or a small UI polish pass unless the request changes the brand system.

## Guardrails

- Read `PRODUCT.md`, `DESIGN.md`, existing tokens, and representative UI before proposing a direction.
- Preserve confirmed brand decisions. Ask before replacing an existing name, logo, or identity.
- Do not claim that a name, domain, trademark, or social handle is legally available without verification.
- Do not invent customers, performance metrics, certifications, or market proof.
- Do not copy a competitor logo or imitate a living designer's distinctive style.
- Keep accessibility, legibility, contrast, responsive use, and production constraints in the brief.
- Separate exploration, approval, and production. Do not present an unapproved concept as final.
- Keep the system useful in monochrome, small sizes, low bandwidth, print, and dark or light surfaces.

## Workflow

### 1. Establish the brief

Collect or infer, then state explicitly:

- Product or organization name and pronunciation.
- Audience, real usage scene, and cultural context.
- Product mechanism and one-sentence value proposition.
- Desired personality and traits to avoid.
- Primary channels: web, mobile, social avatar, print, email, packaging, or video.
- Required language, regions, accessibility needs, and launch constraints.
- Existing decisions that must remain unchanged.

Ask only the questions that change the design. When context is missing, produce a short assumption list and request confirmation before finalizing.

### 2. Analyze the current system

Inspect existing logo files, tokens, typography, color usage, UI screenshots, and documentation. Classify the work as one of:

- **Create:** no usable identity exists.
- **Extend:** the existing identity is coherent and only needs new assets.
- **Refine:** the identity remains valid but needs correction.
- **Replace:** the identity conflicts with the approved product position.

Record what is retained, changed, and intentionally rejected. Avoid silently mixing a discarded identity with the new one.

### 3. Define the brand strategy

Write a compact strategy before drawing:

- Positioning statement.
- Brand promise.
- Three to five personality traits.
- Voice and copy principles.
- Signature behavior or mechanism the visual system must make memorable.
- Competitive category defaults to avoid.

For a SaaS, prioritize recognition, trust, scanability, and repeated daily use over ornamental complexity.

### 4. Explore directions

Create three materially different directions. Each direction must include:

- Direction name and strategic rationale.
- Logo structure: wordmark, monogram, symbol, or combination.
- Shape grammar and construction logic.
- Palette behavior, not only color swatches.
- Typography character and hierarchy.
- Example of the identity in its primary usage scene.
- Risks, production constraints, and what would make it fail.

Do not create three minor color variations of the same concept. Vary the underlying visual logic while preserving product truth.

For each direction, score audience recognition and product clarity. Present one recommended direction and two credible alternatives, then wait for approval when the user is available.

### 5. Build the approved system

Produce the following minimum system:

- Primary logo lockup.
- Compact mark or favicon.
- Wordmark and spacing rules.
- Clear space and minimum size.
- Light, dark, monochrome, and reversed variants.
- Primary, secondary, accent, surface, text, border, and status colors.
- Accessible contrast pairs and failure cases.
- Display and body type choices with fallback stacks.
- Button, link, input, status, and surface examples when the identity targets an app.
- Do and do-not examples.

Prefer real vector construction, an established icon library, or production-ready SVG assets. Do not use text glyphs as a substitute for a logo mark or UI icon system.

### 6. Prepare deliverables

Organize outputs so another developer can use them without interpretation:

```text
brand/
	logo-primary.svg
	logo-mark.svg
	logo-monochrome.svg
	favicon.svg
	tokens.css
	tokens.json
	BRAND.md
	previews/
```

Use valid SVG viewboxes, no accidental raster dependencies, and inspect exports at 16px, 32px, 128px, and a large presentation size. Keep source files editable when the toolchain supports them.

### 7. Validate

Check all of the following before calling the work complete:

- The name and logo are legible and recognizable at small sizes.
- The mark works without color.
- Text and controls meet WCAG contrast expectations.
- The identity does not depend on hover, animation, or a specific background.
- The logo is not clipped, distorted, or accidentally changed by CSS.
- The system works in the actual product shell and at mobile widths.
- Tokens are the single source of truth for the implementation.
- SVGs render in a real browser and have no broken references.
- Documentation matches the shipped artifacts.
- The user knows which assets are final, exploratory, synthetic, or still pending approval.

Run the project's available build, lint, and visual checks. For web surfaces, capture desktop and mobile evidence after the page settles. Report residual risks instead of hiding them.

## Kopi Context

When working in the Kopi repository, treat these decisions as confirmed unless the user changes them:

- Product name: Kopi.
- Product mechanism: organize affiliate offers and produce copies that are quick to distribute.
- MVP channels: WhatsApp, Facebook, Instagram bio, and Instagram stories.
- Audience: affiliates who value a simple, low-friction workflow.
- Positioning: fast, clear, technological, and approachable.
- Recommended exploration: sober technological foundations with a vivid green or orange action accent.

Do not treat the current teal/gold prototype as the final brand identity. It is an implementation baseline that can be refined after approval.

## Completion Report

Summarize the approved direction, retained decisions, generated files, usage rules, validation performed, and unresolved choices. Include a short handoff note explaining how to use the logo and tokens in the frontend.
