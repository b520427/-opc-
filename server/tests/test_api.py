"""End-to-end API tests covering auth, certifications, works, forum, DMs, admin & audit logs."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

# Point backend storage to an isolated temp directory before importing server modules.
_TMP_DIR = tempfile.TemporaryDirectory(prefix="planet_api_test_")
_TMP_ROOT = Path(_TMP_DIR.name)
os.environ["PLANET_DATA_DIR"] = str(_TMP_ROOT / "data")
os.environ["PLANET_DB_PATH"] = str(_TMP_ROOT / "data" / "test_planet.db")
os.environ["PLANET_UPLOAD_DIR"] = str(_TMP_ROOT / "uploads")
os.environ["PLANET_JWT_SECRET"] = "test-only-secret-key-for-automated-suite"

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient  # noqa: E402
from server.main import create_app  # noqa: E402


class InspirationPlanetAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = create_app()
        cls.client_cm = TestClient(cls.app)
        cls.client = cls.client_cm.__enter__()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.client_cm.__exit__(None, None, None)
        _TMP_DIR.cleanup()

    def _auth_headers(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def _login(self, username: str, password: str) -> dict:
        resp = self.client.post("/api/v1/auth/login", json={"username": username, "password": password})
        self.assertEqual(resp.status_code, 200, resp.text)
        return resp.json()

    def test_01_health_and_admin_console_serving(self) -> None:
        r = self.client.get("/api/v1/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

        admin_html = self.client.get("/admin")
        self.assertEqual(admin_html.status_code, 200)
        self.assertIn("灵感星球 · 运营管理后台", admin_html.text)

    def test_02_register_logout_invalidation_and_rbac(self) -> None:
        reg = self.client.post(
            "/api/v1/auth/register",
            json={"username": "tester_01", "password": "password123", "name": "林测", "school": "信息工程学院"},
        )
        self.assertEqual(reg.status_code, 201, reg.text)
        data = reg.json()
        token = data["accessToken"]
        self.assertEqual(data["user"]["role"], "student")
        self.assertFalse(data["user"]["studentVerified"])
        self.assertEqual(data["user"]["verifiedBadge"], "none")

        # Non-admin must be blocked from admin endpoints
        forbidden = self.client.get("/api/v1/admin/dashboard", headers=self._auth_headers(token))
        self.assertEqual(forbidden.status_code, 403)

        # Logout must invalidate the issued token via token_version bump
        out = self.client.post("/api/v1/auth/logout", headers=self._auth_headers(token))
        self.assertEqual(out.status_code, 200)
        after = self.client.get("/api/v1/me", headers=self._auth_headers(token))
        self.assertEqual(after.status_code, 401)

    def test_03_student_cert_unlocks_publish_without_blue_badge(self) -> None:
        student_login = self._login("tester_01", "password123")
        s_headers = self._auth_headers(student_login["accessToken"])
        admin_login = self._login("admin", "admin123456")
        a_headers = self._auth_headers(admin_login["accessToken"])

        work_payload = {
            "title": "地学文献问答助手",
            "shortDesc": "面向地球科学论文的快速摘要与引用检索助手",
            "description": "输入关键词即可整理文献脉络，适合本科课程论文写作。",
            "college": "地球科学学院",
            "workType": "智能体",
            "delivery": "web",
            "entryUrl": "https://example.edu.cn/geo-assistant",
            "tags": ["文献", "问答"],
        }

        # Unverified student cannot publish work
        blocked = self.client.post("/api/v1/works", json=work_payload, headers=s_headers)
        self.assertEqual(blocked.status_code, 403)

        # Submit student certification
        cert_res = self.client.post(
            "/api/v1/certifications",
            json={"kind": "student", "orgName": "河北地质大学", "unitName": "信息工程学院", "remark": "2023级本科生"},
            headers=s_headers,
        )
        self.assertEqual(cert_res.status_code, 201, cert_res.text)
        cert_id = cert_res.json()["application"]["id"]

        # Admin approves student certification
        review_res = self.client.post(
            f"/api/v1/admin/certifications/{cert_id}/review",
            json={"decision": "approved", "reviewNote": "学籍核验通过"},
            headers=a_headers,
        )
        self.assertEqual(review_res.status_code, 200, review_res.text)

        # Verify student has publishing permission AND NO blue badge
        me = self.client.get("/api/v1/me", headers=s_headers).json()["user"]
        self.assertTrue(me["studentVerified"])
        self.assertEqual(me["verifiedBadge"], "none")

        # Now publishing succeeds (enters pending queue for admin approval)
        created = self.client.post("/api/v1/works", json=work_payload, headers=s_headers)
        self.assertEqual(created.status_code, 201, created.text)
        work_id = created.json()["work"]["id"]
        self.assertEqual(created.json()["work"]["status"], "pending")

        # Admin approves and features the work
        approve = self.client.patch(
            f"/api/v1/admin/works/{work_id}",
            json={"status": "published", "featured": True, "reviewNote": "优质作品"},
            headers=a_headers,
        )
        self.assertEqual(approve.status_code, 200, approve.text)
        self.assertEqual(approve.json()["work"]["status"], "published")

    def test_04_school_blue_badge_cert_grants_badge_and_label(self) -> None:
        reg = self.client.post(
            "/api/v1/auth/register",
            json={"username": "mentor_new", "password": "password123", "name": "周教授", "school": "艺术学院"},
        )
        self.assertEqual(reg.status_code, 201)
        m_headers = self._auth_headers(reg.json()["accessToken"])
        a_headers = self._auth_headers(self._login("admin", "admin123456")["accessToken"])

        cert = self.client.post(
            "/api/v1/certifications",
            json={"kind": "school", "orgName": "河北地质大学", "unitName": "艺术学院", "remark": "工号核验"},
            headers=m_headers,
        )
        self.assertEqual(cert.status_code, 201)
        cert_id = cert.json()["application"]["id"]

        rev = self.client.post(
            f"/api/v1/admin/certifications/{cert_id}/review",
            json={"decision": "approved", "reviewNote": "官方蓝标通过"},
            headers=a_headers,
        )
        self.assertEqual(rev.status_code, 200)

        me = self.client.get("/api/v1/me", headers=m_headers).json()["user"]
        self.assertEqual(me["verifiedBadge"], "school")
        self.assertEqual(me["verifiedLabel"], "河北地质大学")
        self.assertEqual(me["role"], "mentor")

    def test_05_work_interactions_and_personal_shelf_consistency(self) -> None:
        s_headers = self._auth_headers(self._login("xiaoman", "student123")["accessToken"])
        feed = self.client.get("/api/v1/home/feed", headers=s_headers)
        self.assertEqual(feed.status_code, 200)
        works = feed.json()["works"]
        self.assertGreater(len(works), 0)
        target_id = works[0]["id"]

        self.assertEqual(self.client.post(f"/api/v1/works/{target_id}/like", headers=s_headers).status_code, 200)
        self.assertEqual(self.client.post(f"/api/v1/works/{target_id}/save", headers=s_headers).status_code, 200)
        self.assertEqual(self.client.post(f"/api/v1/works/{target_id}/trial", headers=s_headers).status_code, 200)

        overview = self.client.get("/api/v1/me/overview", headers=s_headers).json()
        self.assertGreaterEqual(overview["counts"]["liked"], 1)
        self.assertGreaterEqual(overview["counts"]["saved"], 1)
        self.assertGreaterEqual(overview["counts"]["recent"], 1)

        liked_ids = [item["id"] for item in self.client.get("/api/v1/me/shelf/liked", headers=s_headers).json()["items"]]
        saved_ids = [item["id"] for item in self.client.get("/api/v1/me/shelf/saved", headers=s_headers).json()["items"]]
        recent_ids = [item["id"] for item in self.client.get("/api/v1/me/shelf/recent", headers=s_headers).json()["items"]]
        self.assertIn(target_id, liked_ids)
        self.assertIn(target_id, saved_ids)
        self.assertIn(target_id, recent_ids)

    def test_06_nested_comments_comment_likes_and_direct_messages(self) -> None:
        s_login = self._login("xiaoman", "student123")
        s_headers = self._auth_headers(s_login["accessToken"])
        a_login = self._login("admin", "admin123456")
        a_headers = self._auth_headers(a_login["accessToken"])

        post_res = self.client.post(
            "/api/v1/posts",
            json={"kind": "经验分享", "title": "安卓原生开发联调笔记", "content": "记录原生端直连 RESTful API 的接口约定。"},
            headers=s_headers,
        )
        self.assertEqual(post_res.status_code, 201, post_res.text)
        post_id = post_res.json()["post"]["id"]

        # Top-level comment + nested reply + comment like
        c1 = self.client.post(f"/api/v1/posts/{post_id}/comments", json={"content": "很清晰，收藏了"}, headers=a_headers)
        self.assertEqual(c1.status_code, 201, c1.text)
        c1_id = c1.json()["id"]

        c2 = self.client.post(
            f"/api/v1/posts/{post_id}/comments",
            json={"content": "谢谢支持！", "parentId": c1_id, "replyToUserId": a_login["user"]["id"]},
            headers=s_headers,
        )
        self.assertEqual(c2.status_code, 201, c2.text)

        like_c1 = self.client.post(f"/api/v1/comments/{c1_id}/like", headers=s_headers)
        self.assertEqual(like_c1.status_code, 200)
        self.assertTrue(like_c1.json()["liked"])
        self.assertEqual(like_c1.json()["likes"], 1)

        detail = self.client.get(f"/api/v1/posts/{post_id}", headers=s_headers).json()["post"]
        self.assertEqual(len(detail["comments"]), 1)
        self.assertEqual(len(detail["comments"][0]["replies"]), 1)

        # Direct message send and read-marking
        dm = self.client.post(
            f"/api/v1/messages/threads/{a_login['user']['id']}",
            json={"kind": "text", "content": "老师好，接口已调通"},
            headers=s_headers,
        )
        self.assertEqual(dm.status_code, 201, dm.text)
        threads = self.client.get("/api/v1/messages/threads", headers=a_headers).json()["threads"]
        target_thread = next(t for t in threads if t["peer"]["id"] == s_login["user"]["id"])
        self.assertGreaterEqual(target_thread["unread"], 1)

        # Reading thread clears unread count
        self.assertEqual(
            self.client.get(f"/api/v1/messages/threads/{s_login['user']['id']}", headers=a_headers).status_code,
            200,
        )
        threads_after = self.client.get("/api/v1/messages/threads", headers=a_headers).json()["threads"]
        target_after = next(t for t in threads_after if t["peer"]["id"] == s_login["user"]["id"])
        self.assertEqual(target_after["unread"], 0)

    def test_07_admin_announcements_report_takedown_and_audit_logs(self) -> None:
        a_headers = self._auth_headers(self._login("admin", "admin123456")["accessToken"])
        s_headers = self._auth_headers(self._login("xiaoman", "student123")["accessToken"])

        # Create, update, delete announcement
        ann = self.client.post(
            "/api/v1/admin/announcements",
            json={
                "title": "原生安卓内测招募",
                "line1": "原生安卓客户端",
                "line2": "开启校园内测",
                "copyLines": ["流畅原生体验，直连实时云端数据"],
                "theme": "create",
                "sortOrder": 1,
                "isActive": True,
            },
            headers=a_headers,
        )
        self.assertEqual(ann.status_code, 201, ann.text)
        ann_id = ann.json()["announcement"]["id"]
        self.assertEqual(
            self.client.patch(
                f"/api/v1/admin/announcements/{ann_id}",
                json={
                    "title": "原生安卓内测招募（更新）",
                    "line1": "原生安卓客户端",
                    "line2": "欢迎报名体验",
                    "copyLines": ["全面告别网页嵌套"],
                    "theme": "discover",
                    "sortOrder": 2,
                    "isActive": True,
                },
                headers=a_headers,
            ).status_code,
            200,
        )
        self.assertEqual(self.client.delete(f"/api/v1/admin/announcements/{ann_id}", headers=a_headers).status_code, 200)

        # Create a post -> report it -> admin resolves with takedown -> post becomes hidden
        p = self.client.post(
            "/api/v1/posts",
            json={"kind": "观点评价", "title": "待处置测试帖", "content": "测试举报联动隐藏"},
            headers=s_headers,
        ).json()["post"]
        rep = self.client.post(
            "/api/v1/reports",
            json={"targetType": "post", "targetId": p["id"], "reason": "广告引流", "detail": "自动化测试举报"},
            headers=s_headers,
        )
        self.assertEqual(rep.status_code, 201, rep.text)
        rep_id = rep.json()["id"]

        resolve = self.client.post(
            f"/api/v1/admin/reports/{rep_id}/resolve",
            json={"status": "resolved", "takedownTarget": True, "handleNote": "确认违规并隐藏"},
            headers=a_headers,
        )
        self.assertEqual(resolve.status_code, 200, resolve.text)

        hidden_check = self.client.get(f"/api/v1/posts/{p['id']}", headers=s_headers)
        self.assertEqual(hidden_check.status_code, 404)

        # Verify audit logs recorded actions
        audits = self.client.get("/api/v1/admin/audit-logs?limit=20", headers=a_headers).json()["items"]
        actions = {item["action"] for item in audits}
        self.assertIn("announcement.create", actions)
        self.assertIn("announcement.delete", actions)
        self.assertIn("report.resolved", actions)

    def test_08_safe_image_upload_magic_validation(self) -> None:
        s_headers = self._auth_headers(self._login("xiaoman", "student123")["accessToken"])
        # 1x1 transparent PNG
        valid_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
            b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        ok = self.client.post(
            "/api/v1/uploads",
            files={"file": ("demo.png", valid_png, "image/png")},
            headers=s_headers,
        )
        self.assertEqual(ok.status_code, 201, ok.text)
        self.assertTrue(ok.json()["url"].startswith("/uploads/"))
        self.assertTrue(ok.json()["url"].endswith(".png"))

        # Spoofed non-image bytes must be rejected
        bad = self.client.post(
            "/api/v1/uploads",
            files={"file": ("evil.png", b"<script>alert(1)</script>", "image/png")},
            headers=s_headers,
        )
        self.assertEqual(bad.status_code, 400)


if __name__ == "__main__":
    unittest.main()
