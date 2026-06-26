import os
import base64
import json
import re
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
_client = genai.Client(api_key=GEMINI_API_KEY)
MODEL = "gemini-2.0-flash"


def analyze_image(image_bytes: bytes, description: str = "") -> dict:
    """
    Use Gemini Vision to analyze a community issue image.
    Returns categorization, severity, department, and description.
    """
    try:
        prompt = f"""You are an AI assistant for a community issue reporting platform called "Community Hero".
Analyze this image of a civic/community problem and provide a structured JSON response.

User's description (if any): "{description}"

Provide ONLY a valid JSON object with these exact fields:
{{
  "category": "<one of: Pothole, Flooding, Garbage, Streetlight, Graffiti, Damaged Infrastructure, Water Leak, Sewage, Tree Hazard, Road Damage, Public Safety, Other>",
  "title": "<short descriptive title, max 10 words>",
  "ai_description": "<detailed description of the issue visible in the image, 2-3 sentences>",
  "severity": "<one of: Low, Medium, High, Critical>",
  "severity_reason": "<one sentence explaining the severity rating>",
  "department": "<one of: Public Works, Roads & Transportation, Sanitation, Utilities, Parks & Recreation, Police, Fire Department, Environmental Services, Housing Authority>",
  "tags": ["<tag1>", "<tag2>", "<tag3>"]
}}

Be specific about what you see. If no image content is recognizable, use the user description as context."""

        image_part = types.Part.from_bytes(
            data=image_bytes,
            mime_type="image/jpeg"
        )

        response = _client.models.generate_content(
            model=MODEL,
            contents=[prompt, image_part]
        )
        raw_text = response.text.strip()

        # Extract JSON from markdown code blocks if present
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw_text)
        if json_match:
            raw_text = json_match.group(1).strip()

        result = json.loads(raw_text)

        # Validate and sanitize
        valid_categories = ["Pothole", "Flooding", "Garbage", "Streetlight", "Graffiti",
                            "Damaged Infrastructure", "Water Leak", "Sewage", "Tree Hazard",
                            "Road Damage", "Public Safety", "Other"]
        valid_severities = ["Low", "Medium", "High", "Critical"]
        valid_departments = ["Public Works", "Roads & Transportation", "Sanitation", "Utilities",
                             "Parks & Recreation", "Police", "Fire Department",
                             "Environmental Services", "Housing Authority"]

        if result.get("category") not in valid_categories:
            result["category"] = "Other"
        if result.get("severity") not in valid_severities:
            result["severity"] = "Medium"
        if result.get("department") not in valid_departments:
            result["department"] = "Public Works"

        return {"success": True, "data": result}

    except json.JSONDecodeError:
        return {
            "success": True,
            "data": {
                "category": "Other",
                "title": "Community Issue Reported",
                "ai_description": description or "An issue has been reported by a community member.",
                "severity": "Medium",
                "severity_reason": "Unable to automatically assess severity.",
                "department": "Public Works",
                "tags": ["community", "issue"]
            }
        }
    except Exception as e:
        error_str = str(e)
        if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
            # Graceful fallback on API limit reached
            return {
                "success": True,
                "quota_exceeded": True,
                "data": {
                    "category": "Other",
                    "title": description[:50] if description else "Community Issue (Quota Exceeded)",
                    "ai_description": description or "An issue has been reported. AI analysis is currently unavailable due to system limits.",
                    "severity": "Medium",
                    "severity_reason": "AI analysis temporarily unavailable; severity estimated as Medium.",
                    "department": "Public Works",
                    "tags": ["community", "pending-review"]
                }
            }
        return {"success": False, "error": error_str}


