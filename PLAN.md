# Plan

## What I'm building

I'm building a discussion website where people can post comments and reply to any comment, with no limit on how deep the replies go. There's no real login. A switch on the page lets someone view the site as a regular user or as a moderator.

There are two views. The thread view shows comments with their replies underneath. Replies load a few at a time with a "load more replies" button, so a long thread never loads all at once. Where a comment has been removed, the thread shows a visible marker. The moderator view shows comments that users have reported or that the AI check has flagged, and the moderator can approve or remove each one.

Every new comment goes through an AI check for spam or abuse, and users can also report a comment themselves. To stop spam, the system limits how fast one person can post and shows them a message when they're going too fast. New comments and moderation actions appear live for anyone else viewing the same thread, without a refresh.

## My approach

Backend in Python with FastAPI, frontend in React (Vite), and PostgreSQL running in Docker. I write plain SQL with psycopg and no ORM, so I can see every query.

The data is three tables: threads, comments and reports. A reply is just a comment with a parent_id. Both user reports and AI flags are rows in reports, so the moderator queue is one simple query.

When someone posts a comment, the browser sends it with their name and role in headers. The backend checks the name, checks the rate limit, validates the text and saves it. The AI check then runs on the saved comment. If it flags the comment, a report row is added and the comment shows up in the moderator queue. Every change also produces an event, so other viewers of the thread see it live.

Replies are paged with a cursor on id, 10 at a time. Removing a comment keeps its row and its replies, and the server hides the author and text.

I'm building in this order: backend core, rate limiter, thread screen, moderation, AI check, live updates, then tests and writing. The decisions I make along the way go into DECISIONS.md.

## What I'm leaving out

- Real login and user accounts
- Any visual design beyond plain, working screens
- Creating threads from the page, and editing or deleting your own comments
- Anything beyond the brief
- Running on more than one server, and database migration tools