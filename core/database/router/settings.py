import os
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from dotenv import dotenv_values, set_key
from core.security.encryption import encrypt_api_key, decrypt_api_key

router = APIRouter(prefix="/api/settings", tags=["settings"])

# Keys managed via .env (encrypted at rest)
ENV_FILE = Path(".env")

# Keys that should be encrypted when saved
ENCRYPTED_KEYS = {"GEMINI_API_KEY", "CLAUDE_API_KEY", "OPENAI_API_KEY"}


class SettingInput(BaseModel):
    key: str
    value: str
    encrypt: bool = False


def _env_key(key: str) -> str:
    """Normalize to uppercase env key format."""
    return key.upper()


def _read_env() -> dict:
    return dotenv_values(ENV_FILE)


def _write_env(key: str, value: str):
    set_key(str(ENV_FILE), key, value)
    # Reload into os.environ so the running process picks it up
    os.environ[key] = value


@router.get("")
def get_all_settings():
    """Return all .env settings, decrypting known encrypted keys."""
    env = _read_env()
    result = []
    for key, value in env.items():
        if not value:
            continue
        is_encrypted = key in ENCRYPTED_KEYS
        if is_encrypted:
            try:
                value = decrypt_api_key(value)
            except Exception:
                value = "***decryption failed***"
        result.append({"key": key, "value": value, "is_encrypted": is_encrypted})
    return result


@router.get("/{key}")
def get_setting(key: str):
    """Get a single setting by key."""
    env_key = _env_key(key)
    env = _read_env()
    value = env.get(env_key)

    if value is None:
        raise HTTPException(status_code=404, detail="Setting not found")

    is_encrypted = env_key in ENCRYPTED_KEYS
    if is_encrypted and value:
        try:
            value = decrypt_api_key(value)
        except Exception:
            value = "***decryption failed***"

    return {"key": env_key, "value": value or "", "is_encrypted": is_encrypted}


@router.post("")
def save_setting(setting: SettingInput):
    """Save a setting to .env, encrypting if requested or if it's a known API key."""
    env_key = _env_key(setting.key)
    should_encrypt = setting.encrypt or env_key in ENCRYPTED_KEYS

    value = encrypt_api_key(setting.value) if should_encrypt else setting.value
    _write_env(env_key, value)

    return {"message": "Setting saved successfully", "key": env_key}


@router.delete("/{key}")
def delete_setting(key: str):
    """Clear a setting value in .env (sets it to empty)."""
    env_key = _env_key(key)
    _write_env(env_key, "")
    return {"message": "Setting cleared", "key": env_key}
