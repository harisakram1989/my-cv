"""Copy the website into _site, with a tidied copy of cv.json the page can always read."""
import json
import pathlib
import shutil

from cv_schema import load_cv

site = pathlib.Path("_site")
shutil.rmtree(site, ignore_errors=True)
shutil.copytree("site", site)
cv = load_cv("cv.json")
cv.pop("_source", None)   # internal bookkeeping, not needed on the website
(site / "cv.json").write_text(json.dumps(cv, indent=2, ensure_ascii=False))
print(f"Prepared the website for {cv['name']}")
