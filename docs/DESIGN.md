# PromptFlow desktop design

## Audit before redesign

The first pass put a decorative purple ribbon above the input. It consumed the main action area without representing microphone state. The preview and interview lost the position of the input between states. The target was hidden during follow-ups. Three cards truncated starter text. The status tile competed with navigation. Navigation lacked tab stops. Scrollable pages used several widths and heading baselines. Model downloads, deletions and selection had identical emphasis. Template navigation resembled a second button palette. Settings rebuilt every control on resource updates. History offered deletion on an empty database. System details repeated framed surfaces. My AI mixed memory editing, retention and deletion. Onboarding gave little sense of the remaining steps. The old bar crowded its controls, shifted position while expanding, and showed an artificial wave while idle. Text-only preview actions obscured the edit operation. Light mode left white navigation icons on pale surfaces.

## Reference study

- [Linear](https://linear.app/now/how-we-redesigned-the-linear-ui) informs alignment across the sidebar, toolbar and content.
- [Raycast](https://www.raycast.com/) informs visible shortcut hints and focus travel.
- [Wispr Flow](https://wisprflow.ai/) informs access from the active workspace.
- [Arc](https://arc.net/) and [Notion](https://www.notion.com/help/navigate-with-the-sidebar) inform the collapsible sidebar and separation of frequent and secondary actions.
- [Apple](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos) informs window behavior and native platform text defaults.
- [Geist](https://vercel.com/geist/introduction) informs tonal hierarchy, spacing and quiet separators.

## Design decisions

Start in a voice and text workspace. Keep the mic in the center of the live meter. Give recording, stopping, cancellation and generation distinct targets. The non-activating 32 px voice ball uses the same amplitude data as the dashboard to drive a compact ring. Keep review and failure actions in a separate caption. Make recents and starter actions keyboard-operable rows. Group personal controls by intent. Group settings by topic and place machine details below everyday tools.

The layout uses an 8 px grid, 4 px optical corrections, a 56 px toolbar, 32 px standard controls and 40 px navigation targets. A 16 px icon occupies a 20 px slot. Use system sans with 12 px metadata, 13–14 px controls, 15–16 px input, 18 px sections and 24 px primary headings. Prefer medium weights. All icons share round caps and a 24-unit view box.

Use graphite and porcelain surfaces, subtle 1 px rules, a single sea-green action colour with contrasting ink, and warm red for destructive actions. Reserve rounded silhouettes for microphone and bar. Avoid ambient effects. Use 120 ms hover transitions, damped spring expansion around a stable control center, and activity only for recording or processing. Disable decorative motion for reduced motion. Text remains selectable. Use labels alongside unfamiliar icons, focus outlines on keyboard navigation, Escape to cancel and numbered shortcuts for pages.
