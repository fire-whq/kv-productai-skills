# Web Prototype Screenshot Quality

Read this reference before capturing Web prototype screenshots or declaring Web screenshot handoff complete.

## Capture gate

1. Build a capture matrix: functional point, page/state, expected 1920px desktop canvas, PRD location, and completion state.
2. Open each state in its final route and verify the route returns HTTP 200 before capture.
3. Capture on a 1920px-wide desktop canvas. Confirm the shell, main content, right-side content, fixed actions, pagination, and overflow regions are visible.
4. For dialogs, capture the complete overlay, dialog frame, title, fields, validation or feedback, and footer actions. Do not rely on CSS zoom or temporary layout changes to hide clipping.
5. Verify the saved dimensions and inspect every image visually before placing it in the PRD.

## Required coverage

Capture only states that materially verify the change: list, detail, add/edit/configuration when changed, material dialog states, and material validation, empty, permission, success, or failure states.

## PRD placement

- Store images in the PRD asset folder with stable kebab-case names.
- Place each verified image at the end of its matching functional-point description, in user-path order.
- Do not create a separate screenshot chapter unless the user explicitly asks for an index.
- Do not overwrite a user-supplied or user-replaced image without explicit instruction.

## Completion rule

Do not claim screenshots are complete while any capture-matrix row is unverified, cropped, blank, missing a dialog edge, or visually inconsistent with the reviewed page.
