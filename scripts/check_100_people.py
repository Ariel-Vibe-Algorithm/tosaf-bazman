"""Check the whole app on 100 different made-up people, through the real buttons and fields (no browser).

Each person goes through the first-visit questions (onboarding), then opens every tab, the full day, the
separations, the history page, the hours page and the vitamin D form. For each person we check:
1. no screen raises an error;
2. valid hours always reach the summary ("הלוח שלך מוכן", or "השעות שלך שמורות" with no supplements);
3. wrong hours are stopped at the right step with a clear message, never a dead end;
4. every dose in the schedule falls between waking up and going to sleep;
5. the vitamin D score on the screen equals the saved model;
6. the bulb on Today (added 30/12): lights exactly for the nutrients deficiency.check() finds, never for a
   supplement already in the plan, each bulb page opens and shows the same score; no "about you" answers =
   an invitation row instead. deficiency_ok() also checks the scores against the models directly.
The people include the case that broke on 30/12/2026 (wake 04:30, sleep 00:30, late meals, no supplements),
night owls who sleep after midnight, shift workers, people with no supplements and people with 8.
Run from the repo root:  python scripts/check_100_people.py   (about 5-10 minutes, uses all CPU cores)
"""
import logging
import os
import random
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")
N_PEOPLE, N_WRONG, SEED = 100, 10, 2026
AVERAGE = "לא לבחור (ממוצע של כל הקבוצות)"
RACES = ["Non-Hispanic White", "Non-Hispanic Black", "Mexican American", "Other Hispanic", "Non-Hispanic Asian",
         "Other/Multiracial"]
KINDS = ["מולטי-ויטמין", "שמן דגים", "פרוביוטיקה", "קריאטין", "אבקת חלבון"]


