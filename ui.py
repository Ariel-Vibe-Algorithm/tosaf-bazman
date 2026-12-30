"""אבני הבניין המשותפות של המסכים. כולן בנויות מרכיבים של Streamlit ומהטוקנים ב-theme.py.

בסגנון החדש (ענף ui-warm, השראה מהמסכים ששלחה אביטל):
- app_header: הלוגו, שם האפליקציה ותאריך
- summary_card: הכרטיס הגדול "2 מתוך 4 נלקחו היום" עם טבעת בהדרגה חמה
- period_cards: ארבעה כרטיסים קטנים: בוקר, צהריים, ערב, שינה, כל אחד עם טבעת משלו
- group_head: כותרת קטנה עם אייקון מעל המנות של חלק אחד ביום
- week_chart / history_days: שבעה עמודות של השבוע, ורשימת הימים במסך ההיסטוריה
- dose_item: שורת תוסף בכרטיס, עם עיגול סימון "לקחתי" בקצה
- section_head: כותרת של חלק עם כפתור קטן "+ הוספה"
- step_header / step_title / step_footer: מסכי שאלה אחת (פס התקדמות, חץ חזרה, כפתור "המשך" עגול בתחתית)
- choice: כרטיסי בחירה גדולים עם אייקון ועיגול (st.radio)

- section_title: כותרת של חלק במסך

מהגרסאות הקודמות, עדיין בשימוש במסכים שלא עוצבו מחדש (הם מקבלים את הצבעים החדשים דרך הטוקנים):

- section: רשימה מקובצת (inset grouped) עם כותרת והערה מתחת
- row: שורה עם אריח אייקון, כותרת, שורת משנה ומשהו בקצה (חץ, עיגול סימון או ערך)
- icon_tile: אריח צבעוני עם סמל לבן
- primary_button / secondary_button
- progress_ring: טבעת התקדמות בסגנון Activity
- empty_state: מסך ריק עם הסבר ופעולה אחת
- sheet: חלון שעולה מלמטה (על בסיס st.dialog)

העיצוב של כולם ב-style.css. השמות של המפתחות (key) קובעים את המראה: tone-<צבע> לצבע, ו-trail-<סוג> לקצה השורה.
"""
import re
from base64 import b64encode
from contextlib import contextmanager
from html import escape

import streamlit as st

import theme
import icons
from icons import glyph, icon


def icon_tile(name: str, tone: str = "tint", size: str = "") -> str:
    """HTML של אריח: ריבוע מעוגל בצבע הקטגוריה, וסמל לבן. size="lg" לאריח גדול."""
    return f'<span class="tile tone-{tone} {size}" aria-hidden="true">{glyph(name)}</span>'


@contextmanager
def section(key: str, header: str | None = None, footer: str | None = None):
    """רשימה מקובצת. כל מה שנכתב בתוך ה-with מופיע כשורות בכרטיס אחד, עם קו דק ביניהן."""
    if header:
        st.markdown(f'<div class="sec-head">{escape(header)}</div>', unsafe_allow_html=True)
    with st.container(key=f"sec_{key}"):
        yield
    if footer:
        st.markdown(f'<div class="sec-foot">{escape(footer)}</div>', unsafe_allow_html=True)


def row(title: str, subtitle: str = "", *, icon_name: str | None = None, tone: str = "tint", trailing: str = "chevron",
        key: str, on_click=None, args=(), checked: bool = False, state_label: str = "", disabled: bool = False):
    """שורה שלוחצים עליה (כפתור של Streamlit).

    trailing: "chevron" (פותח משהו), "check" (עיגול סימון; checked = מסומן), "none".
    state_label: טקסט שרק קורא מסך שומע (למשל "נלקח"), כי העיגול עצמו הוא ציור.
    """
    kind = f"{trailing}-on" if trailing == "check" and checked else trailing
    label = f"**{title}**" + (f" {subtitle}" if subtitle else "") + (f" *{state_label}*" if state_label else "")
    with st.container(key=f"row_trail-{kind}_tone-{tone}_{key}"):
        return st.button(label, icon=icon(icon_name) if icon_name else None, key=f"btn_{key}", width="stretch",
                         on_click=on_click, args=args, disabled=disabled)


