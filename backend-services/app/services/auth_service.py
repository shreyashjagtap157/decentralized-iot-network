from datetime import datetime, timedelta
from typing import Optional
import jwt
from jwt import InvalidTokenError
from passlib.context import CryptContext
from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        return pwd_context.hash(password)

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None):
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
        return encoded_jwt

    def decode_token(self, token: str, credentials_exception) -> dict:
        """Decode a signed JWT and return its claims for typed authorization."""
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
            )
            if not isinstance(payload, dict) or payload.get("sub") is None:
                raise credentials_exception
            return payload
        except InvalidTokenError:
            raise credentials_exception

    def verify_token(self, token: str, credentials_exception):
        """Backward-compatible subject-only verification for device tokens."""
        payload = self.decode_token(token, credentials_exception)
        return payload["sub"]

auth_service = AuthService()
