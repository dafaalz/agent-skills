def handle_401(state: dict) -> dict:
    return {"user": None, "token": state.get("token"), "session_cleared": False}
