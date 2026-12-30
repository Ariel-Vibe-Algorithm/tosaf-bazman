# UI audit and migration plan to DESIGN.md

Written 19/12/2026 on branch `ui-design-system` (Prompt 1: audit only, no code changed).
Baseline before the migration = commit `27c9b6e` on `avital-ui` (the dark design).

## 1. Audit

### Framework and navigation
- **Streamlit 1.67** (Python), a **web app** shown in the phone's browser. It is not a native iOS or Android app, so there is no
  SwiftUI / React Native / Flutter layer, no simulator build, and no access to native controls.
- Hebrew, right to left. Phone-width frame (max 460px), also on a computer.
- **No navigation library.** `nav.py` keeps two values in `st.session_state`: `tab` (one of 5 windows) and `page`
  (a sub-page inside a window). `app.py` draws the window in a container keyed `win_{tab}_{page}` and a bottom bar of 5
  `st.button`s, pinned to the bottom with CSS. Streamlit's own header and sidebar are hidden.

### Where styles, colours and fonts live today
| Place | What | Hard-coded values |
|---|---|---|
| `.streamlit/config.toml` | Streamlit theme: dark only, teal `#56D8B8` primary, Rubik from Google Fonts | 6 colours, 1 font |
| `style.css` (187 lines) | All custom styling: frame, bottom bar, tiles, ring, hours axis, list rows, gauge, insight bars | ~55 hex colours, ~60 px/rem sizes |
| `schedule_view.py` | 24h clock SVG and the progress ring SVG | 14 hex colours, SVG font sizes, `Rubik` |
| `data_view.py` | Altair chart colours, insight bar colours | 7 hex colours |
| `risk_view.py` | Gauge colour (amber / teal) | 2 hex colours |
| `nav.py` | Category colour numbers `c0..c6` and Material icon names per category | icon names |

There is no theme or tokens module. Light mode does not exist.

### Screens (17 views in 5 windows)
| Window (bottom bar) | Views | DESIGN.md screen |
|---|---|---|
| היום (Today) | home: ring + hours axis with tick circles | 7.1 Today |
| התוספים (Supplements) | menu of 6 tiles; הרשימה שלי (my list, with an "add or remove" popover); הלוח המלא (full day); שעון היום (24h clock); הפרדות ואזהרות (separations, 4 topics); תזכורות (calendar file); מדריך התוספים (one card per supplement) | 7.2 Supplements, 7.3 Add/Edit sheet (the popover), 7.4 Supplement detail (the guide card) |
| ויטמין D | 3-step form + result (gauge, verdict, 2 expanders) | not in DESIGN.md (app-specific) |
| נתונים (Data) | menu with an insight card + 3 tiles; research; blood tests; about the model (charts, metrics) | not in DESIGN.md (app-specific) |
| השעות שלי (My hours) | time pickers, workout switch, biggest meal, reset, about | 7.6 Settings |
| none | — | 7.5 History: **does not exist.** The app keeps only today's ticks, so a history screen needs new storage (see open questions) |

### Shared components today
`nav.title` (window title + back), `nav.menu` (2-column tile grid), bottom bar (`app.py`), `dose_axis` (hours axis rows,
each row a button with a CSS check circle), `ring_src` (progress ring SVG), `clock_svg`, list rows (`.supps` HTML in
`show_list`), gauge (`.gauge` HTML in `risk_view`), insight bars (`.insight` HTML in `data_view`), `supplement_card`
(`data_view`), `memory.py` (saves the plan in the browser).

### Native vs custom
- **Streamlit built-in widgets** (our "native" layer): `st.button`, `st.toggle`, `st.time_input`, `st.radio`,
  `st.segmented_control`, `st.selectbox`, `st.multiselect`, `st.number_input`, `st.slider`, `st.expander`,
  `st.popover`, `st.metric`, `st.altair_chart`, `st.download_button`, `st.dialog` (not used yet).
- **Custom HTML/CSS**: brand header, ring, hours axis rows, tiles, list rows, gauge, insight bars, clock.
- **Restyled built-ins that now look custom**: radio buttons drawn as chips, buttons drawn as tiles and as axis rows.

## 2. Migration plan

1. **Theme / tokens module** `theme.py`: every colour (light + dark), text style, spacing step and radius from
   DESIGN.md sections 2–4, written once in Python. It produces (a) CSS custom properties (`--tint`, `--label`,
   `--text-headline`...) with a `prefers-color-scheme: dark` block, (b) the `[theme.light]` / `[theme.dark]` values in
   `config.toml`, and (c) colours for the SVGs and Altair charts. `style.css` then uses only `var(--...)`.
