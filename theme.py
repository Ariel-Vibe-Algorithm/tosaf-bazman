"""הטוקנים של העיצוב: כל הצבעים, ההדרגות, סגנונות הטקסט, הרווחים והפינות. רק כאן כותבים ערכים.

הכיוון (25/12/2026, ענף ui-warm): נקי ומודרני, בהשראת המסכים ששלחה אביטל (כרטיסים לבנים, כפתור ראשי כהה ועגול,
שאלה אחת בכל מסך), עם הדרגות עדינות בצבעים חמים: אפרסק, ורוד ודבש על רקע שמנת. במקום שחור, פחם חם.
המצב הכהה בנוי מאותן סקאלות. ניגודיות הטקסט נבדקה (4.5:1 לפחות לטקסט, 3:1 לסימנים שצריך לראות).

השימוש:
- `css()`: משתני CSS (`--primary`, `--grad-page`, `--text-h1`, `--space-16`...) עם גרסה כהה. app.py מכניס אותם לפני
  style.css, ו-style.css משתמש רק ב-`var(--...)`.
- `svg_style(...)`: צבעים לתמונות SVG (שעון), שמתחלפים לבד במצב כהה.
- `CHART`: צבעים לגרפים של Altair.
- `python theme.py`: כותב מחדש את .streamlit/config.toml מהטוקנים (צריך להפעיל את האפליקציה מחדש אחרי זה).
"""
from pathlib import Path

# ---------------------------------------------------------------- הסקאלות
SAND = {0: "#FFFFFF", 50: "#FAF6F2", 100: "#F3ECE6", 200: "#E7DDD5", 300: "#D3C6BC", 400: "#9C8F85", 500: "#857970",
        600: "#6E625A", 700: "#4E4540", 750: "#3A332E", 800: "#2F2925", 850: "#26211E", 900: "#1C1816"}  # ניטרלי חם
PEACH = {50: "#FFF4EE", 100: "#FFE4D6", 200: "#FCC9AF", 300: "#F7A47F", 400: "#F08A65", 600: "#B9502F",
         800: "#3B2620"}  # הצבע המוביל
ROSE = {100: "#FBE4E5", 300: "#F2B5B9", 400: "#E68A92", 800: "#33212A"}
HONEY = {100: "#FFF2D9", 300: "#F7D58C", 500: "#E3A63A", 800: "#332A1C"}
SAGE = {50: "#EEF5EF", 400: "#8DBB98", 600: "#4F8A5E", 800: "#22402B"}  # נלקח
CLAY = {50: "#FBEDEA", 300: "#E8907A", 600: "#B84A33", 800: "#4A2219"}  # פוספס, פעולה הרסנית
DUSK = {100: "#ECEBF8", 300: "#A9A6DD", 500: "#6F6BB8", 800: "#27253F"}  # ערב ושינה

# ---------------------------------------------------------------- צבעים לפי תפקיד: (בהיר, כהה)
COLORS = {
    "primary": (SAND[800], SAND[50]),  # הכפתור הראשי, הלשונית הנבחרת, הבחירה במסכי הפתיחה
    "primaryPressed": (SAND[900], SAND[200]),
    "primaryDeep": (SAND[700], SAND[300]),
    "primarySoft": (SAND[100], SAND[750]),
    "onPrimary": (SAND[0], SAND[900]),  # טקסט על הכפתור הראשי
    "accent": (PEACH[400], PEACH[300]),  # טבעות ופסים (רק ציור, לא טקסט)
    "accentText": (PEACH[600], PEACH[300]),  # טקסט בצבע המוביל ("הבא בתור")
    "accentSoft": (PEACH[50], PEACH[800]),
    "page": (SAND[50], SAND[900]),  # רקע המסך (מתחת להדרגה)
    "card": (SAND[0], SAND[850]),  # כרטיסים, סרגל הלשוניות
    "inset": (SAND[100], SAND[800]),  # משהו בתוך כרטיס, מסילה של פס התקדמות
    "textStrong": (SAND[900], SAND[0]),  # כותרות
    "text": (SAND[800], SAND[50]),  # רוב הטקסט
    "textSecondary": (SAND[600], "#C9BCB2"),  # הסברים, לשוניות לא נבחרות
    "textTertiary": (SAND[400], SAND[500]),  # מפרידים וקישוטים בלבד
    "border": (SAND[100], SAND[750]),
    "borderStrong": (SAND[200], SAND[700]),  # מסגרת של כרטיס בחירה, עיגול סימון ריק
    "disabled": (SAND[200], SAND[700]),
    "success": (SAGE[600], SAGE[400]),
    "successSoft": (SAGE[50], SAGE[800]),
    "error": (CLAY[600], CLAY[300]),
    "errorSoft": (CLAY[50], CLAY[800]),
    "warning": (HONEY[500], HONEY[300]),
    "warningSoft": (HONEY[100], HONEY[800]),
    "info": (DUSK[500], DUSK[300]),
    "infoSoft": (DUSK[100], DUSK[800]),
    # הזוהר ברקע ובכרטיסים (בכהה: גוונים עמוקים של אותם צבעים)
    "glowPeach": (PEACH[100], PEACH[800]),
    "glowRose": (ROSE[100], ROSE[800]),
    "glowHoney": (HONEY[100], HONEY[800]),
    "glowDusk": (DUSK[100], DUSK[800]),
    # הצבעים של חלקי היום: בוקר, צהריים, ערב, לפני השינה
    "morning": (HONEY[500], HONEY[300]),
    "noon": (PEACH[400], PEACH[300]),
    "evening": (ROSE[400], ROSE[300]),
    "bedtime": (DUSK[500], DUSK[300]),
}

