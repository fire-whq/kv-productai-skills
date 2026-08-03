# APP Prototype Screenshot Quality

Read this reference before capturing APP prototype screenshots or declaring APP screenshot handoff complete.

## Capture gate

1. Build a capture matrix: functional point, page/state, expected 375×812 viewport, PRD location, and completion state.
2. Open each state in an independent route or reproducible state, set the mobile viewport to 375×812, then reload.
3. Check safe areas, fixed actions, keyboard overlap, horizontal clipping, and the complete scroll range.
4. Capture the full page. For long pages, use one verified long image or ordered continuous segments; never substitute the first viewport for the full page.
5. Verify the saved image dimensions and inspect the image visually before placing it in the PRD.

## Required coverage

Capture only states that materially verify the change: entry, changed main page, relevant add/edit/detail or configuration page, and material empty, error, offline, timeout, permission, confirmation, success, or failure states.

## PRD placement

- Store images in the PRD asset folder with stable kebab-case names.
- Place each verified image at the end of its matching functional-point description, in user-path order.
- Do not create a separate screenshot chapter unless the user explicitly asks for an index.
- Do not overwrite a user-supplied or user-replaced image without explicit instruction.

## Completion rule

Do not claim screenshots are complete while any capture-matrix row is unverified, cropped, blank, wrong-sized, or visually inconsistent with the reviewed page.
