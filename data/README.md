# data/ — everything the site knows

This folder is the **single source of truth**. Edit the files here, restart the backend
(or call `POST /api/admin/reindex`), and the website, the chat assistant and the page
meta tags all follow. Nothing about the person is hard-coded in the code.

| File | Section / purpose |
|------|-------------------|
| `profile.json` | Name, title, summary, status, availability, location, **contact (email, LinkedIn, GitHub)**, CV path, avatar files, brand name, domain |
| `about.json` | **About Me**: `introduction`, `summary`, `careerGoals` |
| `skills.json` | **Skills**: `category` is `language`, `framework`, `database` or `tool` |
| `projects.json` | **Projects**: the `featured` list (the four major projects) |
| `ai_expertise.json` | **AI Expertise**: RAG, LLMs, LangGraph, AI Agents, Multi-Agent Systems (`usedIn` lists project titles) |
| `education.json` | **Education**: B.E., HSC, SSC (`score` is optional) |
| `certifications.json` | **Certifications** |
| `problem_solving.json` | **Problem Solving**: LeetCode, CodeChef, DSA topics |
| `highlights.json` | The four metric tiles (the first four entries are the headline numbers) |
| `chat.json` | The eight sections' order, names and questions (`sections`), starting-question cards, ✦ chips, follow-ups |
| `keyword_answers.json` | Instant answers that need no AI call. `{name}`, `{email}` ... are filled from `profile.json` |
| `guardrails.json` | Refusal messages and the prompt-injection / off-topic filters |
| `ai/system_prompt.md` | The assistant's persona and rules. `{{NAME}}`, `{{STATUS}}` ... are filled from the data |
| `documents/` | **The AI's knowledge base**: see `documents/README.md` |

Images live in `frontend/public/` (`avatar/pranav-{96,320,640,960}.webp`, `profile-full.webp`,
`thumbnails/`, `og-card.jpg`, `assets/Pranav-Vanjari-Resume.pdf`). File names are configured in
`profile.json` / `projects.json`.

Contact details are limited to email, LinkedIn and GitHub. `profile.json` has a `phone` field; leave it empty
unless you want the phone number available to the assistant and in `/api/site`.