def hm(m: int) -> time:
    m %= 1440
    return time(m // 60, m % 60)


def q15(m: float) -> int:
    return int(round(m / 15)) * 15


def make_people(names: list[str]) -> list[dict]:
    rnd = random.Random(SEED)
    people = [  # the real case from 30/12, with and without a supplement
        dict(name="המקרה מ-30/12, בלי תוספים", chosen=[], wake=270, bf=720, lunch=900, dinner=1140, sleep=30,
             big="dinner", workout=None),
        dict(name="המקרה מ-30/12, עם קריאטין", chosen=["קריאטין"], wake=270, bf=720, lunch=900, dinner=1140,
             sleep=30, big="dinner", workout=None),
        dict(name="ארוחת בוקר בשעת הקימה", chosen=["ברזל", "ויטמין C"], wake=360, bf=360, lunch=780, dinner=1170,
             sleep=1380, big="lunch", workout=None),
        dict(name="משמרת לילה", chosen=["ויטמין D3", "מגנזיום", "מלטונין"], wake=900, bf=930, lunch=1260, dinner=90,
             sleep=420, big="lunch", workout=None),
        dict(name="כל 40 התוספים", chosen=list(names), wake=420, bf=450, lunch=780, dinner=1170, sleep=1380,
             big="lunch", workout=1080),
    ]
    while len(people) < N_PEOPLE:
        shift = rnd.random() < 0.1
        wake = q15(rnd.uniform(780, 1020) if shift else rnd.uniform(180, 660))
        bf = wake + q15(rnd.uniform(0, 180))
        lunch = bf + q15(rnd.uniform(120, 360))
        dinner = lunch + q15(rnd.uniform(180, 360))
        sleep = min(dinner + q15(rnd.uniform(60, 300)), wake + 1320)  # awake at most 22 hours
        chosen = [] if rnd.random() < 0.15 else rnd.sample(names, rnd.randint(1, 8))
        workout = q15(rnd.uniform(wake, sleep)) if rnd.random() < 0.4 else None
        people.append(dict(name=f"אדם {len(people) + 1}", chosen=chosen, wake=wake, bf=bf, lunch=lunch,
                           dinner=dinner, sleep=sleep, big=rnd.choice(["lunch", "dinner"]), workout=workout))
    for p in people:  # a vitamin D form for everyone, and "about you" for 85% (the rest skip it)
        p["about"] = None if rnd.random() < 0.15 else dict(
            s_age=rnd.randint(18, 80), s_sex=rnd.choice(["female", "male"]), s_height=rnd.randint(150, 195),
            s_weight=rnd.randint(45, 130))
        uses = rnd.random() < 0.6
        p["risk"] = dict(r_age=rnd.randint(18, 80), r_sex=rnd.choice(["female", "male"]), r_height=rnd.randint(150, 195),
                         r_weight=rnd.randint(45, 130), r_season=rnd.choice(["Nov-Apr", "May-Oct"]),
                         r_race=rnd.choice([AVERAGE] * 3 + RACES), r_uses="כן" if uses else "לא",
                         r_unit=rnd.choice(["IU", "מק\"ג"]), r_vitd_iu=rnd.choice([0, 400, 1000, 2000, 5000]),
                         r_vitd_mcg=float(rnd.choice([0, 10, 25, 50, 100])), r_kinds=rnd.sample(KINDS, rnd.randint(0, 3)),
                         r_n=rnd.randint(1, 6), r_iron=rnd.choice([0, 0, 18, 65]), r_sleep_wd=rnd.choice([5.0, 6.5, 7.5, 9.0]),
                         r_sleep_we=rnd.choice([6.0, 8.0, 10.0]), r_sit=rnd.choice([2.0, 6.0, 10.0, 16.0]))
    wrong = [  # hours that must be stopped, with the step and the words of the message we expect
        dict(name="צהריים לפני בוקר", bf=600, lunch=540, dinner=1140, sleep=1380, workout=None, stop="meals", says="בסדר הזה"),
        dict(name="ערב לפני צהריים", bf=480, lunch=1140, dinner=780, sleep=1380, workout=None, stop="meals", says="בסדר הזה"),
        dict(name="שתי ארוחות באותה שעה", bf=480, lunch=780, dinner=780, sleep=1380, workout=None, stop="meals", says="בסדר הזה"),
        dict(name="שינה לפני ארוחת ערב", bf=480, lunch=780, dinner=1200, sleep=1140, workout=None, stop="sleep", says="אחרי ארוחת הערב"),
        dict(name="שינה בדיוק בשעת הערב", bf=480, lunch=780, dinner=1200, sleep=1200, workout=None, stop="sleep", says="אחרי ארוחת הערב"),
        dict(name="שינה לפני הקימה (ערב אחרי חצות)", bf=480, lunch=780, dinner=60, sleep=1380, workout=None, stop="sleep", says="אחרי ארוחת הערב"),
        dict(name="אימון בזמן השינה", bf=480, lunch=780, dinner=1170, sleep=1380, workout=180, stop="workout", says="בזמן השינה"),
        dict(name="אימון אחרי השינה", bf=480, lunch=780, dinner=1170, sleep=1320, workout=1410, stop="workout", says="בזמן השינה"),
        dict(name="ארוחת בוקר לפני הקימה", bf=360, lunch=780, dinner=1170, sleep=1380, workout=None, stop="meals", says="בסדר הזה"),
        dict(name="הכול באותה שעה", bf=420, lunch=420, dinner=420, sleep=420, workout=None, stop="meals", says="בסדר הזה"),
    ]
    for w in wrong:
        w.update(chosen=["ברזל"], wake=420, big="lunch", risk=None, about=None)
    return people + wrong[:N_WRONG]


def model_tools():
    model = joblib.load(ROOT / "models" / "vitd_low_logreg.joblib")
    df = pd.read_csv(ROOT / "data" / "nhanes_model_ready.csv")
    X = df[list(model.feature_names_in_)]
    X_train = train_test_split(X, df.vitd_low, test_size=0.2, random_state=42,
                               stratify=df.vitd_low.astype(str) + "_" + df.cycle)[0]
    return model, X_train.race_ethnicity.value_counts(normalize=True), X_train.select_dtypes("number").max()


def expected_score(r: dict, model, shares, cap) -> int:
    uses = r["r_uses"] == "כן"
    vitd = (r["r_vitd_iu"] / 40 if r["r_unit"] == "IU" else r["r_vitd_mcg"]) if uses else 0
    kinds = r["r_kinds"] if uses else []
    p = {"cycle": "2021-2023", "age_years": r["r_age"], "sex": r["r_sex"], "exam_season": r["r_season"],
         "bmi": r["r_weight"] / (r["r_height"] / 100) ** 2, "takes_supplement": int(uses), "n_supplements": r["r_n"] if uses else 0,
         "supp_vitd_mcg": vitd, "supp_vitc_mg": 0, "supp_magnesium_mg": 0, "supp_iron_mg": r["r_iron"] if uses else 0,
         "supp_zinc_mg": 0, "supp_b12_mcg": 0, "supp_calcium_mg": 0,
         **{f"takes_{k}": int(h in kinds) for k, h in [("creatine", "קריאטין"), ("probiotic", "פרוביוטיקה"),
                                                       ("fish_oil", "שמן דגים"), ("multivitamin", "מולטי-ויטמין"),
                                                       ("protein_powder", "אבקת חלבון")]},
         "sleep_weekday_h": r["r_sleep_wd"], "sleep_weekend_h": r["r_sleep_we"],
         "sedentary_min": min(r["r_sit"] * 60, (24 - r["r_sleep_wd"]) * 60)}
    p = {k: (min(v, cap[k]) if k in cap else v) for k, v in p.items()}
    if r["r_race"] != AVERAGE:
        return round(model.predict_proba(pd.DataFrame([{**p, "race_ethnicity": r["r_race"]}]))[0, 1] * 100)
    rows = pd.DataFrame([{**p, "race_ethnicity": x} for x in shares.index])
    return round(float(np.dot(model.predict_proba(rows)[:, 1], shares.values)) * 100)


def check_person(p: dict) -> list[str]:
    """Returns a list of problems (empty = all good)."""
    logging.disable(logging.WARNING)
    from streamlit.testing.v1 import AppTest
    sys.path.insert(0, str(ROOT))
    import schedule_view as sv

    bad = []
    at = AppTest.from_file(APP, default_timeout=120).run()

    def err(where):
        if at.exception:
            bad.append(f"{where}: שגיאה {at.exception[0].message[:150]}")
            return True
        return False

    def heading():
        return " | ".join(re.findall(r'aria-level="1">([^<]+)', " ".join(m.value for m in at.markdown)))

    def press(key):
        nonlocal at
        b = at.button(key=key)
        if b.disabled:
            return False
        at = b.click().run()
        return True

    if err("מסך הפתיחה"):
        return bad
    press("ob_start")
    at = at.multiselect(key="ob_more").set_value(p["chosen"]).run()
    if not press("ob_next_supps") or err("שלב התוספים"):
        return bad + ["שלב התוספים: הכפתור המשך נעול"]
    for k, v in (p["about"] or {}).items():
        at = (at.radio(key=k) if k == "s_sex" else at.number_input(key=k)).set_value(v).run()
    if not press("ob_next_about") or err("שלב קצת עליך"):
        return bad + ["שלב קצת עליך: הכפתור המשך נעול"]
    at = at.time_input(key="s_wake").set_value(hm(p["wake"])).run()
    press("ob_next_wake")
    for k in ("bf", "lunch", "dinner"):
        at = at.time_input(key=f"s_{k}").set_value(hm(p[k])).run()
    stop = p.get("stop")
    if not press("ob_next_meals"):
        msg = " ".join(w.value for w in at.warning)
        if stop == "meals" and p["says"] in msg:
            return bad
        return bad + [f"נעצר בשלב הארוחות (הודעה: {msg or 'אין'})"]
    if stop == "meals":
        return bad + ["שעות שגויות עברו את שלב הארוחות"]
    at = at.radio(key="s_big").set_value(p["big"]).run()
    press("ob_next_big")
    at = at.time_input(key="s_sleep").set_value(hm(p["sleep"])).run()
    if not press("ob_next_sleep"):
        msg = " ".join(w.value for w in at.warning)
        if stop == "sleep" and p["says"] in msg:
            return bad
        return bad + [f"נעצר בשלב השינה (הודעה: {msg or 'אין'})"]
    if stop == "sleep":
        return bad + ["שעות שגויות עברו את שלב השינה"]
    if p["workout"] is not None:
        at = at.radio(key="s_has_workout").set_value(True).run()
        at = at.time_input(key="s_workout").set_value(hm(p["workout"])).run()
    if not press("ob_next_workout"):
        msg = " ".join(w.value for w in at.warning)
        if stop == "workout" and p["says"] in msg:
            return bad
        return bad + [f"נעצר בשלב האימון (הודעה: {msg or 'אין'})"]
    if stop == "workout":
        return bad + ["אימון בזמן השינה עבר את שלב האימון"]
    if err("מסך הסיכום"):
        return bad
    h = heading()
    want = "הלוח שלך מוכן" if p["chosen"] else "השעות שלך שמורות"
    if want not in h:
        return bad + [f"מסך הסיכום: \"{h}\" במקום \"{want}\""]
    press("ob_finish" if p["chosen"] else "ob_finish_vitd")
    if err("אחרי הסיכום"):
        return bad

    # the schedule itself: every dose between waking and sleeping
    rules = pd.read_csv(ROOT / "data" / "timing_rules.csv", encoding="utf-8-sig")
    if p["chosen"]:
        rel = lambda m: m + 1440 if m < p["wake"] else m
        day = {"wake": p["wake"], "bf": rel(p["bf"]), "lunch": rel(p["lunch"]), "dinner": rel(p["dinner"]),
               "sleep": rel(p["sleep"]), "big": p["big"], "workout": rel(p["workout"]) if p["workout"] is not None else None}
        table, notes = sv.build_schedule(rules, p["chosen"], day)
        outside = table[(table.minutes < day["wake"]) | (table.minutes > day["sleep"])]
        if len(outside):
            bad.append(f"מנות מחוץ לשעות הערות: {', '.join(outside['תוסף'])}")
        if sorted(set(table.supplement)) != sorted(set(p["chosen"])):
            bad.append("לא כל התוספים שנבחרו נכנסו ללוח")

    for tab, page in [("home", None), ("supps", None), ("supps", "list"), ("supps", "day"), ("supps", "clock"),
                      ("supps", "alerts"), ("supps", "remind"), ("supps", "guide"), ("data", None), ("profile", None)]:
        at.session_state["tab"], at.session_state["page"] = tab, page
        at = at.run()
        if err(f"חלון {tab}/{page or 'ראשי'}"):
            return bad
    bad += bulb_ok(at, p, err)
    if p["risk"]:
        model, shares, cap = model_tools()
        at.session_state["tab"], at.session_state["page"] = "vitd", None
        for k, v in {**p["risk"], "r_step": 4}.items():
            at.session_state[k] = v
        at = at.run()
        if err("ויטמין D"):
            return bad
        shown = re.search(r'class="num">(\d+)<', " ".join(m.value for m in at.markdown))
        exp = expected_score(p["risk"], model, shares, cap)
        if not shown or int(shown.group(1)) != exp:
            bad.append(f"ויטמין D: המסך {shown.group(1) if shown else '?'} מול המודל {exp}")
    return bad


def bulb_ok(at, p, err) -> list[str]:
    """The bulb card on Today and its pages."""
    import deficiency
    bad = []
    at.session_state["tab"], at.session_state["page"] = "home", None
    at = at.run()
    keys = {b.key for b in at.button}
    if p["about"] is None:
        return [] if "btn_def_about" in keys else ["נורה: בלי 'קצת עליך' אין הזמנה לענות"]
    res = deficiency.check({**p["about"], "s_chosen": p["chosen"], "s_wake": hm(p["wake"]), "s_sleep": hm(p["sleep"])})
    want = {f"btn_def_{r['key']}" for r in res if r["lit"]}
    shown = {k for k in keys if k and k.startswith("btn_def_") and k != "btn_def_about"}
    if shown != want:
        bad.append(f"נורה: במסך {sorted(shown)} במקום {sorted(want)}")
    for r in res:
        if r["lit"] and deficiency.NUTRIENTS[r["key"]]["supp"] in p["chosen"]:
            bad.append(f"נורה דולקת ל-{r['key']} למרות שהתוסף בלוח")
        if not r["lit"]:
            continue
        at.session_state["page"] = f"def_{r['key']}"
        at = at.run()
        if err(f"דף הנורה {r['key']}"):
            return bad
        num = re.search(r'class="num">(\d+)<', " ".join(m.value for m in at.markdown))
        if not num or int(num.group(1)) != round(r["score"] * 100):
            bad.append(f"דף הנורה {r['key']}: {num.group(1) if num else '?'} במקום {round(r['score'] * 100)}")
    return bad


def deficiency_ok() -> list[str]:
    """The bulb scores, built by hand and compared with deficiency.score (iron and vitamin C have no cycle)."""
    sys.path.insert(0, str(ROOT))
    import json
    import deficiency
    rep = json.loads((ROOT / "docs" / "deficiency_models.json").read_text(encoding="utf-8"))
    out = []
    for about, chosen in [(dict(s_age=25, s_sex="female", s_height=160, s_weight=55), []),
                          (dict(s_age=70, s_sex="male", s_height=175, s_weight=95), ["מגנזיום", "ויטמין D3"]),
                          (dict(s_age=40, s_sex="female", s_height=168, s_weight=70), ["ברזל", "ויטמין C", "קריאטין"])]:
        state = {**about, "s_chosen": chosen, "s_wake": time(7), "s_sleep": time(23)}
        person = deficiency.person(state)
        if person["sleep_weekday_h"] != 8 or person["n_supplements"] != len(chosen):
            out.append(f"נורה: תכונות שגויות {person}")
        for key, name in (("iron", "iron_low"), ("vitc", "vitc_low")):
            model = joblib.load(ROOT / "models" / f"{name}.joblib")
            shares = rep[name]["race_share"]
            rows = pd.DataFrame([{**person, "race_ethnicity": r} for r in shares])[rep[name]["features"]]
            exp = float(np.dot(model.predict_proba(rows)[:, 1], list(shares.values())))
            if abs(exp - deficiency.score(key, person)) > 1e-9:
                out.append(f"נורה {key}: {deficiency.score(key, person):.4f} מול {exp:.4f}")
        lit = {r["key"] for r in deficiency.check(state) if r["lit"]}
        if any(deficiency.NUTRIENTS[k]["supp"] in chosen for k in lit):
            out.append(f"נורה דולקת לתוסף שבלוח: {lit}")
    return out


def history_page_ok() -> list[str]:
    """The history page (added 30/12) with a few saved days."""
    logging.disable(logging.WARNING)
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state["s_onboarded"] = True
    at.session_state["s_history"] = {"2026-12-28": {"all": ["ברזל", "ויטמין D3"], "taken": ["ברזל"]},
                                     "2026-12-29": {"all": ["ברזל", "ויטמין D3"], "taken": []}}
    pages = re.findall(r'"([a-z_]+)": \("', (ROOT / "schedule_view.py").read_text(encoding="utf-8"))
    out = []
    for page in [x for x in pages if "hist" in x] or ["history"]:
        for tab in ("home", "supps"):
            at.session_state["tab"], at.session_state["page"] = tab, page
            at = at.run()
            if at.exception and "KeyError" not in at.exception[0].message:
                out.append(f"היסטוריה ({tab}/{page}): {at.exception[0].message[:150]}")
    return out


def memory_ok() -> list[str]:
    """The browser memory must not overwrite answers given before it arrived (the bug of 30/12)."""
    sys.path.insert(0, str(ROOT))
    from memory import started
    from memory import unpack
    got = unpack('{"s_age": 30, "s_sex": "male", "s_height": 300, "s_weight": "x"}', set(), [])
    bad = [] if got == {"s_age": 30, "s_sex": "male"} else [f"memory.unpack של קצת עליך: {got}"]
    cases = [({}, False), ({"ob_step": 0, "tab": "home"}, False), ({"ob_step": 3}, True),
             ({"s_onboarded": True}, True), ({"tab": "vitd"}, True)]
    return bad + [f"memory.started({s}) = {started(s)}, צריך {want}" for s, want in cases if started(s) != want]


if __name__ == "__main__":
    os.chdir(ROOT)
    names = pd.read_csv(ROOT / "data" / "timing_rules.csv", encoding="utf-8-sig").supplement_he.tolist()
    people = make_people(names)
    with ProcessPoolExecutor(max_tasks_per_child=1) as pool:  # AppTest takes over __main__, so one person per process
        results = list(pool.map(check_person, people))
        extra = pool.submit(history_page_ok).result()
    failed = 0
    for p, bad in zip(people, results):
        kind = f"שעות שגויות ({p['stop']})" if p.get("stop") else f"{len(p['chosen'])} תוספים"
        print(("עבר   " if not bad else "נכשל  ") + f"{p['name']} [{kind}]" + ("".join(f"\n       - {b}" for b in bad)))
        failed += bool(bad)
    for b in memory_ok() + extra + deficiency_ok():
        print("נכשל  " + b)
        failed += 1
    n_valid = sum(1 for p in people if not p.get("stop"))
    print(f"\n{len(people) - failed if failed <= len(people) else 0} מתוך {len(people)} עברו "
          f"({n_valid} עם שעות תקינות, {len(people) - n_valid} עם שעות שגויות בכוונה), וגם בדיקת הזיכרון וההיסטוריה.")
    sys.exit(1 if failed else 0)
