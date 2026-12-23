"""כל האייקונים באפליקציה עוברים כאן. DESIGN.md סעיף 5.

שם אחד לכל משמעות (למשל "taken"), ומכאן הסמל בפועל. באתר אסור להשתמש ב-SF Symbols (רישיון של Apple), ולכן
משתמשים ב-Material Symbols Rounded, שכבר מגיעים עם Streamlit.
"""
ICONS = {
    # הלשוניות למטה
    "tab.today": "today", "tab.supplements": "pill", "tab.vitamin_d": "sunny", "tab.data": "bar_chart",
    "tab.settings": "schedule",
    # ניווט ופעולות. בעברית "חזרה" מצביע ימינה ו"פתיחה" שמאלה
    "back": "chevron_right", "chevron": "chevron_left", "add": "add", "reset": "restart_alt", "info": "info",
    "download": "download", "warning": "warning", "close": "close", "search": "search",
    # מצבים
    "taken": "check_circle", "not_taken": "radio_button_unchecked", "late": "schedule", "empty": "pill",
    # נושאים בתוך החלונות
    "list": "checklist", "day": "calendar_month", "clock": "schedule", "alerts": "warning",
    "reminders": "notifications", "guide": "menu_book", "research": "science", "blood": "bloodtype",
    "model": "psychology", "calendar": "calendar_month", "sleep": "bedtime", "workout": "fitness_center",
    "meal": "restaurant",
    # קטגוריות של תוספים (לפי timing_rules.csv)
    "cat.ויטמין": "pill", "cat.מינרל": "diamond", "cat.חומצות שומן": "water_drop", "cat.מערכת עיכול": "gastroenterology",
    "cat.ספורט": "fitness_center", "cat.צמחי מרפא": "eco", "cat.תוספים נוספים": "science",
    # תוספים עם סמל משלהם (id ב-timing_rules.csv)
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
    """השם הסמנטי של האייקון של תוסף: סמל משלו אם יש, אחרת של הקטגוריה."""
    return f"supp.{supp_id}" if f"supp.{supp_id}" in ICONS else f"cat.{category}" if f"cat.{category}" in ICONS else "empty"
