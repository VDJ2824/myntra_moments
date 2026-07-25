from typing import Any


def success_response(message: str, data: dict[str, Any] | None = None):
    return {"success": True, "message": message, "data": data or {}}