# הדרגות. משתמשות רק בצבעים שלמעלה, ולכן מתחלפות לבד במצב כהה
GRADIENTS = {
    "page": "radial-gradient(120% 50% at 90% -8%, var(--glowPeach) 0%, transparent 62%), "
            "radial-gradient(90% 40% at -5% 8%, var(--glowRose) 0%, transparent 60%), var(--page)",
    "hero": "linear-gradient(150deg, var(--glowHoney) 0%, var(--card) 48%, var(--glowRose) 130%)",
    "tile": "linear-gradient(145deg, var(--glowHoney) 0%, var(--glowPeach) 55%, var(--glowRose) 100%)",
    "bubble": "radial-gradient(circle at 30% 30%, var(--card) 0%, var(--glowPeach) 70%)",
    "fade": "linear-gradient(to top, var(--page) 62%, transparent)",  # מתחת לכפתור "המשך" שצף בתחתית
}
RING = ("morning", "noon", "evening")  # ההדרגה של טבעת ההתקדמות הגדולה, מהתחלה לסוף

# שמות ישנים (מגרסאות קודמות) שעוד משמשים במסכים שלא עוצבו מחדש. כל אחד מצביע על טוקן
ALIASES = {
    "tint": "primary", "onTint": "onPrimary", "groupedBackground": "page", "secondaryGroupedBackground": "card",
    "tertiaryGroupedBackground": "inset", "label": "text", "secondaryLabel": "textSecondary",
    "tertiaryLabel": "textTertiary", "separator": "border", "fill": "inset", "barBackground": "card",
    "systemGreen": "success", "systemOrange": "warning", "systemRed": "error", "systemYellow": "warning",
    "systemTeal": "info", "systemIndigo": "info", "systemPink": "evening", "systemPurple": "info",
    "systemGray": "textTertiary",
}

CATEGORY_TONES = {c: "accent" for c in ("ויטמין", "מינרל", "חומצות שומן", "צמחי מרפא", "ספורט", "מערכת עיכול",
                                        "תוספים נוספים")}
TONES = sorted(set(COLORS) | set(ALIASES))

# ---------------------------------------------------------------- טקסט: (גודל, משקל) בפיקסלים
TEXT = {
    "display1": (46, 700), "display2": (40, 700), "display3": (34, 700),
    "h1": (30, 700), "h2": (26, 700), "h3": (22, 600), "h4": (20, 600), "h5": (18, 600), "h7": (16, 600), "h8": (14, 600),
    "bodyXL": (16, 400), "bodyXLMedium": (16, 500), "bodyLBold": (14, 700), "bodyLMedium": (14, 500), "bodyM": (14, 400),
    "bodyXMMedium": (12, 500), "bodyXM": (12, 400), "captionL": (12, 400), "captionM": (10, 400),
    "buttonL": (18, 600), "buttonM": (17, 600), "buttonS": (14, 500), "buttonSRegular": (14, 400), "buttonXS": (12, 500),
}
TEXT_ALIASES = {"largeTitle": "h1", "title1": "h2", "title2": "h4", "title3": "h4", "headline": "h7", "body": "bodyXL",
                "callout": "bodyXL", "subheadline": "bodyM", "footnote": "bodyM", "caption1": "captionL",
                "caption2": "captionM"}
