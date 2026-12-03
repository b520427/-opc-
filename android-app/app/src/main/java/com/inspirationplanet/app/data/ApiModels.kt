package com.inspirationplanet.app.data

import com.google.gson.annotations.SerializedName

data class HealthResponse(
    val status: String = "",
    val service: String = "",
    val version: String = ""
)

data class AuthResponse(
    val accessToken: String = "",
    val tokenType: String = "Bearer",
    val user: UserProfile = UserProfile()
)

data class UserWrapResponse(
    val user: UserProfile = UserProfile()
)

data class UserProfile(
    val id: String = "",
    val username: String = "",
    val name: String = "",
    val initial: String = "",
    val role: String = "student",
    val adminRole: String = "",
    val orgId: String = "",
    val school: String = "",
    val bio: String = "",
    val avatarColor: String = "#2d9bf8",
    val avatarUrl: String = "",
    val studentVerified: Boolean = false,
    val verifiedBadge: String = "none",
    val verifiedLabel: String = "",
    val status: String = "active",
    val createdAt: Long = 0L,
    val updatedAt: Long = 0L
)

data class UserBrief(
    val id: String = "",
    val name: String = "",
    val initial: String = "",
    val role: String = "student",
    val school: String = "",
    val avatarColor: String = "#2d9bf8",
    val avatarUrl: String = "",
    val verifiedBadge: String = "none",
    val verifiedLabel: String = ""
)

data class AnnouncementItem(
    val id: String = "",
    val title: String = "",
    val line1: String = "",
    val line2: String = "",
    val copyLines: List<String> = emptyList(),
    val artKey: String = "hero",
    val coverUrl: String = "",
    val actionType: String = "profile-plaza",
    val actionLabel: String = "去看看",
    val theme: String = "discover",
    val sortOrder: Int = 0
)

data class HotDiscussionItem(
    val id: String = "",
    val title: String = "",
    val kind: String = "",
    @SerializedName("ref_work_id") val refWorkId: String = "",
    @SerializedName("likes_base") val likesBase: Int = 0,
    @SerializedName("created_at") val createdAt: Long = 0L
)

data class WorkMetrics(
    val heat7d: Int = 0,
    val rise7d: Int = 0,
    val reuse7d: Int = 0,
    val users30d: Int = 0,
    val repeat30d: Int = 0,
    val ratingAvg: Double = 0.0,
    val ratingCount: Int = 0,
    val likes: Int = 0,
    val saves: Int = 0
)

data class WorkViewerState(
    val liked: Boolean = false,
    val saved: Boolean = false,
    val inCandidates: Boolean = false
)

data class WorkVersionItem(
    val id: Long = 0L,
    val version: String = "1.0",
    val changelog: String = "",
    @SerializedName("created_at") val createdAt: Long = 0L
)

data class WorkReviewItem(
    val id: Long = 0L,
    val userId: String = "",
    val authorName: String = "",
    val authorInitial: String = "",
    val authorColor: String = "#2d9bf8",
    val verifiedBadge: String = "none",
    val rating: Int = 5,
    val content: String = "",
    val createdAt: Long = 0L
)

data class WorkFeedbackItem(
    val id: Long = 0L,
    val userId: String = "",
    val authorName: String = "",
    val version: String = "",
    val summary: String = "",
    val actualOutput: String = "",
    val status: String = "",
    val createdAt: Long = 0L
)

data class WorkItem(
    val id: String = "",
    val authorId: String = "",
    val author: UserBrief = UserBrief(),
    val title: String = "",
    val shortDesc: String = "",
    val description: String = "",
    val college: String = "",
    val workType: String = "",
    val taskScene: String = "",
    val delivery: String = "web",
    val entryUrl: String = "",
    val coverKey: String = "field",
    val coverUrl: String = "",
    val tags: List<String> = emptyList(),
    val version: String = "1.0",
    val changelog: String = "",
    val sourceNote: String = "",
    val licenseNote: String = "",
    val limitsNote: String = "",
    val exportAllowed: Boolean = true,
    val status: String = "published",
    val featured: Boolean = false,
    val nominated: Boolean = false,
    val metrics: WorkMetrics = WorkMetrics(),
    val viewer: WorkViewerState = WorkViewerState(),
    val versions: List<WorkVersionItem> = emptyList(),
    val reviews: List<WorkReviewItem> = emptyList(),
    val feedbacks: List<WorkFeedbackItem> = emptyList(),
    val createdAt: Long = 0L,
    val updatedAt: Long = 0L
)

data class HomeFeedResponse(
    val mode: String = "hot",
    val rank: String = "hot",
    val days: Int = 7,
    val announcements: List<AnnouncementItem> = emptyList(),
    val hotDiscussions: List<HotDiscussionItem> = emptyList(),
    val works: List<WorkItem> = emptyList()
)

data class WorksListResponse(
    val total: Int = 0,
    val items: List<WorkItem> = emptyList()
)

data class WorkDetailResponse(
    val work: WorkItem = WorkItem()
)

data class SearchHotResponse(
    val hot: List<String> = emptyList(),
    val history: List<String> = emptyList()
)

data class MetaOptionsResponse(
    val colleges: List<String> = emptyList(),
    val workTypes: List<String> = emptyList(),
    val postKinds: List<String> = emptyList()
)

data class LikeToggleResponse(
    val liked: Boolean = false,
    val likes: Int = 0
)

data class SaveToggleResponse(
    val saved: Boolean = false,
    val saves: Int = 0
)

data class PostRefWork(
    val id: String = "",
    val title: String = "",
    @SerializedName("work_type") val workType: String = "",
    val college: String = "",
    @SerializedName("cover_key") val coverKey: String = "field",
    @SerializedName("cover_url") val coverUrl: String = ""
)

