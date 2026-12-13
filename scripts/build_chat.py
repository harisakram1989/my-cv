"""Build chat.json: the answers your CV chatbot gives.

Core answers are written by code straight from cv.json, so the chatbot always works.
If OPENROUTER_API_KEY is set, a free AI model adds extra answers, and each one is
checked against your CV before it's used. This script never stops your site from
deploying: if the AI step fails, the core answers are published.

Usage: python scripts/build_chat.py cv.json _site/chat.json
"""
import json
import pathlib
import sys

from cv_schema import invented_numbers, load_cv
from llm import ask, extract_json


def core_answers(cv: dict) -> list:
    """Answers built by code from cv.json, so they can never contain invented facts."""
    contact = f"Please email me at {cv['email']}." if cv["email"] else "Please get in touch through the links on this page."
    if cv["location"]:
        contact += f" I'm based in {cv['location']}."
    qa = []
    if cv["summary"]:
        qa.append({"question": "Tell me about yourself", "keywords": ["about", "summary", "background", "who", "yourself"],
                   "answer": cv["summary"]})
    if cv["skills"]:
        qa.append({"question": "What are your main skills?", "keywords": ["skills", "tools", "technologies", "good", "strengths"],
                   "answer": "My main skills are " + ", ".join(cv["skills"]) + "."})
    if cv["experience"]:
        latest = cv["experience"][0]
        jobs = "; ".join(f"{j['role']} at {j['company']} ({j['start']} to {j['end']})".replace(" ( to )", "")
                         for j in cv["experience"])
        current = "I'm currently" if latest["end"].lower() in ("present", "current", "now", "") else "Most recently I was"
        qa.append({"question": "What is your work experience?",
                   "keywords": ["experience", "jobs", "work", "worked", "roles", "career", "employment"],
                   "answer": f"{current} {latest['role']} at {latest['company']}. My roles so far: {jobs}."})
    if cv["education"]:
        edu = "; ".join(", ".join(x for x in (e["qualification"], e["institution"]) if x)
                        + (f" ({e['year']})" if e["year"] else "") for e in cv["education"])
        qa.append({"question": "What qualifications do you have?",
                   "keywords": ["education", "degree", "qualifications", "university", "study", "certified"],
                   "answer": f"My education: {edu}." + (f" Certifications: {', '.join(cv['certifications'])}."
                                                         if cv["certifications"] else "")})
    if cv["projects"]:
        qa.append({"question": "What projects have you built?", "keywords": ["projects", "built", "portfolio"],
                   "answer": " ".join(f"{p['name']}: {p['description']}" for p in cv["projects"])})
    qa.append({"question": "How can I contact you?", "keywords": ["contact", "email", "reach", "hire", "interview", "available"],
               "answer": contact})
    return qa


SYSTEM = """You write the answers for a chatbot on a job seeker's CV website.
Recruiters will ask it questions. Using ONLY facts in the CV JSON, write 8 likely recruiter
questions with answers, in the first person, as the candidate.

RULES
- Never invent employers, dates, skills, tools, numbers or achievements.
- If the CV doesn't support an answer, don't include that question.
- Each answer is 2-4 sentences and under 90 words. UK English.
- Skip basic questions about the skills list, job list, education or contact details (these exist already).
- Good topics: strongest achievement, biggest impact (using numbers from the CV), working with
  stakeholders, what kind of role they want next, what they learned in a specific job.

Reply with ONLY a JSON list, no other text:
[{"question": "...", "keywords": ["3-6 lowercase words a recruiter might type"], "answer": "..."}]"""


def ai_answers(cv: dict) -> list:
    public = {k: v for k, v in cv.items() if k != "_source"}
    items = extract_json(ask(SYSTEM, "CV JSON:\n" + json.dumps(public, indent=2)))
    good = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        question, answer = str(item.get("question", "")).strip(), str(item.get("answer", "")).strip()
        keywords = [str(k).lower() for k in item.get("keywords", []) if isinstance(k, str)]
        if not question or not answer or len(answer.split()) > 120:
            print("Rejected (empty or too long):", question)
            continue
        made_up = invented_numbers(answer, public)
        if made_up:
            print(f"Rejected (numbers not in the CV: {sorted(made_up)}):", question)
            continue
        good.append({"question": question, "keywords": keywords, "answer": answer})
    return good


def main(cv_path: str, out_path: str):
    cv = load_cv(cv_path)
    qa = core_answers(cv)
    try:
        extra = ai_answers(cv)
        print(f"Added {len(extra)} AI answers that passed the checks.")
        qa = extra[:2] + qa + extra[2:]   # two AI answers first, so they show as suggested questions
    except Exception as error:   # the site must still deploy if the AI step fails
        print("::warning::AI answers skipped:", error)
    out = pathlib.Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"name": cv["name"], "email": cv["email"], "qa": qa}, indent=2, ensure_ascii=False))
    print(f"Wrote {len(qa)} answers to {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
