"""אבני הבניין המשותפות של המסכים. כולן בנויות מרכיבים של Streamlit ומהטוקנים ב-theme.py.

לפי ערכת Pill Mind (עמוד Components ב-Figma):
- greeting: ברכה עם תמונה עגולה (Profile / welcome)
- week_strip: השבוע הנוכחי, והיום מסומן (calender home)
- section_title: כותרת של חלק במסך
- filter_tabs: לשוניות סינון עם מספר (Tab, Section=3)
- dose_card: כרטיס תוסף עם כפתור "לקחתי" ותווית "הבא בתור" או "פוספס" (Cards home + badge + button)
- empty_state: מסך ריק עם אייקון, הסבר ופעולה אחת

מהגרסה הקודמת, למסכים שעוד לא עוצבו מחדש:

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


# ================================================================= רכיבים לפי ערכת Pill Mind
def greeting(title: str, subtitle: str, image: str):
    """ברכה בראש המסך: תמונה עגולה (כאן הלוגו), כותרת ושורה מתחת."""
    img = f'<img src="{image}" alt="">' if image else ""
    st.markdown(f'<div class="greet">{img}<div><div class="greet-t" role="heading" aria-level="1">'
                f'{escape(title)}</div><div class="greet-s">{escape(subtitle)}</div></div></div>', unsafe_allow_html=True)


def week_strip(label: str, days: list[tuple[str, int, bool]]):
    """השבוע במבט אחד. days = [(אות היום, מספר, האם זה היום)]. לקריאה בלבד: אין לוח של ימים אחרים."""
    cells = "".join(f'<li class="{"today" if on else ""}"{" aria-current=\"date\"" if on else ""}><span>{escape(d)}</span>'
                    f'<b>{n}</b></li>' for d, n, on in days)
    st.markdown(f'<div class="week"><div class="week-t">{escape(label)}</div><ol>{cells}</ol></div>', unsafe_allow_html=True)


def section_title(text: str):
    st.markdown(f'<div class="sect-t" role="heading" aria-level="2">{escape(text)}</div>', unsafe_allow_html=True)


def filter_tabs(options: dict, key: str) -> str:
    """לשוניות סינון: {ערך: (שם, מספר)}. מחזיר את הערך שנבחר (הראשון אם לא נבחר כלום)."""
    first = next(iter(options))
    with st.container(key=f"filter_{key}"):
        got = st.segmented_control(" ", list(options), default=first, key=key, label_visibility="collapsed",
                                   format_func=lambda v: f"{options[v][0]} **{options[v][1]}**", width="stretch")
    return got or first


def dose_card(key: str, name: str, lines: list[str], hour: str, state: str, badge: str = "", on_click=None, args=()):
    """כרטיס של מנה אחת.

    state: "taken" (כפתור ירוק "נלקח"), "missed" (תווית אדומה "פוספס"), "next" (תווית כחולה עם הזמן שנשאר),
    "wait" (סתם מחכה). badge = הטקסט של התווית. הכפתור מסמן שלקחת, ולחיצה נוספת מבטלת.
    """
    taken = state == "taken"
    tag = ""
    if state == "next":
        tag = f'<div class="badge next">{icons.kit("badge.clock")}{escape(badge)}</div>'
    elif state == "missed":
        tag = f'<div class="badge missed">{escape(badge or "פוספס")}</div>'
    # טווח כמו "30–60" מתהפך בעברית ("60–30") כשיש קו מפריד ארוך. מקף רגיל נשאר בסדר הנכון
    sub = "".join(f"<span>{escape(re.sub(r'(?<=\d)–(?=\d)', '-', x))}</span>" for x in lines)
    with st.container(key=f"card_{state}_{key}"):
        st.markdown(f'<div class="card-img">{icons.kit("med.capsule")}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="card-txt"><b>{escape(name)}</b>{sub}<span class="when"><time>{hour}</time>'
                    f'<i aria-hidden="true">|</i>כל יום</span></div>{tag}', unsafe_allow_html=True)
        return st.button(f"{'נלקח' if taken else 'לקחתי'} *{name}*", key=f"take_{key}", type="primary", width="stretch",
                         on_click=on_click, args=args)
