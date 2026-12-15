# CHARLIEE UI Architecture — Holographic Command Centre

## Product direction
Cinematic JARVIS-inspired command centre with a functional unified workspace. Dark navy surfaces, cyan/electric-blue holographic accents, animated core, restrained ambient wallpaper, and responsive Android/desktop layouts.

## Layout
- Left navigation: Overview, Assistant, Memory, Agents, Automation, Devices, Security, Settings.
- Top bar: current workspace, API connection state, spoken-response toggle, interface-sound toggle.
- Main hero: animated intelligence core and concise system context.
- Assistant workspace: conversation, model route, voice input, task planning, memory restore.
- Context rail: API token entry, provider configuration state, memory count, agent capabilities, connected-device state.
- Telemetry strip: API, provider, planning and execution-layer status.
- Customizable widgets: memory, agents, devices.

## Interaction contracts
- Chat and task planning continue to use existing authenticated API routes.
- Status is polled from /api/v1/system/status every 30 seconds. A successful HTTP response is labelled connected; failures are labelled unavailable.
- Browser speech recognition is feature-detected and requires browser microphone permission. Unsupported browsers retain keyboard input.
- Spoken replies use browser speech synthesis and can be disabled.
- Optional interface sounds use a short synthesized Web Audio tone; no external audio asset is loaded.
- Widget visibility, wallpaper, sound and spoken-reply preferences are in-memory UI state only. They are not presented as persistent settings.
- The model route is shown as configured only when the API status endpoint reports it. Selection does not imply that a provider is reachable.

## Explicit capability boundaries
The interface does not implement Android pairing, PC control, browser automation, tool execution, approval queue execution, background scheduling, or persistent widget preferences. Those capabilities must be delivered by separate permissioned backend/device services before being represented as operational.

## Accessibility and performance
- Semantic buttons, labels and live chat region.
- Reduced-motion media query disables long-running effects.
- Responsive breakpoints support narrow Android screens, tablets and desktop.
- Animation is CSS-based and does not require a 3D rendering dependency.
