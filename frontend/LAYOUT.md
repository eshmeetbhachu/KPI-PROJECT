# Layout

## Page 1: Thread view
- Top bar: "Threads" title, thread picker (dropdown), "Viewing as" name text box, User/Moderator switch (two buttons, the active one filled). Small note "Moderation queue: moderators only".
- Thread title (h1), a small "Live" badge on the right (placeholder text only for now), line "Top-level comments newest first. Replies oldest first."
- New comment box (textarea), char counter (n / 2000), "Post comment" button.
- 429 banner (yellow, role=alert) under the box: "You are posting too fast. Try again in N seconds." The typed text stays in the box.
- Comment list. Each comment: bold author + relative time, body, buttons: Reply, Report, and "N replies" or "Show N replies".
- Replies are indented with a left border, nested to any depth. A reply box opens inline under the comment with Post reply / Cancel.
- "Load more replies (N left)" button under a reply group when has_more. "Load more comments" button at the bottom of the list when has_more.
- Removed comment: dashed grey box "[removed by moderator]", no author or text. Its replies stay visible under it.

## Page 2: Moderation view (moderators only)
- Same top bar. h1 "Moderation queue", Live badge, line "One entry per comment. Approve or Remove closes all open reports on that comment."
- Yellow banner for a 409: "Already handled: another moderator dealt with this comment a moment ago. The queue has been refreshed."
- Queue: one card per comment with thread name, "N open reports", author + comment text, one label per open report ("AI flagged: ..." or "Reported by bob: spam"), buttons Approve, Remove, View in thread.
- Empty state: "No comments waiting for review." Non-moderators see "Moderators only" (API returns 403).
- In Phase 5 only this page's shell is built: the top bar, the heading, the "Moderators only" state for non-moderators, and the empty state. The queue, buttons and banner come in Phase 6.