def static_rows(rows: list[dict]) -> str:
    """HTML של שורות שלא לוחצים עליהן. כל שורה: title, subtitle, icon_name, tone, value."""
    out = ""
    for r in rows:
        tile = icon_tile(r["icon_name"], r.get("tone", "tint")) if r.get("icon_name") else ""
        sub = f'<span>{escape(r["subtitle"])}</span>' if r.get("subtitle") else ""
        val = f'<em>{escape(r["value"])}</em>' if r.get("value") else ""
        out += f'<div class="srow">{tile}<div><b>{escape(r["title"])}</b>{sub}</div>{val}</div>'
    return f'<div class="srows">{out}</div>'


def primary_button(label: str, key: str, **kw):
    """הכפתור הראשי: מלא, בצבע ה-tint, ברוחב מלא. לכל היותר אחד במסך."""
    return st.button(label, key=key, type="primary", width="stretch", **kw)


def secondary_button(label: str, key: str, **kw):
    """כפתור משני: רקע עדין בגוון ה-tint."""
    return st.button(label, key=key, type="secondary", width="stretch", **kw)


def progress_ring(done: int, total: int, caption: str = "נלקחו היום", size: str = "") -> str:
    """HTML של טבעת התקדמות (כמו טבעות הפעילות של Apple), ובאמצע "X מתוך Y"."""
    r, part = 42, (done / total if total else 0)
    length = 2 * 3.14159 * r
    style = theme.svg_style({"tr": ("stroke", "fill"), "pr": ("stroke", "systemGreen")})
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">{style}'
           f'<circle class="tr" cx="50" cy="50" r="{r}" fill="none" stroke-width="11"/>'
           + (f'<circle class="pr" cx="50" cy="50" r="{r}" fill="none" stroke-width="11" stroke-linecap="round" '
              f'stroke-dasharray="{length * part:.2f} {length:.2f}" transform="rotate(-90 50 50)"/>' if done else "")
           + "</svg>")
    src = "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()
    return (f'<div class="ring {size}" role="img" aria-label="{done} מתוך {total} {escape(caption)}">'
            f'<img src="{src}" alt=""><div class="ring-in"><b>{done}</b><small>מתוך {total}</small>'
            f'<span>{escape(caption)}</span></div></div>')


def empty_state(icon_name: str, title: str, body: str, button: str | None = None, key: str = "empty", **kw):
    """מסך ריק: אייקון גדול, כותרת, הסבר, ולכל היותר פעולה אחת."""
    art = icons.kit(icon_name, "empty-icon") if icon_name in icons.KIT else \
        f'<span class="empty-icon" aria-hidden="true">{glyph(icon_name)}</span>'
    st.markdown(f'<div class="empty">{art}<b>{escape(title)}</b><p>{escape(body)}</p></div>', unsafe_allow_html=True)
    if button:
        primary_button(button, key=key, **kw)


def sheet(title: str):
    """חלון שעולה מלמטה. משתמשים בו כמו ב-st.dialog: @sheet("כותרת") מעל פונקציה."""
    return st.dialog(title, width="small")


def large_title(text: str, eyebrow: str = "", trailing_html: str = ""):
    """כותרת גדולה של מסך (Large Title), ומעליה שורה קטנה (למשל התאריך)."""
    top = f'<div class="eyebrow">{escape(eyebrow)}</div>' if eyebrow else ""
    st.markdown(f'<div class="large-title">{top}<div class="lt-row"><div class="lt" role="heading" aria-level="1">{escape(text)}</div>{trailing_html}</div></div>',
                unsafe_allow_html=True)


# ================================================================= הסגנון החדש (ui-warm)
def ring(part: float, uid: str, size: int = 100, stroke: float = 10, stops=None) -> str:
    """SVG של טבעת התקדמות. stops = שמות של טוקני צבע להדרגה (ברירת מחדל: בוקר, צהריים, ערב).
    הצבעים נקראים מהמשתנים של CSS, ולכן מתחלפים לבד במצב כהה."""
    stops = stops or theme.RING
    r = (size - stroke) / 2
    length = 2 * 3.14159 * r
    grad = "".join(f'<stop offset="{i / max(len(stops) - 1, 1):.2f}" style="stop-color:var(--{c})"/>'
                   for i, c in enumerate(stops))
    arc = (f'<circle cx="{size / 2}" cy="{size / 2}" r="{r:.1f}" fill="none" stroke="url(#g-{uid})" '
           f'stroke-width="{stroke}" stroke-linecap="round" stroke-dasharray="{length * part:.1f} {length:.1f}" '
           f'transform="rotate(-90 {size / 2} {size / 2})"/>' if part > 0 else "")
    return (f'<svg viewBox="0 0 {size} {size}" aria-hidden="true"><defs><linearGradient id="g-{uid}" x1="0" y1="0" '
            f'x2="1" y2="1">{grad}</linearGradient></defs><circle cx="{size / 2}" cy="{size / 2}" r="{r:.1f}" '
            f'fill="none" style="stroke:var(--inset)" stroke-width="{stroke}"/>{arc}</svg>')


