# server/auth_utils.py
from datetime import timedelta
from functools import wraps
import bcrypt
from flask import jsonify
from flask_jwt_extended import create_access_token, set_access_cookies, get_jwt
import re

def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

def create_jwt_and_set_cookie(identity, additional_claims):
    access_token = create_access_token(identity=identity, additional_claims=additional_claims, fresh=True)

    response = jsonify({
        "code": 200,
        "status": "success",
        "message": "Login Successful",
        "user_id": int(identity),
        "additional_claims": additional_claims
    })

    set_access_cookies(response, access_token)
    return response

def is_valid_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if re.match(pattern, email):
        return True
    return False

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = get_jwt()
        if not claims:
            return jsonify({"error": "Authentication required"}), 401
        
        role = claims["role"]
        if role == "admin":
            return fn(*args, **kwargs)
        else:
            return jsonify({"message": "Only admins can perform this operation"}), 403
    return wrapper