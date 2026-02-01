"""users api routes"""
from flask import Blueprint, request, jsonify, make_response
from db import execute_query
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt, unset_jwt_cookies
from auth_utils import admin_required, verify_password

users_bp = Blueprint("users", __name__)

@users_bp.route("/update-profile", methods=["PATCH"])
@jwt_required
def update_profile():
    claims = get_jwt()
    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400
    
    id = claims["id"]

    update_fields = []
    update_values = []

    allowed_fields = {"username", "email"}

    for field in allowed_fields:
        if field in data:
            update_fields.append(f"{field} = %s")
            update_values.append(data[field])

    if not update_fields:
        return jsonify({"error": "No valid fields to update"})
    
    update_fields.append("updated_at = CURRENT_TIMESTAMP")

    update_query = f"""
        UPDATE users
        SET {", ".join(update_fields)}
        WHERE id = %s
    """
    update_values.append(id)

    execute_query(update_query, tuple(update_values))
    return jsonify({"message": "User updated successfully"}), 200

@users_bp.route("/update-password", methods=["PATCH"])
@jwt_required
def update_password():
    claims = get_jwt()
    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400
    
    id = claims["id"]
    old_password = data.get("old_password")
    new_password = data.get("new_password")

    if not all([old_password, new_password]):
        return jsonify({"error": "Missing fields"}), 400

    password_hash = execute_query("SELECT password_hash FROM users WHERE id = %s", (id,), fetchone=True)

    if not verify_password(old_password, password_hash):
        return jsonify({"error": "Wrong credentials"})

    update_query = """
        UPDATE users
        SET password_hash = %s, updated_at = CURRENT_TIMESTAMP
        WHERE id = %s;
    """

    execute_query(update_query, (new_password, id))
    return jsonify({"message": "Password updated successfully"}), 200

@users_bp.route("/get-organizer-info/<int:id>", methods=["GET"])
@jwt_required
def get_organizer_info(id):
    # 1) Make sure the user exists and is an organizer
    user_row = execute_query(
        """
        SELECT id, username, role, profile_bio
        FROM users
        WHERE id = %s
        """,
        (id,),
        fetchone=True
    )

    if not user_row:
        return jsonify({"error": "User not found"}), 404

    user_id = user_row[0]
    username = user_row[1]
    role = user_row[2]
    profile_bio = user_row[3]

    if role != "organizer":
        return jsonify({"error": "Only organizer info is available publicly"}), 400

    # 2) Organizer summary: total events, avg rating, total reviews
    summary_row = execute_query(
        """
        SELECT
            COUNT(e.id) AS total_events,
            AVG(r.rating) AS avg_rating,
            COUNT(r.id) AS total_reviews
        FROM users u
        LEFT JOIN events e ON e.organizer_id = u.id
        LEFT JOIN reviews r ON r.event_id = e.id
        WHERE u.id = %s
        GROUP BY u.id
        """,
        (id,),
        fetchone=True
    )

    # Defaults if no events/reviews yet
    total_events = 0
    avg_rating = None
    total_reviews = 0

    if summary_row:
        total_events = summary_row[0]
        avg_rating = summary_row[1]
        total_reviews = summary_row[2]

    # 3) Upcoming events (title + date)
    upcoming_events_rows = execute_query(
        """
        SELECT
            e.title,
            e.start_time
        FROM events e
        WHERE e.organizer_id = %s
          AND e.start_time > NOW()
          AND e.is_published = TRUE
        ORDER BY e.start_time ASC
        """,
        (id,),
        fetch=True
    )

    upcoming_events = [
        {
            "title": row[0],
            "start_time": row[1]
        }
        for row in (upcoming_events_rows or [])
    ]

    # 4) Final response
    return jsonify({
        "organizer": {
            "id": user_id,
            "username": username,
            "role": role,
            "profile_bio": profile_bio,
            "total_events": total_events,
            "avg_rating": float(avg_rating) if avg_rating is not None else None,
            "total_reviews": total_reviews
        },
        "upcoming_events": upcoming_events
    }), 200

