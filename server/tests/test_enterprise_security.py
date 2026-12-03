"""Enterprise SaaS & full-surface security regression tests."""
from __future__ import annotations

import base64
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient  # noqa: E402
from server import config, database, security  # noqa: E402
from server.main import create_app  # noqa: E402


def _make_png_bytes(trailing_payload: bytes = b"") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color=(22, 93, 255)).save(buf, format="PNG")
    return buf.getvalue() + trailing_payload


class EnterpriseSecurityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory(prefix="planet_ent_sec_")
        root = Path(cls._tmp.name)
        cls._orig_paths = (
            config.DATA_DIR,
            config.BACKUP_DIR,
            config.UPLOAD_DIR,
            config.DB_PATH,
            database.get_db_path(),
        )
        config.DATA_DIR = root / "data"
        config.BACKUP_DIR = config.DATA_DIR / "backups"
        config.UPLOAD_DIR = root / "uploads"
        config.DB_PATH = config.DATA_DIR / "ent_planet.db"
        database.set_db_path(config.DB_PATH)
        security.rate_limiter.reset()

        cls.app = create_app()
        cls.client_cm = TestClient(cls.app)
        cls.client = cls.client_cm.__enter__()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client_cm.__exit__(None, None, None)
        (
            config.DATA_DIR,
            config.BACKUP_DIR,
            config.UPLOAD_DIR,
            config.DB_PATH,
            orig_active_db,
        ) = cls._orig_paths
        database.set_db_path(orig_active_db)
        security.rate_limiter.reset()
        cls._tmp.cleanup()

    def setUp(self) -> None:
        security.rate_limiter.reset()

    def _headers(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def _login(self, username: str, password: str) -> dict:
        resp = self.client.post("/api/v1/auth/login", json={"username": username, "password": password})
        self.assertEqual(resp.status_code, 200, resp.text)
        return resp.json()

    def test_01_security_headers_cors_csp_and_request_id(self) -> None:
        r_admin = self.client.get("/admin")
        self.assertEqual(r_admin.status_code, 200)
        self.assertEqual(r_admin.headers.get("x-frame-options"), "DENY")
        self.assertEqual(r_admin.headers.get("x-content-type-options"), "nosniff")
        self.assertIn("script-src 'self'", r_admin.headers.get("content-security-policy", ""))
        self.assertEqual(r_admin.headers.get("cache-control"), "no-store")

        # CORS allowlist accepts local preview origin and rejects untrusted origin
        ok_cors = self.client.options(
            "/api/v1/health",
            headers={"Origin": "http://127.0.0.1:8792", "Access-Control-Request-Method": "GET"},
        )
        self.assertEqual(ok_cors.headers.get("access-control-allow-origin"), "http://127.0.0.1:8792")

        bad_cors = self.client.options(
            "/api/v1/health",
            headers={"Origin": "https://evil.attacker.invalid", "Access-Control-Request-Method": "GET"},
        )
        self.assertIsNone(bad_cors.headers.get("access-control-allow-origin"))

        # Request-ID injection is sanitized
        r_id = self.client.get("/api/v1/health", headers={"X-Request-ID": "bad id; evil=1"})
        self.assertNotIn(" ", r_id.headers.get("x-request-id", ""))
        self.assertNotIn(";", r_id.headers.get("x-request-id", ""))

        # Sensitive endpoints force no-store
        admin_tok = self._login("admin", "admin123456")["accessToken"]
        r_dash = self.client.get("/api/v1/admin/dashboard", headers=self._headers(admin_tok))
        self.assertEqual(r_dash.status_code, 200)
        self.assertIn("no-store", r_dash.headers.get("cache-control", ""))

    def test_02_live_security_audit_all_endpoints_and_ports(self) -> None:
        admin_tok = self._login("admin", "admin123456")["accessToken"]
        r = self.client.get("/api/v1/admin/security/audit", headers=self._headers(admin_tok))
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        summary = data["summary"]
        self.assertEqual(summary["failedEndpoints"], 0, f"Failed endpoints: {[e for e in data['endpoints'] if e['status'] != 'pass']}")
        self.assertEqual(summary["controlsFail"], 0)
        self.assertGreaterEqual(summary["adminRbacEndpoints"], 35)
        port_nums = {p["port"] for p in data["ports"]}
        self.assertTrue({8000, 8792, 8791}.issubset(port_nums))

    def test_03_fine_grained_rbac_and_custom_roles(self) -> None:
        admin_tok = self._login("admin", "admin123456")["accessToken"]
        auditor_tok = self._login("auditor", "Audit@2026")["accessToken"]
        ops_tok = self._login("ops", "Ops@2026")["accessToken"]

        # Content auditor can list works & certifications, but cannot touch ops/settings/security/rbac
        self.assertEqual(self.client.get("/api/v1/admin/works", headers=self._headers(auditor_tok)).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/certifications", headers=self._headers(auditor_tok)).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/ops/overview", headers=self._headers(auditor_tok)).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/settings", headers=self._headers(auditor_tok)).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/security/ip-rules", headers=self._headers(auditor_tok)).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/rbac/roles", headers=self._headers(auditor_tok)).status_code, 403)

        # Ops engineer can view ops & security audit, but cannot approve works or edit RBAC
        self.assertEqual(self.client.get("/api/v1/admin/ops/overview", headers=self._headers(ops_tok)).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/security/audit", headers=self._headers(ops_tok)).status_code, 200)
        self.assertEqual(
            self.client.post("/api/v1/admin/works/batch", json={"ids": ["x"], "action": "approve"}, headers=self._headers(ops_tok)).status_code,
            403,
        )
        self.assertEqual(self.client.get("/api/v1/admin/rbac/roles", headers=self._headers(ops_tok)).status_code, 403)

        # Super admin creates, updates, and deletes a custom role; system role cannot be deleted
        create_r = self.client.post(
            "/api/v1/admin/rbac/roles",
            json={"code": "qa_observer", "name": "质检观察员", "description": "仅查看看板与审计", "permissions": ["dashboard:view", "audit:view"]},
            headers=self._headers(admin_tok),
        )
        self.assertEqual(create_r.status_code, 201, create_r.text)
        patch_r = self.client.patch(
            "/api/v1/admin/rbac/roles/qa_observer",
            json={"code": "qa_observer", "name": "质检观察员V2", "description": "更新权限", "permissions": ["dashboard:view", "analytics:view", "audit:view"]},
            headers=self._headers(admin_tok),
        )
        self.assertEqual(patch_r.status_code, 200, patch_r.text)
        del_sys = self.client.delete("/api/v1/admin/rbac/roles/super_admin", headers=self._headers(admin_tok))
        self.assertEqual(del_sys.status_code, 400)
        del_custom = self.client.delete("/api/v1/admin/rbac/roles/qa_observer", headers=self._headers(admin_tok))
        self.assertEqual(del_custom.status_code, 200)

    def test_04_brute_force_lockout_and_admin_unlock(self) -> None:
        reg = self.client.post(
            "/api/v1/auth/register",
            json={"username": "lock_victim", "password": "SafePass@123", "name": "锁测试", "school": "信息工程学院"},
        )
        self.assertEqual(reg.status_code, 201, reg.text)

        for _ in range(5):
            bad = self.client.post("/api/v1/auth/login", json={"username": "lock_victim", "password": "wrong_password"})
            self.assertEqual(bad.status_code, 401)

        # 6th attempt is locked out even with the right password
        locked = self.client.post("/api/v1/auth/login", json={"username": "lock_victim", "password": "SafePass@123"})
        self.assertEqual(locked.status_code, 429, locked.text)

        # Admin unlocks the account
        admin_tok = self._login("admin", "admin123456")["accessToken"]
        unlock = self.client.post(
            "/api/v1/admin/security/unlock-login",
            json={"username": "lock_victim", "clientIp": ""},
            headers=self._headers(admin_tok),
        )
        self.assertEqual(unlock.status_code, 200, unlock.text)
        self.assertGreaterEqual(unlock.json()["cleared"], 5)

        # Login succeeds again
        ok = self.client.post("/api/v1/auth/login", json={"username": "lock_victim", "password": "SafePass@123"})
        self.assertEqual(ok.status_code, 200, ok.text)

    def test_05_jwt_hardening_and_single_session_revocation(self) -> None:
        # alg:none token rejected
        h = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        p = base64.urlsafe_b64encode(json.dumps({"sub": "u-admin", "role": "admin", "tv": 1, "exp": 9999999999}).encode()).rstrip(b"=").decode()
        forged = f"{h}.{p}."
        self.assertEqual(self.client.get("/api/v1/admin/dashboard", headers=self._headers(forged)).status_code, 401)

        # Two parallel sessions for same user -> revoking one keeps the other alive
        s1 = self._login("lock_victim", "SafePass@123")["accessToken"]
        s2 = self._login("lock_victim", "SafePass@123")["accessToken"]
        jti1 = security.decode_access_token(s1)["jti"]

        admin_tok = self._login("admin", "admin123456")["accessToken"]
        rev = self.client.delete(f"/api/v1/admin/security/sessions/{jti1}", headers=self._headers(admin_tok))
        self.assertEqual(rev.status_code, 200, rev.text)

        self.assertEqual(self.client.get("/api/v1/me", headers=self._headers(s1)).status_code, 401)
        self.assertEqual(self.client.get("/api/v1/me", headers=self._headers(s2)).status_code, 200)

    def test_06_ssrf_xss_url_guard_unpublished_work_and_mentor_guard(self) -> None:
        admin_tok = self._login("admin", "admin123456")["accessToken"]
        reg = self.client.post(
            "/api/v1/auth/register",
            json={"username": "creator_sec", "password": "SafePass@123", "name": "安创", "school": "信息工程学院"},
        )
        self.assertEqual(reg.status_code, 201, reg.text)
        u_tok = reg.json()["accessToken"]
        u_id = reg.json()["user"]["id"]

        # Approve student cert via admin user patch
        self.assertEqual(
            self.client.patch(f"/api/v1/admin/users/{u_id}", json={"studentVerified": True}, headers=self._headers(admin_tok)).status_code,
            200,
        )

        # Student blocked from mentor candidates workspace
        self.assertEqual(self.client.get("/api/v1/mentors/candidates", headers=self._headers(u_tok)).status_code, 403)

        # Reject SSRF / XSS URLs
        for bad_url in (
            "javascript:alert(1)",
            "http://127.0.0.1:8000/api/v1/health",
            "https://192.168.1.10/internal",
            "https://user:pass@example.edu.cn/app",
        ):
            bad_res = self.client.post(
                "/api/v1/works",
                json={
                    "title": "安全测试作品",
                    "shortDesc": "测试非法入口拦截",
                    "description": "完整介绍文案",
                    "college": "信息工程学院",
                    "workType": "智能体",
                    "delivery": "web",
                    "entryUrl": bad_url,
                },
                headers=self._headers(u_tok),
            )
            self.assertEqual(bad_res.status_code, 422, f"URL {bad_url} should be rejected, got {bad_res.status_code}")

        # Submit valid work (enters pending); formula title tests CSV escaping later
        ok_work = self.client.post(
            "/api/v1/works",
            json={
                "title": "=HYPERLINK(\"http://evil\",\"表格公式\")",
                "shortDesc": "验证未发布隔离与公式转义",
                "description": "正常作品描述",
                "college": "信息工程学院",
                "workType": "网页",
                "delivery": "web",
                "entryUrl": "https://campus.example.edu.cn/work-demo",
            },
            headers=self._headers(u_tok),
        )
        self.assertEqual(ok_work.status_code, 201, ok_work.text)
        wid = ok_work.json()["work"]["id"]
        self.assertEqual(ok_work.json()["work"]["status"], "pending")

        # Another user cannot interact with pending work or leak it via forum post
        other_tok = self._login("lock_victim", "SafePass@123")["accessToken"]
        self.assertEqual(self.client.post(f"/api/v1/works/{wid}/like", headers=self._headers(other_tok)).status_code, 404)
        self.assertEqual(self.client.post(f"/api/v1/works/{wid}/trial", headers=self._headers(other_tok)).status_code, 404)
        self.assertEqual(
            self.client.post(
                "/api/v1/posts",
                json={"title": "关联未发布作品", "content": "应当失败", "kind": "观点评价", "refWorkId": wid},
                headers=self._headers(other_tok),
            ).status_code,
            400,
        )

        # Approve work -> author edits entryUrl -> automatically re-enters pending review
        self.assertEqual(
            self.client.patch(f"/api/v1/admin/works/{wid}", json={"status": "published"}, headers=self._headers(admin_tok)).status_code,
            200,
        )
        edit_res = self.client.patch(
            f"/api/v1/works/{wid}",
            json={"entryUrl": "https://campus.example.edu.cn/work-demo-v2"},
            headers=self._headers(u_tok),
        )
        self.assertEqual(edit_res.status_code, 200, edit_res.text)
        self.assertEqual(edit_res.json()["work"]["status"], "pending")

        # CSV export escapes formula cell
        csv_res = self.client.get("/api/v1/admin/works/export", headers=self._headers(admin_tok))
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("'=HYPERLINK", csv_res.text)

    def test_07_upload_reencoding_sandbox_header_and_mute_guard(self) -> None:
        admin_tok = self._login("admin", "admin123456")["accessToken"]
        u_login = self._login("creator_sec", "SafePass@123")
        u_tok = u_login["accessToken"]
        u_id = u_login["user"]["id"]

        # Polyglot trailing bytes are stripped by Pillow re-encoding
        polyglot_png = _make_png_bytes(b"<!--INJECTED_SCRIPT_MARKER-->")
        up = self.client.post(
            "/api/v1/uploads",
            files={"file": ("avatar.png", polyglot_png, "image/png")},
            headers=self._headers(u_tok),
        )
        self.assertEqual(up.status_code, 201, up.text)
        up_url = up.json()["url"]
        served = self.client.get(up_url)
        self.assertEqual(served.status_code, 200)
        self.assertNotIn(b"INJECTED_SCRIPT_MARKER", served.content)
        self.assertIn("sandbox", served.headers.get("content-security-policy", ""))

        # Mute user -> existing token revoked (401); fresh login token is blocked from write actions (403)
        self.assertEqual(
            self.client.patch(f"/api/v1/admin/users/{u_id}", json={"status": "muted"}, headers=self._headers(admin_tok)).status_code,
            200,
        )
        self.assertEqual(self.client.get("/api/v1/me", headers=self._headers(u_tok)).status_code, 401)
        muted_tok = self._login("creator_sec", "SafePass@123")["accessToken"]
        self.assertEqual(
            self.client.post(
                "/api/v1/uploads",
                files={"file": ("avatar2.png", _make_png_bytes(), "image/png")},
                headers=self._headers(muted_tok),
            ).status_code,
            403,
        )
        self.assertEqual(self.client.patch("/api/v1/me", json={"bio": "muted edit"}, headers=self._headers(muted_tok)).status_code, 403)

    def test_08_ip_rules_and_api_keys(self) -> None:
        admin_tok = self._login("admin", "admin123456")["accessToken"]
        # Create CIDR deny rule for external documentation range
        r_ip = self.client.post(
            "/api/v1/admin/security/ip-rules",
            json={"ipPattern": "203.0.113.0/24", "ruleType": "deny", "scope": "all", "reason": "恶意扫描段", "ttlHours": 24},
            headers=self._headers(admin_tok),
        )
        self.assertEqual(r_ip.status_code, 201, r_ip.text)
        rule_id = r_ip.json()["rule"]["id"]
        self.assertEqual(self.client.delete(f"/api/v1/admin/security/ip-rules/{rule_id}", headers=self._headers(admin_tok)).status_code, 200)

        # Invalid IP rejected
        bad_ip = self.client.post(
            "/api/v1/admin/security/ip-rules",
            json={"ipPattern": "not-an-ip", "ruleType": "deny", "scope": "all"},
            headers=self._headers(admin_tok),
        )
        self.assertEqual(bad_ip.status_code, 400)

        # API keys: plaintext shown once, never in list; revoking updates status
        r_key = self.client.post(
            "/api/v1/admin/security/api-keys",
            json={"name": "BI 同步只读密钥", "scopes": ["analytics:view", "ops:view"], "ttlDays": 30},
            headers=self._headers(admin_tok),
        )
        self.assertEqual(r_key.status_code, 201, r_key.text)
        key_data = r_key.json()
        self.assertTrue(key_data["plainTextKey"].startswith("ipk_live_"))
        listed = self.client.get("/api/v1/admin/security/api-keys", headers=self._headers(admin_tok)).json()["items"]
        found = next(k for k in listed if k["id"] == key_data["id"])
        self.assertNotIn("plainTextKey", found)
        self.assertNotIn("key_hash", found)
        self.assertEqual(self.client.delete(f"/api/v1/admin/security/api-keys/{key_data['id']}", headers=self._headers(admin_tok)).status_code, 200)

    def test_09_orgs_settings_registration_gate_and_maintenance_mode(self) -> None:
        admin_tok = self._login("admin", "admin123456")["accessToken"]
        # Organization CRUD
        c_org = self.client.post(
            "/api/v1/admin/organizations",
            json={
                "code": "LAB_AI",
                "name": "人工智能创新实验室",
                "kind": "college",
                "planTier": "pro",
                "workQuota": 300,
                "memberQuota": 800,
                "contactName": "陈主任",
                "contactEmail": "lab@hgu.edu.cn",
                "status": "active",
            },
            headers=self._headers(admin_tok),
        )
        self.assertEqual(c_org.status_code, 201, c_org.text)
        org_id = c_org.json()["organization"]["id"]
        self.assertEqual(
            self.client.patch(
                f"/api/v1/admin/organizations/{org_id}",
                json={
                    "code": "LAB_AI",
                    "name": "人工智能创新实验室（升级）",
                    "kind": "college",
                    "planTier": "enterprise",
                    "workQuota": 600,
                    "memberQuota": 1500,
                    "status": "active",
                },
                headers=self._headers(admin_tok),
            ).status_code,
            200,
        )
        self.assertEqual(self.client.delete(f"/api/v1/admin/organizations/{org_id}", headers=self._headers(admin_tok)).status_code, 200)

        # Registration toggle
        self.assertEqual(
            self.client.patch("/api/v1/admin/settings", json={"values": {"registration_enabled": False}}, headers=self._headers(admin_tok)).status_code,
            200,
        )
        blocked_reg = self.client.post(
            "/api/v1/auth/register",
            json={"username": "blocked_reg", "password": "SafePass@123", "name": "禁注", "school": "艺术学院"},
        )
        self.assertEqual(blocked_reg.status_code, 403)
        self.client.patch("/api/v1/admin/settings", json={"values": {"registration_enabled": True}}, headers=self._headers(admin_tok))

        # Maintenance mode blocks public APIs while keeping admin & health reachable
        self.client.patch("/api/v1/admin/settings", json={"values": {"maintenance_mode": True}}, headers=self._headers(admin_tok))
        self.assertEqual(self.client.get("/api/v1/works").status_code, 503)
        self.assertEqual(self.client.get("/api/v1/health").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/dashboard", headers=self._headers(admin_tok)).status_code, 200)
        self.client.patch("/api/v1/admin/settings", json={"values": {"maintenance_mode": False}}, headers=self._headers(admin_tok))
        self.assertEqual(self.client.get("/api/v1/works").status_code, 200)

    def test_10_ops_telemetry_hot_backup_maintenance_and_jobs(self) -> None:
        admin_tok = self._login("admin", "admin123456")["accessToken"]

        ov = self.client.get("/api/v1/admin/ops/overview", headers=self._headers(admin_tok))
        self.assertEqual(ov.status_code, 200, ov.text)
        self.assertIn("runtime", ov.json())
        self.assertIn("telemetry", ov.json())
        self.assertGreater(ov.json()["telemetry"]["total24h"], 0)

        # Online hot backup & download + traversal defense
        bk = self.client.post("/api/v1/admin/ops/database/backup", headers=self._headers(admin_tok))
        self.assertEqual(bk.status_code, 201, bk.text)
        fname = bk.json()["filename"]
        dl = self.client.get(f"/api/v1/admin/ops/database/backups/{fname}", headers=self._headers(admin_tok))
        self.assertEqual(dl.status_code, 200)
        self.assertTrue(dl.content.startswith(b"SQLite format 3"))
        self.assertIn(
            self.client.get("/api/v1/admin/ops/database/backups/..%2Fent_planet.db", headers=self._headers(admin_tok)).status_code,
            (400, 404),
        )

        # DB maintenance
        mnt = self.client.post("/api/v1/admin/ops/database/maintenance", headers=self._headers(admin_tok))
        self.assertEqual(mnt.status_code, 200, mnt.text)
        self.assertEqual(mnt.json()["integrityCheck"], "ok")

        # Trigger ops job
        job_run = self.client.post("/api/v1/admin/ops/jobs/security_self_audit/run", headers=self._headers(admin_tok))
        self.assertEqual(job_run.status_code, 200, job_run.text)
        jobs_list = self.client.get("/api/v1/admin/ops/jobs", headers=self._headers(admin_tok))
        self.assertEqual(jobs_list.status_code, 200)
        self.assertGreaterEqual(len(jobs_list.json()["runs"]), 1)


if __name__ == "__main__":
    unittest.main()
