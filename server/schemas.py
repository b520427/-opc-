"""Pydantic v2 request schemas with strict input, URL, and enterprise RBAC validation."""
from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import config
from .security import validate_public_https_url, validate_safe_media_url


class StrictModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class RegisterRequest(StrictModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=6, max_length=72)
    name: str = Field(min_length=1, max_length=20)
    school: str = Field(default="信息工程学院", max_length=48)


class LoginRequest(StrictModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=72)


class ChangePasswordRequest(StrictModel):
    oldPassword: str = Field(min_length=1, max_length=72)
    newPassword: str = Field(min_length=6, max_length=72)


class ProfileUpdateRequest(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=20)
    school: str | None = Field(default=None, min_length=1, max_length=48)
    bio: str | None = Field(default=None, max_length=160)
    avatarUrl: str | None = Field(default=None, max_length=500)

    @field_validator("avatarUrl")
    @classmethod
    def validate_avatar(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_safe_media_url(value, field_label="头像地址")


class WorkCreateRequest(StrictModel):
    title: str = Field(min_length=1, max_length=48)
    shortDesc: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=2000)
    college: str = Field(min_length=1, max_length=48)
    workType: str = Field(min_length=1, max_length=24)
    taskScene: str = Field(default="", max_length=48)
    delivery: Literal["web", "android"] = "web"
    entryUrl: str = Field(min_length=8, max_length=500)
    coverKey: str = Field(default="field", max_length=64)
    coverUrl: str = Field(default="", max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=10)
    version: str = Field(default="1.0", max_length=24)
    changelog: str = Field(default="首个版本发布", max_length=300)
    sourceNote: str = Field(default="", max_length=200)
    licenseNote: str = Field(default="署名后可在校内教学中复用", max_length=200)
    limitsNote: str = Field(default="", max_length=200)
    exportAllowed: bool = True

    @field_validator("entryUrl")
    @classmethod
    def validate_https_url(cls, value: str) -> str:
        return validate_public_https_url(value, field_label="体验或下载地址")

    @field_validator("coverUrl")
    @classmethod
    def validate_cover(cls, value: str) -> str:
        return validate_safe_media_url(value, field_label="封面图片地址")

    @field_validator("workType")
    @classmethod
    def validate_work_type(cls, value: str) -> str:
        if value not in config.WORK_TYPES:
            raise ValueError(f"作品类型必须是以下之一：{', '.join(config.WORK_TYPES)}")
        return value

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        return [t.strip()[:24] for t in value if t and t.strip()][:10]


