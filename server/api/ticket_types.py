"""ticket types api routes"""
from flask import Blueprint, request, jsonify
from db import execute_query
from flask_jwt_extended import jwt_required, get_jwt

ticket_types_bp = Blueprint("ticket_types", __name__)

@ticket_types_bp.route("/events/<int:event_id>", methods=["GET"])
@jwt_required()
def get_ticket_types_for_event(event_id):
    try:
        ticket_types = execute_query(
            """
            SELECT id, event_id, name, price, total_quantity,
                   remaining_quantity, sales_start, sales_end
            FROM ticket_types
            WHERE event_id = %s
            ORDER BY price ASC
            """,
            (event_id,),
            fetch=True
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "ticket types fetched successfully",
            "data": [
                {
                    "id": row[0],
                    "event_id": row[1],
                    "name": row[2],
                    "price": row[3],
                    "total_quantity": row[4],
                    "remaining_quantity": row[5],
                    "sales_start": row[6].isoformat() if hasattr(row[6], "isoformat") else row[6],
                    "sales_end": row[7].isoformat() if hasattr(row[7], "isoformat") else row[7],
                }
                for row in (ticket_types or [])
            ]
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@ticket_types_bp.route("/events/<int:event_id>", methods=["POST"])
@jwt_required()
def create_ticket_type(event_id):
    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]

    # Only organizer and admin can create ticket types
    if role == "user":
        return jsonify({"error": "Can't be accessed"}), 403

    # Check event exists and (if organizer) that it belongs to this organizer
    event_row = execute_query(
        """
        SELECT id, organizer_id
        FROM events
        WHERE id = %s
        """,
        (event_id,),
        fetchone=True
    )

    if not event_row:
        return jsonify({"error": "event not found"}), 404

    event_organizer_id = event_row[1]

    if role == "organizer" and event_organizer_id != user_id:
        return jsonify({"error": "Can't be accessed"}), 403

    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400

    name = data.get("name")
    price = data.get("price")
    total_quantity = data.get("total_quantity")
    remaining_quantity = data.get("remaining_quantity")
    sales_start = data.get("sales_start")
    sales_end = data.get("sales_end")

    # If you want remaining_quantity to default to total_quantity:
    if remaining_quantity is None:
        remaining_quantity = total_quantity

    if not all([name, price, total_quantity, remaining_quantity, sales_start, sales_end]):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        execute_query(
            """
            INSERT INTO ticket_types
                (event_id, name, price, total_quantity,
                 remaining_quantity, sales_start, sales_end)
            VALUES
                (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                event_id,
                name,
                price,
                total_quantity,
                remaining_quantity,
                sales_start,
                sales_end,
            )
        )

        return jsonify({
            "code": 201,
            "status": "success",
            "message": "ticket type created successfully"
        }), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@ticket_types_bp.route("/ticket-types/<int:ticket_type_id>", methods=["PATCH"])
@jwt_required()
def update_ticket_type(ticket_type_id):
    # Get ticket type + event + organizer
    ticket_type_row = execute_query(
        """
        SELECT tt.id, tt.event_id, e.organizer_id
        FROM ticket_types tt
        JOIN events e ON tt.event_id = e.id
        WHERE tt.id = %s
        """,
        (ticket_type_id,),
        fetchone=True
    )

    if not ticket_type_row:
        return jsonify({"error": "ticket type not found"}), 404

    event_organizer_id = ticket_type_row[2]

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

    allowed_fields = {
        "name",
        "price",
        "total_quantity",
        "remaining_quantity",
        "sales_start",
        "sales_end",
    }

    for field in allowed_fields:
        if field in data:
            update_fields.append(f"{field} = %s")
            update_values.append(data[field])

    if not update_fields:
        return jsonify({"error": "No valid fields to update"}), 400

    update_values.append(ticket_type_id)

    try:
        execute_query(
            f"""
            UPDATE ticket_types
            SET {', '.join(update_fields)}
            WHERE id = %s
            """,
            tuple(update_values)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "ticket type updated successfully"
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@ticket_types_bp.route("/ticket-types/<int:ticket_type_id>", methods=["DELETE"])
@jwt_required()
def delete_ticket_type(ticket_type_id):
    # Get ticket type + event + organizer
    ticket_type_row = execute_query(
        """
        SELECT tt.id, tt.event_id, e.organizer_id
        FROM ticket_types tt
        JOIN events e ON tt.event_id = e.id
        WHERE tt.id = %s
        """,
        (ticket_type_id,),
        fetchone=True
    )

    if not ticket_type_row:
        return jsonify({"error": "ticket type not found"}), 404

    event_organizer_id = ticket_type_row[2]

    claims = get_jwt()
    role = claims["role"]
    user_id = claims["id"]

    # user -> not allowed
    # organizer -> only if owns the event
    # admin -> allowed
    
    if role == "user":
        return jsonify({"error": "Can't be accessed"}), 403

    if role == "organizer" and event_organizer_id != user_id:
        return jsonify({"error": "Can't be accessed"}), 403

    try:
        execute_query(
            "DELETE FROM ticket_types WHERE id = %s",
            (ticket_type_id,)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "ticket type deleted successfully"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
