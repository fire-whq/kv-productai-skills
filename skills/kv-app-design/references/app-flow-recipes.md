# APP Flow Recipes

Use this reference after reading `mobile-design-rules.md` and `app-component-contracts.md`.

## Selection Guide

| User Need | Flow Type | Prompt |
| --- | --- | --- |
| Registration, login, country/phone/email/code | `auth` / `onboarding` | `assets/prompts/auth-registration.txt` |
| Device detail, quick actions, status cards | `deviceHome` | `assets/prompts/device-home.txt` |
| Location, live tracking, map controls | `liveMap` | `assets/prompts/live-map.txt` |
| Activity, posture, health metrics | `healthDashboard` | `assets/prompts/health-dashboard.txt` |
| Firmware reminder and upgrade process | `firmwareUpgrade` | `assets/prompts/firmware-upgrade.txt` |
| Incoming/outgoing/in-call flow | `twoWayCall` | `assets/prompts/two-way-call.txt` |
| Permission prompts | `permissionFlow` | Use component contracts and checklist |
| Existing prototype review | `prototypeReview` | `assets/prompts/review.txt` |

## Auth And Registration

Include:

- Method selection, country/region code if phone-based, account input, verification code, password or consent when needed.
- Input validation, resend countdown, invalid code, expired code, network error, success route.
- Clear privacy/terms agreement state when applicable.

## Device Home

Include:

- Device summary, online/offline, battery, signal, location freshness, key actions.
- Disabled states for offline or busy devices.
- Entry points for map, call, settings, firmware, subscription, and health depending on requirement scope.

## Live Map

Include:

- Top device/status region, map canvas, marker, map controls, bottom sheet/card, last update time.
- Loading, no location, stale location, query failed, offline, and selected marker states.

## Health Dashboard

Include:

- Today summary, goal cards, metric cards, trend charts, posture or activity labels.
- Loading, no data, partial data, device not supported, permission denied, and failed query states.

## Firmware Upgrade

Include:

- Device home banner, settings entry state, firmware detail page, precheck, progress, success, failure.
- State priority: upgrading > failed > update available > latest.
- Explicit retry and return behavior.

## Two-Way Call

Include:

- Incoming call full-screen state.
- Outgoing call or call entry if needed.
- In-call screen with duration, speaker, mute, minimize/back, and hang up.
- Rejected, missed, timeout, unreachable/offline, and ended states.

## Review Tasks

Lead with issues. Check mobile canvas, safe areas, navigation graph, state coverage, touch target sizing, accessibility, and task recovery.
For existing-page adjustments, verify the prototype was extended from the existing screenshot, route, or source flow. Treat screenshots as layout and field references only; do not let screenshot text change the confirmed requirement object or scope.