class WorkUpdateRequest(StrictModel):
    title: str | None = Field(default=None, min_length=1, max_length=48)
    shortDesc: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, min_length=1, max_length=2000)
    college: str | None = Field(default=None, min_length=1, max_length=48)
    workType: str | None = Field(default=None, max_length=24)
    taskScene: str | None = Field(default=None, max_length=48)
    delivery: Literal["web", "android"] | None = None
    entryUrl: str | None = Field(default=None, max_length=500)
    coverUrl: str | None = Field(default=None, max_length=500)
    tags: list[str] | None = Field(default=None, max_length=10)
    version: str | None = Field(default=None, max_length=24)
    changelog: str | None = Field(default=None, max_length=300)
    exportAllowed: bool | None = None

    @field_validator("entryUrl")
    @classmethod
    def validate_https_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_public_https_url(value, field_label="体验或下载地址")

    @field_validator("coverUrl")
    @classmethod
    def validate_cover(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_safe_media_url(value, field_label="封面图片地址")

    @field_validator("workType")
    @classmethod
    def validate_work_type(cls, value: str | None) -> str | None:
        if value is not None and value not in config.WORK_TYPES:
            raise ValueError(f"作品类型必须是以下之一：{', '.join(config.WORK_TYPES)}")
        return value

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return [t.strip()[:24] for t in value if t and t.strip()][:10]


class WorkReviewRequest(StrictModel):
    rating: int = Field(ge=1, le=5)
    content: str = Field(min_length=1, max_length=500)


class WorkFeedbackRequest(StrictModel):
    summary: str = Field(min_length=2, max_length=500)
    actualOutput: str = Field(default="", max_length=1000)


class PostCreateRequest(StrictModel):
    kind: str = Field(default="观点评价")
    title: str = Field(min_length=1, max_length=80)
    content: str = Field(min_length=1, max_length=3000)
    refWorkId: str = Field(default="", max_length=64)
    photos: list[str] = Field(default_factory=list, max_length=3)

    @field_validator("kind")
    @classmethod
    def validate_kind(cls, value: str) -> str:
        if value not in config.POST_KINDS:
            raise ValueError(f"讨论类型必须是以下之一：{', '.join(config.POST_KINDS)}")
        return value

    @field_validator("photos")
    @classmethod
    def validate_photos(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value[:3]:
            if len(item) > 500:
                raise ValueError("配图链接长度超出限制")
            url = validate_safe_media_url(item, field_label="配图地址")
            if url:
                cleaned.append(url)
        return cleaned


class CommentCreateRequest(StrictModel):
    content: str = Field(min_length=1, max_length=600)
    parentId: str | None = Field(default=None, max_length=64)
    replyToUserId: str | None = Field(default=None, max_length=64)


class MessageCreateRequest(StrictModel):
    kind: Literal["text", "image", "work"] = "text"
    content: str = Field(default="", max_length=1000)
    mediaUrl: str = Field(default="", max_length=500)
    refWorkId: str = Field(default="", max_length=64)

    @field_validator("mediaUrl")
    @classmethod
    def validate_media(cls, value: str) -> str:
        return validate_safe_media_url(value, field_label="私信媒体地址")


class CertCreateRequest(StrictModel):
    kind: Literal["student", "school", "company"]
    orgName: str = Field(min_length=1, max_length=64)
    unitName: str = Field(min_length=1, max_length=64)
    remark: str = Field(default="", max_length=300)


class MentorCandidateRequest(StrictModel):
    status: Literal["待指导", "指导中", "待复测", "已推荐"] = "待指导"
    note: str = Field(default="", max_length=600)
    dueDate: str = Field(default="", max_length=32)


class ReportCreateRequest(StrictModel):
    targetType: Literal["work", "post", "comment", "user"]
    targetId: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=1, max_length=64)
    detail: str = Field(default="", max_length=600)


class OpinionCreateRequest(StrictModel):
    category: str = Field(default="功能建议", max_length=32)
    content: str = Field(min_length=2, max_length=1000)
    contact: str = Field(default="", max_length=64)


# Admin schemas
class AdminWorkPatchRequest(StrictModel):
    status: Literal["published", "pending", "rejected", "offline"] | None = None
    featured: bool | None = None
    nominated: bool | None = None
    reviewNote: str = Field(default="", max_length=300)


class AdminWorkBatchRequest(StrictModel):
    ids: list[str] = Field(min_length=1, max_length=100)
    action: Literal["approve", "reject", "offline", "feature", "unfeature"]
    reviewNote: str = Field(default="", max_length=300)


class AdminCertReviewRequest(StrictModel):
    decision: Literal["approved", "rejected"]
    reviewNote: str = Field(default="", max_length=300)


class AdminCertBatchRequest(StrictModel):
    ids: list[str] = Field(min_length=1, max_length=100)
    decision: Literal["approved", "rejected"]
    reviewNote: str = Field(default="", max_length=300)


class AdminPostPatchRequest(StrictModel):
    status: Literal["published", "hidden", "deleted"] | None = None
    isPinned: bool | None = None
    isHot: bool | None = None
    note: str = Field(default="", max_length=300)


class AdminPostBatchRequest(StrictModel):
    ids: list[str] = Field(min_length=1, max_length=100)
    action: Literal["publish", "hide", "pin", "unpin", "hot", "unhot"]
    note: str = Field(default="", max_length=300)


class AdminCommentPatchRequest(StrictModel):
    status: Literal["published", "deleted"]
    note: str = Field(default="", max_length=300)


class AdminUserPatchRequest(StrictModel):
    role: Literal["student", "mentor", "enterprise", "admin"] | None = None
    adminRole: str | None = Field(default=None, max_length=32)
    orgId: str | None = Field(default=None, max_length=64)
    status: Literal["active", "muted", "banned"] | None = None
    studentVerified: bool | None = None
    verifiedBadge: Literal["none", "school", "company"] | None = None
    verifiedLabel: str | None = Field(default=None, max_length=48)


class AdminUserBatchRequest(StrictModel):
    ids: list[str] = Field(min_length=1, max_length=100)
    action: Literal["activate", "mute", "ban", "revoke_sessions"]


class AdminResetPasswordRequest(StrictModel):
    newPassword: str = Field(min_length=8, max_length=72)


class AnnouncementUpsertRequest(StrictModel):
    title: str = Field(min_length=1, max_length=60)
    line1: str = Field(min_length=1, max_length=32)
    line2: str = Field(min_length=1, max_length=32)
    copyLines: list[str] = Field(default_factory=list, max_length=6)
    artKey: str = Field(default="hero", max_length=64)
    coverUrl: str = Field(default="", max_length=500)
    actionType: str = Field(default="profile-plaza", max_length=48)
    actionLabel: str = Field(default="探索精选作品", max_length=24)
    theme: Literal["discover", "create", "discuss"] = "discover"
    sortOrder: int = Field(default=10, ge=0, le=999)
    isActive: bool = True

    @field_validator("coverUrl")
    @classmethod
    def validate_cover(cls, value: str) -> str:
        return validate_safe_media_url(value, field_label="公告配图地址")


class AdminReportResolveRequest(StrictModel):
    status: Literal["resolved", "dismissed"]
    handleNote: str = Field(default="", max_length=400)
    takedownTarget: bool = False


class AdminOpinionReplyRequest(StrictModel):
    status: Literal["open", "read", "replied"] = "replied"
    replyNote: str = Field(default="", max_length=400)


# Enterprise SaaS Schemas (Orgs, RBAC, Settings, Security)
class OrgUpsertRequest(StrictModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=64)
    kind: Literal["university", "college", "enterprise"] = "college"
    planTier: Literal["standard", "pro", "enterprise"] = "standard"
    workQuota: int = Field(default=200, ge=10, le=100000)
    memberQuota: int = Field(default=500, ge=10, le=200000)
    contactName: str = Field(default="", max_length=48)
    contactEmail: str = Field(default="", max_length=80)
    status: Literal["active", "suspended"] = "active"


class AdminRoleUpsertRequest(StrictModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[a-z0-9_]+$")
    name: str = Field(min_length=2, max_length=40)
    description: str = Field(default="", max_length=200)
    permissions: list[str] = Field(default_factory=list, max_length=64)

    @field_validator("permissions")
    @classmethod
    def validate_perms(cls, value: list[str]) -> list[str]:
        valid = set(config.ALL_PERMISSION_CODES)
        unknown = [p for p in value if p not in valid]
        if unknown:
            raise ValueError(f"包含未定义的权限码：{', '.join(unknown)}")
        return sorted(set(value))


class SystemSettingsPatchRequest(StrictModel):
    values: dict[str, Any] = Field(min_length=1)


class IpRuleCreateRequest(StrictModel):
    ipPattern: str = Field(min_length=3, max_length=64)
    ruleType: Literal["deny", "allow"] = "deny"
    scope: Literal["all", "admin"] = "all"
    reason: str = Field(default="", max_length=200)
    ttlHours: int | None = Field(default=None, ge=1, le=24 * 365)


class ApiKeyCreateRequest(StrictModel):
    name: str = Field(min_length=2, max_length=60)
    scopes: list[str] = Field(default_factory=lambda: ["ops:view"], max_length=20)
    ttlDays: int | None = Field(default=90, ge=1, le=3650)


class UnlockLoginRequest(StrictModel):
    username: str = Field(min_length=1, max_length=64)
    clientIp: str = Field(default="", max_length=64)
