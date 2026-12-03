PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL,
    initial TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student',           -- student | mentor | enterprise | admin
    school TEXT NOT NULL DEFAULT '信息工程学院',
    bio TEXT NOT NULL DEFAULT '',
    avatar_color TEXT NOT NULL DEFAULT '#2d9bf8',
    avatar_url TEXT NOT NULL DEFAULT '',
    student_verified INTEGER NOT NULL DEFAULT 0,    -- 1 = verified student (unlocks work publishing, NO blue badge)
    verified_badge TEXT NOT NULL DEFAULT 'none',    -- none | school | company
    verified_label TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',          -- active | muted | banned
    token_version INTEGER NOT NULL DEFAULT 1,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS works (
    id TEXT PRIMARY KEY,
    author_id TEXT NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    short_desc TEXT NOT NULL,
    description TEXT NOT NULL,
    college TEXT NOT NULL,
    work_type TEXT NOT NULL,
    task_scene TEXT NOT NULL DEFAULT '',
    delivery TEXT NOT NULL DEFAULT 'web',           -- web | android
    entry_url TEXT NOT NULL DEFAULT '',
    cover_key TEXT NOT NULL DEFAULT 'field',
    cover_url TEXT NOT NULL DEFAULT '',
    tags_json TEXT NOT NULL DEFAULT '[]',
    version TEXT NOT NULL DEFAULT '1.0',
    changelog TEXT NOT NULL DEFAULT '',
    source_note TEXT NOT NULL DEFAULT '',
    license_note TEXT NOT NULL DEFAULT '',
    limits_note TEXT NOT NULL DEFAULT '',
    export_allowed INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'published',       -- published | pending | rejected | offline
    featured INTEGER NOT NULL DEFAULT 0,
    nominated INTEGER NOT NULL DEFAULT 0,
    heat_7d INTEGER NOT NULL DEFAULT 0,
    rise_7d INTEGER NOT NULL DEFAULT 0,
    reuse_7d INTEGER NOT NULL DEFAULT 0,
    users_30d INTEGER NOT NULL DEFAULT 0,
    repeat_30d INTEGER NOT NULL DEFAULT 0,
    rating_avg REAL NOT NULL DEFAULT 0,
    rating_count INTEGER NOT NULL DEFAULT 0,
    review_note TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_works_status_created ON works(status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_works_author ON works(author_id);

CREATE TABLE IF NOT EXISTS work_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    work_id TEXT NOT NULL REFERENCES works(id) ON DELETE CASCADE,
    version TEXT NOT NULL,
    changelog TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS work_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    work_id TEXT NOT NULL REFERENCES works(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id),
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    content TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    UNIQUE(work_id, user_id)
);

CREATE TABLE IF NOT EXISTS work_feedbacks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    work_id TEXT NOT NULL REFERENCES works(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id),
    version TEXT NOT NULL DEFAULT '1.0',
    summary TEXT NOT NULL,
    actual_output TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',            -- open | resolved
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS work_likes (
    work_id TEXT NOT NULL REFERENCES works(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (work_id, user_id)
);

CREATE TABLE IF NOT EXISTS work_saves (
    work_id TEXT NOT NULL REFERENCES works(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (work_id, user_id)
);

CREATE TABLE IF NOT EXISTS work_trials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    work_id TEXT NOT NULL REFERENCES works(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trial_count INTEGER NOT NULL DEFAULT 1,
    last_tried_at INTEGER NOT NULL,
    UNIQUE(work_id, user_id)
);

CREATE TABLE IF NOT EXISTS posts (
    id TEXT PRIMARY KEY,
    author_id TEXT NOT NULL REFERENCES users(id),
    kind TEXT NOT NULL DEFAULT '观点评价',
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    ref_work_id TEXT NOT NULL DEFAULT '',
    photos_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'published',       -- published | hidden | deleted
    is_pinned INTEGER NOT NULL DEFAULT 0,
    is_hot INTEGER NOT NULL DEFAULT 0,
    likes_base INTEGER NOT NULL DEFAULT 0,
    saves_base INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_posts_status_created ON posts(status, created_at DESC);

CREATE TABLE IF NOT EXISTS post_likes (
    post_id TEXT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (post_id, user_id)
);

CREATE TABLE IF NOT EXISTS post_saves (
    post_id TEXT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (post_id, user_id)
);

CREATE TABLE IF NOT EXISTS comments (
    id TEXT PRIMARY KEY,
    post_id TEXT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    parent_id TEXT REFERENCES comments(id) ON DELETE CASCADE,
    reply_to_user_id TEXT REFERENCES users(id),
    author_id TEXT NOT NULL REFERENCES users(id),
    content TEXT NOT NULL,
    likes_base INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'published',       -- published | deleted
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id, created_at ASC);

CREATE TABLE IF NOT EXISTS comment_likes (
    comment_id TEXT NOT NULL REFERENCES comments(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    PRIMARY KEY (comment_id, user_id)
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    sender_id TEXT NOT NULL REFERENCES users(id),
    receiver_id TEXT NOT NULL REFERENCES users(id),
    kind TEXT NOT NULL DEFAULT 'text',              -- text | image | work
    content TEXT NOT NULL DEFAULT '',
    media_url TEXT NOT NULL DEFAULT '',
    ref_work_id TEXT NOT NULL DEFAULT '',
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_pair ON messages(sender_id, receiver_id, created_at ASC);

CREATE TABLE IF NOT EXISTS certifications (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id),
    kind TEXT NOT NULL,                             -- student | school | company
    org_name TEXT NOT NULL,
    unit_name TEXT NOT NULL,
    remark TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',         -- pending | approved | rejected
    reviewer_id TEXT REFERENCES users(id),
    review_note TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    reviewed_at INTEGER
);
CREATE INDEX IF NOT EXISTS idx_certs_status ON certifications(status, created_at DESC);

CREATE TABLE IF NOT EXISTS mentor_candidates (
    mentor_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    work_id TEXT NOT NULL REFERENCES works(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT '待指导',
    note TEXT NOT NULL DEFAULT '',
    due_date TEXT NOT NULL DEFAULT '',
    updated_at INTEGER NOT NULL,
    PRIMARY KEY (mentor_id, work_id)
);

CREATE TABLE IF NOT EXISTS announcements (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    line1 TEXT NOT NULL,
    line2 TEXT NOT NULL,
    copy_json TEXT NOT NULL DEFAULT '[]',
    art_key TEXT NOT NULL DEFAULT 'hero',
    cover_url TEXT NOT NULL DEFAULT '',
    action_type TEXT NOT NULL DEFAULT 'profile-plaza',
    action_label TEXT NOT NULL DEFAULT '查看详情',
    theme TEXT NOT NULL DEFAULT 'discover',
    sort_order INTEGER NOT NULL DEFAULT 10,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    reporter_id TEXT NOT NULL REFERENCES users(id),
    target_type TEXT NOT NULL,                      -- work | post | comment | user
    target_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',            -- open | resolved | dismissed
    handler_id TEXT REFERENCES users(id),
    handle_note TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    handled_at INTEGER
);

CREATE TABLE IF NOT EXISTS opinions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id),
    category TEXT NOT NULL DEFAULT '功能建议',
    content TEXT NOT NULL,
    contact TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',            -- open | read | replied
    reply_note TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS search_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    keyword TEXT NOT NULL,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id TEXT NOT NULL REFERENCES users(id),
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    detail_json TEXT NOT NULL DEFAULT '{}',
    client_ip TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at DESC);

-- Enterprise SaaS: Multi-Organization / Tenant Directory
CREATE TABLE IF NOT EXISTS organizations (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'college',            -- university | college | enterprise
    plan_tier TEXT NOT NULL DEFAULT 'standard',      -- standard | pro | enterprise
    work_quota INTEGER NOT NULL DEFAULT 200,
    member_quota INTEGER NOT NULL DEFAULT 500,
    contact_name TEXT NOT NULL DEFAULT '',
    contact_email TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',           -- active | suspended
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_orgs_status ON organizations(status, kind);

-- Enterprise SaaS: Fine-Grained RBAC Admin Roles
CREATE TABLE IF NOT EXISTS admin_roles (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    permissions_json TEXT NOT NULL DEFAULT '[]',
    is_system INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

-- Security: Active JWT Sessions (for online session visibility & single-session kickout)
CREATE TABLE IF NOT EXISTS user_sessions (
    jti TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    client_ip TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL,
    last_seen_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    revoked_at INTEGER DEFAULT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id, revoked_at);

-- Security: Authentication Events & Brute-Force Tracking
CREATE TABLE IF NOT EXISTS login_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    user_id TEXT NOT NULL DEFAULT '',
    client_ip TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT '',
    success INTEGER NOT NULL DEFAULT 0,
    reason TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_login_events_created ON login_events(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_login_events_user_ip ON login_events(username, client_ip, created_at DESC);

-- Security: IP Allow / Deny Access Rules
CREATE TABLE IF NOT EXISTS ip_rules (
    id TEXT PRIMARY KEY,
    ip_pattern TEXT NOT NULL,
    rule_type TEXT NOT NULL DEFAULT 'deny',          -- deny | allow
    scope TEXT NOT NULL DEFAULT 'all',               -- all | admin
    reason TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    expires_at INTEGER DEFAULT NULL,
    created_by TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ip_rules_active ON ip_rules(is_active, rule_type);

-- Security: Programmatic API Keys (SHA-256 hash stored, show-once plaintext)
CREATE TABLE IF NOT EXISTS api_keys (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    key_prefix TEXT NOT NULL,
    key_hash TEXT NOT NULL UNIQUE,
    scopes_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'active',           -- active | revoked
    created_by TEXT NOT NULL DEFAULT '',
    last_used_at INTEGER DEFAULT NULL,
    expires_at INTEGER DEFAULT NULL,
    created_at INTEGER NOT NULL
);

-- Platform Config: Live System Settings & Feature Flags
CREATE TABLE IF NOT EXISTS system_settings (
    key TEXT PRIMARY KEY,
    group_name TEXT NOT NULL DEFAULT 'general',
    label TEXT NOT NULL,
    value_json TEXT NOT NULL,
    value_type TEXT NOT NULL DEFAULT 'string',       -- boolean | number | string | list
    description TEXT NOT NULL DEFAULT '',
    updated_by TEXT NOT NULL DEFAULT '',
    updated_at INTEGER NOT NULL
);

-- Ops / SRE: Live Request Telemetry
CREATE TABLE IF NOT EXISTS request_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id TEXT NOT NULL DEFAULT '',
    method TEXT NOT NULL,
    path TEXT NOT NULL,
    status_code INTEGER NOT NULL,
    latency_ms REAL NOT NULL,
    client_ip TEXT NOT NULL DEFAULT '',
    user_id TEXT NOT NULL DEFAULT '',
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_req_metrics_created ON request_metrics(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_req_metrics_path ON request_metrics(path, created_at DESC);

-- Ops / SRE: Scheduled Jobs & Run History
CREATE TABLE IF NOT EXISTS ops_jobs (
    job_key TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    schedule_expr TEXT NOT NULL DEFAULT 'manual',
    description TEXT NOT NULL DEFAULT '',
    enabled INTEGER NOT NULL DEFAULT 1,
    last_run_at INTEGER DEFAULT NULL,
    last_status TEXT NOT NULL DEFAULT 'idle',        -- idle | success | failed
    last_duration_ms INTEGER NOT NULL DEFAULT 0,
    last_summary TEXT NOT NULL DEFAULT '',
    run_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ops_job_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_key TEXT NOT NULL REFERENCES ops_jobs(job_key) ON DELETE CASCADE,
    trigger_by TEXT NOT NULL DEFAULT 'system',
    status TEXT NOT NULL DEFAULT 'success',
    duration_ms INTEGER NOT NULL DEFAULT 0,
    summary TEXT NOT NULL DEFAULT '',
    detail_json TEXT NOT NULL DEFAULT '{}',
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_job_runs_created ON ops_job_runs(created_at DESC);