# בגודל קבוע (פיקסלים, לא גדלים עם הטקסט): השמות בסרגל הלשוניות, כמו באפליקציות של הטלפון
TEXT_FIXED = {"tabLabel": (12, 500), "tabNote": (10, 400)}
LINE = 1.25
BASE_PX = 16  # גודל הבסיס (1rem). כל הטקסט ב-rem, כך שהוא גדל יחד עם הגדרת גודל הטקסט של המשתמש
# שני גופנים שנבדקו (Google Fonts, רישיון OFL). אביטל בחרה ב-Rubik (25/12/2026)
FONTS = {
    "heebo": ('"Heebo", system-ui, -apple-system, "Segoe UI", Arial, sans-serif',
              "https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;600;700&display=swap"),
    "rubik": ('"Rubik", system-ui, -apple-system, "Segoe UI", Arial, sans-serif',
              "https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;600;700&display=swap"),
}
FONT, FONT_URL = FONTS["rubik"]

# ---------------------------------------------------------------- רווחים, פינות וצל
SPACE = (2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 56, 64)
RADIUS = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 22, "xxl": 28, "pill": 100}
RADIUS_ALIASES = {"card": "xl", "tile": "md", "control": "lg"}
SHADOW = {"card": ("0 1px 2px rgba(74,48,32,.04), 0 10px 28px -12px rgba(74,48,32,.14)",
                   "0 0 0 1px rgba(255,240,230,.05)"),
          "float": ("0 10px 30px -8px rgba(47,41,37,.45)", "0 10px 30px -8px rgba(0,0,0,.6)")}
TOUCH = 44  # גודל מינימלי לכל דבר שלוחצים עליו
BUTTON = 56  # גובה הכפתור הראשי (העגול) בתחתית המסך
MARGIN = 20  # שוליים בצדי המסך
FRAME = 402  # רוחב המסגרת: רוחב של טלפון
ICON = 24

# ---------------------------------------------------------------- גרפים (Altair לא יודע לקרוא משתני CSS)
CHART = {"main": PEACH[400], "second": HONEY[500], "third": SAGE[600], "muted": SAND[300], "alert": CLAY[600]}


def rem(px: float) -> str:
    """פיקסלים -> rem."""
    return f"{px / BASE_PX:.4f}rem"


def color(name: str, mode: int = 0) -> str:
    """הערך של טוקן צבע (גם שם ישן מ-ALIASES)."""
    return COLORS[ALIASES.get(name, name)][mode]


def _vars(mode: int) -> str:
    return ("".join(f"--{name}: {pair[mode]};" for name, pair in COLORS.items())
            + "".join(f"--shadow-{name}: {pair[mode]};" for name, pair in SHADOW.items()))


def css(font: str = "rubik") -> str:
    """כל הטוקנים כמשתני CSS. מצב כהה מתחלף לבד לפי הגדרת הטלפון."""
    stack, url = FONTS[font]
    text = "".join(f"--text-{n}: {w} {rem(s)}/{LINE} var(--font);" for n, (s, w) in TEXT.items())
    text += "".join(f"--text-{n}: {w} {s}px/{LINE} var(--font);" for n, (s, w) in TEXT_FIXED.items())
    space = "".join(f"--space-{s}: {s}px;" for s in SPACE)
    radius = "".join(f"--radius-{n}: {r}px;" for n, r in RADIUS.items())
    grads = "".join(f"--grad-{n}: {g};" for n, g in GRADIENTS.items())
    aliases = "".join(f"--{old}: var(--{new});" for old, new in ALIASES.items())
    aliases += "".join(f"--text-{old}: var(--text-{new});" for old, new in TEXT_ALIASES.items())
    aliases += "".join(f"--radius-{old}: var(--radius-{new});" for old, new in RADIUS_ALIASES.items())
    tones = "".join(f'[class*="tone-{t}"], .tone-{t} {{--tone: var(--{t});}}' for t in TONES)
    return (f"@import url('{url}');"
            f":root {{color-scheme: light dark; --font: {stack}; {_vars(0)} {grads} {aliases} {text} {space} {radius}"
            f"--touch: {TOUCH}px; --button: {BUTTON}px; --margin: {MARGIN}px; --frame: {FRAME}px; --icon: {ICON}px;}}"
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
                f'borderColor = "{c["borderStrong"]}"\n')
    return ("# נכתב על ידי theme.py (python theme.py). לא לערוך ידנית: משנים את theme.py ומריצים שוב.\n"
            "# אחרי שינוי כאן צריך לעצור את האפליקציה ולהריץ אותה מחדש.\n"
            f'[theme]\nbaseRadius = "{RADIUS["lg"]}px"\nbaseFontSize = {BASE_PX}\nfont = "Rubik, sans-serif"\n'
            "showWidgetBorder = false\n" + mode("light", 0) + mode("dark", 1))


if __name__ == "__main__":
    path = Path(__file__).resolve().parent / ".streamlit" / "config.toml"
    path.write_text(config_toml(), encoding="utf-8")
    print("wrote", path)
