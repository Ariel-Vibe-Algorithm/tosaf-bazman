"""הטוקנים של העיצוב: כל הצבעים, סגנונות הטקסט, הרווחים והפינות. רק כאן כותבים ערכים.

המקור: ערכת העיצוב Pill Mind ב-Figma (עמוד Style Guide), ראו DESIGN.md. הערכה מגיעה במצב בהיר בלבד. הגרסה הכהה
בנויה מאותן סקאלות צבע של הערכה (Neutral, Primary-Blue וכו'), בלי צבעים חדשים.

השימוש:
- `css()`: משתני CSS (`--primary`, `--text-h7`, `--space-16`...) עם גרסה כהה. app.py מכניס אותם לפני style.css,
  ו-style.css משתמש רק ב-`var(--...)`.
- `svg_style(...)`: צבעים לתמונות SVG (טבעת, שעון), שמתחלפים לבד במצב כהה.
- `CHART`: צבעים לגרפים של Altair.
- `python theme.py`: כותב מחדש את .streamlit/config.toml מהטוקנים (צריך להפעיל את האפליקציה מחדש אחרי זה).
"""
from pathlib import Path

# ---------------------------------------------------------------- הסקאלות של הערכה (Style Guide > Color)
PRIMARY = {50: "#EAEFFB", 100: "#D3DFF6", 200: "#A4BDEE", 300: "#6897F3", 400: "#3674EE", 500: "#1256DB",
           600: "#0E45B0", 700: "#0B3484", 800: "#0B2455", 900: "#06122B"}
NEUTRAL = {0: "#FFFFFF", 50: "#F2F2F2", 100: "#E6E6E6", 200: "#CECECE", 300: "#B6B6B6", 400: "#9E9E9E", 500: "#868686",
           600: "#6B6B6B", 700: "#505050", 800: "#353535", 900: "#151515"}
SUCCESS = {50: "#E6F5E6", 200: "#B0E1B0", 500: "#009E00", 800: "#0D3616"}
ERROR = {50: "#FCE6E6", 200: "#F4B0B0", 500: "#DC0000", 800: "#4D0000"}
WARNING = {200: "#FFEBB2", 500: "#F6B500", 800: "#805E00"}
INFO = {200: "#82C3DF", 500: "#007BAF", 800: "#003146"}
PAGE = "#F7F7F7"  # background/page בערכה (לא חלק מסקאלה)

# ---------------------------------------------------------------- צבעים לפי תפקיד: (בהיר, כהה)
COLORS = {
    "primary": (PRIMARY[500], PRIMARY[400]),  # כפתורים, הלשונית הנבחרת, היום בלוח
    "primaryPressed": (PRIMARY[600], PRIMARY[300]),
    "primaryDeep": (PRIMARY[800], PRIMARY[800]),  # המספר בתוך הלשונית הנבחרת
    "primarySoft": (PRIMARY[50], PRIMARY[800]),  # רקע עדין בגוון הכחול
    "onPrimary": (NEUTRAL[0], NEUTRAL[0]),  # טקסט על כחול, ירוק או אדום
    "page": (PAGE, NEUTRAL[900]),  # רקע המסך
    "card": (NEUTRAL[0], NEUTRAL[800]),  # כרטיסים, סרגל הלשוניות
    "inset": (PAGE, NEUTRAL[900]),  # משהו בתוך כרטיס: הריבוע של התמונה, מספר בלשונית לא נבחרת
    "textStrong": (NEUTRAL[900], NEUTRAL[0]),  # כותרות
    "text": (NEUTRAL[800], NEUTRAL[50]),  # רוב הטקסט
    "textSecondary": (NEUTRAL[600], NEUTRAL[300]),  # הסברים, לשוניות לא נבחרות
    "textTertiary": (NEUTRAL[400], NEUTRAL[500]),  # המפריד "|" וטקסט חלש
    "border": (NEUTRAL[100], NEUTRAL[700]),
    "disabled": (NEUTRAL[200], NEUTRAL[600]),
    "success": (SUCCESS[500], SUCCESS[500]),  # נלקח
    "successSoft": (SUCCESS[50], SUCCESS[800]),
    "error": (ERROR[500], ERROR[500]),  # פוספס, פעולה הרסנית
    "errorSoft": (ERROR[50], ERROR[800]),
    "warning": (WARNING[500], WARNING[500]),
    "warningSoft": (WARNING[200], WARNING[800]),
    "info": (INFO[500], INFO[200]),
    "infoSoft": (INFO[200], INFO[800]),
}

