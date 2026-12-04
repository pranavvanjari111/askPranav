# AI documents

Everything in this folder is the **knowledge base for the AI chat assistant**.
The assistant answers only from what is written here (plus the persona in
`../ai/system_prompt.md`), so if you want it to know something, put it here.

## What you can add

| Type | Notes |
|------|-------|
| `.md` | Best format. Optional front matter (see below). |
| `.txt` | Plain text. |
| `.pdf` | Text is extracted automatically (scanned PDFs without a text layer will be empty). |

Files named `README.md` or starting with `_` are ignored.

## Optional front matter for .md files

```yaml
---
title: Projects
keywords: [projects, rag, langgraph]   # used by the keyword fallback search
priority: high                              # high | medium | low
---
```

## After you change anything here

Re-index so the assistant sees the changes:

```bash
cd backend
python -m app.ingest          # rebuild the index (embeddings need OPENAI_API_KEY)
```

or, with the server running, call `POST /api/admin/reindex` with your admin password.
Without an OpenAI key the assistant still works using keyword search over these files.

Keep these documents consistent with the JSON files in `data/`: the website shows the JSON, the assistant answers from here.
