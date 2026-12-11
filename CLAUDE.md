# CLAUDE.md

## What this project is

A take-home hiring assignment: **Discussion Threads & Moderation Console**.
I have 72 hours. The core work should fit in 2 days. I build it from scratch.

A small website where people post comments, reply to any comment at any depth, and a moderator removes bad comments. Other viewers see updates live.

### What must be built
- Post a comment, and reply to any comment at any depth
- Replies load in pages ("load more replies" under any comment)
- Rate limit on posting
- AI spam/abuse check on every new comment. Flagged comments go into the moderation queue
- Moderation view: comments reported by users or flagged by the AI, with approve and remove
- Removed comments with replies are handled (a visible marker shows where a comment was removed)
- New comments and moderation actions appear live for other viewers
- Two screens: thread view and moderation view, plus a "viewing as: user / moderator" switch. No real login
- Plain interface. Looks are not scored

### What must be delivered
1. Repository link with the working app
2. PLAN.md (half a page, written before coding)
3. DECISIONS.md (the four decisions below, with my reasoning)
4. README with setup steps and my assumptions
5. A live walkthrough call, where I run the app, explain it, and change something small in my own code on the spot

### The four decisions I must make and write down
1. A comment with replies is removed: delete the replies, orphan them, or show "[deleted]" and keep the replies?
2. How do I detect posting too fast, and what happens to that person?
3. How do live updates work, and what does a viewer get after being disconnected for 30 seconds?
4. When does the AI flag a comment, does a flagged comment stay visible until a moderator acts, and what happens if the AI check is slow or fails?

### What is being scored
How the comment data is modelled, whether pagination and rate limiting really hold up, whether live updates behave sensibly, how well my DECISIONS.md is reasoned, and whether I can explain every choice. Extra features earn nothing.

## The most important rule

I must be able to explain every line of this project, live, to the people who reviewed it. They will ask me to change code on the spot. So:

- Simple code beats clever code. Always.
- Never add something I did not ask for.
- If I cannot explain it, it should not be in the repo.

## Stack (already decided)

- Backend: Python, FastAPI, uvicorn
- Database: PostgreSQL, started with docker-compose
- DB access: psycopg with plain SQL. No ORM. I want to see the queries
- Frontend: React with Vite, plain JavaScript, `fetch`, plain CSS. No TypeScript, no UI library, no state library
- Tests: pytest for the backend
- Live updates: decided in Phase 8, I will choose
- Give me terminal commands for BOTH Windows PowerShell and macOS/Linux whenever they differ

## Folder structure

Use this layout. Do not change it without telling me why.

```
backend/
  app/
    main.py            app setup and routers
    config.py          reads environment variables
    db.py              database connection helper
    schema.sql         all tables
    routes/            one file per area (comments, moderation, events)
    services/          rate limiter, AI check, event publishing
  scripts/             seed script and other small tools
  tests/
  requirements.txt
frontend/
  src/
    App.jsx
    api.js             all fetch calls live here
    components/
docker-compose.yml
.env.example
PLAN.md                mine
DECISIONS.md           mine
README.md
```

## How we work

1. **One phase at a time.** I will tell you which phase to do. Do only that phase. When it is finished, stop. Do not start the next phase until I say "next phase".
2. **Steps in order.** Each phase prompt lists steps. Do them in order. Make a git commit after each step with a short plain message, for example `add reply pagination endpoint`. Never commit `.env` or any secret.
3. **Run what you write.** After each step, run it and show me the real output. Do not tell me it works if you have not run it.
4. **Ask, do not guess.** If the brief is unclear, or a step has more than one reasonable answer, ask me.

## Decisions are mine

When a step needs a real design decision, **stop**. Then:

- Give me 2 or 3 options in simple words.
- For each option, say the good side and the bad side.
- Say which one you would pick and why, in two lines.
- Wait for my answer. Do not build until I choose.

After I choose, tell me in two lines what I should note in DECISIONS.md.

For small decisions (naming, status codes, page size, validation rules), give me only your pick and a one-line reason, and carry on. Show full options and trade-offs only for the four required decisions in the brief, and for the database design, the reply tree and the AI check. Keep every solution as simple as it can be while still meeting the brief.

**Do not write the content of PLAN.md or DECISIONS.md.** They have to be in my own words. The README setup and run steps you may write. The "assumptions" part of the README is mine.

Decision points you must stop for: database design choices, how the reply tree is stored, what removal does to replies, how the caller is identified without login, the rate limit method and numbers, where rate limit counters live, the AI provider, the AI flag rule, what happens when the AI fails, the live update method, and the reconnect behaviour.

## Code style (make it read like a student wrote it, carefully)

- Short, simple functions. One job each.
- Plain names: `get_replies`, `post_comment`, `is_rate_limited`. No clever abbreviations.
- No classes unless there is a real reason. No design patterns. No "for future use" code.
- No unnecessary layers, wrappers or helpers used only once.
- Keep files short. If a file passes about 150 lines, tell me why or split it.
- Comments: short, one line, plain words, only where they say **why** something is done. Do not comment what is obvious. No big docstrings. No banner comments. No emoji. No "TODO" stubs.
- SQL is always parameterised (never built with string formatting). Keep the SQL readable and close to where it is used.
- Frontend: function components, `useState` and `useEffect`. Keep each component small. All `fetch` calls go through `api.js`.
- Handle errors only where they can really happen, and give a clear message.
- Do not add any package that is not needed. If you want a new one, ask me first and explain why.

## End-of-phase explanation (do this every time a phase is finished)

When the last step of a phase is done and tested, stop and explain the whole phase to me. I am a fresher and I must understand it well enough to defend it. Use short sentences and plain English. Explain any technical word the first time you use it.

Structure it like this:

1. **What we built**, in 3 or 4 lines.
2. **File by file.** For every file created or changed:
   - Why the file exists.
   - Then go through it section by section: every function, every SQL query, every block. Show the small piece of code, then explain it in plain words. Do not skip sections because they look simple.
3. **One full journey.** Take one real example (for instance "a user posts a reply") and trace it step by step through the files, in order.
4. **Choices made.** The decisions in this phase, what the alternatives were, and why they lost. (Do not write these into DECISIONS.md. That is mine.)
5. **What can break or is limited.** Be honest about weak spots.
6. **Three questions a reviewer might ask me about this phase**, with short answers I can say out loud.
7. **One small live change they might ask me to make**, and exactly which file and line I would edit.
8. **How I can test it myself**, with the exact commands.

End by asking which part I want explained again. Wait for my answer.
