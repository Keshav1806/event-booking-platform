"""venues api routes"""
from flask import Blueprint, request, jsonify, make_response
from db import execute_query
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt, unset_jwt_cookies
from auth_utils import admin_required, verify_password

venues_bp = Blueprint("venues", __name__)

@venues_bp.route("/", methods=["GET"])
@jwt_required()
def get_venues():
    try:
        venues = execute_query(
            "SELECT id, name, address_line1, address_line2, city, state, country, postal_code FROM venues ORDER BY created_at DESC",
            fetch=True
        )
        return jsonify({
            "code": 200,
            "status": "success",
            "message": "Venues fetched successfully",
            "data": [
                {
                    "id": row[0],
                    "name": row[1],
                    "address_line1": row[2],
                    "address_line2": row[3],
                    "city": row[4],
                    "state": row[5],
                    "country": row[6],
                    "postal_code": row[7],
                } for row in venues
            ]
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@venues_bp.route("/<int:venue_id>", methods=["GET"])
@jwt_required()
def get_venue(venue_id):
    venue = execute_query(
        "SELECT id, name, address_line1, address_line2, city, state, country, postal_code FROM venues WHERE id = %s",
        (venue_id,), fetchone=True
    )

    if not venue:
        return jsonify({"error": "venue not found."}), 404

    return jsonify({
        "code": 200,
        "status": "success",
        "message": "venue fetched successfully",
        "data": {
            "id": venue[0],
            "name": venue[1],
            "address_line1": venue[2],
            "address_line2": venue[3],
            "city": venue[4],
            "state": venue[5],
            "country": venue[6],
            "postal_code": venue[7],
        }
    }), 200


@venues_bp.route("/", methods=["POST"])
@jwt_required()
def create_venue():
    claims = get_jwt()
    role = claims["role"]
    if role == "user":
        return jsonify({"error": "Can't be accessed"})
    
    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400
    
    name = data.get(name) 
    address_line1 = data.get(address_line1) 
    address_line2 = data.get(address_line2) 
    city = data.get(city) 
    state = data.get(state) 
    country = data.get(country)
    postal_code = data.get(postal_code)

    if not all([name, address_line1, city, state, country]):
        return jsonify({"error": "Missing fields"}), 400

    try:
        execute_query(
            "INSERT INTO venues (name, address_line1, address_line2, city, state, country, postal_code) VALUES (%s, %s)",
            (name, address_line1, address_line2, city, state, country, postal_code)
        )
        return jsonify({
            "code": 201,
            "status": "success",
            "message": "venue created successfully"
        }), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@venues_bp.route("/<int:venue_id>", methods=["PATCH"])
@jwt_required()
def update_venue(venue_id):
    venue_exist = execute_query(
        "SELECT id, name, address_line1, address_line2, city, state, country, postal_code FROM venues WHERE id = %s",
        (venue_id,), fetchone=True
    )

    if not venue_exist:
        return jsonify({"error": "venue not found."}), 404
    
    claims = get_jwt()
    role = claims["role"]
    id = claims["id"]

    organizer_venue_event_exist = execute_query(
        "SELECT * FROM events WHERE organizer_id = %d AND venue_id = %s",
        (id, venue_id), fetch=True
    )

    if role == "user" or (role == "organizer" and organizer_venue_event_exist is None):
        return jsonify({"error": "Can't be accessed"})
    
    data = request.get_json()

    if not data:
        return jsonify({"error": "Invalid JSON body"}), 400

    update_fields = []
    update_values = []

    allowed_fields = {"name", "address_line1", "address_line2", "city", "state", "country", "postal_code"}

    for field in allowed_fields:
        if field in data:
            update_fields.append(f"{field} = %s")
            update_values.append(data[field])

    if not update_fields:
        return jsonify({"error": "No valid fields to update"})

    update_values.append(venue_id)

    try:
        execute_query(
            f"UPDATE venues SET {', '.join(update_fields)}, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
            tuple(update_values)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "venue updated successfully"
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@venues_bp.route("/<int:venue_id>", methods=["DELETE"])
@jwt_required()
@admin_required
def delete_venue(venue_id):
    try:
        exist_venue = execute_query(
            "SELECT * FROM venues WHERE id = %s",
            (venue_id,), fetchone=True
        )
        if not exist_venue:
            return jsonify({"error": "venue not found"}), 404

        execute_query(
            "DELETE FROM venues WHERE id = %s",
            (venue_id,)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "venue deleted successfully"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500