2. **Icon wrapper** `icons.py`: one function `icon(name)` that maps a semantic name (`taken`, `supplements`,
   `vitamin`, `mineral`, `omega`, `sleep`...) to a **Material Symbols Rounded** glyph. On the web we cannot ship SF
   Symbols (Apple licence), so the Android rule applies everywhere.
3. **Shared primitives** `ui.py`, built only from tokens and Streamlit widgets: `section` (inset grouped section with
   header and footer), `row` (icon tile + headline + subheadline + trailing chevron / value / check), `icon_tile`,
   `primary_button`, `secondary_button`, `progress_ring`, `empty_state`, `sheet` (on `st.dialog`). Plus a hidden
   **Design System** screen (`?screen=design-system`) that renders every token, text style, icon and primitive.
4. **Screens, one at a time** (Prompt 4), each with light + dark screenshots and its own commit:
   Today → Supplements (my list) → Add/Edit sheet (popover → `st.dialog`) → Supplement detail (guide card) →
   History (only if approved, see below) → Settings (My hours). Then the two app-specific windows (Vitamin D, Data)
   with the same primitives.
5. **QA pass** (Prompt 5): search for leftover hex / px values, test 200% text, check labels and 44px targets,
   check dark mode.

### Libraries for native iOS behaviour
**None added.** This is a Streamlit web app, and the course deploys it as one on 23/12 (Streamlit Community Cloud).
Everything in DESIGN.md that a browser can do is done with Streamlit widgets + CSS. Things a browser cannot do
natively (see Decisions in DESIGN.md): collapsing large titles, swipe actions, long-press context menus, haptics,
sheet detents, SF Symbols. Getting those would mean rewriting the app as a native app (for example SwiftUI, or
React Native with Expo + `react-native-screens` for the native navigation stack and large titles, `expo-symbols`
for SF Symbols on iOS, `expo-haptics`, and `react-native-gesture-handler` for swipe actions). That is a rewrite,
not a restyle, and not realistic before Demo Day.

### Screenshots
There is no iOS simulator or Android emulator on this Windows machine, and the app is a web page. Screenshots are
taken in Chrome emulating an **iPhone 15 (390×844)** and a **Pixel 7 (412×915)**, each in light and dark mode, plus a
200% text-size check.

## 3. Open questions for the team (decide before the screen steps)
1. **Tint colour.** DESIGN.md says one accent = system blue. The logo is teal. Keep blue for controls and leave the
   logo teal, or recolour the logo too?
2. **Today layout.** DESIGN.md 7.1 wants grouped sections by time of day (Morning / Afternoon / Evening / Bedtime)
   with a trailing check, and allows scrolling. Earlier we chose an hours axis with no scrolling.
3. **History screen.** Needs storing past days (today only today's ticks are stored, in the browser). That is a
   storage change, which CLAUDE.md rule 6 forbids during a restyle without an explicit go-ahead.
4. **Tabs.** DESIGN.md lists Today / Supplements / History / Settings. Our 5 windows stay as they are (rule 6: no
   navigation changes) unless the team decides otherwise.
5. **Figma frames.** Prompt 4 needs a Figma link per screen. Without one, screens are matched to DESIGN.md only.

### Team decisions (30/12/2026, answered by Oz)
1. **Tint colour: A.** Blue stays the colour of controls (buttons, links, selection); the logo stays teal.
   Note: this question was written before the warm redesign of 25/12 (peach accent, dark primary in `theme.py`).
   Avital: apply the decision to the current theme, or say if it no longer fits.
   **Avital's answer (30/12/2026): it no longer fits. The warm colours stay** (charcoal buttons, peach accent).
2. **Today layout: B.** Group the doses by time of day (Morning / Afternoon / Evening / Bedtime) with a trailing
   check on each dose; scrolling is allowed. This replaces the earlier hours axis with no scrolling.
3. **History screen: B, go-ahead given.** Store past days (the ticks of each day) in the browser, next to the
   schedule that `memory.py` already saves. This is the explicit go-ahead that CLAUDE.md rule 6 asks for, for this
   storage change only.
4. **Tabs: A.** Keep the 5 tabs (היום, התוספים, ויטמין D, נתונים, השעות שלי). Since there is no History tab,
   the History screen lives inside an existing tab (for example a card or menu item in היום or התוספים).
5. **Figma: B.** There are no Figma frames. Match each screen to DESIGN.md only.
