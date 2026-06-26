import os
import tempfile
import cv2
import base64
from flask import request, jsonify
from gemini_service import analyze_image, generate_predictive_insights, check_duplicate
from firebase_service import (
    create_issue,
    get_all_issues,
    get_latest_issue,
    get_issue_by_id,
    update_issue_status,
    verify_issue,
    get_dashboard_stats,
    add_comment,
)
from gamification_service import (
    get_or_create_user,
    award_report_points,
    award_verify_points,
    get_user_profile,
    get_leaderboard,
    BADGES,
    LEVELS,
)

import math

def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371000  # Radius of earth in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c

def register_routes(app):

    # ── Health Check ──────────────────────────────────────────────────────────
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "Community Hero API"})

    # ── Firebase Config ───────────────────────────────────────────────────────
    @app.route("/api/config/firebase", methods=["GET"])
    def firebase_config():
        return jsonify({
            "success": True,
            "config": {
                "apiKey": os.environ.get("FIREBASE_API_KEY", ""),
                "authDomain": os.environ.get("FIREBASE_AUTH_DOMAIN", ""),
                "projectId": os.environ.get("FIREBASE_PROJECT_ID", ""),
                "storageBucket": os.environ.get("FIREBASE_STORAGE_BUCKET", ""),
                "messagingSenderId": os.environ.get("FIREBASE_MESSAGING_SENDER_ID", ""),
                "appId": os.environ.get("FIREBASE_APP_ID", ""),
                "measurementId": os.environ.get("FIREBASE_MEASUREMENT_ID", "")
            }
        })

    # ── Report an Issue ───────────────────────────────────────────────────────
    @app.route("/api/issues", methods=["POST"])
    def report_issue():
        try:
            location      = request.form.get("location", "").strip()
            description   = request.form.get("description", "").strip()
            lat           = request.form.get("lat", "")
            lng           = request.form.get("lng", "")
            reporter_name = request.form.get("reporter_name", "Anonymous").strip()
            username      = request.form.get("username", "").strip()
            media_type    = request.form.get("media_type", "image")  # "image" or "video"

            if not location:
                return jsonify({"success": False, "error": "Location is required"}), 400

            # Handle image upload
            image_files = request.files.getlist("images")
            if not image_files and request.files.get("image"):
                image_files = [request.files.get("image")]

            images_b64 = []
            first_image_bytes = None
            for img in image_files:
                img_bytes = img.read()
                if img_bytes:
                    if first_image_bytes is None:
                        first_image_bytes = img_bytes
                    images_b64.append(base64.b64encode(img_bytes).decode("utf-8"))
            
            image_b64 = images_b64[0] if images_b64 else ""

            # Handle video upload
            video_file  = request.files.get("video")
            video_b64 = ""
            has_video = False
            video_frame_bytes = None

            if video_file:
                has_video = True
                video_bytes = video_file.read()
                if video_bytes:
                    video_b64 = base64.b64encode(video_bytes).decode("utf-8")
                    
                    # Extract first frame using OpenCV
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as temp_video:
                        temp_video.write(video_bytes)
                        temp_video_path = temp_video.name
                    
                    try:
                        cap = cv2.VideoCapture(temp_video_path)
                        ret, frame = cap.read()
                        if ret:
                            success, buffer = cv2.imencode('.jpg', frame)
                            if success:
                                video_frame_bytes = buffer.tobytes()
                                thumb_b64 = base64.b64encode(video_frame_bytes).decode("utf-8")
                                images_b64.append(thumb_b64)
                                if not image_b64:
                                    image_b64 = thumb_b64
                        cap.release()
                    finally:
                        if os.path.exists(temp_video_path):
                            os.remove(temp_video_path)

            ai_bytes = first_image_bytes or video_frame_bytes
            if ai_bytes:
                ai_result = analyze_image(ai_bytes, description)
            else:
                ai_result = {
                    "success": True,
                    "data": {
                        "category":        "Other",
                        "title":           description[:50] if description else "Community Issue",
                        "ai_description":  description or "Issue reported without media.",
                        "severity":        "Medium",
                        "severity_reason": "No media provided for severity assessment.",
                        "department":      "Public Works",
                        "tags":            ["community", "report"]
                    }
                }

            if not ai_result["success"]:
                return jsonify({"success": False, "error": ai_result.get("error", "AI analysis failed")}), 500

            ai_data = ai_result["data"]
            new_lat = float(lat) if lat else None
            new_lng = float(lng) if lng else None

            # Duplicate Detection
            if new_lat is not None and new_lng is not None:
                all_issues_res = get_all_issues()
                if all_issues_res["success"]:
                    nearby_issues = []
                    for existing_issue in all_issues_res["issues"]:
                        e_lat = existing_issue.get("lat")
                        e_lng = existing_issue.get("lng")
                        if e_lat is not None and e_lng is not None:
                            dist = haversine_distance(new_lat, new_lng, e_lat, e_lng)
                            if dist <= 100:
                                nearby_issues.append({
                                    "id": existing_issue["id"],
                                    "description": existing_issue.get("description", "") + " " + existing_issue.get("ai_description", ""),
                                    "category": existing_issue.get("category", "Other")
                                })
                    
                    if nearby_issues:
                        dup_check = check_duplicate(description + " " + ai_data.get("ai_description", ""), ai_data.get("category", "Other"), nearby_issues)
                        if dup_check.get("is_duplicate"):
                            return jsonify({
                                "success": False,
                                "error": "Duplicate issue detected within 100 meters.",
                                "is_duplicate": True,
                                "duplicate_of_id": dup_check.get("duplicate_of_id")
                            }), 409

            reporter_email = ""
            if username:
                user_res = get_user_profile(username)
                if user_res.get("success"):
                    reporter_email = user_res.get("user", {}).get("email", "")

            issue_doc = {
                "location":       location,
                "lat":            new_lat,
                "lng":            new_lng,
                "description":    description,
                "reporter_name":  reporter_name,
                "reporter_email": reporter_email,
                "username":       username,
                "image_b64":      image_b64,
                "images_b64":     images_b64,
                "video_b64":      video_b64,
                "has_video":      has_video,
                "media_type":     "video" if has_video else ("image" if image_b64 else "none"),
                "category":       ai_data.get("category",       "Other"),
                "title":          ai_data.get("title",          "Community Issue"),
                "ai_description": ai_data.get("ai_description", ""),
                "severity":       ai_data.get("severity",       "Medium"),
                "severity_reason":ai_data.get("severity_reason",""),
                "department":     ai_data.get("department",     "Public Works"),
                "tags":           ai_data.get("tags",           []),
            }

            db_result = create_issue(issue_doc)
            if not db_result["success"]:
                return jsonify({"success": False, "error": db_result.get("error")}), 500

            # ── Award gamification points ──────────────────────────────────────
            gamification = None
            if username:
                gamification = award_report_points(username, reporter_name)

            return jsonify({
                "success":       True,
                "message":       "Issue reported successfully",
                "issue_id":      db_result["id"],
                "ai_analysis":   ai_data,
                "quota_exceeded": ai_result.get("quota_exceeded", False),
                "has_video":     has_video,
                "gamification":  gamification,
            }), 201

        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    # ── Get All Issues ────────────────────────────────────────────────────────
    @app.route("/api/issues", methods=["GET"])
    def list_issues():
        result = get_all_issues()
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 500

    # ── Get Latest Issue (For Admin Polling) ──────────────────────────────────
    @app.route("/api/issues/latest", methods=["GET"])
    def latest_issue():
        result = get_latest_issue()
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 500

    # ── Get Single Issue ──────────────────────────────────────────────────────
    @app.route("/api/issues/<issue_id>", methods=["GET"])
    def get_issue(issue_id):
        result = get_issue_by_id(issue_id)
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 404

    # ── Update Issue Status ───────────────────────────────────────────────────
    @app.route("/api/issues/<issue_id>/status", methods=["PATCH"])
    def patch_status(issue_id):
        body   = request.get_json(silent=True) or {}
        admin_username = body.get("admin_username", "").strip()
        
        if not admin_username:
            return jsonify({"success": False, "error": "Unauthorized: Admin username required"}), 401

        user_profile_res = get_user_profile(admin_username)
        if not user_profile_res["success"]:
            return jsonify({"success": False, "error": "Unauthorized: User not found"}), 401
            
        user_data = user_profile_res.get("user", {})
        if not user_data.get("is_admin"):
            return jsonify({"success": False, "error": "Unauthorized: User is not an admin"}), 403

        status = body.get("status", "").strip()
        if not status:
            return jsonify({"success": False, "error": "Status field required"}), 400
        result = update_issue_status(issue_id, status)
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 400

    # ── Add Comment ───────────────────────────────────────────────────────────
    @app.route("/api/issues/<issue_id>/comments", methods=["POST"])
    def post_comment(issue_id):
        body = request.get_json(silent=True) or {}
        username = body.get("username", "").strip()
        display_name = body.get("display_name", "").strip()
        text = body.get("text", "").strip()

        if not username or not display_name:
            return jsonify({"success": False, "error": "Must be logged in to comment."}), 401
        
        result = add_comment(issue_id, username, display_name, text)
        if result["success"]:
            return jsonify(result), 201
        return jsonify(result), 400

    # ── Verify / Upvote Issue ─────────────────────────────────────────────────
    @app.route("/api/issues/<issue_id>/verify", methods=["POST"])
    def verify(issue_id):
        user_ip  = request.remote_addr or "unknown"
        body     = request.get_json(silent=True) or {}
        username = body.get("username", "").strip()

        result = verify_issue(issue_id, user_ip)
        if not result["success"]:
            return jsonify(result), 400

        # ── Award gamification points ──────────────────────────────────────
        gamification = None
        if username:
            display = body.get("display_name", "")
            gamification = award_verify_points(username, display)

        result["gamification"] = gamification
        return jsonify(result)

    # ── Dashboard Stats ───────────────────────────────────────────────────────
    @app.route("/api/dashboard", methods=["GET"])
    def dashboard():
        result = get_dashboard_stats()
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 500

    # ── Predictive Insights ───────────────────────────────────────────────────
    @app.route("/api/insights", methods=["GET"])
    def insights():
        issues_result = get_all_issues()
        if not issues_result["success"]:
            return jsonify(issues_result), 500
        result = generate_predictive_insights(issues_result["issues"])
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 500

    # ══════════════════════════════════════════════════════════════════════════
    # GAMIFICATION ENDPOINTS
    # ══════════════════════════════════════════════════════════════════════════

    # ── Setup / Get User ──────────────────────────────────────────────────────
    @app.route("/api/users/setup", methods=["POST"])
    def setup_user():
        """Create or retrieve user profile. Body: { username, display_name, is_admin }"""
        body         = request.get_json(silent=True) or {}
        username     = body.get("username", "").strip()
        display_name = body.get("display_name", "").strip()
        email        = body.get("email", "").strip()
        is_admin     = body.get("is_admin", False)
        if not username:
            return jsonify({"success": False, "error": "username required"}), 400
        result = get_or_create_user(username, display_name, is_admin, email)
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 500

    # ── Get User Profile ──────────────────────────────────────────────────────
    @app.route("/api/users/<username>", methods=["GET"])
    def user_profile(username):
        result = get_user_profile(username)
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 404

    # ── Leaderboard ───────────────────────────────────────────────────────────
    @app.route("/api/leaderboard", methods=["GET"])
    def leaderboard():
        limit  = min(int(request.args.get("limit", 10)), 50)
        result = get_leaderboard(limit)
        if result["success"]:
            return jsonify(result)
        return jsonify(result), 500

    # ── Badge & Level Constants ───────────────────────────────────────────────
    @app.route("/api/gamification/meta", methods=["GET"])
    def gamification_meta():
        return jsonify({
            "success": True,
            "badges":  list(BADGES.values()),
            "levels":  LEVELS,
            "points":  {"report": 10, "verify": 5},
        })
