# APP Component Contracts

Use these contracts when generating APP prototypes. Translate them to HTML, React, SwiftUI, Flutter, or another mobile UI stack as needed.

## Component Inventory

| Component | Use For | Required States |
| --- | --- | --- |
| `PhoneFrame` | Browser-preview device canvas | normal, scrollable, overflow-safe |
| `TopNav` | title, back, right action | default, hidden right action, modal close |
| `BottomTabs` | primary APP navigation | active, inactive, disabled, center action optional |
| `ActionButton` | primary/secondary/destructive actions | default, pressed, disabled, loading |
| `FormField` | APP inputs and verification code | focus, invalid, disabled, filled |
| `ListItem` | settings, choices, records | default, selected, disabled, disclosure |
| `StatusChip` | battery, signal, GPS/LBS, posture, online/offline | normal, warning, error, stale |
| `MapCanvas` | live location and history | loading, selected marker, no data, failed |
| `BottomSheet` | details, choices, map card, partial form | collapsed, expanded, loading, error |
| `Modal` | confirmation and blocking flows | open, loading, success, failure |
| `Toast` / `Banner` | lightweight feedback | info, success, warning, error |
| `Progress` | firmware/upload/checking | idle, running, success, failure |

## Navigation Contract

- Use `TopNav` for stack pages unless the screen is an immersive full-screen state such as incoming call.
- Back action must specify behavior: return, close, minimize, cancel, or keep task running.
- Bottom tabs should represent stable APP sections. Do not use bottom tabs for step-by-step wizard actions.

## Form Contract

- Show labels or strong placeholders for every required field.
- Provide validation failure near the field and a submit-level message when submission fails.
- Verification code screens need countdown, resend disabled state, invalid code, expired code, and submit loading.
- Keyboard overlap must not hide the primary action; use scroll or fixed bottom action.

## Device Card Contract

- Show device name, online/offline status, battery, signal, location freshness, and primary action.
- Device action buttons must reflect availability: disabled offline, warning low battery, busy during ongoing tasks.
- Device-specific status must include text, not color alone.

## Map Contract

- Provide a map surface with visible marker, selected marker detail, last update, and map controls.
- Show positioning mode: GPS, LBS, Wi-Fi, or unknown.
- Show stale location when last update is old.
- Provide empty/no-location and query-failed states.

## Call Contract

- Incoming call: device/avatar, device name, ringing timer, accept, reject, timeout.
- In-call: duration, speaker, mute, minimize/back behavior, end call.
- Outgoing call: dialing, unreachable/offline, rejected, timeout, connected.
- Every terminal state returns somewhere explicit and records whether a call was missed, rejected, or ended.

## Firmware Contract

- Entry points: device home banner, settings row, firmware page.
- States: current/latest version, update available, no update, precheck failed, upgrading progress, success, failure/retry.
- Preconditions: device online, battery threshold, network status, charging or not if relevant.
- Warn about not closing the device/app only when it affects the operation.

## Feedback Contract

- Use toast for lightweight success/failure.
- Use banner for persistent warnings.
- Use modal for blocking or irreversible choices.
- Use bottom sheet for contextual choices and map/device details.
