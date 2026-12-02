"""Local authentication: salted PBKDF2 hashes and signed, expiring JWTs."""
import hashlib, hmac, secrets, time, jwt
ITERATIONS = 600_000

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), ITERATIONS)
    return f'{ITERATIONS}${salt}${digest.hex()}'

def verify_password(password: str, stored: str) -> bool:
    try:
        rounds, salt, expected = stored.split('$')
        actual = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), int(rounds))
        return hmac.compare_digest(actual.hex(), expected)
    except (ValueError, TypeError): return False

def issue_token(user_id: int, secret: str) -> str:
    now = int(time.time())
    return jwt.encode({'sub': str(user_id), 'iat': now, 'exp': now + 3600, 'iss': 'studyflow'}, secret, algorithm='HS256')

def read_token(token: str, secret: str) -> int:
    claims = jwt.decode(token, secret, algorithms=['HS256'], issuer='studyflow', options={'require': ['sub','iat','exp','iss']})
    return int(claims['sub'])
