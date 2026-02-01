"""favorites api routes"""
from flask import Blueprint, jsonify
from db import execute_query
from flask_jwt_extended import jwt_required, get_jwt

favorites_bp = Blueprint("favorites", __name__)

@favorites_bp.route("/favorites", methods=["GET"])
@jwt_required()
def get_my_favorites():
    claims = get_jwt()
    user_id = claims["id"]

    try:
        rows = execute_query(
            """
            SELECT
                f.event_id,
                e.title,
                e.description,
                e.start_time,
                e.end_time,
                e.venue_id,
                e.category_id,
                e.is_published
            FROM favourites f
            JOIN events e ON e.id = f.event_id
            WHERE f.user_id = %s
            ORDER BY f.created_at DESC
            """,
            (user_id,),
            fetch=True
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "favorites fetched successfully",
            "data": [
                {
                    "event_id": row[0],
                    "title": row[1],
                    "description": row[2],
                    "start_time": row[3].isoformat() if hasattr(row[3], "isoformat") else row[3],
                    "end_time": row[4].isoformat() if hasattr(row[4], "isoformat") else row[4],
                    "venue_id": row[5],
                    "category_id": row[6],
                    "is_published": row[7],
                }
                for row in (rows or [])
            ]
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@favorites_bp.route("/favorites/<int:event_id>", methods=["POST"])
@jwt_required()
def add_favorite(event_id):
    claims = get_jwt()
    user_id = claims["id"]

    # Optional: check event exists and is published
    event = execute_query(
        """
        SELECT id, is_published
        FROM events
        WHERE id = %s AND is_published = True
        """,
        (event_id,),
        fetchone=True
    )

    if not event:
        return jsonify({"error": "event not found"}), 404

    try:
        execute_query(
            """
            INSERT INTO favourites (user_id, event_id)
            VALUES (%s, %s)
            ON CONFLICT (user_id, event_id) DO NOTHING
            """,
            (user_id, event_id)
        )

        return jsonify({
            "code": 201,
            "status": "success",
            "message": "event added to favorites"
        }), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@favorites_bp.route("/favorites/<int:event_id>", methods=["DELETE"])
@jwt_required()
def remove_favorite(event_id):
    claims = get_jwt()
    user_id = claims["id"]

    event = execute_query(
        """
        SELECT id, is_published
        FROM events
        WHERE id = %s AND is_published = True
        """,
        (event_id,),
        fetchone=True
    )

    if not event:
        return jsonify({"error": "event not found"}), 404
    
    try:
        execute_query(
            """
            DELETE FROM favourites
            WHERE user_id = %s AND event_id = %s
            """,
            (user_id, event_id)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "event removed from favorites"
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