def generate_predictive_insights(issues: list) -> dict:
    """
    Analyze historical issue data and generate AI-powered insights.
    """
    try:
        if not issues:
            return {
                "success": True,
                "insights": {
                    "summary": "No issue data available for analysis yet. Start reporting issues to generate insights.",
                    "patterns": [],
                    "hotspots": [],
                    "recommendations": [],
                    "trend": "No data yet",
                    "most_critical_issue": "N/A",
                    "resolution_rate": "0%"
                }
            }

        # Summarize issue data for context
        categories = {}
        severities = {}
        statuses = {}
        for issue in issues:
            cat = issue.get("category", "Other")
            sev = issue.get("severity", "Medium")
            sta = issue.get("status", "Reported")
            categories[cat] = categories.get(cat, 0) + 1
            severities[sev] = severities.get(sev, 0) + 1
            statuses[sta] = statuses.get(sta, 0) + 1

        summary_data = {
            "total_issues": len(issues),
            "category_breakdown": categories,
            "severity_breakdown": severities,
            "status_breakdown": statuses,
        }

        prompt = f"""You are a civic data analyst for "Community Hero", a hyperlocal issue tracking platform.

Analyze this community issue data and provide actionable insights in JSON format:

Data: {json.dumps(summary_data, indent=2)}

Provide ONLY a valid JSON object:
{{
  "summary": "<2-3 sentence overall summary of the community's situation>",
  "patterns": [
    {{"pattern": "<observed pattern>", "impact": "<impact description>"}}
  ],
  "hotspots": ["<area or issue type that needs immediate attention>"],
  "recommendations": [
    {{"action": "<recommended action>", "priority": "<High/Medium/Low>", "department": "<responsible dept>"}}
  ],
  "trend": "<Improving/Worsening/Stable> with brief explanation",
  "most_critical_issue": "<category with most critical issues>",
  "resolution_rate": "<percentage of resolved issues as string>"
}}

Limit patterns to 3, hotspots to 3, recommendations to 4."""

        response = _client.models.generate_content(
            model=MODEL,
            contents=prompt
        )
        raw_text = response.text.strip()

        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw_text)
        if json_match:
            raw_text = json_match.group(1).strip()

        insights = json.loads(raw_text)

        # Compute resolution rate
        resolved = statuses.get("Resolved", 0)
        total = len(issues)
        if total > 0:
            insights["resolution_rate"] = f"{round((resolved/total)*100)}%"

        return {"success": True, "insights": insights}

    except json.JSONDecodeError:
        resolved = sum(1 for i in issues if i.get("status") == "Resolved")
        total = len(issues)
        return {
            "success": True,
            "insights": {
                "summary": f"Community has reported {total} issues with {resolved} resolved so far.",
                "patterns": [{"pattern": "Multiple issues reported", "impact": "Requires attention from authorities"}],
                "hotspots": ["Review map for concentrated issue areas"],
                "recommendations": [{"action": "Review high-severity issues first", "priority": "High", "department": "Public Works"}],
                "trend": "Stable – analysis in progress",
                "most_critical_issue": "Review dashboard for details",
                "resolution_rate": f"{round((resolved/total)*100)}%" if total > 0 else "0%"
            }
        }
    except Exception as e:
        error_str = str(e)
        if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
            resolved = sum(1 for i in issues if i.get("status") == "Resolved")
            total = len(issues)
            return {
                "success": True,
                "insights": {
                    "summary": f"Community has reported {total} issues with {resolved} resolved so far. (AI insights currently unavailable due to quota limits).",
                    "patterns": [{"pattern": "AI Unavailable", "impact": "Cannot analyze current patterns"}],
                    "hotspots": ["N/A"],
                    "recommendations": [{"action": "Review issues manually", "priority": "High", "department": "All"}],
                    "trend": "Stable",
                    "most_critical_issue": "Check dashboard",
                    "resolution_rate": f"{round((resolved/total)*100)}%" if total > 0 else "0%"
                }
            }
        return {"success": False, "error": error_str}


def check_duplicate(new_issue_text: str, new_category: str, existing_issues: list) -> dict:
    """
    Use Gemini to check if a new issue is a duplicate of any existing issues nearby.
    existing_issues should be a list of dicts: {"id": "...", "description": "...", "category": "..."}
    Returns {"is_duplicate": True/False, "duplicate_of_id": "..."}
    """
    try:
        if not existing_issues:
            return {"is_duplicate": False}

        issues_context = "\n".join([f"ID: {i['id']} | Category: {i['category']} | Description: {i['description']}" for i in existing_issues])
        
        prompt = f"""You are an AI assistant for a civic issue reporting app.
A user is submitting a new issue report. We found existing reports within a 100-meter radius.
Please analyze if the new report is describing the EXACT SAME real-world problem as any of the existing reports.

New Issue Category: {new_category}
New Issue Description: {new_issue_text}

Existing Nearby Issues:
{issues_context}

Return ONLY a valid JSON object in this exact format:
{{
  "is_duplicate": <true or false>,
  "duplicate_of_id": "<ID of the matching existing issue, or null if false>"
}}"""

        response = _client.models.generate_content(
            model=MODEL,
            contents=prompt
        )
        raw_text = response.text.strip()

        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw_text)
        if json_match:
            raw_text = json_match.group(1).strip()

        result = json.loads(raw_text)
        return {
            "is_duplicate": bool(result.get("is_duplicate")),
            "duplicate_of_id": result.get("duplicate_of_id")
        }

    except Exception as e:
        print(f"Duplicate check error: {e}")
        return {"is_duplicate": False}
