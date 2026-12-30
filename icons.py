"""כל האייקונים באפליקציה עוברים כאן.

1. האייקונים שלנו, בתיקייה assets/icons: מסט Magicoon של ערכת Pill Mind ב-Figma, ועוד כמה אייקונים בקו דק שציירנו
   בעצמנו באותו סגנון (sunrise, moon, bed, sun-line, dumbbell, rest, check, arrow-back, bell). הם מצוירים בצבע של טוקן
   (currentColor), ולכן מתחלפים לבד במצב כהה:
   - `kit(name)`: HTML של אייקון בתוך טקסט או כרטיס.
   - `button_css({key: name})`: מחבר אייקון לכפתור של Streamlit לפי ה-key שלו (למשל הלשוניות למטה).
   - `choice_css(key, [names])`: אייקון לכל אפשרות בכרטיסי בחירה (st.radio בתוך ui.choice).
2. מסכים שעוד לא עוצבו מחדש לפי הערכה משתמשים זמנית ב-Material Symbols שמגיעים עם Streamlit (`icon`, `glyph`).
"""
import re
from base64 import b64encode
from functools import cache
from pathlib import Path

DIR = Path(__file__).resolve().parent / "assets" / "icons"

# שם לפי משמעות -> (קובץ רגיל, קובץ כשהוא נבחר). השמות של הקבצים כמו בערכה
KIT = {
    "tab.today": ("home-tab-active", "home-tab-active"),
    "tab.supplements": ("pills", "pills-filled"),
    "tab.vitamin_d": ("sun", "sun"),
    "tab.data": ("chart-bar-filled", "chart-bar-filled"),
    "tab.settings": ("settings", "settings-filled"),
    "clock": ("clock", "clock"),
    "badge.clock": ("clock-badge", "clock-badge"),
    "prev": ("angle-right-small", "angle-right-small"),  # בעברית "הקודם" מצביע ימינה
    "next": ("angle-left-small", "angle-left-small"),
    "add": ("plus", "plus"),
    "add.square": ("plus-square", "plus-square"),
    "med.capsule": ("capsule-56", "capsule-56"),
    "med.pill": ("pill-56", "pill-56"),
    "back": ("arrow-back", "arrow-back"),  # בעברית "חזרה" מצביע ימינה
    "check": ("check", "check"),
    "bell": ("bell", "bell"),
    "time.morning": ("sunrise", "sunrise"),
    "time.noon": ("sun-line", "sun-line"),
    "time.evening": ("moon", "moon"),
    "time.bedtime": ("bed", "bed"),
    "workout": ("dumbbell", "dumbbell"),
    "rest": ("rest", "rest"),
}
# אייקונים עם פרטים פנימיים: נכנסים לדף כ-SVG (ולא כמסכה), והצבע הכהה שלהם מוחלף ב-currentColor
INLINE = {"med.capsule", "med.pill"}


@cache
def _svg(file: str) -> str:
    return (DIR / f"{file}.svg").read_text(encoding="utf-8")


def uri(name: str, active: bool = False) -> str:
    """האייקון כ-data URI, לשימוש כמסכה ב-CSS."""
    return "data:image/svg+xml;base64," + b64encode(_svg(KIT[name][active]).encode()).decode()


@cache
def _inline(name: str) -> str:
    svg = _svg(KIT[name][0])
    head, rest = svg.split(">", 1)
    head = re.sub(r'\s(width|height|preserveAspectRatio|overflow|style)="[^"]*"', "", head)
    rest = re.sub(r"(fill|stroke):color\(display-p3[^)]*\);?", "", rest)
    svg = re.sub(r"#(151515|353535)", "currentColor", head + ">" + rest)
    # מזהים פנימיים (mask) ייחודיים לכל אייקון, כדי ששני אייקונים באותו דף לא יתנגשו
    return re.sub(r'(id="|url\(#|href="#)', lambda m: f"{m.group(1)}{name.replace('.', '-')}-", svg)


def kit(name: str, cls: str = "", label: str = "") -> str:
    """HTML של אייקון מהערכה. בלי label הוא קישוט בלבד, וקורא מסך מדלג עליו."""
    aria = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    if name in INLINE:
        return f'<span class="kic {cls}" {aria}>{_inline(name)}</span>'
    return f'<i class="kic {cls}" style="--ic:url({uri(name)})" {aria}></i>'


def button_css(buttons: dict) -> str:
    """CSS שמוסיף אייקון לכפתורים לפי ה-key שלהם: {key: שם}. בכפתור נבחר (type=primary) מוצגת הגרסה המלאה."""
    return "".join(f'.st-key-{key} button::before {{--ic: url({uri(name)});}}'
                   f'.st-key-{key} button[kind="primary"]::before {{--ic: url({uri(name, True)});}}'
                   for key, name in buttons.items())


def choice_css(key: str, names: list) -> str:
    """CSS שמוסיף אייקון בעיגול לכל אפשרות בכרטיסי בחירה, לפי הסדר: הראשונה מקבלת את names[0] וכו'."""
    return "".join(f'.st-key-choice_{key} [role="radiogroup"] > div:nth-of-type({i}) label {{--ic: url({uri(n)});}}'
                   for i, n in enumerate(names, 1))


# ---------------------------------------------------------------- זמני: Material Symbols למסכים שעוד לא עוצבו מחדש
ICONS = {
    "back": "chevron_right", "chevron": "chevron_left", "add": "add", "reset": "restart_alt", "info": "info",
    "download": "download", "warning": "warning", "close": "close", "search": "search",
    "taken": "check_circle", "not_taken": "radio_button_unchecked", "late": "schedule", "empty": "pill",
    "list": "checklist", "day": "calendar_month", "clock": "schedule", "alerts": "warning",
    "reminders": "notifications", "guide": "menu_book", "research": "science", "blood": "bloodtype",
    "model": "psychology", "calendar": "calendar_month", "sleep": "bedtime", "workout": "fitness_center",
    "meal": "restaurant", "bulb": "lightbulb",
    "cat.ויטמין": "pill", "cat.מינרל": "diamond", "cat.חומצות שומן": "water_drop", "cat.מערכת עיכול": "gastroenterology",
    "cat.ספורט": "fitness_center", "cat.צמחי מרפא": "eco", "cat.תוספים נוספים": "science",
    "supp.1": "sunny", "supp.12": "bloodtype", "supp.13": "bedtime", "supp.14": "skeleton", "supp.20": "set_meal",
    "supp.35": "bedtime", "supp.38": "fitness_center", "supp.37": "bolt", "supp.3": "nutrition",
}


def glyph(name: str) -> str:
    """שם הסמל ב-Material Symbols (לשימוש בתוך HTML עם הגופן של הסמלים)."""
    return ICONS[name]


def icon(name: str) -> str:
    """הסמל בפורמט של Streamlit, למשל ל-st.button(icon=...)."""
    return f":material/{ICONS[name]}:"


def supplement(supp_id: int, category: str) -> str:
    """השם של האייקון של תוסף (Material, למסכים הישנים): סמל משלו אם יש, אחרת של הקטגוריה."""
    return f"supp.{supp_id}" if f"supp.{supp_id}" in ICONS else f"cat.{category}" if f"cat.{category}" in ICONS else "empty"
