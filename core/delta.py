from __future__ import annotations


def calculate_delta(previous: dict | None, current: dict) -> dict:
    """Compare known snapshot fields while keeping unknown fields explicit."""
    if previous is None:
        return {"initial_snapshot": True, "current": current}
    changes: dict[str, dict] = {}
    for field in ("game_date", "map_name", "heroes", "resources", "towns"):
        old, new = previous.get(field), current.get(field)
        if old != new:
            changes[field] = {"before": old, "after": new}
    return {"initial_snapshot": False, "changes": changes}
