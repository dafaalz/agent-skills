import json

def serialize_job(row: dict) -> str:
    return json.dumps({"id": row["id"], "title": row["title"], "status": row["status"].lower()})
