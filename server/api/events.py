"""events api routes"""
from flask import Blueprint, request, jsonify
from db import execute_query
from flask_jwt_extended import jwt_required, get_jwt

events_bp = Blueprint("events", __name__)

@events_bp.route("/", methods=["GET"])
@jwt_required()
def get_events():
    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]

    try:
        # Normal users -> only published events
        if role == "user":
            events = execute_query(
                """
                SELECT id, title, description, organizer_id, venue_id, category_id,
                       start_time, end_time, is_published
                FROM events
                WHERE is_published = TRUE
                ORDER BY start_time ASC
                """,
                fetch=True
            )
        else:
            # organizer / admin -> see all events
            events = execute_query(
                """
                SELECT id, title, description, organizer_id, venue_id, category_id,
                       start_time, end_time, is_published
                FROM events
                ORDER BY start_time ASC
                """,
                fetch=True
            )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "events fetched successfully",
            "data": [
                {
                    "id": row[0],
                    "title": row[1],
                    "description": row[2],
                    "organizer_id": row[3],
                    "venue_id": row[4],
                    "category_id": row[5],
                    "start_time": row[6],
                    "end_time": row[7],
                    "is_published": row[8],
                }
                for row in (events or [])
            ]
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@events_bp.route("/<int:event_id>", methods=["GET"])
@jwt_required()
def get_event(event_id):
    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]

    event = execute_query(
        """
        SELECT id, title, description, organizer_id, venue_id, category_id,
               start_time, end_time, is_published
        FROM events
        WHERE id = %s
        """,
        (event_id,),
        fetchone=True
    )

    if not event:
        return jsonify({"error": "event not found."}), 404

    evt_id = event[0]
    title = event[1]
    description = event[2]
    organizer_id = event[3]
    venue_id = event[4]
    category_id = event[5]
    start_time = event[6]
    end_time = event[7]
    is_published = event[8]

    # Visibility rules:
    # - user -> only published events
    # - organizer -> can see unpublished only if they own it
    # - admin -> can see everything

    if role == "user" and not is_published:
        return jsonify({"error": "event not available"}), 403

    if role == "organizer" and not is_published and organizer_id != user_id:
        return jsonify({"error": "event not available"}), 403

    return jsonify({
        "code": 200,
        "status": "success",
        "message": "event fetched successfully",
        "data": {
            "id": evt_id,
            "title": title,
            "description": description,
            "organizer_id": organizer_id,
            "venue_id": venue_id,
            "category_id": category_id,
            "start_time": start_time,
            "end_time": end_time,
            "is_published": is_published,
        }
    }), 200

@events_bp.route("/", methods=["POST"])
@jwt_required()
def create_event():
    claims = get_jwt()
    role = claims["role"]
    organizer_id = claims["id"]

    # Only organizer and admin can create events
    if role == "user":
        return jsonify({"error": "Can't be accessed"}), 403

    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400

    title = data.get("title")
    description = data.get("description")
    venue_id = data.get("venue_id")
    category_id = data.get("category_id")
    start_time = data.get("start_time")
    end_time = data.get("end_time")
    is_published = data.get("is_published", False)

    if not all([title, venue_id, category_id, start_time, end_time]):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        execute_query(
            """
            INSERT INTO events
                (title, description, organizer_id, venue_id, category_id,
                 start_time, end_time, is_published)
            VALUES
                (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (title, description, organizer_id, venue_id, category_id, start_time, end_time, is_published,)
        )

        return jsonify({
            "code": 201,
            "status": "success",
            "message": "event created successfully"
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@events_bp.route("/<int:event_id>", methods=["PATCH"])
@jwt_required()
def update_event(event_id):
    # Check event exists
    event_exist = execute_query(
        """
        SELECT id, organizer_id
        FROM events
        WHERE id = %s
        """,
        (event_id,),
        fetchone=True
    )

    if not event_exist:
        return jsonify({"error": "event not found."}), 404

    event_organizer_id = event_exist[1]

    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]

    # Access rules: user -> no, organizer -> only own event, admin -> all
    if role == "user":
        return jsonify({"error": "Can't be accessed"}), 403

    if role == "organizer" and event_organizer_id != user_id:
        return jsonify({"error": "Can't be accessed"}), 403

    data = request.get_json()
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Invalid JSON body"}), 400

    update_fields = []
    update_values = []

    allowed_fields = {"title", "description", "venue_id", "category_id", "start_time", "end_time", "is_published",}

    for field in allowed_fields:
        if field in data:
            update_fields.append(f"{field} = %s")
            update_values.append(data[field])

    if not update_fields:
        return jsonify({"error": "No valid fields to update"}), 400

    # Add event_id at the end for WHERE clause
    update_values.append(event_id)

    try:
        execute_query(
            f"""
            UPDATE events
            SET {', '.join(update_fields)}, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            tuple(update_values)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "event updated successfully"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@events_bp.route("/<int:event_id>", methods=["DELETE"])
@jwt_required()
def delete_event(event_id):
    event_exist = execute_query(
        """
        SELECT id, organizer_id
        FROM events
        WHERE id = %s
        """,
        (event_id,),
        fetchone=True
    )

    if not event_exist:
        return jsonify({"error": "event not found"}), 404

    event_organizer_id = event_exist[1]

    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]

    # user -> not allowed
    # organizer -> only own event
    # admin -> allowed

    if role == "user":
        return jsonify({"error": "Can't be accessed"}), 403

    if role == "organizer" and event_organizer_id != user_id:
        return jsonify({"error": "Can't be accessed"}), 403

    try:
        execute_query(
            "DELETE FROM events WHERE id = %s",
            (event_id,)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "event deleted successfully"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
