"""הטוקנים של העיצוב: כל הצבעים, סגנונות הטקסט, הרווחים והפינות, לפי DESIGN.md סעיפים 2 עד 4. רק כאן כותבים ערכים.

השימוש:
- `css()`: משתני CSS (`--tint`, `--text-headline`, `--space-16`...) עם גרסה כהה. app.py מכניס אותם לפני style.css,
  ו-style.css משתמש רק ב-`var(--...)`.
- `svg_style(...)`: צבעים לתמונות SVG (טבעת, שעון), שמתחלפים לבד במצב כהה.
- `CHART`: צבעים לגרפים של Altair.
- `python theme.py`: כותב מחדש את .streamlit/config.toml מהטוקנים (צריך להפעיל את האפליקציה מחדש אחרי זה).
"""
from pathlib import Path

# ---------------------------------------------------------------- צבעים: (בהיר, כהה). DESIGN.md סעיף 2
COLORS = {
    "tint": ("#007AFF", "#0A84FF"),  # systemBlue: כפתורים, קישורים, בחירה, מתגים
    "onTint": ("#FFFFFF", "#FFFFFF"),  # טקסט על צבע ה-tint
    "groupedBackground": ("#F2F2F7", "#000000"),  # רקע המסך מאחורי הרשימות
    "secondaryGroupedBackground": ("#FFFFFF", "#1C1C1E"),  # כרטיסים ושורות
    "tertiaryGroupedBackground": ("#F2F2F7", "#2C2C2E"),  # משהו בתוך שורה
    "label": ("#000000", "#FFFFFF"),
    "secondaryLabel": ("rgba(60,60,67,0.60)", "rgba(235,235,245,0.60)"),
    "tertiaryLabel": ("rgba(60,60,67,0.30)", "rgba(235,235,245,0.30)"),
    "separator": ("rgba(60,60,67,0.29)", "rgba(84,84,88,0.65)"),
    "fill": ("rgba(120,120,128,0.20)", "rgba(120,120,128,0.36)"),  # מסלול של טבעת או פס, צ'יפים
    "systemGreen": ("#34C759", "#30D158"),  # נלקח, הצלחה
    "systemOrange": ("#FF9500", "#FF9F0A"),  # בקרוב
    "systemRed": ("#FF3B30", "#FF453A"),  # מנה שהזמן שלה עבר, פעולה הרסנית
    "systemTeal": ("#30B0C7", "#40C8E0"),
    "systemIndigo": ("#5856D6", "#5E5CE6"),
    "systemPink": ("#FF2D55", "#FF375F"),
    "systemYellow": ("#FFCC00", "#FFD60A"),
    "systemPurple": ("#AF52DE", "#BF5AF2"),
    "systemGray": ("#8E8E93", "#8E8E93"),
    "barBackground": ("rgba(249,249,249,0.94)", "rgba(22,22,24,0.94)"),  # סרגל הלשוניות (שקוף למחצה כמו ב-iOS)
}

# צבע לכל קטגוריה בטבלת התזמון. רק לאריח האייקון ולסדרות בגרפים, אף פעם לא לרקע גדול
CATEGORY_TONES = {
    "ויטמין": "systemOrange", "מינרל": "systemTeal", "חומצות שומן": "systemYellow", "צמחי מרפא": "systemGreen",
    "ספורט": "systemPink", "מערכת עיכול": "systemPurple", "תוספים נוספים": "systemIndigo",
}
TONES = sorted(set(CATEGORY_TONES.values()) | {"tint", "systemRed", "systemGray"})

# ---------------------------------------------------------------- טקסט. DESIGN.md סעיף 3: (גודל, גובה שורה, משקל) בנקודות
TEXT = {
    "largeTitle": (34, 41, 700), "title1": (28, 34, 700), "title2": (22, 28, 700), "title3": (20, 25, 600),
    "headline": (17, 22, 600), "body": (17, 22, 400), "callout": (16, 21, 400), "subheadline": (15, 20, 400),
    "footnote": (13, 18, 400), "caption1": (12, 16, 400), "caption2": (11, 13, 400),
}
BODY_PT = 17  # גודל הבסיס (1rem). באייפון הוא נקבע לפי הגדרת גודל הטקסט של המשתמש (Dynamic Type)
# גופן המערכת: באייפון SF Pro (ו-SF Hebrew), באנדרואיד Roboto. שום גופן לא נארז עם האפליקציה
FONT = '-apple-system, BlinkMacSystemFont, system-ui, "Segoe UI", Roboto, "Noto Sans Hebrew", Arial, sans-serif'

