"""categories api routes"""
from flask import Blueprint, request, jsonify
from db import execute_query
from flask_jwt_extended import jwt_required
from auth_utils import admin_required

categories_bp = Blueprint("categories", __name__)

@categories_bp.route("/", methods=["GET"])
@jwt_required()
def get_categories():
    try:
        categories = execute_query(
            """
            SELECT id, name, description
            FROM categories
            ORDER BY id DESC
            """,
            fetch=True
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "categories fetched successfully",
            "data": [
                {
                    "id": row[0],
                    "name": row[1],
                    "description": row[2],
                }
                for row in (categories or [])
            ]
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@categories_bp.route("/", methods=["POST"])
@jwt_required()
@admin_required
def create_category():
    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400

    name = data.get("name")
    description = data.get("description")

    if not name:
        return jsonify({"error": "Missing field: name"}), 400

    try:
        execute_query(
            """
            INSERT INTO categories (name, description)
            VALUES (%s, %s)
            """,
            (name, description)
        )
        return jsonify({
            "code": 201,
            "status": "success",
            "message": "category created successfully"
        }), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@categories_bp.route("/<int:category_id>", methods=["PATCH"])
@jwt_required()
@admin_required
def update_category(category_id):
    category_exist = execute_query(
        """
        SELECT id, name, description
        FROM categories
        WHERE id = %s
        """,
        (category_id,),
        fetchone=True
    )

    if not category_exist:
        return jsonify({"error": "category not found."}), 404

    data = request.get_json()
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Invalid JSON body"}), 400

    update_fields = []
    update_values = []

    allowed_fields = {"name", "description"}

    for field in allowed_fields:
        if field in data:
            update_fields.append(f"{field} = %s")
            update_values.append(data[field])

    if not update_fields:
        return jsonify({"error": "No valid fields to update"}), 400

    update_values.append(category_id)

    try:
        execute_query(
            f"""
            UPDATE categories
            SET {', '.join(update_fields)}
            WHERE id = %s
            """,
            tuple(update_values)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "category updated successfully"
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@categories_bp.route("/<int:category_id>", methods=["DELETE"])
@jwt_required()
@admin_required
def delete_category(category_id):
    try:
        exist_category = execute_query(
            "SELECT * FROM categories WHERE id = %s",
            (category_id,),
            fetchone=True
        )
        if not exist_category:
            return jsonify({"error": "category not found"}), 404

        execute_query(
            "DELETE FROM categories WHERE id = %s",
            (category_id,)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "category deleted successfully"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