data class PostViewerState(
    val liked: Boolean = false,
    val saved: Boolean = false
)

data class CommentItem(
    val id: String = "",
    val postId: String = "",
    val parentId: String? = null,
    val author: UserBrief = UserBrief(),
    val replyTo: UserBrief? = null,
    val content: String = "",
    val likes: Int = 0,
    val viewerLiked: Boolean = false,
    val createdAt: Long = 0L,
    val replies: List<CommentItem> = emptyList()
)

data class PostItem(
    val id: String = "",
    val kind: String = "观点评价",
    val title: String = "",
    val content: String = "",
    val photos: List<String> = emptyList(),
    val refWorkId: String = "",
    val refWork: PostRefWork? = null,
    val author: UserBrief = UserBrief(),
    val status: String = "published",
    val isPinned: Boolean = false,
    val isHot: Boolean = false,
    val likes: Int = 0,
    val saves: Int = 0,
    val commentCount: Int = 0,
    val viewer: PostViewerState = PostViewerState(),
    val comments: List<CommentItem> = emptyList(),
    val createdAt: Long = 0L,
    val updatedAt: Long = 0L
)

data class PostsListResponse(
    val total: Int = 0,
    val items: List<PostItem> = emptyList()
)

data class PostDetailResponse(
    val post: PostItem = PostItem()
)

data class LastMessageBrief(
    val id: String = "",
    val kind: String = "text",
    val content: String = "",
    val mine: Boolean = false,
    val createdAt: Long = 0L
)

data class MessageThreadItem(
    val peer: UserBrief = UserBrief(),
    val lastMessage: LastMessageBrief = LastMessageBrief(),
    val unread: Int = 0
)

data class ThreadsListResponse(
    val threads: List<MessageThreadItem> = emptyList()
)

data class ChatMessageItem(
    val id: String = "",
    val mine: Boolean = false,
    val kind: String = "text",
    val content: String = "",
    val mediaUrl: String = "",
    val refWorkId: String = "",
    val createdAt: Long = 0L
)

data class ThreadMessagesResponse(
    val peer: UserBrief = UserBrief(),
    val messages: List<ChatMessageItem> = emptyList()
)

data class MeOverviewStats(
    val works: Int = 0,
    val articles: Int = 0,
    val receivedLikes: Int = 0
)

data class MeOverviewCounts(
    val candidates: Int = 0,
    val threads: Int = 0,
    val unreadMessages: Int = 0,
    val liked: Int = 0,
    val saved: Int = 0,
    val recent: Int = 0
)

data class CertApplicationItem(
    val id: String = "",
    @SerializedName("user_id") val userId: String = "",
    val kind: String = "student",
    @SerializedName("org_name") val orgName: String = "",
    @SerializedName("unit_name") val unitName: String = "",
    val remark: String = "",
    val status: String = "pending",
    @SerializedName("review_note") val reviewNote: String = "",
    @SerializedName("created_at") val createdAt: Long = 0L,
    @SerializedName("reviewed_at") val reviewedAt: Long = 0L
)

data class MeOverviewResponse(
    val user: UserProfile = UserProfile(),
    val stats: MeOverviewStats = MeOverviewStats(),
    val counts: MeOverviewCounts = MeOverviewCounts(),
    val latestCert: CertApplicationItem? = null
)

data class ShelfWorksResponse(
    val kind: String = "works",
    val items: List<WorkItem> = emptyList()
)

data class ShelfArticleRow(
    val id: String = "",
    val kind: String = "观点评价",
    val title: String = "",
    val content: String = "",
    val status: String = "published",
    @SerializedName("likes_base") val likesBase: Int = 0,
    @SerializedName("created_at") val createdAt: Long = 0L
)

data class ShelfArticlesResponse(
    val kind: String = "articles",
    val items: List<ShelfArticleRow> = emptyList()
)

data class CertificationsMeResponse(
    val studentVerified: Boolean = false,
    val verifiedBadge: String = "none",
    val verifiedLabel: String = "",
    val applications: List<CertApplicationItem> = emptyList()
)

data class MentorCandidateItem(
    @SerializedName("work_id") val workId: String = "",
    val title: String = "",
    @SerializedName("short_desc") val shortDesc: String = "",
    val college: String = "",
    @SerializedName("work_type") val workType: String = "",
    val status: String = "待指导",
    val note: String = "",
    @SerializedName("due_date") val dueDate: String = "",
    @SerializedName("updated_at") val updatedAt: Long = 0L
)

data class MentorCandidatesResponse(
    val items: List<MentorCandidateItem> = emptyList()
)

data class UploadResponse(
    val url: String = "",
    val size: Long = 0L,
    val uploadedBy: String = ""
)

data class WorkDraft(
    val title: String = "",
    val shortDesc: String = "",
    val description: String = "",
    val college: String = "信息工程学院",
    val workType: String = "智能体",
    val taskScene: String = "",
    val delivery: String = "web",
    val entryUrl: String = "",
    val coverKey: String = "field",
    val coverUrl: String = "",
    val tagsText: String = "",
    val version: String = "1.0",
    val changelog: String = "首个版本发布",
    val updatedAt: Long = 0L
) {
    val isNotEmpty: Boolean
        get() = title.isNotBlank() || shortDesc.isNotBlank() || description.isNotBlank() || entryUrl.isNotBlank()
}

data class PostDraft(
    val kind: String = "观点评价",
    val title: String = "",
    val content: String = "",
    val refWorkId: String = "",
    val photos: List<String> = emptyList(),
    val updatedAt: Long = 0L
) {
    val isNotEmpty: Boolean
        get() = title.isNotBlank() || content.isNotBlank() || photos.isNotEmpty()
}
