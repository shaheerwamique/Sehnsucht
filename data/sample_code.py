"""Sample Python module for testing code ingestion."""


def authenticate_user(username: str, password: str) -> dict:
    """Authenticate a user with username and password.
    
    Args:
        username: User email or handle
        password: User password (should be hashed)
    
    Returns:
        dict with auth token or error
    """
    if not username or not password:
        return {"error": "Missing credentials", "status": 400}
    
    # Check database
    user = get_user_by_email(username)
    if not user or not verify_password(password, user["password_hash"]):
        return {"error": "Invalid credentials", "status": 401}
    
    token = generate_jwt_token(user["id"])
    return {"token": token, "user_id": user["id"], "status": 200}


def get_user_by_email(email: str) -> dict | None:
    """Retrieve user from database."""
    # Mock implementation
    return None


def verify_password(plaintext: str, hashed: str) -> bool:
    """Verify password against hash."""
    # Mock implementation
    return False


def generate_jwt_token(user_id: str) -> str:
    """Generate JWT token for user."""
    # Mock implementation
    return "token_" + user_id
