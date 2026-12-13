# My dynamic CV

Upload your CV as a Word document or PDF, and this repo turns it into:

1. **A CV website** at `https://<your-username>.github.io/<repo-name>/`
2. **A chatbot** on that website that answers recruiters' questions using only facts from your CV
3. **A job-application agent**: paste a job ad and get a tailored CV, a cover letter and an honest fit report, as Word and Markdown files

Everything runs free on GitHub Pages, GitHub Actions and free AI models on OpenRouter.

---

## Set up (about 10 minutes)

You need a free **GitHub** account and a free **OpenRouter** account.

### 1. Create your repo and upload these files

1. On GitHub, click **+ → New repository**. Name it `my-cv`, choose **Public**, and click **Create repository**.
2. Click **uploading an existing file**.
3. Unzip the starter files on your computer. **Show hidden files first**, because the `.github` folder is hidden:
   - **Mac:** in Finder, press **Cmd + Shift + .** (full stop)
   - **Windows:** in File Explorer, choose **View → Show → Hidden items**
4. Open the unzipped folder, select **everything** inside it (including `.github`), drag it onto the GitHub page, and click **Commit changes**.
5. Check that a `.github` folder appears in your repo. If it doesn't, follow `_if-actions-tab-is-empty/README.md`.

A red, failed run may appear in the **Actions** tab at this point. That's expected, and the next steps fix it.

### 2. Switch on GitHub Pages

**Settings → Pages → Build and deployment → Source → GitHub Actions**

### 3. Add your OpenRouter key

1. On [openrouter.ai](https://openrouter.ai), go to **Keys → Create Key**. Copy the key, which starts with `sk-or-`.
2. In your repo, go to **Settings → Secrets and variables → Actions → New repository secret**.
3. For **Name**, type exactly `OPENROUTER_API_KEY`. For **Secret**, paste your key. Click **Add secret**.

### 4. Upload your CV

1. **Remove your phone number and home address from your CV first.** This repo is public, so anyone can download the file you upload.
2. Open the `upload-your-cv-here` folder and click **Add file → Upload files**.
3. Drag in your CV as a **Word (.docx)** file or a **PDF**, and click **Commit changes**.

Uploading starts the build automatically.

### 5. Watch it build

1. Open the **Actions** tab and click the latest **Build my dynamic CV** run. It takes about 2 minutes.
2. When it's green, the run page shows your website link and a summary of what was read from your CV.
3. Open your site. Your CV and chatbot are live.

Don't see a run? Go to **Actions → Build my dynamic CV → Run workflow → Run workflow**. If the Actions tab asks you to enable workflows, click the green button first.

---

## Tailor a job application

1. Go to **Actions → Tailor my application → Run workflow** (on the right).
2. Fill in the company and job title, paste the full job ad, and click **Run workflow**.
3. Open the run. After 1–2 minutes, the application pack appears on the run page.
4. Download it under **Artifacts → application-pack**. It includes `application.docx` for Word and `application.md`.

The pack contains a tailored profile and bullets, your skills reordered for the job, a cover letter, a match score, your strengths and your **gaps**, which are requirements you don't meet yet. Your job titles, dates and education are copied by code, so the AI can't change them.

**Read every line before you send anything. You are responsible for what you submit.**

---

## Improve your CV

- **Fix anything the AI got wrong:** open `cv.json`, click the pencil icon, edit and commit. Your site updates in about a minute. Your edits are kept until you upload a different CV file.
- **Upload a new version of your CV:** upload it to `upload-your-cv-here`. The newest file is converted automatically. You can delete old ones.
- **Convert the same file again** (this replaces your hand edits): **Actions → Build my dynamic CV → Run workflow**, then tick **Convert my uploaded CV again**.
- **Change how the AI writes applications:** edit the `SYSTEM` text near the top of `scripts/tailor.py`.

---

## If something goes wrong

Open the failed run in **Actions** and read the red message.

| Message | Fix |
| --- | --- |
| GitHub Pages is not switched on | **Settings → Pages → Source → GitHub Actions**, then run the workflow again |
| No CV found | Upload a .docx or .pdf into `upload-your-cv-here` |
| OPENROUTER_API_KEY is not set | Add the secret, named exactly `OPENROUTER_API_KEY` |
| HTTP 401 | Your key is wrong. Create a new one and update the secret. |
| Free models are busy (429) / stayed busy | Wait a few minutes and run it again |
| Could only read N words … scanned image | Upload a Word version, or a PDF exported from Word or Google Docs |
| Old .doc file | Save it as .docx or PDF and upload that |
| Your site shows "Please check these in cv.json" items | The AI may have changed something. Fix those lines in `cv.json`. |

---

## Privacy and limits

- This repo and your website are **public**. Don't include your phone number, home address or date of birth. Phone numbers are removed from the website automatically, but not from the file you upload.
- Anyone can see your workflow runs, including which jobs you tailored for.
- Your OpenRouter key stays in GitHub Secrets. It never appears on your website or in the logs.
- Free AI models allow about 50 requests a day. Building your site uses 1–3, and each application uses 1–2.

## What's in this repo

| Path | What it does |
| --- | --- |
| `upload-your-cv-here/` | Put your Word or PDF CV here |
| `cv.json` | Your CV as data, created from your upload. Edit it to fix anything. |
| `site/` | The website and chatbot (`index.html`, `style.css`) |
| `scripts/convert_cv.py` | Reads your Word/PDF CV and converts it with AI, checking for invented facts |
| `scripts/cv_schema.py` | Tidies `cv.json`, removes phone numbers, and checks facts |
| `scripts/build_chat.py` | Writes the chatbot's answers |
| `scripts/tailor.py` | The job-application agent |
| `scripts/llm.py` | Calls the free AI models on OpenRouter |
| `.github/workflows/build-cv.yml` | Converts your CV, builds the chatbot and publishes the site |
| `.github/workflows/tailor.yml` | The **Tailor my application** form |
