"""Turn the CV you uploaded (Word or PDF) into cv.json.

Runs in the "Build my dynamic CV" workflow. It only calls the AI when your CV file is
new or has changed. Once cv.json exists, you can also edit it by hand, and your edits
are kept until you upload a different CV file.

Set FORCE_CONVERT=true to convert again even if the file hasn't changed.
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys

from cv_schema import check_against_source, normalise
from llm import ask, extract_json

UPLOAD_DIR = pathlib.Path("upload-your-cv-here")
CV_JSON = pathlib.Path("cv.json")
SUPPORTED = {".docx", ".pdf", ".txt", ".md"}


def summary(text: str):
    """Write to the workflow run's summary page, which is easier to read than the log."""
    print(text)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a") as f:
            f.write(text + "\n")


def fail(message: str):
    """Stop the workflow with a clear message on the run's summary page."""
    summary(f"## Something needs fixing\n\n{message}\n")
    sys.exit(message)


def find_cv_file() -> pathlib.Path:
    files = [p for p in UPLOAD_DIR.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED
             and p.name.lower() != "readme.md"] if UPLOAD_DIR.exists() else []
    old_word = [p for p in UPLOAD_DIR.glob("*") if p.suffix.lower() == ".doc"] if UPLOAD_DIR.exists() else []
    if not files:
        if old_word:
            fail("Your CV is an old .doc file. Open it in Word and use File > Save As > Word Document (.docx), "
                     "or save it as a PDF, then upload that instead.")
        return None
    if len(files) == 1:
        return files[0]

    def last_changed(p):   # newest upload wins
        out = subprocess.run(["git", "log", "-1", "--format=%ct", "--", str(p)], capture_output=True, text=True)
        return int(out.stdout.strip() or 0)
    newest = max(files, key=last_changed)
    print(f"Found {len(files)} CV files. Using the most recent upload: {newest.name}")
    return newest


def extract_text(path: pathlib.Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        import docx
        document = docx.Document(str(path))
        lines = [p.text for p in document.paragraphs]
        for table in document.tables:   # many CV templates put content in tables
            for row in table.rows:
                cells = []
                for cell in row.cells:
                    if cell.text.strip() and cell.text not in cells:
                        cells.append(cell.text)
                lines.append(" | ".join(cells))
        return "\n".join(line for line in lines if line.strip())
    if suffix == ".pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    return path.read_text(errors="replace")


SYSTEM = """You convert a CV into structured JSON for a CV website.

RULES
1. Use ONLY facts in the CV text. Never add, improve, guess or invent anything.
2. Keep the candidate's own wording for bullet points. Fix obvious line-break or spacing problems only.
3. Dates as YYYY-MM (or YYYY if only the year is given). Use "present" for a current job.
4. Most recent job first. Every job needs role, company, start, end and bullets.
5. "title" is the candidate's headline or most recent job title.
6. "summary": use the CV's own profile/summary if it has one. If not, write 2 plain sentences
   using only facts from the CV.
7. Leave out phone numbers, home addresses, date of birth, photos and references.
8. Use empty strings or empty lists for anything the CV doesn't include.
9. Reply with ONLY the JSON object, no other text, exactly in this shape:

{
  "name": "", "title": "", "location": "town, country", "email": "",
  "links": {"LinkedIn": "", "GitHub": "", "Portfolio": ""},
  "summary": "",
  "skills": [""],
  "experience": [{"role": "", "company": "", "start": "", "end": "", "bullets": [""]}],
  "projects": [{"name": "", "description": "", "tech": [""], "url": ""}],
  "education": [{"qualification": "", "institution": "", "year": ""}],
  "certifications": [""]
}"""


def main():
    cv_file = find_cv_file()
    if cv_file is None:
        if CV_JSON.exists():
            print("No CV file uploaded; using the existing cv.json.")
            return
        fail("No CV found. Upload your CV (Word .docx or PDF) into the 'upload-your-cv-here' folder, "
                 "then run this workflow again.")

    file_hash = hashlib.sha256(cv_file.read_bytes()).hexdigest()
    if CV_JSON.exists() and os.environ.get("FORCE_CONVERT", "").lower() != "true":
        try:
            if json.loads(CV_JSON.read_text()).get("_source", {}).get("sha256") == file_hash:
                print(f"cv.json is already up to date with {cv_file.name}. Skipping conversion "
                      "(your hand edits to cv.json are kept).")
                return
        except json.JSONDecodeError:
            print("cv.json is not valid JSON, so it will be rebuilt from your CV file.")

    text = extract_text(cv_file)
    print(f"Read {len(text.split())} words from {cv_file.name}")
    if len(text.split()) < 60:
        fail(f"Could only read {len(text.split())} words from {cv_file.name}. It may be a scanned image. "
                 "Upload a Word (.docx) version or a PDF exported from Word or Google Docs instead.")

    user = "CV TEXT:\n" + text[:30000]
    cv, problems = None, []
    for attempt in (1, 2):
        try:
            candidate = normalise(extract_json(ask(SYSTEM, user)))
        except RuntimeError as error:   # missing key, wrong key or models busy
            fail(str(error))
        except ValueError as error:
            print(f"Attempt {attempt}: the reply was not valid JSON ({error})")
            user += "\n\nYour previous reply was not valid JSON. Reply with the JSON object only."
            continue
        found = check_against_source(candidate, text)
        if cv is None or len(found) < len(problems):
            cv, problems = candidate, found
        if not found:
            break
        print(f"Attempt {attempt} problems:", *found, sep="\n- ")
        user += ("\n\nYOUR PREVIOUS REPLY HAD THESE PROBLEMS. Use only facts from the CV text and "
                 "reply with the full JSON again:\n- " + "\n- ".join(found))

    if cv is None:
        fail("The free AI models didn't return usable output. Wait a few minutes and run the workflow again.")

    cv["_source"] = {"file": cv_file.name, "sha256": file_hash,
                     "note": "Made from your uploaded CV. Edit this file to fix anything; edits are kept "
                             "until you upload a new CV file."}
    CV_JSON.write_text(json.dumps(cv, indent=2, ensure_ascii=False) + "\n")

    summary(f"## Your CV was converted\n\nFrom **{cv_file.name}**: {len(cv['experience'])} jobs, "
            f"{len(cv['education'])} qualifications, {len(cv['skills'])} skills.\n")
    if problems:
        summary("### Please check these in cv.json\n\nThe AI may have changed or added something:\n")
        summary("\n".join(f"- {p}" for p in problems) + "\n")
    summary("Your uploaded CV file is **public** in this repo. Make sure it has no phone number or home address.\n")


if __name__ == "__main__":
    main()
