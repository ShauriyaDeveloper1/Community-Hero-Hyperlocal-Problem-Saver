"""
Gamification Service – Community Hero
Handles points, levels, badges, and leaderboard via Firestore.
"""
import re
from datetime import datetime, timezone
from firebase_service import get_db
from firebase_admin import firestore

# ── Constants ──────────────────────────────────────────────────────────────────

REPORT_POINTS = 10
VERIFY_POINTS  = 5

LEVELS = [
    {"name": "Beginner Reporter",  "min": 0,   "max": 50,  "icon": "🌱", "color": "#34a853"},
    {"name": "Active Citizen",     "min": 51,  "max": 150, "icon": "⭐", "color": "#fbbc04"},
    {"name": "Community Guardian", "min": 151, "max": 300, "icon": "🛡️", "color": "#1a73e8"},
    {"name": "Civic Hero",         "min": 301, "max": None,"icon": "🏆", "color": "#9c27b0"},
]

BADGES = {
    "first_report": {
        "id":   "first_report",
        "name": "First Report",
        "icon": "📸",
        "desc": "Submitted your first issue report",
        "color": "#1a73e8",
    },
    "first_verification": {
        "id":   "first_verification",
        "name": "First Verification",
        "icon": "👍",
        "desc": "Verified your first community issue",
        "color": "#34a853",
    },
    "top_contributor": {
        "id":   "top_contributor",
        "name": "Top Contributor",
        "icon": "🌟",
        "desc": "Submitted 10 or more issue reports",
        "color": "#fbbc04",
    },
    "community_hero": {
        "id":   "community_hero",
        "name": "Community Hero",
        "icon": "🏆",
        "desc": "Earned 500 or more total points",
        "color": "#9c27b0",
    },
}

# ── Helpers ─────────────────────────────────────────────────────────────────────

def sanitize_username(name: str) -> str:
    """Lowercase alphanumeric + underscore, max 30 chars."""
    clean = re.sub(r'[^a-zA-Z0-9_]', '_', name.strip()).lower()
    return clean[:30] or "anonymous"


def get_level(points: int) -> dict:
    for lvl in reversed(LEVELS):
        if points >= lvl["min"]:
            return lvl
    return LEVELS[0]


def get_next_level(points: int) -> dict | None:
    for lvl in LEVELS:
        if lvl["max"] is not None and points <= lvl["max"]:
            return lvl
    return None  # Already at max level


def compute_badges(user_data: dict) -> tuple[list, list]:
    """
    Returns (all_badges, newly_earned_badges).
    Checks all badge conditions against current user state.
    """
    current = list(user_data.get("badges", []))
    new_badges = []

    checks = [
        ("first_report",       user_data.get("reports_count", 0) >= 1),
        ("first_verification", user_data.get("verifications_count", 0) >= 1),
        ("top_contributor",    user_data.get("reports_count", 0) >= 10),
        ("community_hero",     user_data.get("points", 0) >= 500),
    ]

    for badge_id, condition in checks:
        if condition and badge_id not in current:
            current.append(badge_id)
            new_badges.append(badge_id)

    return current, new_badges


# ── Firestore Operations ────────────────────────────────────────────────────────

def get_or_create_user(username: str, display_name: str = "", is_admin: bool = False, email: str = "") -> dict:
    """Fetch user profile; create if not exists."""
    try:
        db  = get_db()
        uid = sanitize_username(username)
        ref = db.collection("users").document(uid)
        doc = ref.get()

        if doc.exists:
            data = doc.to_dict()
            data["uid"] = uid
            if data.get("is_admin", False) != is_admin or data.get("email") != email:
                ref.update({
                    "is_admin": is_admin,
                    "email": email or data.get("email", "")
                })
                data["is_admin"] = is_admin
                data["email"] = email or data.get("email", "")
            return {"success": True, "user": data, "created": False}

        # Create new user
        now  = datetime.now(timezone.utc).isoformat()
        data = {
            "uid":                uid,
            "display_name":       display_name or username,
            "points":             0,
            "reports_count":      0,
            "verifications_count":0,
            "badges":             [],
            "level":              LEVELS[0]["name"],
            "level_icon":         LEVELS[0]["icon"],
            "is_admin":           is_admin,
            "email":              email,
            "created_at":         now,
            "updated_at":         now,
        }
        ref.set(data)
        return {"success": True, "user": data, "created": True}

    except Exception as e:
        return {"success": False, "error": str(e)}


