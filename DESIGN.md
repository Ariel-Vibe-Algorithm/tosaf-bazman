# DESIGN.md — Apple Human Interface Design System

> **Update 30/12/2026 (branch `ui-team-decisions`): the team's answers in `docs/ui_plan.md`, applied to the warm look.**
> Where this disagrees with the 25/12 section below, this wins.
> - **Colours stay warm** (Avital, 30/12): the question "blue or teal" was asked before the warm redesign. No blue controls.
> - **Today is grouped** by Morning / Afternoon / Evening / Bedtime (7.1), each group with a small icon header. The small cards are
>   now four, so their counts match the groups. Bedtime = the last 90 minutes before sleep. Scrolling is allowed on Today.
> - **History** (7.5) is a page inside התוספים, no new tab: a card with seven bars, then the days with what was not ticked. A day the
>   app was not opened has a dashed bar and no count, so it is not shown as missed. Deleting it asks first.
> - **No Figma frames:** screens are matched to this file only.

> **Update 25/12/2026 (branch `ui-warm`), approved by Avital: the warm direction.** Inspired by modern one-question-per-screen
> onboarding apps (style only: no brand, logo or screens copied). This section wins over the older ones below where they disagree.
>
> ### Decisions (warm)
> - **Colours:** warm scales in `theme.py` (Sand, Peach, Rose, Honey, Sage, Clay, Dusk). The main button is charcoal (Sand 800), not black.
>   Peach is the accent for graphics only. Text uses `accentText`, which passes contrast (4.9:1 on white). Gradients: `--grad-page`
>   (soft glows behind every screen), `--grad-hero`, `--grad-tile`, `--grad-fade` (under the floating "המשך" button).
> - **Dark mode:** the same idea at night: warm dark brown, not cold black.
> - **Font:** **Rubik** (Avital chose it over Heebo after seeing both, 25/12/2026).
> - **Onboarding:** one question per screen with a round back button and a thin progress bar; big choice cards with an icon bubble and a
>   radio at the end; a floating charcoal "המשך" pill. "דילוג" shows a sample schedule.
> - **Today:** a big summary card (taken/total, a gradient ring, next dose), three small cards (morning, noon, evening), then one card per
>   dose with a round 44px "לקחתי" button (green with a check when taken). No week strip or filter tabs (no history to show). "+ הוספה" in the
>   section header instead of a floating "+" button, which covered the tick circles.
> - **No scrolling:** every screen fits on 390×844 and 412×915. Number cards sit two per row. On short phones (height ≤ 720px) spacing and
>   titles shrink a little. Only a long dose list or the long vitamin D form may scroll.
> - **Logo:** the same capsule and clock, recoloured in honey, peach and rose.
> - **Icons:** self-drawn stroke icons added to `assets/icons/` (sunrise, sun, moon, dumbbell, rest, check, back, bell), drawn through `icons.py`.

> **Update 23/12/2026 (branch `ui-pill-mind`): the visual source of truth is now the Figma kit "Pill Mind – Medication
> Reminder App (Community)":** https://www.figma.com/design/sa5l0SADjfQETrH4Vd0sMt
> Colours, type, spacing, corners, icons and components come from its pages *Style Guide*, *Components*, *Icon Pack* and
> *UI Design*. Where this file (Apple HIG) and the kit disagree on looks, **the kit wins**. The rules about accessibility,
> light and dark, text scaling, tokens only and one screen at a time (sections 1 and 10) still apply.
>
> ### Decisions (Pill Mind)
> - **Tokens:** `theme.py` holds the kit's colour scales (Primary-Blue, Neutral, Success, Error, Warning, Info) and maps them
>   to roles (`primary`, `page`, `card`, `text`...). The old Apple names (`tint`, `label`...) are aliases, so screens not yet
>   restyled still get the kit colours.
> - **Dark mode:** the kit is light only. The dark theme uses the same scales (page Neutral 900, card Neutral 800, primary
>   Blue 400), with no new colours.
> - **Font:** the kit uses Roboto, which has no Hebrew. We use **Heebo** (Roboto with Hebrew letters, Google Fonts, OFL).
> - **Icons:** the kit's own set (Magicoon, page *Icon Pack*), saved in `assets/icons/`, drawn in token colours through
>   `icons.py`. Screens not yet restyled still use Material Symbols for now. The outline versions of the home and chart icons
>   were not exported yet (Figma request limit), so the filled versions are used in both tab states.
> - **Tab bar:** the kit's tab bar (white, rounded top, icon over label, active in blue) with our 5 tabs (rule 6: navigation
>   unchanged). Labels are a fixed 14px and don't scale, like native tab bars.
> - **Today = the kit's *home* screen:** greeting with a round picture (our app icon, since there are no user accounts), the
>   week strip (read only: the app keeps no history, so no arrows), "התוספים של היום", the All / Taken / Missed filter, and one
>   card per dose. "Missed" = more than 30 minutes past its time and not ticked (same rule as before). The blue badge shows
>   the time left to the next dose.
> - **Cards:** no product photos (we don't know the brand), so the grey box shows the kit's capsule icon. The second line is
>   *when* to take it, never a dose (project rule: no dosing). The take button is 44px high instead of the kit's 32px, for the
>   44px touch target rule, and its text is 14px instead of 12px for Hebrew legibility.
> - **The progress ring is gone** from Today: the kit shows progress as the counts in the filter tabs.
> - **RTL:** the kit is mirrored (picture on the right, badge in the top-left corner). A range like "30–60" is shown with a
>   plain hyphen, because an en dash between numbers is reversed in right-to-left text.

This app follows Apple's Human Interface Guidelines (HIG) and the official
**Apple iOS 27 UI Kit (Figma)**. The target look is Apple Health / Fitness /
Reminders: calm, native, content-first. When in doubt, do what a first-party
Apple app would do.

Source of truth, in priority order:
1. Figma frames from the Apple iOS 27 UI Kit, read via the Figma MCP server
2. This file
3. Apple HIG: https://developer.apple.com/design/human-interface-guidelines/

---

## 1. Principles

- **Native first.** Use the platform's real components (navigation stack,
  tab bar, lists, sheets, switches, date pickers) before building custom ones.
  Custom versions are only allowed when no native equivalent exists.