# שמות ישנים (מהגרסה הקודמת לפי Apple) שעוד משמשים במסכים שלא עוצבו מחדש. כל אחד מצביע על טוקן של הערכה
ALIASES = {
    "tint": "primary", "onTint": "onPrimary", "groupedBackground": "page", "secondaryGroupedBackground": "card",
    "tertiaryGroupedBackground": "inset", "label": "text", "secondaryLabel": "textSecondary",
    "tertiaryLabel": "textTertiary", "separator": "border", "fill": "border", "barBackground": "card",
    "systemGreen": "success", "systemOrange": "warning", "systemRed": "error", "systemYellow": "warning",
    "systemTeal": "info", "systemIndigo": "primary", "systemPink": "error", "systemPurple": "primary",
    "systemGray": "textTertiary",
}

# בערכה אין צבעי קטגוריות: כל התוספים בכחול, כמו התרופות בערכה
CATEGORY_TONES = {c: "primary" for c in ("ויטמין", "מינרל", "חומצות שומן", "צמחי מרפא", "ספורט", "מערכת עיכול",
                                         "תוספים נוספים")}
TONES = sorted(set(COLORS) | set(ALIASES))

# ---------------------------------------------------------------- טקסט (Style Guide > Typography): (גודל, משקל) בפיקסלים
# בכל הסגנונות גובה השורה 120%. השמות כמו בערכה
TEXT = {
    "display1": (46, 600), "display2": (42, 600), "display3": (36, 600),
    "h1": (32, 700), "h2": (30, 600), "h3": (24, 400), "h4": (20, 500), "h5": (18, 500), "h7": (16, 500), "h8": (14, 600),
    "bodyXL": (16, 400), "bodyXLMedium": (16, 500), "bodyLBold": (14, 700), "bodyLMedium": (14, 500), "bodyM": (14, 400),
    "bodyXMMedium": (12, 500), "bodyXM": (12, 400), "captionL": (12, 400), "captionM": (10, 400),
    "buttonL": (18, 500), "buttonM": (16, 500), "buttonS": (14, 500), "buttonSRegular": (14, 400), "buttonXS": (12, 500),
}
# שמות ישנים של סגנונות טקסט, למסכים שעוד לא עוצבו מחדש
TEXT_ALIASES = {"largeTitle": "h1", "title1": "h2", "title2": "h4", "title3": "h4", "headline": "h7", "body": "bodyXL",
                "callout": "bodyXL", "subheadline": "bodyM", "footnote": "bodyM", "caption1": "captionL",
                "caption2": "captionM"}
# סגנונות בגודל קבוע (פיקסלים, לא גדלים עם הטקסט): השמות בסרגל הלשוניות, כמו באפליקציות של הטלפון
TEXT_FIXED = {"tabLabel": (14, 500), "tabNote": (10, 400)}
LINE = 1.2
BASE_PX = 16  # גודל הבסיס (1rem). כל הטקסט ב-rem, כך שהוא גדל יחד עם הגדרת גודל הטקסט של המשתמש
# הערכה משתמשת ב-Roboto, שאין בו עברית. Heebo הוא Roboto עם אותיות עבריות (Google Fonts, רישיון OFL)
FONT = '"Heebo", "Roboto", system-ui, -apple-system, "Segoe UI", Arial, sans-serif'
FONT_URL = "https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;600;700&display=swap"

# ---------------------------------------------------------------- רווחים ופינות (Style Guide > Spacing, Corner)
SPACE = (2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 56, 64)
RADIUS = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24, "xxl": 32, "pill": 100}
RADIUS_ALIASES = {"card": "lg", "tile": "sm", "control": "md"}  # שמות ישנים
TOUCH = 44  # גודל מינימלי לכל דבר שלוחצים עליו
MARGIN = 20  # שוליים בצדי המסך (בערכה 20)
FRAME = 402  # רוחב המסגרת: רוחב המסכים בערכה
ICON = 24  # גודל אייקון רגיל בערכה

