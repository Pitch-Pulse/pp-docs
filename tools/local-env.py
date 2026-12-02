#!/usr/bin/env python3
"""Populate missing local settings without copying the LLM key into other services."""

from pathlib import Path
import re
import secrets

ROOT = Path(__file__).resolve().parents[2]


def read(path):
    values = {}
    if path.exists():
        for line in path.read_text().splitlines():
            match = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if match:
                value = match[2]
                if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                    value = value[1:-1]
                values[match[1]] = value
    return values


def write_missing(relative, values):
    path = ROOT / relative
    existing = read(path)
    additions = {key: value for key, value in values.items() if not existing.get(key)}
    if additions:
        path.parent.mkdir(parents=True, exist_ok=True)
        original = path.read_text() if path.exists() else ""
        path.write_text(original.rstrip() + ("\n" if original else "") + "\n".join(
            f"{key}={value}" for key, value in additions.items()
        ) + "\n")
    path.chmod(0o600)
    print(f"{relative}: {len(additions)} missing/empty settings filled; nonempty values preserved")


def main():
    infra_path = ROOT / "pp-infra/hosts/local/.env"
    infra = read(infra_path)
    infra_defaults = {name: infra.get(name) or secrets.token_urlsafe(24) for name in (
        "POSTGRES_PASSWORD", "CORE_DB_PASSWORD", "OCR_DB_PASSWORD", "MQ_ADMIN_PASSWORD",
        "CORE_MQ_PASSWORD", "OCR_MQ_PASSWORD", "ANALYSIS_MQ_PASSWORD",
    )}
    infra_defaults |= {"COMPOSE_PROJECT_NAME": "pp-live-e2e", "S3_BUCKET": "pp-local", "CORS_ORIGINS": "http://127.0.0.1:5173"}
    write_missing("pp-infra/hosts/local/.env", infra_defaults)
    infra = read(infra_path)
    core = read(ROOT / "pp-core/.env")
    signing = core.get("PP_LIVE_SIGNING_KEY") or secrets.token_urlsafe(32)
    # Access tokens use a Core-only key; pp-stt receives only the socket ticket key above.
    access = core.get("PP_AUTH_TOKEN_SIGNING_KEY") or secrets.token_urlsafe(32)
    if access == signing:
        print("pp-core/.env: PP_AUTH_TOKEN_SIGNING_KEY must differ from PP_LIVE_SIGNING_KEY; set a new value")
    internal = core.get("PP_LIVE_INTERNAL_TOKEN") or secrets.token_urlsafe(32)
    stt = read(ROOT / "pp-stt/.env")
    tts = read(ROOT / "pp-tts/.env")
    stt_token = stt.get("PP_STT_API_TOKEN") or secrets.token_urlsafe(32)
    tts_token = tts.get("PP_TTS_API_TOKEN") or secrets.token_urlsafe(32)
    write_missing("pp-core/.env", {
        "SPRING_PROFILES_ACTIVE": "local", "PP_CORE_PORT": "18080", "PP_LIVE_ENABLED": "true",
        "PP_LIVE_DEVELOPMENT_LOGIN": "true", "PP_LIVE_SIGNING_KEY": signing, "PP_AUTH_TOKEN_SIGNING_KEY": access,
        # Local HTTP: the refresh/login cookies cannot be Secure. Google client ID/secret are entered by hand.
        "PP_AUTH_COOKIE_SECURE": "false",
        # Production keeps sign-up closed by default; locally a first Google sign-in creates the user.
        "PP_AUTH_SIGNUP_ENABLED": "true",
        "PP_AUTH_GOOGLE_REDIRECT_URI": "http://127.0.0.1:5173/api/v1/auth/login/oauth2/code/google",
        "PP_LIVE_INTERNAL_TOKEN": internal, "PP_LIVE_ALLOWED_ORIGIN": "http://127.0.0.1:5173",
        "PP_LIVE_STT_WS_URL": "ws://127.0.0.1:8001/ws/live",
        "PP_LIVE_TTS_BASE_URL": "http://127.0.0.1:8002", "PP_LIVE_TTS_TOKEN": tts_token,
        "PP_LIVE_DEFAULT_VOICE_ID": "persona_neutral", "PP_LLM_CHAT_MODEL": "openai",
        "SPRING_DATASOURCE_URL": "jdbc:postgresql://127.0.0.1:5433/pitchpulse",
        "SPRING_DATASOURCE_USERNAME": "core", "SPRING_DATASOURCE_PASSWORD": infra["CORE_DB_PASSWORD"],
        "SPRING_RABBITMQ_HOST": "127.0.0.1", "SPRING_RABBITMQ_PORT": "5673",
        "SPRING_RABBITMQ_VIRTUAL_HOST": "pp", "SPRING_RABBITMQ_USERNAME": "core",
        "SPRING_RABBITMQ_PASSWORD": infra["CORE_MQ_PASSWORD"],
        "PP_STORAGE_S3_BUCKET": "pp-local", "PP_STORAGE_S3_REGION": "ap-northeast-2",
        "PP_STORAGE_S3_ENDPOINT": "http://127.0.0.1:4566", "PP_STORAGE_S3_PATH_STYLE": "true",
        "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test",
    })
    write_missing("pp-stt/.env", {
        "PP_STT_PORT": "8001", "PP_STT_HOST": "127.0.0.1", "PP_STT_API_TOKEN": stt_token,
        "PP_STT_DEVICE": "cpu", "PP_STT_MODEL": "small", "PP_STT_LIVE_ENABLED": "true",
        "PP_STT_LIVE_SIGNING_KEY": signing, "PP_STT_LIVE_ORIGINS": '["http://127.0.0.1:5173"]',
        "PP_STT_LIVE_CORE_URL": "http://127.0.0.1:18080", "PP_STT_LIVE_CORE_TOKEN": internal,
    })
    write_missing("pp-tts/.env", {
        "PP_TTS_PORT": "8002", "PP_TTS_HOST": "127.0.0.1", "PP_TTS_API_TOKEN": tts_token,
        "PP_TTS_DEVICE": "cpu", "PP_TTS_QWEN3_BACKEND": "official",
        "PP_TTS_VOICES_DIR": str(ROOT / "pp-tts/voices/generated"),
    })
    write_missing("pp-ocr/.env", {
        "PP_OCR_ENVIRONMENT": "development", "PP_OCR_DEVICE": "cpu",
        "PP_OCR_API_TOKEN": secrets.token_urlsafe(32),
        "PP_OCR_DATABASE_URL": f'postgresql+psycopg://ocr:{infra["OCR_DB_PASSWORD"]}@127.0.0.1:5433/ocr',
        "PP_OCR_AMQP_URL": f'amqp://ocr:{infra["OCR_MQ_PASSWORD"]}@127.0.0.1:5673/pp',
        "PP_OCR_STORAGE_BACKEND": "s3", "PP_OCR_S3_BUCKET": "pp-local",
        "PP_OCR_S3_ENDPOINT_URL": "http://127.0.0.1:4566",
        "PP_OCR_AWS_REGION": "ap-northeast-2", "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test",
    })
    write_missing("pp-client/.env.local", {"VITE_API_BASE_URL": "/api/v1", "VITE_CORE_PROXY_TARGET": "http://127.0.0.1:18080", "VITE_LIVE_DEV_LOGIN_ENABLED": "true"})
    # Reuse already prepared local weights only; this tool never downloads models.
    tts_model = ROOT / "pp-tts/.cache/models/base"
    if tts_model.is_dir():
        write_missing("pp-tts/.env", {"PP_TTS_MODEL": str(tts_model), "PP_TTS_MODEL_LOCAL_FILES_ONLY": "true"})
    ocr_model = ROOT / "pp-playground/.cache/models"
    if (ocr_model / "paddlevl16").is_dir() and (ocr_model / "PP-DocLayoutV3_infer").is_dir():
        write_missing("pp-ocr/.env", {"PP_OCR_MODEL_DIR": str(ocr_model), "PP_OCR_ENABLED_ENGINES": '["vl"]'})


if __name__ == "__main__":
    main()
