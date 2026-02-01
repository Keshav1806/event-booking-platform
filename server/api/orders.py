"""orders api routes"""
from flask import Blueprint, request, jsonify
from db import execute_query
from flask_jwt_extended import jwt_required, get_jwt

orders_bp = Blueprint("orders", __name__)

@orders_bp.route("/", methods=["POST"])
@jwt_required()
def create_order():
    claims = get_jwt()
    user_id = claims["id"]

    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400

    items = data.get("items")  # [{ "ticket_type_id": 1, "quantity": 2 }, ...]
    if not isinstance(items, list) or len(items) == 0:
        return jsonify({"error": "Items must be a non-empty list"}), 400

    # Validate and prepare items
    order_items = []
    total_amount = 0

    try:
        for item in items:
            ticket_type_id = item.get("ticket_type_id")
            quantity = item.get("quantity")

            if not all ([ticket_type_id, quantity]):
                return jsonify({"error": "Each item must have ticket_type_id and quantity"}), 400

            if quantity <= 0:
                return jsonify({"error": "quantity must be greater than 0"}), 400

            # Check ticket type exists and availability
            tt_row = execute_query(
                """
                SELECT id, price, remaining_quantity
                FROM ticket_types
                WHERE id = %s
                """,
                (ticket_type_id,),
                fetchone=True
            )

            if not tt_row:
                return jsonify({"error": f"ticket_type_id {ticket_type_id} not found"}), 404

            price= tt_row[1]
            remaining_quantity = tt_row[2]

            if remaining_quantity < quantity:
                return jsonify({"error": f"Not enough tickets available for ticket_type_id {ticket_type_id}"}), 400

            unit_price = price
            line_total = unit_price * quantity
            total_amount += line_total

            order_items.append({
                "ticket_type_id": ticket_type_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": line_total,
            })

        # Insert into orders (status = 'paid' for now; you can change to 'pending' if you add payments)
        order_row = execute_query(
            """
            INSERT INTO orders (user_id, status, total_amount)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (user_id, "paid", total_amount),
            fetchone=True
        )
        order_id = order_row[0]

        # Insert order_items and update remaining_quantity
        for oi in order_items:
            execute_query(
                """
                INSERT INTO order_items (order_id, ticket_type_id, quantity, unit_price, line_total)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    order_id,
                    oi["ticket_type_id"],
                    oi["quantity"],
                    oi["unit_price"],
                    oi["line_total"],
                )
            )

            execute_query(
                """
                UPDATE ticket_types
                SET remaining_quantity = remaining_quantity - %s
                WHERE id = %s
                """,
                (oi["quantity"], oi["ticket_type_id"])
            )

        return jsonify({
            "code": 201,
            "status": "success",
            "message": "order created successfully",
            "data": {
                "order_id": order_id,
                "total_amount": total_amount,
            }
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@orders_bp.route("/", methods=["GET"])
@jwt_required()
def get_my_orders():
    claims = get_jwt()
    user_id = claims["id"]

    try:
        orders = execute_query(
            """
            SELECT id, status, total_amount, created_at, updated_at
            FROM orders
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (user_id,),
            fetch=True
        )

        if orders is None:
            return jsonify({"error": "You don't have any present or past orders"})
        
        # For each order, fetch its items
        orders_data = []
        for o in orders:
            order_id = o[0]
            items = execute_query(
                """
                SELECT
                    oi.id,
                    oi.ticket_type_id,
                    oi.quantity,
                    oi.unit_price,
                    oi.line_total
                FROM order_items oi
                WHERE oi.order_id = %s
                """,
                (order_id,),
                fetch=True
            )

            orders_data.append({
                "id": order_id,
                "status": o[1],
                "total_amount": o[2],
                "created_at": o[3].isoformat() if hasattr(o[3], "isoformat") else o[3],
                "updated_at": o[4].isoformat() if hasattr(o[4], "isoformat") else o[4],
                "items": [
                    {
                        "id": i[0],
                        "ticket_type_id": i[1],
                        "quantity": i[2],
                        "unit_price": i[3],
                        "line_total": i[4],
                    }
                    for i in (items or [])
                ]
            })

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "orders fetched successfully",
            "data": orders_data
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@orders_bp.route("/<int:order_id>", methods=["GET"])
@jwt_required()
def get_order(order_id):
    claims = get_jwt()
    user_id = claims["id"]

    order = execute_query(
        """
        SELECT id, user_id, status, total_amount, created_at, updated_at
        FROM orders
        WHERE id = %s
        """,
        (order_id,),
        fetchone=True
    )

    if not order:
        return jsonify({"error": "order not found"}), 404

    if order[1] != user_id:
        return jsonify({"error": "Can't be accessed"}), 403

    items = execute_query(
        """
        SELECT
            oi.id,
            oi.ticket_type_id,
            oi.quantity,
            oi.unit_price,
            oi.line_total
        FROM order_items oi
        WHERE oi.order_id = %s
        """,
        (order_id,),
        fetch=True
    )

    return jsonify({
        "code": 200,
        "status": "success",
        "message": "order fetched successfully",
        "data": {
            "id": order[0],
            "status": order[2],
            "total_amount": order[3],
            "created_at": order[4].isoformat() if hasattr(order[4], "isoformat") else order[4],
            "updated_at": order[5].isoformat() if hasattr(order[5], "isoformat") else order[5],
            "items": [
                {
                    "id": i[0],
                    "ticket_type_id": i[1],
                    "quantity": i[2],
                    "unit_price": i[3],
                    "line_total": i[4],
                }
                for i in (items or [])
            ]
        }
    }), 200

@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
@jwt_required()
def cancel_order(order_id):
    claims = get_jwt()
    user_id = claims["id"]

    order = execute_query(
        """
        SELECT id, user_id, status
        FROM orders
        WHERE id = %s
        """,
        (order_id,),
        fetchone=True
    )

    if not order:
        return jsonify({"error": "order not found"}), 404

    if order[1] != user_id:
        return jsonify({"error": "Can't be accessed"}), 403

    current_status = order[2]

    if current_status == "cancelled":
        return jsonify({"error": "order already cancelled"}), 400

    # (Optional rule) Only allow cancelling 'paid' or 'pending'
    # if current_status != "paid" or :
    #     return jsonify({"error": "order cannot be cancelled"}), 400

    try:
        # Restore ticket quantities
        items = execute_query(
            """
            SELECT ticket_type_id, quantity
            FROM order_items
            WHERE order_id = %s
            """,
            (order_id,),
            fetch=True
        )

        for i in (items or []):
            ticket_type_id, quantity = i[0], i[1]
            execute_query(
                """
                UPDATE ticket_types
                SET remaining_quantity = remaining_quantity + %s
                WHERE id = %s
                """,
                (quantity, ticket_type_id)
            )

        # Update order status
        execute_query(
            """
            UPDATE orders
            SET status = 'cancelled',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (order_id,)
        )

        return jsonify({
            "code": 200,
            "status": "success",
            "message": "order cancelled successfully"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