# ---------------------------------------------------------------- רווחים ופינות. DESIGN.md סעיף 4 (פיקסלים)
SPACE = (4, 8, 12, 16, 20, 24, 32, 40)
RADIUS = {"card": 12, "tile": 8, "control": 10, "pill": 999}
TOUCH = 44  # גודל מינימלי לכל דבר שלוחצים עליו
MARGIN = 16  # שוליים בצדי המסך
FRAME = 460  # רוחב המסגרת (טלפון), גם במחשב

# ---------------------------------------------------------------- גרפים (Altair לא יודע לקרוא משתני CSS)
# הגוונים של מצב כהה, שקריאים גם על רקע בהיר
CHART = {"main": COLORS["tint"][1], "second": COLORS["systemOrange"][1], "third": COLORS["systemGreen"][1],
         "muted": COLORS["systemGray"][1], "alert": COLORS["systemRed"][1]}


def rem(pt: float) -> str:
    """נקודות לפי DESIGN.md -> rem, כך שהטקסט גדל יחד עם הגדרת גודל הטקסט של המשתמש."""
    return f"{pt / BODY_PT:.4f}rem"


def _vars(mode: int) -> str:
    return "".join(f"--{name}: {pair[mode]};" for name, pair in COLORS.items())


def css() -> str:
    """כל הטוקנים כמשתני CSS. מצב כהה מתחלף לבד לפי הגדרת הטלפון."""
    text = "".join(f"--text-{n}: {w} {rem(s)}/{rem(lh)} var(--font);" for n, (s, lh, w) in TEXT.items())
    space = "".join(f"--space-{s}: {s}px;" for s in SPACE)
    radius = "".join(f"--radius-{n}: {r}px;" for n, r in RADIUS.items())
    tones = "".join(f'[class*="tone-{t}"], .tone-{t} {{--tone: var(--{t});}}' for t in TONES)
    return (f":root {{color-scheme: light dark; --font: {FONT}; {_vars(0)} {text} {space} {radius}"
            f"--touch: {TOUCH}px; --margin: {MARGIN}px; --frame: {FRAME}px;}}"
            f"@media (prefers-color-scheme: dark) {{:root {{{_vars(1)}}}}}"
            # באייפון: גודל הבסיס לפי הגדרת גודל הטקסט של המשתמש. בשאר המכשירים 17px
            "@supports (font: -apple-system-body) {html {font: -apple-system-body !important;}}"
            f"{tones}")


def svg_style(classes: dict) -> str:
    """<style> לתוך SVG: {מחלקה: (תכונה, טוקן)}. התמונה מתחלפת לבד בין בהיר לכהה."""
    def block(mode):
        return "".join(f".{c}{{{prop}:{COLORS[tok][mode]}}}" for c, (prop, tok) in classes.items())
    return (f"<style>text{{font-family:{FONT.replace(chr(34), chr(39))}}}{block(0)}"
            f"@media (prefers-color-scheme: dark){{{block(1)}}}</style>")


def config_toml() -> str:
    """.streamlit/config.toml מהטוקנים: ערכת צבעים בהירה וכהה, והאפליקציה בוחרת לפי הגדרת הטלפון."""
    font = FONT.replace('"', "")

    def mode(name, m):
        c = {k: v[m] for k, v in COLORS.items()}
        return (f'\n[theme.{name}]\nprimaryColor = "{c["tint"]}"\nbackgroundColor = "{c["groupedBackground"]}"\n'
                f'secondaryBackgroundColor = "{c["secondaryGroupedBackground"]}"\ntextColor = "{c["label"]}"\n'
                f'borderColor = "{COLORS["systemGray"][m]}55"\n')
    return ("# נכתב על ידי theme.py (python theme.py). לא לערוך ידנית: משנים את theme.py ומריצים שוב.\n"
            "# אחרי שינוי כאן צריך לעצור את האפליקציה ולהריץ אותה מחדש.\n"
            f'[theme]\nbaseRadius = "{RADIUS["control"]}px"\nbaseFontSize = {BODY_PT}\nfont = "{font}"\n'
            "showWidgetBorder = false\n" + mode("light", 0) + mode("dark", 1))


if __name__ == "__main__":
    path = Path(__file__).resolve().parent / ".streamlit" / "config.toml"
    path.write_text(config_toml(), encoding="utf-8")
    print("wrote", path)
