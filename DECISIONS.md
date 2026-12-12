# Decisions

## 1. What happens to replies when a comment with replies is removed

A removed comment stays in the database with status "removed", and its replies stay where they are. The thread shows a placeholder in its place. The server blanks the author and text in the SQL itself, so the removed text never reaches the browser, even in the raw response.

I rejected deleting the replies too, because it punishes people who replied politely and it destroys the record of who moderated. I rejected orphaning the replies, because they lose their context and jump into the wrong place in the list.

The cost is that the removed text still sits in the database. You can't reply directly to a removed comment (409), but you can reply to its visible replies.

## 2. Rate limiting

(To fill in during the rate limiter phase: how I identify one person, the method, the numbers, and what they see when blocked.)

## 3. Live updates and reconnecting

(To fill in during the live updates phase: the method, and what a viewer gets after being disconnected for 30 seconds.)

## 4. The AI check

(To fill in during the AI check phase: what makes it flag, whether a flagged comment stays visible, and what happens if the check is slow or fails.)

## Other decisions

**Threads.** Two seeded threads and a simple picker, with no "create thread". Comments need a discussion to belong to, and two threads let me show that live updates stay inside one thread.

**One table for comments and replies.** A reply is a comment with a parent_id, so one shape and one set of queries covers both. Every comment also stores its thread_id, and a reply copies it from its parent, so a reply can't end up in the wrong thread.

**Reply tree.** Each reply stores only its parent_id. Replies load one parent at a time, so an index on (parent_id, id) answers the page query directly. I rejected depth, stored paths and a closure table, because they speed up whole-subtree queries, which nothing here needs. If I ever needed a whole subtree, I'd use a recursive query.

**AI flags are rows in reports.** A report means "a reason for a moderator to look at this", with a source of user or ai. This gives one queue query, and approve and remove work the same for both. I rejected putting AI columns on comments, because "dealt with" would be tracked in two places and forgetting one would leave a comment stuck in the queue. The cost is that reporter is empty for AI rows.

**One queue entry per comment.** The queue groups by comment, so a comment reported by two people and flagged by the AI shows once with three labels.

**Reports are resolved, not deleted.** A moderator action fills in resolved_at and resolved_by, which keeps the history. I dropped moderated_by and moderated_at from comments, because they stored the same fact twice. Approve and remove return 409 if there are no open reports, so every action leaves a record, and a removed comment can't be reported.

**Unique indexes and CHECK rules.** One open report per person per comment. A separate index allows one open AI report per comment, because AI rows have no reporter, and SQL never treats two NULLs as equal, so the first index can't stop duplicates there. CHECK rules also enforce a reporter for user reports and none for AI reports, and a body of 1 to 2000 characters.

**ai_status on comments.** It tracks the AI check itself (pending, passed, flagged, failed). A failed check creates no report, so without it a failure would be invisible and couldn't be retried.

**Transactions.** Flagging a comment (set ai_status, add the report) and removing one (set the status, resolve its reports) each happen in one transaction, so they can't end up half done.

**Identity.** The caller is identified by X-User-Name and X-User-Role headers, and the server checks the role on every moderator endpoint (403 otherwise). With no real login, the server only knows what the caller claims, so this stops accidents, not someone lying on purpose. The live stream is public, so it needs no headers.

**Paging.** A cursor on id, not offset, so comments posted while someone is reading don't cause repeats or skips. Top-level comments are newest first, replies are oldest first, and the page size is 10. The frontend skips any comment id it already shows, so live updates and "load more" don't duplicate.

**Left out for now.** An events table (it depends on my live updates decision) and any rate limit storage (decided in that phase).