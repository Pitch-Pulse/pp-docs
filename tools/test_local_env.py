import contextlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("local_env", Path(__file__).with_name("local-env.py"))
local_env = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local_env)


class LocalEnvTest(unittest.TestCase):
    def test_secrets_stay_scoped_and_configuration_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            local_env.ROOT = Path(temp)
            for folder in ["pp-tts/.cache/models/base", "pp-playground/.cache/models/paddlevl16", "pp-playground/.cache/models/PP-DocLayoutV3_infer"]:
                (local_env.ROOT / folder).mkdir(parents=True)
            core = local_env.ROOT / "pp-core/.env"
            core.parent.mkdir()
            core.write_text("OPENAI_API_KEY=private-test-value\nPP_LIVE_SIGNING_KEY=\n")
            ocr = local_env.ROOT / "pp-ocr/.env"
            ocr.parent.mkdir()
            ocr.write_text("HARBOR_PASSWORD=existing-private-value\n")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                local_env.main()
            snapshot = {p: p.read_bytes() for p in local_env.ROOT.rglob(".env*")}
            with contextlib.redirect_stdout(output):
                local_env.main()
            self.assertEqual(snapshot, {p: p.read_bytes() for p in local_env.ROOT.rglob(".env*")})
            self.assertEqual(local_env.read(local_env.ROOT / "pp-client/.env.local")["VITE_LIVE_DEV_LOGIN_ENABLED"], "true")
            self.assertEqual(local_env.read(local_env.ROOT / "pp-tts/.env")["PP_TTS_MODEL"], str(local_env.ROOT / "pp-tts/.cache/models/base"))
            self.assertEqual(local_env.read(local_env.ROOT / "pp-ocr/.env")["PP_OCR_ENABLED_ENGINES"], '["vl"]')
            values = local_env.read(core)
            self.assertEqual(values["OPENAI_API_KEY"], "private-test-value")
            self.assertGreaterEqual(len(values["PP_LIVE_SIGNING_KEY"]), 32)
            self.assertEqual(values["PP_LIVE_SIGNING_KEY"], local_env.read(local_env.ROOT / "pp-stt/.env")["PP_STT_LIVE_SIGNING_KEY"])
            self.assertGreaterEqual(len(values["PP_AUTH_TOKEN_SIGNING_KEY"]), 32)
            self.assertNotEqual(values["PP_AUTH_TOKEN_SIGNING_KEY"], values["PP_LIVE_SIGNING_KEY"])
            self.assertNotIn(values["PP_AUTH_TOKEN_SIGNING_KEY"], (local_env.ROOT / "pp-stt/.env").read_text())
            self.assertEqual(values["PP_AUTH_COOKIE_SECURE"], "false")
            self.assertEqual(values["PP_AUTH_GOOGLE_REDIRECT_URI"], "http://127.0.0.1:5173/api/v1/auth/login/oauth2/code/google")
            self.assertNotIn("PP_AUTH_GOOGLE_CLIENT_SECRET", values)
            self.assertEqual(local_env.read(ocr)["HARBOR_PASSWORD"], "existing-private-value")
            self.assertNotIn("private-test-value", output.getvalue())
            self.assertNotIn("existing-private-value", output.getvalue())
            for path in snapshot:
                if path != core:
                    self.assertNotIn("OPENAI_API_KEY", path.read_text())
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
