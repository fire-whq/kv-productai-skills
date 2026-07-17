# Mobile APP Design Rules

Use these rules for KV/ProductAI APP prototypes. They are intentionally separate from Web admin rules.

## Screen And Device Canvas

- Default canvas: 375x812 for iPhone-style prototypes when no target is specified.
- Use a responsive mobile max width for browser previews: `max-width: 430px; min-height: 100vh`.
- Include a device frame only when useful for stakeholder review. Do not let the frame hide content or interactions.
- Respect safe areas: top navigation/status area, bottom tab/action area, keyboard overlap, and scrollable content.
- Keep the first viewport focused on the actual APP screen, not a marketing wrapper.

## Navigation

- Use page-stack navigation for flows: back, next, success, failure, retry, timeout.
- Use bottom tabs for primary APP areas only. Keep labels short and icons consistent.
- Use modal sheets for contained choices, confirmation, uploads, permissions, and device status prompts.
- Keep back behavior explicit: close modal, return previous screen, minimize call, or keep ongoing task.

## Visual System

- Use system fonts: `-apple-system`, BlinkMacSystemFont, `Segoe UI`, `PingFang SC`, `SF Pro`, `Noto Sans SC`, sans-serif.
- Use 4px spacing rhythm with common mobile steps: 4, 8, 12, 16, 20, 24, 32.
- Use card radius around 16-24px for consumer APP cards; controls commonly use 12-28px depending on shape.
- Primary actions should be visually clear and reachable near the bottom when the task is linear.
- Avoid tiny text: body 14-17px, title 17-28px, captions 11-13px.
- Avoid emoji as production icons unless the prototype is explicitly playful or the source screen already uses it as placeholder. Prefer SVG or icon-font style placeholders.

## Touch And Accessibility

- Tap targets should be at least 44x44px.
- Do not place destructive and primary actions too close without visual separation.
- Ensure text contrast is readable on map, image, or translucent surfaces.
- Icon-only controls need accessible labels or visible labels in code comments/prototype notes.
- State changes should be perceivable through text, not color alone.

## Mobile State Coverage

Include relevant states for every generated flow:

- Loading and skeleton.
- Empty/no device/no data.
- Error and retry.
- Disabled or unavailable action.
- Permission denied or permission pending.
- Offline device, low battery, weak signal, GPS/LBS/Wi-Fi positioning state.
- Timeout for calls, uploads, firmware checks, and network requests.
- Success and failure recovery.

## Device And IoT Interaction Rules

- Device actions must show preconditions: online, battery level, firmware version, subscription/package state, network status, and permissions.
- Firmware upgrade flows must show available update, no update, precheck, upgrading, success, failure, retry, and "do not close device/app" warnings when relevant.
- Two-way call flows must show incoming, outgoing, ringing, connected, muted, speaker, minimized, rejected, missed, timeout, and ended states when relevant.
- Live map flows must show current location, last update time, battery, network, positioning mode, selected marker, map controls, and stale location warning when relevant.

## Copy Rules

- Button labels should be action verbs, not vague "OK" when the consequence matters.
- Error text should explain the issue and the next step.
- Empty state text should explain why it is empty and what to do next.
- Permission prompts should name why the permission is needed.
- Keep mobile copy short; put details in secondary text or sheets.