- **Content over chrome.** No decorative gradients, heavy shadows, or borders.
  Hierarchy comes from typography, spacing, and grouped backgrounds.
- **One accent colour.** The tint colour is used for interactive elements
  only (buttons, links, toggles, selected states).
- **Semantic tokens only.** Never hard-code a hex value or font size in a
  screen. Use the tokens below so light/dark mode and Dynamic Type work.
- **Accessibility is not optional.** Dynamic Type, VoiceOver labels,
  44×44pt minimum touch targets, WCAG AA contrast.

## 2. Colour tokens (iOS semantic colours)

Prefer the system's dynamic colours directly (SwiftUI `Color(.systemBackground)`,
React Native `PlatformColor('systemBackground')`, Flutter
`CupertinoColors.systemBackground`). Hex values below are fallbacks for Android
and for reference only.

| Token | Light | Dark | Use |
|---|---|---|---|
| `tint` (systemBlue) | #007AFF | #0A84FF | Buttons, links, selection, toggles |
| `groupedBackground` | #F2F2F7 | #000000 | Screen background behind grouped lists |
| `secondaryGroupedBackground` | #FFFFFF | #1C1C1E | Cards / list cells on grouped bg |
| `tertiaryGroupedBackground` | #F2F2F7 | #2C2C2E | Nested elements inside a cell |
| `label` | #000000 | #FFFFFF | Primary text |
| `secondaryLabel` | rgba(60,60,67,0.60) | rgba(235,235,245,0.60) | Subtitles, metadata |
| `tertiaryLabel` | rgba(60,60,67,0.30) | rgba(235,235,245,0.30) | Placeholders, disabled |
| `separator` | rgba(60,60,67,0.29) | rgba(84,84,88,0.65) | Hairline dividers |
| `fill` | rgba(120,120,128,0.20) | rgba(120,120,128,0.36) | Progress tracks, chips |
| `systemGreen` | #34C759 | #30D158 | "Taken", success, streaks |
| `systemOrange` | #FF9500 | #FF9F0A | "Due soon", low stock |
| `systemRed` | #FF3B30 | #FF453A | Missed dose, destructive |
| `systemTeal` / `systemIndigo` / `systemPink` | system values | system values | Supplement category colours |

**Supplement category colours:** assign each category one system colour
(e.g. Vitamins = orange, Minerals = teal, Omega/Oils = yellow, Herbal = green,
Sleep = indigo, Protein = pink). Use it only for the small icon tile and chart
series, never for large backgrounds.

## 3. Typography (iOS text styles)

Font: **SF Pro** via the system font on iOS. Never bundle SF Pro in the app.
On Android use the system font (Roboto) or Inter at the same sizes. Every
text style must scale with Dynamic Type or Android font scale.

| Style | Size / Line height (pt) | Weight | Use |
|---|---|---|---|
| Large Title | 34 / 41 | Bold | Top-level screen titles (collapsing) |
| Title 1 | 28 / 34 | Bold | Big hero numbers ("4 of 6") |
| Title 2 | 22 / 28 | Bold | Section heroes |
| Title 3 | 20 / 25 | Semibold | Card titles |
| Headline | 17 / 22 | Semibold | Row titles, emphasis |
| Body | 17 / 22 | Regular | Default text |
| Callout | 16 / 21 | Regular | Secondary body |
| Subheadline | 15 / 20 | Regular | Row subtitles |
| Footnote | 13 / 18 | Regular | Section footers, helper text |
| Caption 1 | 12 / 16 | Regular | Timestamps, chart labels |
| Caption 2 | 11 / 13 | Regular | Tiny labels |