def award_report_points(username: str, display_name: str = "") -> dict:
    """Award +10 points for submitting a report. Returns updated profile + new badges."""
    try:
        db  = get_db()
        uid = sanitize_username(username)
        ref = db.collection("users").document(uid)

        @firestore.transactional
        def _txn(transaction, ref):
            snap = ref.get(transaction=transaction)
            if snap.exists:
                d = snap.to_dict()
            else:
                now = datetime.now(timezone.utc).isoformat()
                d = {
                    "uid": uid, "display_name": display_name or username,
                    "points": 0, "reports_count": 0, "verifications_count": 0,
                    "badges": [], "level": LEVELS[0]["name"],
                    "level_icon": LEVELS[0]["icon"],
                    "created_at": now, "updated_at": now,
                }

            d["points"]        = d.get("points", 0) + REPORT_POINTS
            d["reports_count"] = d.get("reports_count", 0) + 1
            d["updated_at"]    = datetime.now(timezone.utc).isoformat()

            lvl               = get_level(d["points"])
            d["level"]        = lvl["name"]
            d["level_icon"]   = lvl["icon"]

            all_badges, new_b = compute_badges(d)
            d["badges"]       = all_badges

            transaction.set(ref, d)
            return d, new_b

        txn        = db.transaction()
        user, new_b = _txn(txn, ref)
        user["uid"] = uid

        return {
            "success":      True,
            "points_earned": REPORT_POINTS,
            "total_points":  user["points"],
            "level":         user["level"],
            "level_icon":    user["level_icon"],
            "new_badges":    [BADGES[b] for b in new_b if b in BADGES],
            "user":          user,
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


def award_verify_points(username: str, display_name: str = "") -> dict:
    """Award +5 points for verifying an issue."""
    try:
        db  = get_db()
        uid = sanitize_username(username)
        ref = db.collection("users").document(uid)

        @firestore.transactional
        def _txn(transaction, ref):
            snap = ref.get(transaction=transaction)
            if snap.exists:
                d = snap.to_dict()
            else:
                now = datetime.now(timezone.utc).isoformat()
                d = {
                    "uid": uid, "display_name": display_name or username,
                    "points": 0, "reports_count": 0, "verifications_count": 0,
                    "badges": [], "level": LEVELS[0]["name"],
                    "level_icon": LEVELS[0]["icon"],
                    "created_at": now, "updated_at": now,
                }

            d["points"]               = d.get("points", 0) + VERIFY_POINTS
            d["verifications_count"]  = d.get("verifications_count", 0) + 1
            d["updated_at"]           = datetime.now(timezone.utc).isoformat()

            lvl             = get_level(d["points"])
            d["level"]      = lvl["name"]
            d["level_icon"] = lvl["icon"]

            all_badges, new_b = compute_badges(d)
            d["badges"]       = all_badges

            transaction.set(ref, d)
            return d, new_b

        txn        = db.transaction()
        user, new_b = _txn(txn, ref)
        user["uid"] = uid

        return {
            "success":       True,
            "points_earned": VERIFY_POINTS,
            "total_points":  user["points"],
            "level":         user["level"],
            "level_icon":    user["level_icon"],
            "new_badges":    [BADGES[b] for b in new_b if b in BADGES],
            "user":          user,
        }

    except Exception as e:
        return {"success": False, "error": str(e)}


def get_user_profile(username: str) -> dict:
    """Fetch full profile with enriched level/badge/progress info."""
    try:
        db  = get_db()
        uid = sanitize_username(username)
        doc = db.collection("users").document(uid).get()

        if not doc.exists:
            return {"success": False, "error": "User not found"}

        d   = doc.to_dict()
        d["uid"] = uid

        pts      = d.get("points", 0)
        lvl      = get_level(pts)
        next_lvl = get_next_level(pts)

        # Progress to next level (%)
        if next_lvl:
            span     = next_lvl["max"] - lvl["min"]
            progress = round(((pts - lvl["min"]) / max(span, 1)) * 100)
            progress = min(progress, 100)
        else:
            progress = 100

        d["level_info"]     = lvl
        d["next_level"]     = next_lvl
        d["level_progress"] = progress
        d["badges_full"]    = [BADGES[b] for b in d.get("badges", []) if b in BADGES]
        d["all_levels"]     = LEVELS

        return {"success": True, "user": d}

    except Exception as e:
        return {"success": False, "error": str(e)}


def get_leaderboard(limit: int = 10) -> dict:
    """Return top N users sorted by points desc."""
    try:
        db   = get_db()
        docs = (db.collection("users")
                  .order_by("points", direction=firestore.Query.DESCENDING)
                  .stream())

        users = []
        for doc in docs:
            d = doc.to_dict()
            if d.get("is_admin", False): continue
            
            d["uid"]  = doc.id
            d["rank"] = len(users) + 1
            lvl       = get_level(d.get("points", 0))
            d["level_icon"] = lvl["icon"]
            d["level_name"] = lvl["name"]
            users.append(d)
            if len(users) >= limit: break

        return {"success": True, "leaderboard": users}

    except Exception as e:
        return {"success": False, "error": str(e)}
