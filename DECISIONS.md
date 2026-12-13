# Decisions

## 1. Removing a comment that has replies

A thread is made of comments, and each comment can have any number of replies, to any depth. When a moderator removes a comment, we do not delete it. Every comment and reply has a status, either "visible" or "removed". When the status is "removed", the thread shows "[removed by moderator]" in its place, and the replies under it stay visible.

This is handled on both sides. In the back end, the SQL leaves out the author and text of a removed comment when it reads, so the removed text is never sent to the browser. In the front end, a removed comment is drawn as the marker.

I considered two other options. Deleting the replies too would punish people who replied politely. Leaving the replies orphaned would make them lose the comment they were answering, and they could jump to the wrong place in the thread.

The limitation of my method is that a removed comment still exists in the database. It is only hidden from the view, and its status is "removed".

## 2. Rate limiting

Our application has no login, so the only way to recognise a user is the X-User-Name header. We count each name as one person.

For rate limiting we use a sliding window that allows 5 posts in any 60 seconds. Each post drops out of the count 60 seconds after it was made, so the allowance comes back one post at a time. I did not choose a fixed window, because in a fixed window a person can send a burst of requests at the very end of one window and again at the very start of the next, which gets around the limit.

When a person posts too fast, they get a 429 error with a message telling them how many seconds to wait before they can post again.

The counts are kept in the server's memory and not in the database, so a restart empties them. This is one limitation. The other is that a person can change their name and get around the limit.

## 3. Live updates and reconnecting

For live updates we use Server-Sent Events. The page keeps one connection open, and the server sends changes through it. Unlike a WebSocket, it is a one-way connection. I chose it because only the server needs to tell the browser what changed, so a two-way connection isn't needed. I also chose it because the browser's built-in EventSource reconnects by itself and sends the id of the last event it saw. This is useful because when a person goes offline, for example for 30 seconds, they can replay every event that happened after the last one they saw.

To make this work, we added a fourth table, an events table, which acts like a logbook. Every change, whether it's a new comment, a removal or a report, is also written to the events table at the same time as the change itself. For each open page, the server checks this table once every second for events after the last one it sent. The same check does both the live updates and the catching up.

To keep the events in order, we use a lock in PostgreSQL when writing them. Events are kept for 24 hours. If a browser comes back with an id older than the 24 hours of events we keep, the server sends a 'reset' and the page reloads the thread from scratch.

## 4. The AI check

Besides a user reporting a comment, the other way a comment gets flagged is an AI check. We use the Gemini free tier. Every new comment is sent to Gemini, which answers with a flag (true or false) and a short reason. If the flag is true, the comment is treated as a problem. A flagged comment still stays visible until a moderator decides what to do with it. I did not hide flagged comments, because the AI can be wrong, and a wrong flag would silently hide a good comment.

Every comment is first saved and shown, and only after that does the AI check run, in the background, so posting never waits for the AI. If the check cannot be done, because of a technical error or because Gemini is too slow, we give it 10 seconds and one retry. If it still fails, the comment stays visible and is moved into a "Failed AI checks" list on the moderation page, where a moderator can run the check again.

If no Gemini API key is set, a simple word-list checker runs instead, and a comment containing a listed word is flagged. Flagged comments, from the AI or from the word list, go into the moderation queue together with the reports made by users.

One limitation is that nothing retries by itself, so a bad comment can stay up until a moderator checks again.

## Other decisions

1. One table for comments and replies. A reply is just a comment with a parent_id, so the same queries work for both, at any depth. Every row also stores thread_id, copied from its parent, so a reply can't land in the wrong thread.

2. Paging. We use a cursor (the last id), not offset, so new comments cause no repeats or skips. Page size is 5, and the query asks for one extra row to know if there is another page. Top-level comments are newest first, and replies are oldest first.

3. One queue entry per comment. A moderator acts on the comment, not on one report. A comment with several reports shows once with all its labels, and one click closes them all. The queue shows at most 100.

4. Two moderators at once. The database decides. Approve and remove only update reports that are still open, so the second moderator finds nothing and gets a 409. Removing is one transaction, so it all happens or none of it does.

5. AI flags are reports. They are rows in reports with the source "ai", so user reports and AI flags share one queue query and one approve/remove path. The reporter is empty for AI rows.

6. Identity. We use the X-User-Name and X-User-Role headers, and one check on every moderator route returns 403 for non-moderators. With no real login, this stops accidents, not someone lying on purpose.

7. A live reply only goes on screen if all older replies are loaded. Otherwise only the reply count goes up, and the reply arrives in the right order through "Load more". This stops a reply from appearing out of order.

## Known limits and left out

No real login. The rate limiter works with one server process only. Reports are not rate limited. Thread counts in the picker don't update live.

Left out: real login, creating threads, editing or deleting your own comments, automatic retry of failed AI checks, paging in the moderation queue.