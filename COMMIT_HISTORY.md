# Suggested commit history

Use these as a meaningful commit sequence when adding the project to Git. They are proposed commit messages, not commits already made in this ZIP.

```text
git init
git add .gitignore requirements.txt .env.example
git commit -m "chore: initialize Flask project and environment template"

git add app.py
git commit -m "feat: add Flask routes, SQLite schema and visitor cookie"

git add templates static
git commit -m "feat: build responsive upload form and slideshow display"

git add tests
git commit -m "test: add upload, consent, listing and deletion tests"

git add README.md ASSUMPTIONS.md ARCHITECTURE.md AI_LOG.md TEST_PLAN.md
git commit -m "docs: document architecture, assumptions, AI log and test plan"
```

Do not commit `.env`, real secrets, private visitor photos, the runtime database, or generated uploads.
