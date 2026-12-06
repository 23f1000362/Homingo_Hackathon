"""Quality eval: python eval/run_eval.py  ->  prints score, writes eval/results.md"""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv()
import tutor

CASES = [("Photosynthesis", "English", "Beginner"), ("Newton's laws of motion", "English", "Beginner"),
         ("Python for loops", "English", "Beginner"), ("Fractions", "English", "Beginner"),
         ("Ohm's law", "English", "Intermediate"), ("GST basics in India", "English", "Intermediate"),
         ("The water cycle", "Hindi", "Beginner"), ("Democracy and elections", "Hindi", "Beginner"),
         ("Supply and demand", "Hinglish", "Beginner"), ("SQL joins", "English", "Intermediate")]


def deva_ratio(t):
    letters = [ch for ch in t if ch.isalpha()]
    return sum("\u0900" <= ch <= "\u097f" for ch in letters) / max(1, len(letters))


ok_topics = total_q = agree = hindi_total = hindi_ok = 0
lines = []
for topic, lang, level in CASES:
    try:
        items = tutor.diagnose(topic, lang, level)
    except Exception as e:
        lines.append(f"| {topic} | {lang} | FAILED: {e} | | |")
        continue
    ok_topics += 1
    a = 0
    for it in items:
        total_q += 1
        if tutor.solve_blind(it["question"]) == it["question"]["answer"]:
            agree += 1; a += 1
        time.sleep(0.5)
    h = ""
    if lang == "Hindi":
        hindi_total += 1
        good = deva_ratio(" ".join(i["question"]["q"] for i in items)) > 0.4
        hindi_ok += good; h = "pass" if good else "fail"
    lines.append(f"| {topic} | {lang} | {len(items)} concepts | {a}/{len(items)} | {h} |")

res = [f"# Eval results", "", f"- Topics producing a valid diagnosis: {ok_topics}/{len(CASES)}",
       f"- Answer-key accuracy (independent blind solve agrees): {agree}/{total_q}",
       f"- Hindi output actually in Devanagari: {hindi_ok}/{hindi_total}", "",
       "| Topic | Language | Diagnosis | Key verified | Hindi script |", "|---|---|---|---|---|"] + lines
open(os.path.join(os.path.dirname(__file__), "results.md"), "w", encoding="utf-8").write("\n".join(res))
print("\n".join(res))
