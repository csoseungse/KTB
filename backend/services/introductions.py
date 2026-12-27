def introduction(history, scope):
    """Records arrive newest first. A withdrawal supersedes earlier approval."""
    latest = {}
    for record in history:
        if record["scope"] == scope:
            latest.setdefault(record["party"], record["status"])
    missing = [p for p in ("client", "candidate") if latest.get(p) != "approved"]
    return {"scope": scope, "allowed": not missing, "missing": missing}
