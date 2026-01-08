from datetime import datetime, timedelta
from typing import Optional
import hashlib
import bcrypt
from jose import JWTError, jwt
from app.config import settings


def _preprocess_password(password: str) -> bytes:
    """
    Preprocess password to handle bcrypt's 72-byte limit.
    Hash with SHA256 first to get a fixed 32-byte output, then hash with bcrypt.
    This maintains security while avoiding bcrypt's length limitation.
    """
    # Hash with SHA256 to get a fixed 32-byte output
    sha256_hash = hashlib.sha256(password.encode('utf-8')).digest()
    return sha256_hash


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify password. Supports both old format (direct bcrypt) and new format (SHA256 + bcrypt).
    """
    # Try new format first (SHA256 + bcrypt)
    preprocessed = _preprocess_password(plain_password)
    try:
        if bcrypt.checkpw(preprocessed, hashed_password.encode('utf-8')):
            return True
    except (ValueError, TypeError):
        pass
    
    # Fallback to old format (direct bcrypt) for backward compatibility
    # Only if password is 72 bytes or less
    password_bytes = plain_password.encode('utf-8')
    if len(password_bytes) <= 72:
        try:
            return bcrypt.checkpw(password_bytes, hashed_password.encode('utf-8'))
        except (ValueError, TypeError):
            pass
    
    return False


def get_password_hash(password: str) -> str:
    """
    Hash password using SHA256 preprocessing to handle bcrypt's 72-byte limit.
    """
    # Preprocess password: SHA256 produces 32 bytes, well under the 72-byte limit
    preprocessed = _preprocess_password(password)
    # Generate salt and hash
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(preprocessed, salt)
    return hashed.decode('utf-8')


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None

