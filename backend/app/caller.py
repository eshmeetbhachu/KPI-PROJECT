from fastapi import Depends, Header, HTTPException

MAX_NAME_LENGTH = 30


# There is no login, so the caller is whoever these headers say they are.
def get_caller(
    x_user_name: str | None = Header(default=None),
    x_user_role: str | None = Header(default=None),
):
    name = (x_user_name or "").strip()
    if not name:
        raise HTTPException(status_code=401, detail="X-User-Name header is required")
    if len(name) > MAX_NAME_LENGTH:
        raise HTTPException(
            status_code=401,
            detail=f"X-User-Name must be at most {MAX_NAME_LENGTH} characters",
        )
    return {"name": name, "is_moderator": x_user_role == "moderator"}


# Used by every moderation route, so the role is checked on the server, not only in the UI.
def get_moderator(caller=Depends(get_caller)):
    if not caller["is_moderator"]:
        raise HTTPException(status_code=403, detail="Moderators only")
    return caller