# ---------------------------------------------------------------- גרפים (Altair לא יודע לקרוא משתני CSS)
CHART = {"main": PRIMARY[500], "second": WARNING[500], "third": SUCCESS[500], "muted": NEUTRAL[400], "alert": ERROR[500]}


def rem(px: float) -> str:
    """פיקסלים לפי הערכה -> rem."""
    return f"{px / BASE_PX:.4f}rem"


def color(name: str, mode: int = 0) -> str:
    """הערך של טוקן צבע (גם שם ישן מ-ALIASES)."""
    return COLORS[ALIASES.get(name, name)][mode]


def _vars(mode: int) -> str:
    return "".join(f"--{name}: {pair[mode]};" for name, pair in COLORS.items())


def css() -> str:
    """כל הטוקנים כמשתני CSS. מצב כהה מתחלף לבד לפי הגדרת הטלפון."""
    text = "".join(f"--text-{n}: {w} {rem(s)}/{LINE} var(--font);" for n, (s, w) in TEXT.items())
    text += "".join(f"--text-{n}: {w} {s}px/{LINE} var(--font);" for n, (s, w) in TEXT_FIXED.items())
    space = "".join(f"--space-{s}: {s}px;" for s in SPACE)
    radius = "".join(f"--radius-{n}: {r}px;" for n, r in RADIUS.items())
    aliases = "".join(f"--{old}: var(--{new});" for old, new in ALIASES.items())
    aliases += "".join(f"--text-{old}: var(--text-{new});" for old, new in TEXT_ALIASES.items())
    aliases += "".join(f"--radius-{old}: var(--radius-{new});" for old, new in RADIUS_ALIASES.items())
    tones = "".join(f'[class*="tone-{t}"], .tone-{t} {{--tone: var(--{t});}}' for t in TONES)
    return (f"@import url('{FONT_URL}');"
            f":root {{color-scheme: light dark; --font: {FONT}; {_vars(0)} {aliases} {text} {space} {radius}"
            f"--touch: {TOUCH}px; --margin: {MARGIN}px; --frame: {FRAME}px; --icon: {ICON}px;}}"
            f"@media (prefers-color-scheme: dark) {{:root {{{_vars(1)}}}}}"
            f"{tones}")


def svg_style(classes: dict) -> str:
    """<style> לתוך SVG: {מחלקה: (תכונה, טוקן)}. התמונה מתחלפת לבד בין בהיר לכהה."""
    def block(mode):
        return "".join(f".{c}{{{prop}:{color(tok, mode)}}}" for c, (prop, tok) in classes.items())
    return (f"<style>text{{font-family:{FONT.replace(chr(34), chr(39))}}}{block(0)}"
            f"@media (prefers-color-scheme: dark){{{block(1)}}}</style>")


def config_toml() -> str:
    """.streamlit/config.toml מהטוקנים: ערכת צבעים בהירה וכהה, והאפליקציה בוחרת לפי הגדרת הטלפון."""
    def mode(name, m):
        c = {k: v[m] for k, v in COLORS.items()}
        return (f'\n[theme.{name}]\nprimaryColor = "{c["primary"]}"\nbackgroundColor = "{c["page"]}"\n'
                f'secondaryBackgroundColor = "{c["card"]}"\ntextColor = "{c["text"]}"\n'
                f'borderColor = "{c["border"]}"\n')
    return ("# נכתב על ידי theme.py (python theme.py). לא לערוך ידנית: משנים את theme.py ומריצים שוב.\n"
            "# אחרי שינוי כאן צריך לעצור את האפליקציה ולהריץ אותה מחדש.\n"
            f'[theme]\nbaseRadius = "{RADIUS["md"]}px"\nbaseFontSize = {BASE_PX}\nfont = "Heebo, Roboto, sans-serif"\n'
            "showWidgetBorder = false\n" + mode("light", 0) + mode("dark", 1))


if __name__ == "__main__":
    path = Path(__file__).resolve().parent / ".streamlit" / "config.toml"
    path.write_text(config_toml(), encoding="utf-8")
    print("wrote", path)