@users_bp.route("get-users", methods=["GET"])    
@jwt_required
@admin_required
def get_users():
    query = """
        SELECT
        u.id,
        u.username,
        u.email,
        u.role,
        u.profile_bio,
        u.created_at,
        u.updated_at,
        COUNT(DISTINCT o.id) AS total_orders,
        COALESCE(SUM(oi.quantity), 0) AS total_tickets_purchased,
        COUNT(DISTINCT r.id) AS total_reviews_written,
        COUNT(DISTINCT f.event_id) AS total_favorites
        FROM users u
        LEFT JOIN orders o ON o.user_id = u.id
        LEFT JOIN order_items oi ON oi.order_id = o.id
        LEFT JOIN reviews r ON r.user_id = u.id
        LEFT JOIN favourites f ON f.user_id = u.id
        ORDER BY u.id
        GROUP BY u.id;
    """

    data = execute_query(query, fetch=True)

    user_data = [
        {
            "id": row[0],
            "username": row[1],
            "email": row[2],
            "role": row[3],
            "profile_bio": row[4],
            "created_at": row[5],
            "updated_at": row[6],
            "total_orders": row[7],
            "total_tickets_purchased": row[8],
            "total_reviews_written": row[9],
            "total_favorites": row[10],
        }
        for row in data or []
    ]

    return jsonify(
        {
            "code": 200,
            "status": "success",
            "message": "Users fetched successfully",
            "data": user_data,
        }
    )

@users_bp.route("get-user/<int:id>", methods=["GET"])    
@jwt_required
def get_user(id):
    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]
    
    user_row = execute_query(
        """
        SELECT id, username, role, profile_bio
        FROM users
        WHERE id = %s
        """,
        (id,),
        fetchone=True
    )
    if not user_row:
        return jsonify({"error": "User not found"}), 404

    if role != "admin" and user_id != id:
        return jsonify({"error": "Can't be accessed"})
    
    query = """
        SELECT
        u.id,
        u.username,
        u.email,
        u.role,
        u.profile_bio,
        u.created_at,
        u.updated_at,
        COUNT(DISTINCT o.id) AS total_orders,
        COALESCE(SUM(oi.quantity), 0) AS total_tickets_purchased,
        COUNT(DISTINCT r.id) AS total_reviews_written,
        COUNT(DISTINCT f.event_id) AS total_favorites
        FROM users u
        LEFT JOIN orders o ON o.user_id = u.id
        LEFT JOIN order_items oi ON oi.order_id = o.id
        LEFT JOIN reviews r ON r.user_id = u.id
        LEFT JOIN favourites f ON f.user_id = u.id
        WHERE id = %s
        ORDER BY u.id
        GROUP BY u.id;
    """

    data = execute_query(query, fetchone=True)

    user_data = {
        "id": data[0],
        "username": data[1],
        "email": data[2],
        "role": data[3],
        "profile_bio": data[4],
        "created_at": data[5],
        "updated_at": data[6],
        "total_orders": data[7],
        "total_tickets_purchased": data[8],
        "total_reviews_written": data[9],
        "total_favorites": data[10],
    }
    

    return jsonify(
        {
            "code": 200,
            "status": "success",
            "message": "Users fetched successfully",
            "data": user_data,
        }
    )

@users_bp.route("delete-user/<int:id>", methods=["DELETE"])    
@jwt_required
@admin_required
def delete_user(id):
    user_row = execute_query(
        """
        SELECT id, username, role, profile_bio
        FROM users
        WHERE id = %s
        """,
        (id,),
        fetchone=True
    )
    if not user_row:
        return jsonify({"error": "User not found"}), 404
    
    execute_query(
        """
        UPDATE users
        SET is_active = false
        WHERE id = %s;
        """, (id,),
    )

    return jsonify(message="User deleted successfully"), 200