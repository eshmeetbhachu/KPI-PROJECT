import math
import threading

from app.config import RATE_LIMIT_POSTS, RATE_LIMIT_WINDOW_SECONDS

# Name -> times of that person's posts inside the window, oldest first.
recent_posts = {}
# Requests run on several threads, so checking and recording must happen as one step.
lock = threading.Lock()


# Returns 0 and records the post if it is allowed.
# Otherwise records nothing and returns how many seconds to wait.
def check_rate_limit(name, now):
    with lock:
        window_start = now - RATE_LIMIT_WINDOW_SECONDS
        times = [t for t in recent_posts.get(name, []) if t > window_start]
        if len(times) >= RATE_LIMIT_POSTS:
            recent_posts[name] = times
            # The oldest post leaves the window first, and that frees one slot.
            return math.ceil(times[0] + RATE_LIMIT_WINDOW_SECONDS - now)
        times.append(now)
        recent_posts[name] = times
        return 0


def reset():
    with lock:
        recent_posts.clear()
