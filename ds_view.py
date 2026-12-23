"""מסך מערכת העיצוב (מוסתר): הטוקנים, הטקסט, האייקונים והרכיבים של ערכת Pill Mind, לבדיקה בבהיר ובכהה.

נפתח בכתובת ?screen=design-system. לא מופיע בסרגל הלשוניות.
"""
import streamlit as st

import icons
import theme
import ui


def show():
    ui.greeting("Design System", "ערכת Pill Mind · מוסתר, לבדיקה בלבד", "")

    ui.section_title("צבעים")
    sw = "".join(f'<div class="ds-sw"><div><i style="background:{lt}"></i><i style="background:{dk}"></i></div>{name}</div>'
                 for name, (lt, dk) in theme.COLORS.items())
    st.markdown(f'<div class="ds-grid">{sw}</div>', unsafe_allow_html=True)
    scales = {"Primary": theme.PRIMARY, "Neutral": theme.NEUTRAL, "Success": theme.SUCCESS, "Error": theme.ERROR,
              "Warning": theme.WARNING, "Info": theme.INFO}
    st.markdown("".join(f'<div class="ds-sw"><div>{"".join(f"<i style=background:{v}></i>" for v in sc.values())}</div>'
                        f'{n}</div>' for n, sc in scales.items()), unsafe_allow_html=True)
    st.caption("למעלה: בכל צבע, בהיר משמאל וכהה מימין. למטה: הסקאלות של הערכה, מהבהיר לכהה.")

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
    ui.week_strip("היום, 23 בדצמבר", [(d, 20 + i, i == 3) for i, d in enumerate(["א׳", "ב׳", "ג׳", "ד׳", "ה׳", "ו׳", "ש׳"])])
    ui.filter_tabs({"all": ("הכול", 4), "taken": ("נלקחו", 1), "missed": ("פוספסו", 1)}, key="ds_filter")
    ui.dose_card("ds1", "ויטמין D3", ["עם הארוחה הגדולה"], "13:00", "next", badge="בעוד 2 ש׳ 23 ד׳")
    ui.dose_card("ds2", "ברזל", ["לפני ארוחת הבוקר"], "07:00", "taken")
    ui.dose_card("ds3", "מגנזיום", ["כשעה לפני השינה"], "22:00", "missed")
    ui.dose_card("ds4", "סידן", ["עם ארוחת הצהריים"], "13:00", "wait")
    ui.primary_button("כפתור ראשי", key="ds_primary")
    ui.secondary_button("כפתור משני", key="ds_secondary")
    ui.empty_state("med.capsule", "עדיין אין תוספים בלוח", "בוחרים אותם פעם אחת, והלוח של כל יום נבנה לבד.",
                   "הוספת תוספים", key="ic_ds_empty")
    st.toggle("מתג", value=True, key="ds_toggle")
    st.time_input("שעה", key="ds_time")