def app_header(image: str, date_text: str):
    """שורה עליונה: לוגו ושם האפליקציה, ומשמאל התאריך."""
    st.markdown(f'<div class="apphead"><div class="brand"><img src="{image}" alt=""><b>תוסף בזמן</b></div>'
                f'<span class="datechip">{escape(date_text)}</span></div>', unsafe_allow_html=True)


def page_title(text: str, sub: str = ""):
    """כותרת גדולה של מסך, ושורת הסבר אופציונלית מתחת."""
    st.markdown(f'<div class="ptitle" role="heading" aria-level="1">{escape(text)}</div>'
                + (f'<div class="psub">{escape(sub)}</div>' if sub else ""), unsafe_allow_html=True)


def summary_card(done: int, total: int, line: str, name: str = "", hour: str = ""):
    """הכרטיס הגדול: כמה נלקחו מתוך כמה, וטבעת בהדרגה חמה. מתחת: line, ואחריו שם ושעה (למשל "הבא בתור:").
    השם והשעה מבודדים (bdi), כי שם כמו "ויטמין D3" ליד שעה מתבלגן בעברית."""
    part = done / total if total else 0
    if name:
        line = f"{escape(line)} <bdi>{escape(name)}</bdi> · <bdi>{escape(hour)}</bdi>"
    else:
        line = escape(line)
    st.markdown(f'<div class="hero" role="group" aria-label="{done} מתוך {total} נלקחו היום">'
                f'<div class="hero-txt"><b class="hero-num">{done}<small>/{total}</small></b>'
                f'<span class="hero-cap">נלקחו היום</span><span class="hero-line">{line}</span></div>'
                f'<div class="hero-ring">{ring(part, "hero", 120, 11)}{icons.kit("med.capsule")}</div></div>',
                unsafe_allow_html=True)


def period_cards(periods: list[tuple[str, str, int, int]]):
    """כרטיסים קטנים בשורה: [(שם, מפתח: morning/noon/evening/bedtime, נלקחו, סך הכול)]."""
    cells = ""
    for name, key, done, total in periods:
        part = done / total if total else 0
        count = f'{done}<small>/{total}</small>' if total else '<small>אין</small>'
        said = f"{done} מתוך {total}" if total else "אין מנות"
        cells += (f'<div class="period tone-{key}{" none" if not total else ""}" role="group" aria-label="{escape(name)}: {said}">'
                  f'<div class="pring">{ring(part, key, 64, 8, (key, key))}{icons.kit("time." + key)}</div>'
                  f'<div class="ptxt"><b>{count}</b><span>{escape(name)}</span></div></div>')
    st.markdown(f'<div class="periods">{cells}</div>', unsafe_allow_html=True)


def group_head(name: str, key: str):
    """כותרת של חלק ביום מעל המנות שלו. key: morning/noon/evening/bedtime (קובע אייקון וצבע)."""
    st.markdown(f'<div class="grp tone-{key}" role="heading" aria-level="3">{icons.kit("time." + key)}{escape(name)}</div>',
                unsafe_allow_html=True)


def week_chart(done: int, total: int, days: list[tuple[str, str, int, int]]):
    """כרטיס של שבעה ימים: [(אות היום, שם מלא לקורא מסך, סומנו, סך הכול)]. סך הכול 0 = אין רישום."""
    bars = ""
    for letter, full, n, m in days:
        said = f"{n} מתוך {m}" if m else "אין רישום"
        bars += (f'<div class="wday{"" if m else " none"}" role="img" aria-label="{escape(full)}: {said}">'
                 f'<small>{f"{n}/{m}" if m else "–"}</small><div class="wbar"><i style="height:{100 * n / m if m else 0:.0f}%"></i></div>'
                 f'<b>{escape(letter)}</b></div>')
    st.markdown(f'<div class="week"><b class="hero-num">{done}<small>/{total}</small></b>'
                f'<span class="hero-cap">מנות סומנו ב-7 הימים האחרונים</span><div class="wdays">{bars}</div></div>',
                unsafe_allow_html=True)


