import json
import requests
from jose import jwt
from functools import lru_cache
from flask import request, jsonify

# ================================
# Cognito Configuration
# ================================
COGNITO_REGION = "ca-central-1"
USER_POOL_ID = "ca-central-1_H9fkp4KmK"
APP_CLIENT_ID = "s508un013b6mucmca3oepntt7"

JWKS_URL = f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{USER_POOL_ID}/.well-known/jwks.json"
ISSUER = f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{USER_POOL_ID}"


# ================================
# Fetch and cache JWKS keys
# ================================
@lru_cache(maxsize=1)
def get_jwks():
    response = requests.get(JWKS_URL)
    return response.json()


# ================================
# Main JWT Verification Function
# ================================
def verify_jwt(token):
    jwks = get_jwks()
    headers = jwt.get_unverified_header(token)

    kid = headers.get("kid")
    key = None

    for jwk in jwks["keys"]:
        if jwk["kid"] == kid:
            key = jwk
            break

    if key is None:
        raise Exception("Public key not found in JWKS")

    # Validate and decode token
    decoded_token = jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        audience=APP_CLIENT_ID,
        issuer=ISSUER
    )

    return decoded_token


# ================================
# Decorator for Flask Endpoints
# ================================
def require_jwt(role_required=None):
    def decorator(f):
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", None)

            if not auth_header or not auth_header.startswith("Bearer "):
                return jsonify({"error": "Authorization header missing"}), 401

            token = auth_header.split(" ")[1]

            try:
                claims = verify_jwt(token)
            except Exception as e:
                return jsonify({"error": "Invalid token", "details": str(e)}), 401

            # Extract core user info
            user_info = {
                "user_id": claims.get("sub"),
                "email": claims.get("email")
            }

            # Attach user info to Flask request context
            request.user_info = user_info

            return f(*args, **kwargs)

        wrapper.__name__ = f.__name__
        return wrapper

    return decorator

