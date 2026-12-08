import os, time, jwt
from werkzeug.security import generate_password_hash, check_password_hash
from src.database import get_connection

SECRET = os.environ.get("SIP_JWT_SECRET", "CHANGE-THIS-DEMO-SECRET-BEFORE-DEPLOYMENT")

def register_user(username, password):
    username = (username or "").strip()
    if len(username) < 3 or len(username) > 32:
        return False, "Username must be 3–32 characters."
    if not username.replace("_","").isalnum():
        return False, "Use letters, numbers and underscores only."
    try:
        with get_connection() as con:
            con.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",
                        (username, generate_password_hash(password)))
        return True, "Account created. You can now sign in."
    except Exception:
        return False, "That username is already registered."

def login_user(username, password):
    with get_connection() as con:
        row = con.execute("SELECT * FROM users WHERE username=?", ((username or "").strip(),)).fetchone()
    if row and check_password_hash(row["password_hash"], password or ""):
        return {"id": row["id"], "username": row["username"]}
    return None

def issue_token(user_id, username):
    now = int(time.time())
    return jwt.encode({"user_id": user_id, "username": username, "iat": now, "exp": now + 8*60*60},
                      SECRET, algorithm="HS256")

def verify_token(token):
    try:
        return jwt.decode(token, SECRET, algorithms=["HS256"])
    except (jwt.InvalidTokenError, TypeError):
        return None
