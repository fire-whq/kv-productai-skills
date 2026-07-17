# APP Prototype Review Checklist

Use this before delivery or when reviewing an existing APP prototype.

## Structure Gate

- Screen list and navigation graph are clear.
- Existing-page adjustments preserve the current route, source screen structure, and entry point unless a redesign was explicitly requested.
- User-provided screenshots are used as page, field, style, and interaction references only; the confirmed requirement object and scope are not changed by screenshot text.
- First viewport shows the real APP screen or entry flow.
- Screen dimensions and safe areas are intentional.
- Top navigation, bottom navigation, fixed actions, sheets, and modals do not overlap content.
- Scrollable regions preserve access to primary actions.

## Mobile UI Gate

- Tap targets are at least 44x44px.
- Text sizes are readable on mobile.
- Primary, secondary, and destructive actions are visually separated.
- Icons are consistent and do not rely on emoji unless explicitly acceptable for the prototype.
- Cards, sheets, and lists use mobile density rather than Web admin density.

## Interaction Gate

- Back, close, cancel, retry, and success paths are explicit.
- Long-running tasks show progress or loading.
- Submit actions prevent duplicate taps.
- Device actions check online/offline, battery, signal, permission, and busy states when relevant.
- Terminal states route the user somewhere clear.

## State Gate

- Loading.
- Empty or no data.
- Error and retry.
- Disabled/unavailable action.
- Permission denied or pending.
- Offline device or weak network.
- Timeout where calls, uploads, upgrades, or verification can expire.
- Success and failure recovery.

## Accessibility Gate

- Icon-only controls have accessible labels or visible notes.
- State is not communicated through color alone.
- Contrast is readable on maps, images, cards, and translucent surfaces.
- Inputs have labels or clear field meaning.
- Keyboard/input focus does not hide the active field or primary action.

## Delivery Gate

- Single-file HTML APP prototypes pass `scripts/validate_app_html.py`.
- Project-native prototypes pass the narrowest available build or test.
- Delivery notes mention screen flow, state branches, and any intentional deviations from these references.
- PRD-linked delivery includes the required screenshots and a patch-style inventory containing only added, modified, or deleted requirement items.
- Requirement, permission, and implementation annotations are collapsed behind blue `?` markers in the default screenshot state.
