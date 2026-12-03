"""Idempotent seed data loader synced with canonical ui/src domain data."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from . import config
from .database import get_conn, now_ms
from .security import hash_password


def _date_to_ms(date_str: str) -> int:
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    except Exception:
        return now_ms()


def seed_if_empty() -> None:
    if config.ENABLE_DEMO_SEED:
        _seed_demo_domain()
    seed_enterprise_defaults()


def _seed_demo_domain() -> None:
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count > 0:
            return

        now = now_ms()
        admin_pw = hash_password(config.ADMIN_INIT_PASSWORD)
        demo_pw = hash_password("student123")

        # 1. Core admin + demo student ("小满")
        core_users = [
            (
                "admin",
                "admin",
                admin_pw,
                "星球运营官",
                "运",
                "admin",
                "河北地质大学 · OPC 运营组",
                "灵感星球平台运营与内容审核管理员。",
                "#1b66cf",
                "",
                1,
                "school",
                "官方运营",
                "active",
                1,
                now - 30 * 86400_000,
                now,
            ),
            (
                "me",
                "xiaoman",
                demo_pw,
                "小满",
                "满",
                "student",
                "信息工程学院",
                "专注校园 AI 工具与工作流探索。",
                "#2d9bf8",
                "",
                1,
                "none",
                "",
                "active",
                1,
                now - 14 * 86400_000,
                now,
            ),
        ]
        conn.executemany(
            """
            INSERT INTO users (
                id, username, password_hash, name, initial, role, school, bio,
                avatar_color, avatar_url, student_verified, verified_badge, verified_label,
                status, token_version, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            core_users,
        )

        # 2. Seed authors from ui/src/authors.json
        authors_file = config.UI_SRC_DIR / "authors.json"
        if authors_file.is_file():
            authors = json.loads(authors_file.read_text("utf-8"))
            for uid, info in authors.items():
                name, kind_cn, school, color = info
                role = "mentor" if kind_cn == "高校" else "enterprise" if kind_cn == "企业" else "student"
                badge = "school" if kind_cn == "高校" else "company" if kind_cn == "企业" else "none"
                badge_label = school if badge != "none" else ""
                student_v = 1 if role == "student" else 0
                conn.execute(
                    """
                    INSERT OR IGNORE INTO users (
                        id, username, password_hash, name, initial, role, school, bio,
                        avatar_color, avatar_url, student_verified, verified_badge, verified_label,
                        status, token_version, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, 'active', 1, ?, ?)
                    """,
                    (
                        uid,
                        uid,
                        demo_pw,
                        name,
                        name[0],
                        role,
                        school,
                        f"{school} · {kind_cn}创作者",
                        color,
                        student_v,
                        badge,
                        badge_label,
                        now - 20 * 86400_000,
                        now,
                    ),
                )

        # 3. Seed catalog works from ui/src/catalog.json
        catalog_file = config.UI_SRC_DIR / "catalog.json"
        if catalog_file.is_file():
            catalog = json.loads(catalog_file.read_text("utf-8"))
            for item in catalog:
                created = _date_to_ms(item.get("date", "2026-11-10"))
                p30 = item.get("period30") or {}
                work_id = item["id"]
                entry_url = item.get("url") or f"https://campus-demo.jianz.app/works/{work_id}"
                conn.execute(
                    """
                    INSERT OR IGNORE INTO works (
                        id, author_id, title, short_desc, description, college, work_type,
                        task_scene, delivery, entry_url, cover_key, cover_url, tags_json,
                        version, changelog, source_note, license_note, limits_note,
                        export_allowed, status, featured, nominated,
                        heat_7d, rise_7d, reuse_7d, users_30d, repeat_30d,
                        rating_avg, rating_count, review_note, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?, ?, 'published', ?, 0, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                    """,
                    (
                        work_id,
                        item["author"],
                        item["title"],
                        item["short"],
                        item["desc"],
                        item["college"],
                        item["type"],
                        item.get("task", ""),
                        item.get("delivery", "web"),
                        entry_url,
                        item.get("art", "field"),
                        json.dumps(item.get("tags", []), ensure_ascii=False),
                        item.get("version", "1.0"),
                        item.get("change", "首个版本发布"),
                        item.get("source", ""),
                        item.get("license", ""),
                        item.get("limits", ""),
                        1 if item.get("exportAllowed", True) else 0,
                        1 if item.get("last") else 0,
                        int(item.get("heat", 0)),
                        int(item.get("rise", 0)),
                        int(item.get("reuse", 0)),
                        int(p30.get("users", 0)),
                        int(p30.get("repeat", 0)),
                        float(item.get("base", 4.6)),
                        int(item.get("count", 1)),
                        created,
                        created,
                    ),
                )
                conn.execute(
                    "INSERT INTO work_versions (work_id, version, changelog, created_at) VALUES (?, ?, ?, ?)",
                    (work_id, item.get("version", "1.0"), item.get("change", "首个版本发布"), created),
                )

        # Add one pending work so Admin Console review queue is immediately populated
        conn.execute(
            """
            INSERT OR IGNORE INTO works (
                id, author_id, title, short_desc, description, college, work_type,
                task_scene, delivery, entry_url, cover_key, cover_url, tags_json,
                version, changelog, source_note, license_note, limits_note,
                export_allowed, status, featured, nominated,
                heat_7d, rise_7d, reuse_7d, users_30d, repeat_30d,
                rating_avg, rating_count, review_note, created_at, updated_at
            ) VALUES (
                'gem-lens', 'he', '宝玉石鉴定速查助手', '拍照与特征词联合比对常见宝玉石折射率与包裹体。',
                '面向宝石与材料学院实验课，支持按颜色、光泽、密度快速检索常见标本，并附实验安全提醒。',
                '宝石与材料学院', '智能体', '实验课辅助', 'web',
                'https://campus-demo.jianz.app/works/gem-lens', 'bench', '',
                '["宝石","实验","鉴定"]', '0.9', '初版提审，补充实验课常用 40 种矿物条目。',
                '课程实验讲义整理', '署名后可在校内教学中复用', '仅作教学辅助，不替代仪器检测。',
                1, 'pending', 0, 0, 12, 8, 4, 18, 5, 0, 0, '', ?, ?
            )
            """,
            (now - 3 * 3600_000, now - 3 * 3600_000),
        )

        # 4. Seed work reviews
        reviews = [
            ("field", "nan", 5, "这版没有再把空栏补成砂岩，拿来核对实习记录很顺手。", now - 5 * 3600_000),
            ("poster", "lin", 5, "招新海报的标题换起来很快。", now - 8 * 3600_000),
        ]
        conn.executemany(
            "INSERT OR IGNORE INTO work_reviews (work_id, user_id, rating, content, created_at) VALUES (?, ?, ?, ?, ?)",
            reviews,
        )

        # 5. Seed forum posts & 2-level nested comments
        posts = [
            (
                "p1",
                "tang",
                "观点评价",
                "招新海报上，二维码应该留多大？",
                "昨晚把两版海报贴在食堂门口，远一点就扫不到小的那张。你们印 A3 时会留多大？",
                "poster",
                "[]",
                "published",
                1,
                1,
                28,
                11,
                now - 78 * 60_000,
                now - 78 * 60_000,
            ),
            (
                "p2",
                "lin",
                "比赛组队",
                "挑战杯组队｜想找一位爱做田野访谈的同学",
                "地图和记录表已经能跑了。周三去实习课旁听，想找一位同学一起做访谈、记下大家用不顺的地方。",
                "field",
                "[]",
                "published",
                0,
                1,
                19,
                8,
                now - 215 * 60_000,
                now - 215 * 60_000,
            ),
            (
                "p3",
                "club",
                "经验分享",
                "同一个主题的读书卡，怎么合并才不丢出处？",
                "试了按题名合并，反倒把不同版次的摘录并在了一起。有人愿意互换一份样例看看吗？",
                "index",
                "[]",
                "published",
                0,
                1,
                14,
                16,
                now - 19 * 3600_000,
                now - 19 * 3600_000,
            ),
        ]
        conn.executemany(
            """
            INSERT INTO posts (
                id, author_id, kind, title, content, ref_work_id, photos_json,
                status, is_pinned, is_hot, likes_base, saves_base, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            posts,
        )

        comments = [
            ("r1", "p1", None, None, "lin", "我们留了四厘米，还会拿到走廊尽头试扫，顺便给二维码留一圈白边识别快很多。", 12, "published", now - 52 * 60_000),
            ("r1-1", "p1", "r1", "lin", "tang", "太实用了！刚加了 6mm 静区白边，在两米外秒扫出来。", 5, "published", now - 36 * 60_000),
            ("r1-2", "p1", "r1", "lin", "he", "A3 海报建议至少 4.5cm × 4.5cm，食堂反光重最好选哑光铜版纸。", 3, "published", now - 21 * 60_000),
            ("r2", "p1", None, None, "teacher", "如果二维码链接带了很长的参数，码点太密会降识别率，建议先转短链再出图。", 9, "published", now - 29 * 60_000),
            ("r2-1", "p1", "r2", "teacher", "tang", "收到赵老师！马上去缩短链接重新生成一版。", 4, "published", now - 14 * 60_000),
            ("r3", "p2", None, None, "nan", "管理学院大三，之前做过两次用户访谈和问卷整理，周三下午有空可以一起去旁听！", 7, "published", now - 140 * 60_000),
            ("r3-1", "p2", "r3", "nan", "lin", "太好了！晚上把这周的访谈提纲发你一起看～", 4, "published", now - 95 * 60_000),
            ("r4", "p2", None, None, "club", "支持！后面整理访谈记录时可以试试接入我们的卡片归档模板。", 5, "published", now - 88 * 60_000),
            ("r5", "p3", None, None, "he", "给每张摘录加一个「版次 + 页码」联合键，合并时只归并主题标签、保留独立来源数组最稳。", 8, "published", now - 14 * 3600_000),
        ]
        conn.executemany(
            """
            INSERT INTO comments (
                id, post_id, parent_id, reply_to_user_id, author_id, content, likes_base, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            comments,
        )

        # 6. Seed direct message threads for demo user "me"
        messages = [
            ("msg-t1", "teacher", "me", "text", "想约你聊聊地学作品的下一轮试用。", "", "", 0, now - 42 * 60_000),
            ("msg-l1", "lab", "me", "text", "你们的校园作品展什么时候开放体验？", "", "", 0, now - 185 * 60_000),
        ]
        conn.executemany(
            """
            INSERT INTO messages (id, sender_id, receiver_id, kind, content, media_url, ref_work_id, is_read, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            messages,
        )

        # 7. Seed homepage announcements
        announcements = [
            ("ann-1", "发现校园 AI 新玩法", "发现校园", "AI 新玩法", '["试用","分享","交流","进步"]', "hero", "", "profile-plaza", "探索精选作品", "discover", 1, 1, now - 7 * 86400_000, now),
            ("ann-2", "把你的创作带到校园", "把你的创作", "带到校园", '["分享作品，也交流方法"]', "pose-guide", "", "compose-menu", "分享我的创作", "create", 2, 1, now - 5 * 86400_000, now),
            ("ann-3", "一起聊聊创作难题", "一起聊聊", "创作难题", '["从海报排版到校园灵感"]', "pose-wave", "", "showcase-forum", "去校园论坛", "discuss", 3, 1, now - 3 * 86400_000, now),
        ]
        conn.executemany(
            """
            INSERT INTO announcements (
                id, title, line1, line2, copy_json, art_key, cover_url, action_type, action_label, theme, sort_order, is_active, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            announcements,
        )

        # 8. Seed sample pending certifications & report for Admin Console triage
        certs = [
            ("cert-1", "nan", "student", "河北地质大学", "管理学院", "学号尾号 2304，申请开通作品发布权限", "pending", None, "", now - 2 * 3600_000, None),
            ("cert-2", "club", "school", "河北地质大学", "创新创业中心", "申请校园官方蓝标认证，用于发布社团联展通知", "pending", None, "", now - 90 * 60_000, None),
            ("cert-3", "teacher", "school", "河北地质大学", "地球科学学院", "课程导师官方蓝标认证", "approved", "admin", "院系邮箱核验通过", now - 10 * 86400_000, now - 9 * 86400_000),
        ]
        conn.executemany(
            """
            INSERT INTO certifications (
                id, user_id, kind, org_name, unit_name, remark, status, reviewer_id, review_note, created_at, reviewed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            certs,
        )

        conn.execute(
            """
            INSERT INTO reports (id, reporter_id, target_type, target_id, reason, detail, status, created_at)
            VALUES ('rep-1', 'nan', 'post', 'p3', '疑似重复发帖', '想确认一下读书卡样例贴是否需要合并到同一话题下。', 'open', ?)
            """,
            (now - 50 * 60_000,),
        )
        conn.execute(
            """
            INSERT INTO opinions (id, user_id, category, content, contact, status, created_at)
            VALUES ('op-1', 'lin', '功能建议', '希望原生安卓版支持离线查看导师指导意见和复测清单。', 'lin@hgu.edu.cn', 'open', ?)
            """,
            (now - 4 * 3600_000,),
        )


def seed_enterprise_defaults() -> None:
    """Idempotently populate enterprise SaaS roles, organizations, settings, and ops jobs."""
    now = now_ms()
    with get_conn() as conn:
        # 1. Admin RBAC roles
        for role in config.DEFAULT_ADMIN_ROLES:
            conn.execute(
                """
                INSERT OR IGNORE INTO admin_roles (code, name, description, permissions_json, is_system, created_at, updated_at)
                VALUES (?, ?, ?, ?, 1, ?, ?)
                """,
                (
                    role["code"],
                    role["name"],
                    role["description"],
                    json.dumps(role["permissions"], ensure_ascii=False),
                    now,
                    now,
                ),
            )
        # Ensure default admin belongs to super_admin
        conn.execute(
            "UPDATE users SET admin_role = 'super_admin' WHERE role = 'admin' AND (admin_role = '' OR admin_role IS NULL)"
        )

        # Optional scoped demo staff accounts (only if demo seed is enabled)
        if config.ENABLE_DEMO_SEED:
            staff_seeds = [
                (
                    "staff-auditor",
                    "auditor",
                    hash_password("Audit@2026"),
                    "内容审核专员",
                    "审",
                    "admin",
                    "content_auditor",
                    "河北地质大学 · 内容审核组",
                    "负责作品与校园身份认证审核、社区内容治理。",
                    "#0ea5e9",
                ),
                (
                    "staff-ops",
                    "ops",
                    hash_password("Ops@2026"),
                    "平台运维工程师",
                    "维",
                    "admin",
                    "ops_engineer",
                    "河北地质大学 · SRE 运维组",
                    "负责后端性能遥测、数据库备份维护与全端口安全核查。",
                    "#334155",
                ),
            ]
            for uid, uname, pwh, name, init, role, arole, school, bio, color in staff_seeds:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO users (
                        id, username, password_hash, name, initial, role, admin_role, school, bio,
                        avatar_color, avatar_url, student_verified, verified_badge, verified_label,
                        status, token_version, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', 1, 'school', '平台运营', 'active', 1, ?, ?)
                    """,
                    (uid, uname, pwh, name, init, role, arole, school, bio, color, now - 15 * 86400_000, now),
                )

        # 2. Organizations / Tenants
        orgs = [
            ("org-hgu", "HGU-ROOT", "河北地质大学", "university", "enterprise", 2000, 10000, "OPC 运营中心", "opc@hgu.edu.cn", "active"),
            ("org-geo", "HGU-GEO", "地球科学学院", "college", "pro", 400, 1200, "赵老师", "geo@hgu.edu.cn", "active"),
            ("org-info", "HGU-INFO", "信息工程学院", "college", "pro", 600, 2000, "信息学院教研室", "info@hgu.edu.cn", "active"),
            ("org-art", "HGU-ART", "艺术学院", "college", "standard", 300, 900, "艺术视觉中心", "art@hgu.edu.cn", "active"),
            ("org-mgmt", "HGU-MGMT", "管理学院", "college", "standard", 300, 1100, "管理案例中心", "mgmt@hgu.edu.cn", "active"),
            ("org-gem", "HGU-GEM", "宝石与材料学院", "college", "pro", 350, 1000, "宝石鉴定实验室", "gem@hgu.edu.cn", "active"),
            ("org-ent", "OPC-ENT-01", "产教融合 AI 企业联盟", "enterprise", "enterprise", 500, 800, "校企协同办", "partner@opc-planet.cn", "active"),
        ]
        for oid, code, name, kind, tier, wq, mq, cname, cemail, st in orgs:
            conn.execute(
                """
                INSERT OR IGNORE INTO organizations (
                    id, code, name, kind, plan_tier, work_quota, member_quota, contact_name, contact_email, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (oid, code, name, kind, tier, wq, mq, cname, cemail, st, now - 25 * 86400_000, now),
            )
        # Bind existing users to organizations by school name where unset
        org_map = {name: oid for oid, _c, name, *_rest in orgs}
        users_without_org = conn.execute("SELECT id, school, role FROM users WHERE org_id = '' OR org_id IS NULL").fetchall()
        for u in users_without_org:
            school = (u["school"] or "").strip()
            matched_org = org_map.get(school)
            if not matched_org:
                if "河北地质大学" in school:
                    matched_org = "org-hgu"
                elif u["role"] == "enterprise":
                    matched_org = "org-ent"
                else:
                    matched_org = "org-info"
            conn.execute("UPDATE users SET org_id = ? WHERE id = ?", (matched_org, u["id"]))

        # 3. System Settings & Feature Flags
        settings = [
            ("site_name", "general", "平台名称", "灵感星球 · 见作", "string", "展示在多端与管理后台标题中的品牌名称"),
            ("registration_enabled", "access", "开放新用户注册", True, "boolean", "关闭后 /api/v1/auth/register 将拒绝新用户自助注册"),
            ("work_require_review", "content", "作品发布强制审核", True, "boolean", "开启后非管理员发布或编辑作品均需进入待审核队列"),
            ("student_cert_required", "content", "学生发作品需先完成身份认证", True, "boolean", "学生须通过无蓝标校园身份认证才可发布作品"),
            ("maintenance_mode", "ops", "平台维护模式", False, "boolean", "开启后普通用户端只读/维护提示，管理后台与健康检查保持可用"),
            ("login_max_failures", "security", "登录连续失败锁定阈值", 5, "number", "同一账号+IP在锁定期内连续失败达到该次数将触发自动锁定"),
            ("login_lockout_seconds", "security", "登录失败锁定时长（秒）", 900, "number", "触发暴力破解防护后的自动解锁冷却秒数"),
            ("max_upload_mb", "ops", "单张图片上传上限（MB）", 5, "number", "上传接口魔数校验与体积拦截上限"),
            ("banner_autoplay_sec", "general", "App 首页公告轮播间隔（秒）", 5, "number", "同步下发给原生 Android App 的公告切换周期"),
            ("hot_keywords", "content", "首页热搜推荐词", ["智能体", "地质识别", "招新海报", "论文助手", "原生安卓"], "list", "搜索页热门推荐标签"),
        ]
        for key, grp, label, val, vtype, desc in settings:
            conn.execute(
                """
                INSERT OR IGNORE INTO system_settings (key, group_name, label, value_json, value_type, description, updated_by, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 'system', ?)
                """,
                (key, grp, label, json.dumps(val, ensure_ascii=False), vtype, desc, now),
            )

        # 4. Scheduled Ops Jobs Registry
        jobs = [
            ("db_hot_backup", "SQLite 在线热备份", "0 3 * * *", "使用 sqlite3.backup 在线创建一致快照至 server/data/backups/，不阻塞读写。"),
            ("db_wal_checkpoint", "WAL 日志压缩与完整性校验", "30 3 * * *", "执行 PRAGMA wal_checkpoint(TRUNCATE) 与 PRAGMA integrity_check 检查存储健康。"),
            ("session_cleanup", "过期会话与历史遥测清理", "0 */6 * * *", "清理过期超过 7 天的已吊销会话与 30 天前的请求明细，控制数据库体积。"),
            ("heat_recalculate", "作品热度与排行榜重算", "*/30 * * * *", "依据真实点赞、收藏与试用记录校验并刷新作品 7 日热度指标。"),
            ("security_self_audit", "全端口与路由安全巡检", "0 */4 * * *", "自动扫描 FastAPI 全部注册路由的鉴权覆盖率、CORS、安全头与本机端口绑定状态。"),
        ]
        for jkey, jname, sched, desc in jobs:
            conn.execute(
                """
                INSERT OR IGNORE INTO ops_jobs (job_key, name, schedule_expr, description, enabled, last_status, last_duration_ms, last_summary, run_count)
                VALUES (?, ?, ?, ?, 1, 'idle', 0, '尚未运行，可点击立即执行', 0)
                """,
                (jkey, jname, sched, desc),
            )
