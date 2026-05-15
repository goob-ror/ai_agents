import os
import base64
from pathlib import Path
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from dotenv import load_dotenv, set_key

load_dotenv()

SALT_FILE = Path(".salt")
ENV_FILE = Path(".env")

def _load_or_create_salt() -> bytes:
    """Load salt from .salt file, or generate and save a new one."""
    if SALT_FILE.exists():
        return base64.b64decode(SALT_FILE.read_text().strip())
    salt = os.urandom(32)
    SALT_FILE.write_text(base64.b64encode(salt).decode())
    print("Generated new .salt file. Keep it safe and never commit it.")
    return salt


def _load_or_create_secret() -> str:
    """Load ENCRYPTION_KEY from env, or generate and save to .env."""
    secret = os.getenv("ENCRYPTION_KEY")
    if not secret:
        secret = base64.urlsafe_b64encode(os.urandom(32)).decode()
        if ENV_FILE.exists():
            set_key(str(ENV_FILE), "ENCRYPTION_KEY", secret)
        os.environ["ENCRYPTION_KEY"] = secret
        print("Generated and saved new ENCRYPTION_KEY to .env")
    return secret


def get_cipher() -> Fernet:
    """Derive a Fernet cipher from ENCRYPTION_KEY + salt via PBKDF2."""
    secret = _load_or_create_secret()
    salt = _load_or_create_salt()

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=390_000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(secret.encode()))
    return Fernet(key)


def encrypt_api_key(api_key: str) -> str:
    return base64.b64encode(get_cipher().encrypt(api_key.encode())).decode()


def decrypt_api_key(encrypted_key: str) -> str:
    return get_cipher().decrypt(base64.b64decode(encrypted_key.encode())).decode()