Numbers that change (dose counts, streaks) use **monospaced digits**
(`.monospacedDigit()` / `fontVariant: ['tabular-nums']`).

## 4. Spacing, layout, shape

- Base unit **4pt**. Allowed spacing: 4, 8, 12, 16, 20, 24, 32, 40.
- Screen horizontal margin: **16pt** (20pt on larger iPhones is acceptable
  if the native list provides it, so don't fight the system).
- Gap between grouped sections: **24–32pt**. Gap inside a card: **12–16pt**.
- Minimum touch target: **44×44pt** (Android 48×48dp).
- Corner radius: use the native inset-grouped list's radius. For custom
  cards match it (≈ 12–16pt on current iOS, use continuous/"squircle"
  corners). Small icon tiles: 8pt. Pill buttons: fully rounded.
- Shadows: none on cards. Hierarchy comes from the grouped background.
- Respect safe areas everywhere. Content scrolls under translucent bars.

## 5. Iconography

- **iOS: SF Symbols** (e.g. `pills.fill`, `capsule`, `cross.vial`, `leaf`,
  `drop.fill`, `bell.badge`, `checkmark.circle.fill`, `calendar`,
  `chart.bar.fill`, `plus`). Use `.hierarchical` or `.palette` rendering for
  supplement tiles.
- **Android: SF Symbols may NOT be shipped on Android** (Apple licence).
  Use **Material Symbols (Rounded)** or **Lucide** with matching meanings,
  through one `Icon` wrapper component that maps a single semantic name to
  the right glyph per platform.
- Icon tile pattern (like Settings/Health): 28–32pt rounded square, category
  colour background, white glyph.

## 6. Components (map each to native)

| Component | iOS native | Notes |
|---|---|---|
| Navigation | Navigation stack with **large titles** that collapse on scroll | Back button = system chevron + title |
| Tab bar | System tab bar (Liquid Glass on iOS 26+) | 3–5 tabs: Today, Supplements, History, Settings |
| List | **Inset grouped** list | Section headers in Footnote caps-free style; footers for help text |
| Row | Icon tile + Headline + Subheadline + trailing accessory | Trailing: chevron, value, toggle, or check |
| Primary button | Filled, tint colour, pill/large, full width in sheets | One per screen max |
| Secondary button | Tinted / gray fill | |
| Sheet | Native modal sheet with detents (medium/large) + grabber | Use for "Add supplement", "Log dose" |
| Toggles / pickers | Native Switch, DatePicker (wheel/compact), segmented control | Never custom |
| Swipe actions | Trailing: Skip (orange), Delete (red). Leading: Taken (green) | |
| Context menu | Native long-press menu | Edit, Duplicate, Pause, Delete |
| Progress | Activity-style ring or thin linear bar on `fill` track | Ring for "today's doses" hero |
| Empty state | SF Symbol (large, secondaryLabel) + Title 3 + Body + one button | ContentUnavailableView on iOS |
| Search | Native search bar in nav bar | |
| Haptics | Success on "taken", light impact on toggles | |

## 7. Key screens (target layout)

1. **Today**: Large title "Today" + date. Hero card: progress ring
   ("4 of 6 taken") + next dose time. Then grouped sections by time of day
   (Morning / Afternoon / Evening / Bedtime); each row is a supplement with
   dose and a trailing check button. Swipe to mark taken or skip.
2. **Supplements**: Searchable inset-grouped list by category. "+" in nav
   bar opens Add sheet.
3. **Add / Edit Supplement (sheet)**: Native form: Name, Category, Form
   (capsule/tablet/powder/liquid), Dose + unit, Schedule (times, days),
   With food toggle, Reminder toggle, Inventory count + refill alert.
4. **Supplement detail**: Header with icon tile + name, then grouped sections:
   Schedule, Inventory, Adherence (small chart), Notes.
5. **History**: Week strip / calendar + adherence chart (Swift Charts style:
   simple bars, rounded tops, no grid clutter) + log list.
6. **Settings**: Standard Settings-style list (Notifications, Health app
   sync, Appearance, Export data, About).

## 8. Motion

System defaults only: native push/pop, sheet presentation, spring
animations (~0.35s). Respect Reduce Motion. No custom page transitions.

## 9. Android strategy

Same layouts, tokens, and spacing on Android so the brand is consistent,
with these swaps: system font instead of SF Pro, Material Symbols/Lucide
instead of SF Symbols, Android back gesture + 48dp targets, and native
Android date/time pickers. Do not fake an iOS status bar or iOS chrome on
Android.

## 10. Definition of done (every screen)

- [ ] Uses only tokens from this file, with no raw hex or font sizes in screens
- [ ] Looks correct in light AND dark mode
- [ ] Works at the largest Dynamic Type / font-scale setting without clipping
- [ ] All interactive elements ≥ 44pt and have accessibility labels
- [ ] Matches the referenced Figma frame (spacing, type, colours)
- [ ] Screenshot captured on an iPhone simulator and an Android emulator
