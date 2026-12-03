package com.inspirationplanet.app.data

import com.google.gson.Gson
import com.google.gson.JsonParser
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException
import java.util.concurrent.TimeUnit

class ApiException(
    val statusCode: Int,
    override val message: String
) : IOException(message)

class PlanetApiClient(
    private val baseUrlProvider: () -> String,
    private val tokenProvider: () -> String
) {
    private val gson = Gson()
    private val jsonMediaType = "application/json; charset=utf-8".toMediaType()

    val httpClient: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(20, TimeUnit.SECONDS)
        .writeTimeout(25, TimeUnit.SECONDS)
        .build()

    private fun buildUrl(path: String, query: Map<String, String?> = emptyMap()): String {
        val root = baseUrlProvider().trimEnd('/')
        val builder = "$root$path".toHttpUrl().newBuilder()
        for ((key, value) in query) {
            if (!value.isNullOrBlank()) {
                builder.addQueryParameter(key, value)
            }
        }
        return builder.build().toString()
    }

    private suspend fun <T> execute(
        method: String,
        path: String,
        clazz: Class<T>,
        query: Map<String, String?> = emptyMap(),
        body: Any? = null
    ): T = withContext(Dispatchers.IO) {
        val url = buildUrl(path, query)
        val reqBuilder = Request.Builder()
            .url(url)
            .header("Accept", "application/json")

        val token = tokenProvider().trim()
        if (token.isNotEmpty()) {
            reqBuilder.header("Authorization", "Bearer $token")
        }

        val reqBody = when {
            body != null -> gson.toJson(body).toRequestBody(jsonMediaType)
            method in listOf("POST", "PUT", "PATCH") -> "{}".toRequestBody(jsonMediaType)
            else -> null
        }
        reqBuilder.method(method, reqBody)

        val response = try {
            httpClient.newCall(reqBuilder.build()).execute()
        } catch (err: IOException) {
            throw ApiException(0, "无法连接后端服务，请检查服务地址（${baseUrlProvider()}）与网络")
        }

        response.use { res ->
            val raw = res.body?.string().orEmpty()
            if (!res.isSuccessful) {
                val detail = extractErrorDetail(raw) ?: "请求失败 (${res.code})"
                throw ApiException(res.code, detail)
            }
            if (clazz == Unit::class.java) {
                @Suppress("UNCHECKED_CAST")
                return@withContext Unit as T
            }
            gson.fromJson(raw, clazz)
        }
    }

    private fun extractErrorDetail(raw: String): String? {
        if (raw.isBlank()) return null
        return runCatching {
            val obj = JsonParser.parseString(raw).asJsonObject
            val detail = obj.get("detail") ?: return null
            when {
                detail.isJsonPrimitive -> detail.asString
                detail.isJsonArray && detail.asJsonArray.size() > 0 -> {
                    val first = detail.asJsonArray[0].asJsonObject
                    first.get("msg")?.asString ?: detail.toString()
                }
                else -> detail.toString()
            }
        }.getOrNull()
    }

    suspend fun health(): HealthResponse = execute("GET", "/api/v1/health", HealthResponse::class.java)

    suspend fun metaOptions(): MetaOptionsResponse = execute("GET", "/api/v1/meta/options", MetaOptionsResponse::class.java)

    suspend fun login(username: String, password: String): AuthResponse =
        execute("POST", "/api/v1/auth/login", AuthResponse::class.java, body = mapOf("username" to username, "password" to password))

    suspend fun register(username: String, password: String, name: String, school: String): AuthResponse =
        execute(
            "POST",
            "/api/v1/auth/register",
            AuthResponse::class.java,
            body = mapOf("username" to username, "password" to password, "name" to name, "school" to school)
        )

    suspend fun logout() {
        execute("POST", "/api/v1/auth/logout", Unit::class.java)
    }

    suspend fun changePassword(oldPassword: String, newPassword: String): AuthResponse =
        execute(
            "POST",
            "/api/v1/auth/change-password",
            AuthResponse::class.java,
            body = mapOf("oldPassword" to oldPassword, "newPassword" to newPassword)
        )

    suspend fun me(): UserWrapResponse = execute("GET", "/api/v1/me", UserWrapResponse::class.java)

    suspend fun updateProfile(name: String, school: String, bio: String): UserWrapResponse =
        execute(
            "PATCH",
            "/api/v1/me",
            UserWrapResponse::class.java,
            body = mapOf("name" to name, "school" to school, "bio" to bio)
        )

    suspend fun meOverview(): MeOverviewResponse = execute("GET", "/api/v1/me/overview", MeOverviewResponse::class.java)

    suspend fun meShelfWorks(kind: String): ShelfWorksResponse =
        execute("GET", "/api/v1/me/shelf/$kind", ShelfWorksResponse::class.java)

    suspend fun meShelfArticles(): ShelfArticlesResponse =
        execute("GET", "/api/v1/me/shelf/articles", ShelfArticlesResponse::class.java)

    suspend fun homeFeed(mode: String = "hot", rank: String = "hot", days: Int = 7): HomeFeedResponse =
        execute(
            "GET",
            "/api/v1/home/feed",
            HomeFeedResponse::class.java,
            query = mapOf("mode" to mode, "rank" to rank, "days" to days.toString())
        )

    suspend fun listWorks(
        q: String = "",
        workType: String = "",
        college: String = "",
        delivery: String = "",
        sort: String = "hot",
        days: Int = 7
    ): WorksListResponse = execute(
        "GET",
        "/api/v1/works",
        WorksListResponse::class.java,
        query = mapOf(
            "q" to q,
            "workType" to workType,
            "college" to college,
            "delivery" to delivery,
            "sort" to sort,
            "days" to days.toString()
        )
    )

    suspend fun searchHot(): SearchHotResponse = execute("GET", "/api/v1/search/hot", SearchHotResponse::class.java)

    suspend fun workDetail(workId: String): WorkDetailResponse =
        execute("GET", "/api/v1/works/$workId", WorkDetailResponse::class.java)

    suspend fun createWork(payload: Map<String, Any>): WorkDetailResponse =
        execute("POST", "/api/v1/works", WorkDetailResponse::class.java, body = payload)

    suspend fun toggleWorkLike(workId: String): LikeToggleResponse =
        execute("POST", "/api/v1/works/$workId/like", LikeToggleResponse::class.java)

    suspend fun toggleWorkSave(workId: String): SaveToggleResponse =
        execute("POST", "/api/v1/works/$workId/save", SaveToggleResponse::class.java)

    suspend fun recordWorkTrial(workId: String) {
        execute("POST", "/api/v1/works/$workId/trial", Unit::class.java)
    }

    suspend fun submitWorkReview(workId: String, rating: Int, content: String) {
        execute(
            "POST",
            "/api/v1/works/$workId/reviews",
            Unit::class.java,
            body = mapOf("rating" to rating, "content" to content)
        )
    }

    suspend fun submitWorkFeedback(workId: String, summary: String, actualOutput: String = "") {
        execute(
            "POST",
            "/api/v1/works/$workId/feedback",
            Unit::class.java,
            body = mapOf("summary" to summary, "actualOutput" to actualOutput)
        )
    }

    suspend fun mentorCandidates(): MentorCandidatesResponse =
        execute("GET", "/api/v1/mentors/candidates", MentorCandidatesResponse::class.java)

    suspend fun upsertMentorCandidate(workId: String, status: String = "待指导", note: String = "") {
        execute(
            "PUT",
            "/api/v1/mentors/candidates/$workId",
            Unit::class.java,
            body = mapOf("status" to status, "note" to note)
        )
    }

    suspend fun removeMentorCandidate(workId: String) {
        execute("DELETE", "/api/v1/mentors/candidates/$workId", Unit::class.java)
    }

    suspend fun listPosts(kind: String = "", q: String = ""): PostsListResponse =
        execute(
            "GET",
            "/api/v1/posts",
            PostsListResponse::class.java,
            query = mapOf("kind" to kind, "q" to q)
        )

    suspend fun postDetail(postId: String): PostDetailResponse =
        execute("GET", "/api/v1/posts/$postId", PostDetailResponse::class.java)

    suspend fun createPost(
        kind: String,
        title: String,
        content: String,
        refWorkId: String = "",
        photos: List<String> = emptyList()
    ): PostDetailResponse = execute(
        "POST",
        "/api/v1/posts",
        PostDetailResponse::class.java,
        body = mapOf(
            "kind" to kind,
            "title" to title,
            "content" to content,
            "refWorkId" to refWorkId,
            "photos" to photos
        )
    )

    suspend fun togglePostLike(postId: String): LikeToggleResponse =
        execute("POST", "/api/v1/posts/$postId/like", LikeToggleResponse::class.java)

    suspend fun togglePostSave(postId: String): SaveToggleResponse =
        execute("POST", "/api/v1/posts/$postId/save", SaveToggleResponse::class.java)

    suspend fun createComment(
        postId: String,
        content: String,
        parentId: String? = null,
        replyToUserId: String? = null
    ) {
        val payload = mutableMapOf<String, Any>("content" to content)
        if (!parentId.isNullOrBlank()) payload["parentId"] = parentId
        if (!replyToUserId.isNullOrBlank()) payload["replyToUserId"] = replyToUserId
        execute("POST", "/api/v1/posts/$postId/comments", Unit::class.java, body = payload)
    }

    suspend fun toggleCommentLike(commentId: String): LikeToggleResponse =
        execute("POST", "/api/v1/comments/$commentId/like", LikeToggleResponse::class.java)

    suspend fun messageThreads(): ThreadsListResponse =
        execute("GET", "/api/v1/messages/threads", ThreadsListResponse::class.java)

    suspend fun threadMessages(peerId: String): ThreadMessagesResponse =
        execute("GET", "/api/v1/messages/threads/$peerId", ThreadMessagesResponse::class.java)

    suspend fun sendMessage(
        peerId: String,
        kind: String = "text",
        content: String = "",
        mediaUrl: String = ""
    ) {
        execute(
            "POST",
            "/api/v1/messages/threads/$peerId",
            Unit::class.java,
            body = mapOf("kind" to kind, "content" to content, "mediaUrl" to mediaUrl)
        )
    }

    suspend fun certificationsMe(): CertificationsMeResponse =
        execute("GET", "/api/v1/certifications/me", CertificationsMeResponse::class.java)

    suspend fun submitCertification(kind: String, orgName: String, unitName: String, remark: String) {
        execute(
            "POST",
            "/api/v1/certifications",
            Unit::class.java,
            body = mapOf("kind" to kind, "orgName" to orgName, "unitName" to unitName, "remark" to remark)
        )
    }

    suspend fun submitReport(targetType: String, targetId: String, reason: String, detail: String) {
        execute(
            "POST",
            "/api/v1/reports",
            Unit::class.java,
            body = mapOf("targetType" to targetType, "targetId" to targetId, "reason" to reason, "detail" to detail)
        )
    }

    suspend fun submitOpinion(category: String, content: String, contact: String) {
        execute(
            "POST",
            "/api/v1/opinions",
            Unit::class.java,
            body = mapOf("category" to category, "content" to content, "contact" to contact)
        )
    }

    suspend fun uploadImage(bytes: ByteArray, fileName: String, mimeType: String): UploadResponse =
        withContext(Dispatchers.IO) {
            val url = buildUrl("/api/v1/uploads")
            val part = MultipartBody.Builder()
                .setType(MultipartBody.FORM)
                .addFormDataPart(
                    "file",
                    fileName,
                    bytes.toRequestBody(mimeType.toMediaType())
                )
                .build()

            val reqBuilder = Request.Builder()
                .url(url)
                .post(part)
            val token = tokenProvider().trim()
            if (token.isNotEmpty()) {
                reqBuilder.header("Authorization", "Bearer $token")
            }
            val response = try {
                httpClient.newCall(reqBuilder.build()).execute()
            } catch (err: IOException) {
                throw ApiException(0, "图片上传失败，请检查网络连接")
            }
            response.use { res ->
                val raw = res.body?.string().orEmpty()
                if (!res.isSuccessful) {
                    throw ApiException(res.code, extractErrorDetail(raw) ?: "图片上传失败 (${res.code})")
                }
                gson.fromJson(raw, UploadResponse::class.java)
            }
        }
}