def history_days(days: list[tuple[str, int, int, str]]):
    """רשימת ימים: [(תאריך, סומנו, סך הכול, שורת פירוט)]."""
    rows = "".join(f'<div class="hday{" full" if n == m else ""}"><div><b>{escape(name)}</b><span>{escape(note)}</span></div>'
                   f'<em>{n}/{m}</em></div>' for name, n, m, note in days)
    st.markdown(f'<div class="hdays">{rows}</div>', unsafe_allow_html=True)


def dose_item(key: str, name: str, sub: str, hour: str, state: str, chip: str = "", on_click=None, args=()):
    """שורת תוסף בכרטיס. state: taken / missed / next / wait.
    העיגול בקצה הוא כפתור: לחיצה מסמנת שלקחת, ולחיצה נוספת מבטלת. השם שלו (למשל "לקחתי ברזל") נשמע בקורא מסך."""
    taken = state == "taken"
    tag = ""
    if state == "next":
        tag = f'<em class="chip next">{icons.kit("clock")}{escape(chip)}</em>'
    elif state == "missed":
        tag = '<em class="chip missed">פוספס</em>'
    elif taken:
        tag = '<em class="chip taken">נלקח</em>'
    sub = re.sub(r'(?<=\d)–(?=\d)', '-', sub)  # טווח "30–60" מתהפך בעברית עם קו ארוך. מקף רגיל לא
    with st.container(key=f"dose_{state}_{key}", horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown(f'<div class="dose"><span class="dose-tile">{icons.kit("med.capsule")}</span><div class="dose-txt">'
                    f'<div class="dose-top"><b>{escape(name)}</b><time>{hour}</time></div>'
                    f'<div class="dose-sub"><span>{escape(sub)}</span>{tag}</div></div></div>', unsafe_allow_html=True)
        return st.button(f"{'ביטול הסימון של' if taken else 'לקחתי'} {name}", key=f"take_{key}",
                         on_click=on_click, args=args)


def section_head(text: str, button: str, key: str, **kw):
    """כותרת של חלק, ומשמאל כפתור קטן עם + (למשל "הוספה")."""
    with st.container(key="secthead", horizontal=True, vertical_alignment="center"):
        section_title(text)
        return st.button(button, key=f"ic_{key}", **kw)


def step_header(step: int, total: int, key: str, on_back=None, args=()):
    """ראש של מסך שאלה: עיגול עם חץ חזרה, ופס התקדמות דק."""
    with st.container(key=f"stephead_{key}", horizontal=True, vertical_alignment="center"):
        if on_back:
            st.button("חזרה", key=f"ic_back_{key}", on_click=on_back, args=args)
        pct = round(100 * step / total)
        st.markdown(f'<div class="stepbar" role="progressbar" aria-label="שלב {step} מתוך {total}" aria-valuemin="0" '
                    f'aria-valuemax="{total}" aria-valuenow="{step}"><i style="width:{pct}%"></i></div>',
                    unsafe_allow_html=True)


def section_title(text: str):
    st.markdown(f'<div class="sect-t" role="heading" aria-level="2">{escape(text)}</div>', unsafe_allow_html=True)


def step_title(text: str, sub: str = ""):
    page_title(text, sub)


def step_footer(label: str, key: str, **kw):
    """הכפתור הראשי של מסך שאלה: עגול ושחור-חם, צף בתחתית המסך."""
    with st.container(key="stepfoot"):
        return st.button(label, key=key, type="primary", width="stretch", **kw)


def choice(label: str, options: list, key: str, names: dict, icon_names: list, subs: dict | None = None):
    """כרטיסי בחירה גדולים (כמו "Choose your sex" בהשראה): אייקון בעיגול, שם, ועיגול בחירה בקצה.
    בנוי על st.radio, כך שהמקלדת וקורא המסך עובדים כרגיל. subs = שורת הסבר קטנה לכל אפשרות."""
    st.markdown(f"<style>{icons.choice_css(key, icon_names)}</style>", unsafe_allow_html=True)
    subs = subs or {}
    with st.container(key=f"choice_{key}"):
        return st.radio(label, options, key=key, label_visibility="collapsed",
                        format_func=lambda o: f"**{names[o]}**" + (f"  \n{subs[o]}" if o in subs else ""))
