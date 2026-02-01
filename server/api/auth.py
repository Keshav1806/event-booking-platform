"""auth api routes"""
from flask import Blueprint, request, jsonify, make_response
from db import execute_query
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt, unset_jwt_cookies
from auth_utils import hash_password, verify_password, create_jwt_and_set_cookie, is_valid_email

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400
    
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")
    profile_bio = data.get("profile_bio", "").strip()

    if not all([username, email, password, role]):
        return jsonify({"error": "Missing fields"}), 400
    
    if not is_valid_email(email):
        return jsonify({"error": "Invalid email format"}), 400
    
    result = execute_query(
        "SELECT email FROM users WHERE email = %s",
        (email,), fetchone= True
    )

    if result:
        return jsonify({"error": "User with this email already exists, try loging in"})
    
    hashed = hash_password(password)

    try:
        execute_query(
            "INSERT INTO users (username, email, password_hash, role, profile_bio) VALUES (%s, %s, %s, %s, %s)",
            (username, email, hashed, role, profile_bio)
        )
        return jsonify({"message": "User registered successfully"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    if not isinstance(data, dict) or data is None:
        return jsonify({"error": "Invalid JSON body"}), 400
    
    email = data.get("email")
    password = data.get("password")

    if not all([email, password]):
        return jsonify({"error": "Missing fields"}), 400
    
    result = execute_query(
        "SELECT id, username, email, password_hash, role FROM users WHERE email = %s AND is_active = TRUE",
        (email,), fetchone=True
    )

    if not result:
        return jsonify({"error": "Invalid email or password."}), 401
    
    user_id = result[0]
    identity = str(user_id)

    additional_claims = {
        "id": user_id,
        "username": result[1],
        "email": result[2],
        "role": result[4]
    }

    return create_jwt_and_set_cookie(identity, additional_claims)

@auth_bp.route("/profile", methods=["GET"])
@jwt_required()
def profile():
    claims = get_jwt()
    return jsonify({
        "code": 200,
        "status": "success",
        "message": "Profile fetched successfully",
        "data":{
            "id": claims["id"],
            "username": claims["username"],
            "email": claims["email"],
            "role": claims["role"]
        }
    })

@auth_bp.route("/logout", methods=["GET"])
@jwt_required()
def logout():
    response = jsonify({
        "code": 200, 
        "status": "success", 
        "message": "Logged out successfully"
    })

    unset_jwt_cookies(response)
    return response