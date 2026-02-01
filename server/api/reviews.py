"""reviews api routes"""
from flask import Blueprint, request, jsonify
from db import execute_query
from flask_jwt_extended import jwt_required, get_jwt

reviews_bp = Blueprint("reviews", __name__)

@reviews_bp.route("/reviews/<int:event_id>", methods=["GET"])
@jwt_required()
def get_event_reviews(event_id):
    try:
        rows = execute_query(
            """
            SELECT
                r.id,
                r.user_id,
                u.username,
                r.rating,
                r.comment,
                r.created_at
            FROM reviews r
            JOIN users u ON u.id = r.user_id
            WHERE r.event_id = %s
            ORDER BY r.created_at DESC
            """,
            (event_id,),
            fetch=True
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "reviews fetched successfully",
            "data": [
                {
                    "id": row[0],
                    "user_id": row[1],
                    "username": row[2],
                    "rating": row[3],
                    "comment": row[4],
                    "created_at": row[5].isoformat() if hasattr(row[5], "isoformat") else row[5],
                }
                for row in (rows or [])
            ]
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@reviews_bp.route("/reviews/<int:event_id>", methods=["POST"])
@jwt_required()
def add_event_review(event_id):
    claims = get_jwt()
    user_id = claims["id"]

    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400

    rating = data.get("rating")
    comment = data.get("comment")

    if rating is None:
        return jsonify({"error": "Missing field: rating"}), 400

    if rating < 1 or rating > 5:
        return jsonify({"error": "rating must be between 1 and 5"}), 400

    # Check user has at least one PAID order containing tickets for this event
    attended = execute_query(
        """
        SELECT 1
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        JOIN ticket_types tt ON tt.id = oi.ticket_type_id
        WHERE o.user_id = %s
          AND o.status = 'paid'
          AND tt.event_id = %s
        LIMIT 1
        """,
        (user_id, event_id),
        fetchone=True
    )

    if not attended:
        return jsonify({"error": "You can only review events you have attended"}), 403

    try:
        execute_query(
            """
            INSERT INTO reviews (user_id, event_id, rating, comment)
            VALUES (%s, %s, %s, %s)
            """,
            (user_id, event_id, rating, comment)
        )

        return jsonify({
            "code": 201,
            "status": "success",
            "message": "review added successfully"
        }), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@reviews_bp.route("/reviews/<int:review_id>", methods=["PATCH"])
@jwt_required()
def update_review(review_id):
    # Fetch review and owner
    review_row = execute_query(
        """
        SELECT id, user_id
        FROM reviews
        WHERE id = %s
        """,
        (review_id,),
        fetchone=True
    )

    if not review_row:
        return jsonify({"error": "review not found"}), 404

    review_user_id = review_row[1]

    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]

    # Only owner or admin can update
    if user_id != review_user_id and role != "admin":
        return jsonify({"error": "Can't be accessed"}), 403

    data = request.get_json()
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Invalid JSON body"}), 400

    update_fields = []
    update_values = []

    if "rating" in data:
        rating = data["rating"]
        if rating < 1 or rating > 5:
            return jsonify({"error": "rating must be between 1 and 5"}), 400

        update_fields.append("rating = %s")
        update_values.append(rating)

    if "comment" in data:
        update_fields.append("comment = %s")
        update_values.append(data["comment"])

    if not update_fields:
        return jsonify({"error": "No valid fields to update"}), 400

    update_values.append(review_id)

    try:
        execute_query(
            f"""
            UPDATE reviews
            SET {', '.join(update_fields)}
            WHERE id = %s
            """,
            tuple(update_values)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "review updated successfully"
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@reviews_bp.route("/reviews/<int:review_id>", methods=["DELETE"])
@jwt_required()
def delete_review(review_id):
    # Fetch review and owner
    review_row = execute_query(
        """
        SELECT id, user_id
        FROM reviews
        WHERE id = %s
        """,
        (review_id,),
        fetchone=True
    )

    if not review_row:
        return jsonify({"error": "review not found"}), 404

    review_user_id = review_row[1]

    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]

    # Only owner or admin can delete
    if user_id != review_user_id and role != "admin":
        return jsonify({"error": "Can't be accessed"}), 403

    try:
        execute_query(
            "DELETE FROM reviews WHERE id = %s",
            (review_id,)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "review deleted successfully"
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
