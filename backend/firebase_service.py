import os
import json
from datetime import datetime, timezone
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

# Path to Firebase service account key
FIREBASE_KEY_PATH = os.path.join(os.path.dirname(__file__), '..', 'firebase_key.json')

_db = None


def get_db():
    """Initialize and return Firestore client (singleton)."""
    global _db
    if _db is None:
        if not firebase_admin._apps:
            cred = credentials.Certificate(FIREBASE_KEY_PATH)
            firebase_admin.initialize_app(cred)
        _db = firestore.client()
    return _db





# ──────────────────────────────────────────────
# ISSUES
# ──────────────────────────────────────────────

def create_issue(data: dict) -> dict:
    """Create a new issue document in Firestore."""
    try:
        db = get_db()
        now = datetime.now(timezone.utc).isoformat()
        data["created_at"] = now
        data["updated_at"] = now
        data["status"] = "Reported"
        data["verifications"] = 0
        data["verified_by"] = []

        doc_ref = db.collection("issues").document()
        doc_ref.set(data)
        return {"success": True, "id": doc_ref.id, "data": data}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_all_issues() -> dict:
    """Fetch all issues ordered by creation date."""
    try:
        db = get_db()
        docs = db.collection("issues").order_by(
            "created_at", direction=firestore.Query.DESCENDING
        ).stream()
        issues = []
        for doc in docs:
            d = doc.to_dict()
            d["id"] = doc.id
            issues.append(d)
        return {"success": True, "issues": issues}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_latest_issue() -> dict:
    """Fetch the single most recent issue."""
    try:
        db = get_db()
        docs = db.collection("issues").order_by(
            "created_at", direction=firestore.Query.DESCENDING
        ).limit(1).stream()
        for doc in docs:
            d = doc.to_dict()
            d["id"] = doc.id
            return {"success": True, "issue": d}
        return {"success": True, "issue": None}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_issue_by_id(issue_id: str) -> dict:
    """Fetch a single issue by ID."""
    try:
        db = get_db()
        doc = db.collection("issues").document(issue_id).get()
        if doc.exists:
            d = doc.to_dict()
            d["id"] = doc.id
            return {"success": True, "issue": d}
        return {"success": False, "error": "Issue not found"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def update_issue_status(issue_id: str, status: str) -> dict:
    """Update the status of an issue."""
    valid_statuses = ["Reported", "In Progress", "Resolved"]
    if status not in valid_statuses:
        return {"success": False, "error": f"Invalid status. Must be one of: {valid_statuses}"}
    try:
        db = get_db()
        now = datetime.now(timezone.utc).isoformat()
        db.collection("issues").document(issue_id).update({
            "status": status,
            "updated_at": now
        })
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def verify_issue(issue_id: str, user_ip: str) -> dict:
    """
    Upvote/verify an issue. Each IP can only verify once.
    Uses a transaction for atomic increment.
    """
    try:
        db = get_db()
        doc_ref = db.collection("issues").document(issue_id)

        @firestore.transactional
        def upvote_in_transaction(transaction, doc_ref):
            snapshot = doc_ref.get(transaction=transaction)
            if not snapshot.exists:
                raise Exception("Issue not found")
            d = snapshot.to_dict()
            verified_by = d.get("verified_by", [])
            if user_ip in verified_by:
                return {"already_verified": True}
            new_count = d.get("verifications", 0) + 1
            updates = {
                "verifications": new_count,
                "verified_by": firestore.ArrayUnion([user_ip])
            }
            
            # Severity escalation logic
            triggered_escalation = False
            if new_count >= 10 and d.get("severity") != "Critical":
                updates["severity"] = "Critical"
                updates["severity_reason"] = "Escalated by community due to high number of verifications."
            elif new_count >= 5 and new_count < 10 and d.get("severity") not in ["High", "Critical"]:
                updates["severity"] = "High"
                updates["severity_reason"] = "Escalated by community due to number of verifications."
                triggered_escalation = True

            transaction.update(doc_ref, updates)
            return {"verifications": new_count, "triggered_escalation": triggered_escalation, "issue_title": d.get("title", "Community Issue"), "reporter_email": d.get("reporter_email", "")}

        transaction = db.transaction()
        result = upvote_in_transaction(transaction, doc_ref)
        if result.get("already_verified"):
            return {"success": False, "error": "You have already verified this issue"}
        
        # If escalation was triggered, dispatch the agent
        if result.get("triggered_escalation") and result.get("reporter_email"):
            from email_agent import dispatch_escalation_email_async
            dispatch_escalation_email_async(
                issue_id, 
                result.get("issue_title"), 
                result.get("reporter_email")
            )
            
        return {"success": True, "verifications": result.get("verifications")}
    except Exception as e:
        return {"success": False, "error": str(e)}


def add_comment(issue_id: str, username: str, display_name: str, text: str) -> dict:
    """Add a comment to an issue."""
    try:
        if not text.strip():
            return {"success": False, "error": "Comment text cannot be empty."}

        db = get_db()
        doc_ref = db.collection("issues").document(issue_id)
        
        now = datetime.now(timezone.utc).isoformat()
        comment = {
            "id": f"cmt_{int(datetime.now().timestamp() * 1000)}",
            "username": username,
            "display_name": display_name,
            "text": text.strip(),
            "created_at": now
        }

        doc_ref.update({
            "comments": firestore.ArrayUnion([comment])
        })
        return {"success": True, "comment": comment}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ──────────────────────────────────────────────
# DASHBOARD STATS
# ──────────────────────────────────────────────

def get_dashboard_stats() -> dict:
    """Aggregate dashboard statistics from Firestore."""
    try:
        result = get_all_issues()
        if not result["success"]:
            return result

        issues = result["issues"]
        total = len(issues)
        pending = sum(1 for i in issues if i.get("status") == "Reported")
        in_progress = sum(1 for i in issues if i.get("status") == "In Progress")
        resolved = sum(1 for i in issues if i.get("status") == "Resolved")

        categories = {}
        areas = {}
        for issue in issues:
            cat = issue.get("category", "Other")
            categories[cat] = categories.get(cat, 0) + 1
            area = issue.get("location", "Unknown")
            # Use first part of location as area
            area_key = area.split(",")[0].strip() if area else "Unknown"
            areas[area_key] = areas.get(area_key, 0) + 1

        # Sort areas by count
        top_areas = sorted(areas.items(), key=lambda x: x[1], reverse=True)[:5]

        return {
            "success": True,
            "stats": {
                "total": total,
                "pending": pending,
                "in_progress": in_progress,
                "resolved": resolved,
                "resolution_rate": round((resolved / total) * 100) if total > 0 else 0,
                "category_distribution": categories,
                "most_affected_areas": [{"area": k, "count": v} for k, v in top_areas],
            }
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
