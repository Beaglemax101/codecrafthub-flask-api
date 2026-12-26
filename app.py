import json
import os
import re
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

# Store course data in courses.json inside the same folder as app.py.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "courses.json")

ALLOWED_STATUSES = {"Not Started", "In Progress", "Completed"}
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def ensure_data_file() -> None:
    """Create courses.json with an empty list if it does not already exist."""
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2)


def load_courses() -> list[dict]:
    """Load courses from courses.json, creating the file if missing."""
    ensure_data_file()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("courses.json must contain a JSON array.")
        return data
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"Failed to read courses data: {exc}") from exc


def save_courses(courses: list[dict]) -> None:
    """Atomically write courses to courses.json to reduce corruption risk."""
    ensure_data_file()
    temp_file = f"{DATA_FILE}.tmp"
    try:
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(courses, f, indent=2)
        os.replace(temp_file, DATA_FILE)
    except OSError as exc:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except OSError:
                pass
        raise RuntimeError(f"Failed to save courses data: {exc}") from exc


def validate_date(value: object) -> bool:
    """Validate YYYY-MM-DD format and ensure it is a real calendar date."""
    if not isinstance(value, str) or not DATE_PATTERN.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def next_course_id(courses: list[dict]) -> int:
    """Return the next integer ID, starting at 1."""
    if not courses:
        return 1
    existing_ids = [c.get("id", 0) for c in courses if isinstance(c.get("id"), int)]
    return (max(existing_ids) + 1) if existing_ids else 1


def find_course_index(courses: list[dict], course_id: int) -> int:
    """Return the list index for course_id, or -1 if not found."""
    for idx, course in enumerate(courses):
        if course.get("id") == course_id:
            return idx
    return -1


@app.route("/api/courses", methods=["POST"])
def create_course():
    """Add a new course to courses.json."""
    if not request.is_json:
        return jsonify({"error": "Request body must be valid JSON."}), 400

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON payload must be an object."}), 400

    required_fields = ("name", "description", "target_date", "status")
    missing = [field for field in required_fields if not payload.get(field)]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    name = payload["name"]
    description = payload["description"]
    target_date = payload["target_date"]
    status = payload["status"]

    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Field 'name' must be a non-empty string."}), 400
    if not isinstance(description, str) or not description.strip():
        return jsonify({"error": "Field 'description' must be a non-empty string."}), 400
    if not validate_date(target_date):
        return jsonify({"error": "Field 'target_date' must be a valid date in YYYY-MM-DD format."}), 400
    if status not in ALLOWED_STATUSES:
        return jsonify({
            "error": f"Invalid status '{status}'. Allowed values: {', '.join(sorted(ALLOWED_STATUSES))}"
        }), 400

    try:
        courses = load_courses()
        new_course = {
            "id": next_course_id(courses),
            "name": name.strip(),
            "description": description.strip(),
            "target_date": target_date,
            "status": status,
            "created_at": utc_now_iso(),
        }
        courses.append(new_course)
        save_courses(courses)
        return jsonify(new_course), 201
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/courses", methods=["GET"])
def get_all_courses():
    """Return all stored courses."""
    try:
        courses = load_courses()
        return jsonify({"courses": courses, "count": len(courses)}), 200
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/courses/<int:course_id>", methods=["GET"])
def get_course(course_id: int):
    """Return a single course by ID."""
    try:
        courses = load_courses()
        idx = find_course_index(courses, course_id)
        if idx == -1:
            return jsonify({"error": f"Course with id {course_id} not found."}), 404
        return jsonify(courses[idx]), 200
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/courses/<int:course_id>", methods=["PUT"])
def update_course(course_id: int):
    """Update one or more fields of an existing course."""
    if not request.is_json:
        return jsonify({"error": "Request body must be valid JSON."}), 400

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not payload:
        return jsonify({"error": "JSON payload must be a non-empty object."}), 400

    # Prevent overwriting immutable fields.
    if "id" in payload or "created_at" in payload:
        return jsonify({"error": "Fields 'id' and 'created_at' cannot be modified."}), 400

    allowed_updates = {"name", "description", "target_date", "status"}
    unknown_fields = set(payload.keys()) - allowed_updates
    if unknown_fields:
        return jsonify({"error": f"Unknown fields: {', '.join(sorted(unknown_fields))}"}), 400

    if "name" in payload and (not isinstance(payload["name"], str) or not payload["name"].strip()):
        return jsonify({"error": "Field 'name' must be a non-empty string."}), 400
    if "description" in payload and (
        not isinstance(payload["description"], str) or not payload["description"].strip()
    ):
        return jsonify({"error": "Field 'description' must be a non-empty string."}), 400
    if "target_date" in payload and not validate_date(payload["target_date"]):
        return jsonify({"error": "Field 'target_date' must be a valid date in YYYY-MM-DD format."}), 400
    if "status" in payload and payload["status"] not in ALLOWED_STATUSES:
        return jsonify({
            "error": f"Invalid status '{payload['status']}'. Allowed values: {', '.join(sorted(ALLOWED_STATUSES))}"
        }), 400

    try:
        courses = load_courses()
        idx = find_course_index(courses, course_id)
        if idx == -1:
            return jsonify({"error": f"Course with id {course_id} not found."}), 404

        course = courses[idx]
        if "name" in payload:
            course["name"] = payload["name"].strip()
        if "description" in payload:
            course["description"] = payload["description"].strip()
        if "target_date" in payload:
            course["target_date"] = payload["target_date"]
        if "status" in payload:
            course["status"] = payload["status"]

        save_courses(courses)
        return jsonify(course), 200
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/courses/<int:course_id>", methods=["DELETE"])
def delete_course(course_id: int):
    """Delete a course by ID."""
    try:
        courses = load_courses()
        idx = find_course_index(courses, course_id)
        if idx == -1:
            return jsonify({"error": f"Course with id {course_id} not found."}), 404

        deleted = courses.pop(idx)
        save_courses(courses)
        return jsonify({"message": "Course deleted.", "course": deleted}), 200
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/courses/stats", methods=["GET"])
def get_course_stats():
    """Return total courses and counts grouped by status (optional challenge endpoint)."""
    try:
        courses = load_courses()
        counts = {"Not Started": 0, "In Progress": 0, "Completed": 0}
        for course in courses:
            status = course.get("status")
            if status in counts:
                counts[status] += 1
        return jsonify({"total_courses": len(courses), "by_status": counts}), 200
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    ensure_data_file()
    print("CodeCraftHub API is starting...")
    print(f"Data will be stored in: {DATA_FILE}")
    print("API will be available at: http://localhost:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
