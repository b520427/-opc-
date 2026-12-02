"""Pydantic v2 request schemas with strict input validation."""
from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field, field_validator

from . import config


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=6, max_length=72)
    name: str = Field(min_length=1, max_length=20)
    school: str = Field(default="信息工程学院", max_length=48)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=72)


class ChangePasswordRequest(BaseModel):
    oldPassword: str = Field(min_length=1, max_length=72)
    newPassword: str = Field(min_length=6, max_length=72)


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=20)
    school: str | None = Field(default=None, min_length=1, max_length=48)
    bio: str | None = Field(default=None, max_length=160)
    avatarUrl: str | None = Field(default=None, max_length=500)


class WorkCreateRequest(BaseModel):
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
        cleaned = value.strip()
        if not cleaned.startswith("https://"):
            raise ValueError("体验或下载地址必须使用 HTTPS 协议")
        return cleaned

    @field_validator("workType")
    @classmethod
    def validate_work_type(cls, value: str) -> str:
        if value not in config.WORK_TYPES:
            raise ValueError(f"作品类型必须是以下之一：{', '.join(config.WORK_TYPES)}")
        return value


class WorkUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=48)
    shortDesc: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, min_length=1, max_length=2000)
    college: str | None = Field(default=None, max_length=48)
    workType: str | None = Field(default=None, max_length=24)
    taskScene: str | None = Field(default=None, max_length=48)
    delivery: Literal["web", "android"] | None = None
    entryUrl: str | None = Field(default=None, max_length=500)
    coverUrl: str | None = Field(default=None, max_length=500)
    tags: list[str] | None = None
    version: str | None = Field(default=None, max_length=24)
    changelog: str | None = Field(default=None, max_length=300)
    exportAllowed: bool | None = None


class WorkReviewRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    content: str = Field(min_length=1, max_length=500)


class WorkFeedbackRequest(BaseModel):
    summary: str = Field(min_length=2, max_length=500)
    actualOutput: str = Field(default="", max_length=1000)


class PostCreateRequest(BaseModel):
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


class CommentCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=600)
    parentId: str | None = Field(default=None, max_length=64)
    replyToUserId: str | None = Field(default=None, max_length=64)


class MessageCreateRequest(BaseModel):
    kind: Literal["text", "image", "work"] = "text"
    content: str = Field(default="", max_length=1000)
    mediaUrl: str = Field(default="", max_length=500)
    refWorkId: str = Field(default="", max_length=64)


class CertCreateRequest(BaseModel):
    kind: Literal["student", "school", "company"]
    orgName: str = Field(min_length=1, max_length=64)
    unitName: str = Field(min_length=1, max_length=64)
    remark: str = Field(default="", max_length=300)


class MentorCandidateRequest(BaseModel):
    status: Literal["待指导", "指导中", "待复测", "已推荐"] = "待指导"
    note: str = Field(default="", max_length=600)
    dueDate: str = Field(default="", max_length=32)


class ReportCreateRequest(BaseModel):
    targetType: Literal["work", "post", "comment", "user"]
    targetId: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=1, max_length=64)
    detail: str = Field(default="", max_length=600)


class OpinionCreateRequest(BaseModel):
    category: str = Field(default="功能建议", max_length=32)
    content: str = Field(min_length=2, max_length=1000)
    contact: str = Field(default="", max_length=64)


# Admin schemas
class AdminWorkPatchRequest(BaseModel):
    status: Literal["published", "pending", "rejected", "offline"] | None = None
    featured: bool | None = None
    nominated: bool | None = None
    reviewNote: str = Field(default="", max_length=300)


class AdminCertReviewRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    reviewNote: str = Field(default="", max_length=300)


class AdminPostPatchRequest(BaseModel):
    status: Literal["published", "hidden", "deleted"] | None = None
    isPinned: bool | None = None
    isHot: bool | None = None
    note: str = Field(default="", max_length=300)


class AdminUserPatchRequest(BaseModel):
    role: Literal["student", "mentor", "enterprise", "admin"] | None = None
    status: Literal["active", "muted", "banned"] | None = None
    studentVerified: bool | None = None
    verifiedBadge: Literal["none", "school", "company"] | None = None
    verifiedLabel: str | None = Field(default=None, max_length=48)


class AnnouncementUpsertRequest(BaseModel):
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


class AdminReportResolveRequest(BaseModel):
    status: Literal["resolved", "dismissed"]
    handleNote: str = Field(default="", max_length=400)
    takedownTarget: bool = False


class AdminOpinionReplyRequest(BaseModel):
    status: Literal["open", "read", "replied"] = "replied"
    replyNote: str = Field(default="", max_length=400)
