"""מסך מערכת העיצוב (מוסתר): הטוקנים, ההדרגות, הטקסט, האייקונים והרכיבים, לבדיקה בבהיר ובכהה.

נפתח בכתובת ?screen=design-system. לא מופיע בסרגל הלשוניות.
"""
import streamlit as st

import icons
import schedule_view
import theme
import ui


def show():
    ui.app_header(schedule_view.ICON, "Design System")
    ui.page_title("מערכת העיצוב", "מוסתר, לבדיקה בלבד")

    ui.section_title("צבעים")
    sw = "".join(f'<div class="ds-sw"><div><i style="background:{lt}"></i><i style="background:{dk}"></i></div>{name}</div>'
                 for name, (lt, dk) in theme.COLORS.items())
    st.markdown(f'<div class="ds-grid">{sw}</div>', unsafe_allow_html=True)
    scales = {"Sand": theme.SAND, "Peach": theme.PEACH, "Rose": theme.ROSE, "Honey": theme.HONEY, "Sage": theme.SAGE,
              "Clay": theme.CLAY, "Dusk": theme.DUSK}
    st.markdown("".join(f'<div class="ds-sw"><div>{"".join(f"<i style=background:{v}></i>" for v in sc.values())}</div>'
                        f'{n}</div>' for n, sc in scales.items()), unsafe_allow_html=True)
    st.caption("למעלה: בכל צבע, בהיר משמאל וכהה מימין. למטה: הסקאלות, מהבהיר לכהה.")

    ui.section_title("הדרגות")
    st.markdown('<div class="ds-grad">' + "".join(f'<div style="background:var(--grad-{n})">{n}</div>' for n in theme.GRADIENTS)
                + "</div>", unsafe_allow_html=True)

    ui.section_title("טקסט")
    rows = "".join(f'<div class="ds-type"><span style="font:var(--text-{n})">ויטמין D3 · 13:00</span>'
                   f'<small>{n} {s}px {w}</small></div>' for n, (s, w) in theme.TEXT.items())
    st.markdown(f"<div>{rows}</div>", unsafe_allow_html=True)

    ui.section_title("רווחים ופינות")
    st.markdown("".join(f'<div class="ds-space"><i style="width:var(--space-{s})"></i>{s}</div>' for s in theme.SPACE)
                + '<div class="ds-radius">' + "".join(f'<div style="border-radius:var(--radius-{n})" title="{n}"></div>'
                                                      for n in theme.RADIUS) + "</div>", unsafe_allow_html=True)

    ui.section_title("אייקונים")
    st.markdown('<div class="ds-icons">' + "".join(f"<div>{icons.kit(n)}{n}</div>" for n in icons.KIT) + "</div>",
                unsafe_allow_html=True)

    ui.section_title("רכיבים")
    ui.summary_card(2, 4, "הבא בתור: ברזל · 19:30")
    ui.period_cards([("בוקר", "morning", 1, 2), ("צהריים", "noon", 1, 1), ("ערב", "evening", 0, 1),
                     ("שינה", "bedtime", 0, 1)])
    ui.group_head("לפני השינה", "bedtime")
    ui.dose_item("ds1", "ויטמין D3", "עם הארוחה הגדולה", "13:00", "next", chip="בעוד 2 ש׳ 23 ד׳")
    ui.dose_item("ds2", "ברזל", "לפני ארוחת הבוקר", "07:00", "taken")
    ui.dose_item("ds3", "מגנזיום", "כשעה לפני השינה", "22:00", "missed")
    ui.dose_item("ds4", "סידן", "עם ארוחת הצהריים", "13:00", "wait")
    ui.choice("בחירה", ["a", "b"], "ds_choice", {"a": "ארוחת צהריים", "b": "ארוחת ערב"}, ["time.noon", "time.evening"])
    st.radio("מתג", ["IU", "מק\"ג"], horizontal=True, key="ds_seg")
    st.pills("גלולות", ["ויטמין D3", "ברזל", "סידן"], selection_mode="multi", default=["ברזל"], key="ds_pills")
    ui.primary_button("כפתור ראשי", key="ds_primary")
    ui.secondary_button("כפתור משני", key="ds_secondary")
    ui.empty_state("med.capsule", "עדיין אין תוספים בלוח", "בוחרים אותם פעם אחת, והלוח של כל יום נבנה לבד.",
                   "הוספת תוספים", key="ic_ds_empty")
    st.toggle("מתג", value=True, key="ds_toggle")
    st.time_input("שעה", key="ds_time")
