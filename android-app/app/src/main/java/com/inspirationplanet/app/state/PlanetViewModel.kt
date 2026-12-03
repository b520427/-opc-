package com.inspirationplanet.app.state

import android.app.Application
import android.content.ContentResolver
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.inspirationplanet.app.data.AnnouncementItem
import com.inspirationplanet.app.data.ApiException
import com.inspirationplanet.app.data.CertApplicationItem
import com.inspirationplanet.app.data.ChatMessageItem
import com.inspirationplanet.app.data.HotDiscussionItem
import com.inspirationplanet.app.data.MeOverviewResponse
import com.inspirationplanet.app.data.MentorCandidateItem
import com.inspirationplanet.app.data.MessageThreadItem
import com.inspirationplanet.app.data.MetaOptionsResponse
import com.inspirationplanet.app.data.PlanetApiClient
import com.inspirationplanet.app.data.PostDraft
import com.inspirationplanet.app.data.PostItem
import com.inspirationplanet.app.data.SessionStore
import com.inspirationplanet.app.data.ShelfArticleRow
import com.inspirationplanet.app.data.UserBrief
import com.inspirationplanet.app.data.UserProfile
import com.inspirationplanet.app.data.WorkDraft
import com.inspirationplanet.app.data.WorkItem
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

enum class MainTab(val label: String) {
    HOME("首页"),
    PLAZA("广场"),
    FORUM("论坛"),
    MINE("我的")
}

enum class ForumSubTab(val label: String) {
    COMMUNITY("社区"),
    MESSAGES("私信"),
    ACTIVITY("互动")
}

sealed interface AppScreen {
    data class WorkDetail(val workId: String) : AppScreen
    data class PostDetail(val postId: String) : AppScreen
    data class Chat(val peerId: String, val peerName: String = "") : AppScreen
    data object PublishWork : AppScreen
    data object ComposePost : AppScreen
    data object Certifications : AppScreen
    data class ShelfDetail(val kind: String, val title: String) : AppScreen
    data object MentorCandidates : AppScreen
    data object Settings : AppScreen
    data object Opinion : AppScreen
    data class Auth(val hint: String = "") : AppScreen
}

data class PlanetUiState(
    val baseUrl: String = "",
    val serverHealthy: Boolean? = null,
    val serverVersion: String = "",
    val isLoggedIn: Boolean = false,
    val currentUser: UserProfile? = null,
    val activeTab: MainTab = MainTab.HOME,
    val backStack: List<AppScreen> = emptyList(),
    val showComposeSheet: Boolean = false,
    val showServerDialog: Boolean = false,
    val toastMessage: String? = null,
    val toastIsError: Boolean = false,
    val meta: MetaOptionsResponse = MetaOptionsResponse(
        colleges = listOf("地球科学学院", "艺术学院", "信息工程学院", "管理学院", "宝石与材料学院"),
        workTypes = listOf("智能体", "网页", "工作流", "Skill", "安卓应用"),
        postKinds = listOf("观点评价", "比赛组队", "经验分享")
    ),
    // Home
    val homeMode: String = "hot",
    val homeRank: String = "hot",
    val homeDays: Int = 7,
    val homeLoading: Boolean = false,
    val homeError: String? = null,
    val announcements: List<AnnouncementItem> = emptyList(),
    val hotDiscussions: List<HotDiscussionItem> = emptyList(),
    val homeWorks: List<WorkItem> = emptyList(),
    // Plaza & Search
    val plazaLoading: Boolean = false,
    val plazaQuery: String = "",
    val plazaEditingSearch: Boolean = false,
    val plazaWorkType: String = "",
    val plazaCollege: String = "",
    val plazaDelivery: String = "",
    val plazaSort: String = "hot",
    val plazaDays: Int = 7,
    val plazaWorks: List<WorkItem> = emptyList(),
    val plazaTotal: Int = 0,
    val hotKeywords: List<String> = emptyList(),
    val searchHistory: List<String> = emptyList(),
    // Work Detail
    val workDetailLoading: Boolean = false,
    val currentWorkDetail: WorkItem? = null,
    // Forum & Messages
    val forumSubTab: ForumSubTab = ForumSubTab.COMMUNITY,
    val forumKind: String = "",
    val postsLoading: Boolean = false,
    val posts: List<PostItem> = emptyList(),
    val postDetailLoading: Boolean = false,
    val currentPostDetail: PostItem? = null,
    val threadsLoading: Boolean = false,
    val threads: List<MessageThreadItem> = emptyList(),
    val chatLoading: Boolean = false,
    val chatPeer: UserBrief? = null,
    val chatMessages: List<ChatMessageItem> = emptyList(),
    // Mine & Shelf
    val mineLoading: Boolean = false,
    val mineOverview: MeOverviewResponse? = null,
    val mineShelfTab: Int = 0,
    val myWorks: List<WorkItem> = emptyList(),
    val myArticles: List<ShelfArticleRow> = emptyList(),
    val shelfDetailLoading: Boolean = false,
    val shelfDetailWorks: List<WorkItem> = emptyList(),
    // Certifications & Mentors
    val certsLoading: Boolean = false,
    val certApplications: List<CertApplicationItem> = emptyList(),
    val studentVerified: Boolean = false,
    val verifiedBadge: String = "none",
    val verifiedLabel: String = "",
    val mentorsLoading: Boolean = false,
    val mentorCandidates: List<MentorCandidateItem> = emptyList(),
    // Drafts & Actions
    val workDraft: WorkDraft = WorkDraft(),
    val postDraft: PostDraft = PostDraft(),
    val authBusy: Boolean = false,
    val actionBusy: Boolean = false
) {
    val unreadMessagesCount: Int
        get() = mineOverview?.counts?.unreadMessages ?: threads.sumOf { it.unread }

    val draftCount: Int
        get() = (if (workDraft.isNotEmpty) 1 else 0) + (if (postDraft.isNotEmpty) 1 else 0)
}

class PlanetViewModel(application: Application) : AndroidViewModel(application) {
    val sessionStore = SessionStore(application)
    val api = PlanetApiClient(
        baseUrlProvider = { sessionStore.getBaseUrl() },
        tokenProvider = { sessionStore.getAccessToken() }
    )

    private val _uiState = MutableStateFlow(
        PlanetUiState(
            baseUrl = sessionStore.getBaseUrl(),
            searchHistory = sessionStore.getSearchHistory(),
            workDraft = sessionStore.getWorkDraft(),
            postDraft = sessionStore.getPostDraft()
        )
    )
    val uiState: StateFlow<PlanetUiState> = _uiState.asStateFlow()

    init {
        bootstrap()
    }

    fun bootstrap() {
        viewModelScope.launch {
            checkServerHealth()
            loadMetaOptions()
            restoreSessionIfPresent()
            loadHomeFeed()
            loadPlazaWorks()
            loadHotSearch()
            loadPosts()
        }
    }

    fun clearToast() {
        _uiState.update { it.copy(toastMessage = null) }
    }

    fun showToast(message: String, isError: Boolean = false) {
        _uiState.update { it.copy(toastMessage = message, toastIsError = isError) }
    }

    fun openServerDialog(show: Boolean) {
        _uiState.update { it.copy(showServerDialog = show) }
    }

    fun updateBaseUrl(rawUrl: String) {
        val normalized = SessionStore.normalizeUrl(rawUrl)
        sessionStore.saveBaseUrl(normalized)
        _uiState.update { it.copy(baseUrl = normalized, showServerDialog = false) }
        showToast("已切换后端地址：$normalized")
        bootstrap()
    }

    fun checkServerHealth() {
        viewModelScope.launch {
            runCatching { api.health() }
                .onSuccess { res ->
                    _uiState.update { it.copy(serverHealthy = true, serverVersion = res.version) }
                }
                .onFailure {
                    _uiState.update { it.copy(serverHealthy = false) }
                }
        }
    }

    private suspend fun loadMetaOptions() {
        runCatching { api.metaOptions() }
            .onSuccess { opts ->
                _uiState.update { it.copy(meta = opts) }
            }
    }

    private suspend fun restoreSessionIfPresent() {
        val token = sessionStore.getAccessToken()
        if (token.isBlank()) {
            _uiState.update { it.copy(isLoggedIn = false, currentUser = null) }
            return
        }
        runCatching { api.me() }
            .onSuccess { res ->
                _uiState.update {
                    it.copy(
                        isLoggedIn = true,
                        currentUser = res.user,
                        studentVerified = res.user.studentVerified,
                        verifiedBadge = res.user.verifiedBadge,
                        verifiedLabel = res.user.verifiedLabel
                    )
                }
                loadMineOverview()
                loadMessageThreads()
            }
            .onFailure { err ->
                if (err is ApiException && err.statusCode == 401) {
                    sessionStore.clearSession()
                    _uiState.update { it.copy(isLoggedIn = false, currentUser = null) }
                }
            }
    }

    // --- Navigation ---

    fun selectTab(tab: MainTab) {
        _uiState.update { it.copy(activeTab = tab, backStack = emptyList(), showComposeSheet = false) }
        when (tab) {
            MainTab.HOME -> loadHomeFeed()
            MainTab.PLAZA -> {
                if (_uiState.value.plazaWorks.isEmpty()) loadPlazaWorks()
            }
            MainTab.FORUM -> {
                loadPosts()
                if (_uiState.value.isLoggedIn) loadMessageThreads()
            }
            MainTab.MINE -> {
                if (_uiState.value.isLoggedIn) {
                    loadMineOverview()
                    loadMyShelfData()
                }
            }
        }
    }

    fun selectForumSubTab(subTab: ForumSubTab) {
        if (subTab == ForumSubTab.MESSAGES && !_uiState.value.isLoggedIn) {
            pushScreen(AppScreen.Auth("登录后查看私信会话"))
            return
        }
        _uiState.update { it.copy(activeTab = MainTab.FORUM, forumSubTab = subTab, backStack = emptyList()) }
        when (subTab) {
            ForumSubTab.COMMUNITY -> loadPosts()
            ForumSubTab.MESSAGES -> loadMessageThreads()
            ForumSubTab.ACTIVITY -> {
                if (_uiState.value.isLoggedIn) loadMineOverview()
            }
        }
    }

    fun openInbox() {
        if (!_uiState.value.isLoggedIn) {
            pushScreen(AppScreen.Auth("登录后查看校园私信"))
            return
        }
        _uiState.update { it.copy(activeTab = MainTab.FORUM, forumSubTab = ForumSubTab.MESSAGES, backStack = emptyList()) }
        loadMessageThreads()
    }

    fun toggleComposeSheet(show: Boolean) {
        _uiState.update { it.copy(showComposeSheet = show) }
    }

    fun pushScreen(screen: AppScreen) {
        _uiState.update { it.copy(backStack = it.backStack + screen, showComposeSheet = false) }
        when (screen) {
            is AppScreen.WorkDetail -> loadWorkDetail(screen.workId)
            is AppScreen.PostDetail -> loadPostDetail(screen.postId)
            is AppScreen.Chat -> loadChatMessages(screen.peerId)
            is AppScreen.Certifications -> loadCertifications()
            is AppScreen.ShelfDetail -> loadShelfDetail(screen.kind)
            is AppScreen.MentorCandidates -> loadMentorCandidates()
            else -> Unit
        }
    }

    fun popScreen(): Boolean {
        val stack = _uiState.value.backStack
        if (stack.isEmpty()) return false
        _uiState.update { it.copy(backStack = stack.dropLast(1)) }
        return true
    }

    fun requireAuthThen(hint: String, action: () -> Unit) {
        if (_uiState.value.isLoggedIn) {
            action()
        } else {
            pushScreen(AppScreen.Auth(hint))
        }
    }

    // --- Auth ---

    fun login(username: String, password: String) {
        if (username.isBlank() || password.isBlank()) {
            showToast("请输入账号和密码", isError = true)
            return
        }
        viewModelScope.launch {
            _uiState.update { it.copy(authBusy = true) }
            runCatching { api.login(username.trim(), password) }
                .onSuccess { res ->
                    sessionStore.saveAccessToken(res.accessToken)
                    _uiState.update {
                        val popped = if (it.backStack.lastOrNull() is AppScreen.Auth) it.backStack.dropLast(1) else it.backStack
                        it.copy(
                            authBusy = false,
                            isLoggedIn = true,
                            currentUser = res.user,
                            studentVerified = res.user.studentVerified,
                            verifiedBadge = res.user.verifiedBadge,
                            verifiedLabel = res.user.verifiedLabel,
                            backStack = popped
                        )
                    }
                    showToast("欢迎回来，${res.user.name}")
                    loadHomeFeed()
                    loadMineOverview()
                    loadMyShelfData()
                    loadMessageThreads()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(authBusy = false) }
                    showToast(err.message ?: "登录失败", isError = true)
                }
        }
    }

    fun register(username: String, password: String, name: String, school: String) {
        if (username.trim().length < 3 || password.length < 6 || name.isBlank()) {
            showToast("请填写完整信息（账号≥3位，密码≥6位）", isError = true)
            return
        }
        viewModelScope.launch {
            _uiState.update { it.copy(authBusy = true) }
            runCatching { api.register(username.trim(), password, name.trim(), school.trim()) }
                .onSuccess { res ->
                    sessionStore.saveAccessToken(res.accessToken)
                    _uiState.update {
                        val popped = if (it.backStack.lastOrNull() is AppScreen.Auth) it.backStack.dropLast(1) else it.backStack
                        it.copy(
                            authBusy = false,
                            isLoggedIn = true,
                            currentUser = res.user,
                            studentVerified = res.user.studentVerified,
                            verifiedBadge = res.user.verifiedBadge,
                            verifiedLabel = res.user.verifiedLabel,
                            backStack = popped
                        )
                    }
                    showToast("注册成功，欢迎来到灵感星球")
                    loadMineOverview()
                    loadHomeFeed()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(authBusy = false) }
                    showToast(err.message ?: "注册失败", isError = true)
                }
        }
    }

    fun logout() {
        viewModelScope.launch {
            runCatching { api.logout() }
            sessionStore.clearSession()
            _uiState.update {
                it.copy(
                    isLoggedIn = false,
                    currentUser = null,
                    mineOverview = null,
                    threads = emptyList(),
                    myWorks = emptyList(),
                    myArticles = emptyList(),
                    backStack = emptyList(),
                    activeTab = MainTab.HOME
                )
            }
            showToast("已安全退出登录")
            loadHomeFeed()
        }
    }

    fun changePassword(oldPassword: String, newPassword: String, onDone: () -> Unit) {
        if (newPassword.length < 6) {
            showToast("新密码至少 6 位", isError = true)
            return
        }
        viewModelScope.launch {
            _uiState.update { it.copy(actionBusy = true) }
            runCatching { api.changePassword(oldPassword, newPassword) }
                .onSuccess { res ->
                    if (res.accessToken.isNotBlank()) {
                        sessionStore.saveAccessToken(res.accessToken)
                    }
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast("密码已更新，旧设备令牌已失效")
                    onDone()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast(err.message ?: "修改密码失败", isError = true)
                }
        }
    }

    fun updateProfile(name: String, school: String, bio: String, onDone: () -> Unit) {
        viewModelScope.launch {
            _uiState.update { it.copy(actionBusy = true) }
            runCatching { api.updateProfile(name.trim(), school.trim(), bio.trim()) }
                .onSuccess { res ->
                    _uiState.update { it.copy(actionBusy = false, currentUser = res.user) }
                    loadMineOverview()
                    showToast("个人资料已更新")
                    onDone()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast(err.message ?: "更新失败", isError = true)
                }
        }
    }

    // --- Home ---

    fun setHomeMode(mode: String) {
        _uiState.update { it.copy(homeMode = mode) }
        loadHomeFeed()
    }

    fun setHomeRank(rank: String) {
        _uiState.update { it.copy(homeRank = rank) }
        loadHomeFeed()
    }

    fun setHomeDays(days: Int) {
        _uiState.update { it.copy(homeDays = days) }
        loadHomeFeed()
    }

    fun loadHomeFeed() {
        val state = _uiState.value
        viewModelScope.launch {
            _uiState.update { it.copy(homeLoading = true, homeError = null) }
            runCatching { api.homeFeed(state.homeMode, state.homeRank, state.homeDays) }
                .onSuccess { res ->
                    _uiState.update {
                        it.copy(
                            homeLoading = false,
                            homeError = null,
                            serverHealthy = true,
                            announcements = res.announcements,
                            hotDiscussions = res.hotDiscussions,
                            homeWorks = res.works
                        )
                    }
                }
                .onFailure { err ->
                    _uiState.update {
                        it.copy(homeLoading = false, homeError = err.message ?: "首页加载失败")
                    }
                }
        }
    }

    fun handleAnnouncementAction(item: AnnouncementItem) {
        when (item.actionType) {
            "profile-plaza" -> selectTab(MainTab.PLAZA)
            "publish-work" -> requireAuthThen("登录后发布校园 AI 作品") { pushScreen(AppScreen.PublishWork) }
            "forum" -> selectTab(MainTab.FORUM)
            else -> selectTab(MainTab.PLAZA)
        }
    }

    // --- Plaza & Search ---

    fun loadHotSearch() {
        viewModelScope.launch {
            runCatching { api.searchHot() }
                .onSuccess { res ->
                    _uiState.update { it.copy(hotKeywords = res.hot) }
                }
        }
    }

    fun setPlazaEditingSearch(editing: Boolean) {
        _uiState.update { it.copy(plazaEditingSearch = editing) }
    }

    fun submitPlazaSearch(query: String) {
        val trimmed = query.trim()
        if (trimmed.isNotEmpty()) {
            sessionStore.addSearchHistory(trimmed)
        }
        _uiState.update {
            it.copy(
                plazaQuery = trimmed,
                plazaEditingSearch = false,
                searchHistory = sessionStore.getSearchHistory()
            )
        }
        loadPlazaWorks()
    }

    fun clearSearchHistory() {
        sessionStore.clearSearchHistory()
        _uiState.update { it.copy(searchHistory = emptyList()) }
    }

    fun setPlazaWorkType(type: String) {
        _uiState.update { it.copy(plazaWorkType = type) }
        loadPlazaWorks()
    }

    fun setPlazaSort(sort: String) {
        _uiState.update { it.copy(plazaSort = sort) }
        loadPlazaWorks()
    }

    fun setPlazaDays(days: Int) {
        _uiState.update { it.copy(plazaDays = days) }
        loadPlazaWorks()
    }

    fun applyPlazaFilters(college: String, delivery: String) {
        _uiState.update { it.copy(plazaCollege = college, plazaDelivery = delivery) }
        loadPlazaWorks()
    }

    fun loadPlazaWorks() {
        val st = _uiState.value
        viewModelScope.launch {
            _uiState.update { it.copy(plazaLoading = true) }
            runCatching {
                api.listWorks(
                    q = st.plazaQuery,
                    workType = st.plazaWorkType,
                    college = st.plazaCollege,
                    delivery = st.plazaDelivery,
                    sort = st.plazaSort,
                    days = st.plazaDays
                )
            }
                .onSuccess { res ->
                    _uiState.update {
                        it.copy(plazaLoading = false, plazaWorks = res.items, plazaTotal = res.total)
                    }
                }
                .onFailure { err ->
                    _uiState.update { it.copy(plazaLoading = false) }
                    showToast(err.message ?: "广场加载失败", isError = true)
                }
        }
    }

    // --- Work Detail & Interactions ---

    fun loadWorkDetail(workId: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(workDetailLoading = true) }
            runCatching { api.workDetail(workId) }
                .onSuccess { res ->
                    _uiState.update { it.copy(workDetailLoading = false, currentWorkDetail = res.work) }
                }
                .onFailure { err ->
                    _uiState.update { it.copy(workDetailLoading = false) }
                    showToast(err.message ?: "作品详情加载失败", isError = true)
                }
        }
    }

    fun toggleWorkLike(workId: String) {
        requireAuthThen("登录后可点赞支持作品") {
            viewModelScope.launch {
                runCatching { api.toggleWorkLike(workId) }
                    .onSuccess { res ->
                        _uiState.update { state ->
                            val updatedDetail = state.currentWorkDetail?.takeIf { it.id == workId }?.let { work ->
                                work.copy(
                                    metrics = work.metrics.copy(likes = res.likes),
                                    viewer = work.viewer.copy(liked = res.liked)
                                )
                            } ?: state.currentWorkDetail
                            state.copy(currentWorkDetail = updatedDetail)
                        }
                        showToast(if (res.liked) "已点赞作品" else "已取消点赞")
                        loadMineOverview()
                    }
                    .onFailure { err -> showToast(err.message ?: "操作失败", isError = true) }
            }
        }
    }

    fun toggleWorkSave(workId: String) {
        requireAuthThen("登录后可收藏作品") {
            viewModelScope.launch {
                runCatching { api.toggleWorkSave(workId) }
                    .onSuccess { res ->
                        _uiState.update { state ->
                            val updatedDetail = state.currentWorkDetail?.takeIf { it.id == workId }?.let { work ->
                                work.copy(
                                    metrics = work.metrics.copy(saves = res.saves),
                                    viewer = work.viewer.copy(saved = res.saved)
                                )
                            } ?: state.currentWorkDetail
                            state.copy(currentWorkDetail = updatedDetail)
                        }
                        showToast(if (res.saved) "已收藏作品" else "已取消收藏")
                        loadMineOverview()
                    }
                    .onFailure { err -> showToast(err.message ?: "操作失败", isError = true) }
            }
        }
    }

    fun recordWorkTrial(workId: String) {
        if (!_uiState.value.isLoggedIn) return
        viewModelScope.launch {
            runCatching { api.recordWorkTrial(workId) }
                .onSuccess { loadMineOverview() }
        }
    }

    fun submitWorkReview(workId: String, rating: Int, content: String, onDone: () -> Unit) {
        requireAuthThen("登录后可提交作品评价") {
            if (content.isBlank()) {
                showToast("请输入评价内容", isError = true)
                return@requireAuthThen
            }
            viewModelScope.launch {
                _uiState.update { it.copy(actionBusy = true) }
                runCatching { api.submitWorkReview(workId, rating, content.trim()) }
                    .onSuccess {
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast("评价已发布")
                        loadWorkDetail(workId)
                        onDone()
                    }
                    .onFailure { err ->
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast(err.message ?: "评价发布失败", isError = true)
                    }
            }
        }
    }

    fun submitWorkFeedback(workId: String, summary: String, actualOutput: String, onDone: () -> Unit) {
        requireAuthThen("登录后可提交复测反馈") {
            if (summary.trim().length < 2) {
                showToast("请填写至少 2 个字的反馈摘要", isError = true)
                return@requireAuthThen
            }
            viewModelScope.launch {
                _uiState.update { it.copy(actionBusy = true) }
                runCatching { api.submitWorkFeedback(workId, summary.trim(), actualOutput.trim()) }
                    .onSuccess {
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast("复测反馈已提交给作者")
                        loadWorkDetail(workId)
                        onDone()
                    }
                    .onFailure { err ->
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast(err.message ?: "反馈提交失败", isError = true)
                    }
            }
        }
    }

    fun toggleMentorCandidate(work: WorkItem) {
        requireAuthThen("请以导师身份登录") {
            viewModelScope.launch {
                val remove = work.viewer.inCandidates
                runCatching {
                    if (remove) api.removeMentorCandidate(work.id)
                    else api.upsertMentorCandidate(work.id)
                }
                    .onSuccess {
                        showToast(if (remove) "已移出导师候选夹" else "已加入导师候选夹")
                        loadWorkDetail(work.id)
                        loadMineOverview()
                    }
                    .onFailure { err -> showToast(err.message ?: "仅导师/认证教职工可使用候选夹", isError = true) }
            }
        }
    }

    // --- Forum & Comments ---

    fun setForumKind(kind: String) {
        _uiState.update { it.copy(forumKind = kind) }
        loadPosts()
    }

    fun loadPosts() {
        val kind = _uiState.value.forumKind
        viewModelScope.launch {
            _uiState.update { it.copy(postsLoading = true) }
            runCatching { api.listPosts(kind = kind) }
                .onSuccess { res ->
                    _uiState.update { it.copy(postsLoading = false, posts = res.items) }
                }
                .onFailure { err ->
                    _uiState.update { it.copy(postsLoading = false) }
                    showToast(err.message ?: "论坛加载失败", isError = true)
                }
        }
    }

    fun loadPostDetail(postId: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(postDetailLoading = true) }
            runCatching { api.postDetail(postId) }
                .onSuccess { res ->
                    _uiState.update { it.copy(postDetailLoading = false, currentPostDetail = res.post) }
                }
                .onFailure { err ->
                    _uiState.update { it.copy(postDetailLoading = false) }
                    showToast(err.message ?: "帖子详情加载失败", isError = true)
                }
        }
    }

    fun togglePostLike(postId: String) {
        requireAuthThen("登录后点赞帖子") {
            viewModelScope.launch {
                runCatching { api.togglePostLike(postId) }
                    .onSuccess { res ->
                        _uiState.update { state ->
                            state.copy(
                                posts = state.posts.map { post ->
                                    if (post.id == postId) post.copy(likes = res.likes, viewer = post.viewer.copy(liked = res.liked)) else post
                                },
                                currentPostDetail = state.currentPostDetail?.let { detail ->
                                    if (detail.id == postId) detail.copy(likes = res.likes, viewer = detail.viewer.copy(liked = res.liked)) else detail
                                }
                            )
                        }
                    }
                    .onFailure { err -> showToast(err.message ?: "操作失败", isError = true) }
            }
        }
    }

    fun togglePostSave(postId: String) {
        requireAuthThen("登录后收藏帖子") {
            viewModelScope.launch {
                runCatching { api.togglePostSave(postId) }
                    .onSuccess { res ->
                        _uiState.update { state ->
                            state.copy(
                                posts = state.posts.map { post ->
                                    if (post.id == postId) post.copy(saves = res.saves, viewer = post.viewer.copy(saved = res.saved)) else post
                                },
                                currentPostDetail = state.currentPostDetail?.let { detail ->
                                    if (detail.id == postId) detail.copy(saves = res.saves, viewer = detail.viewer.copy(saved = res.saved)) else detail
                                }
                            )
                        }
                        showToast(if (res.saved) "已收藏帖子" else "已取消收藏")
                    }
                    .onFailure { err -> showToast(err.message ?: "操作失败", isError = true) }
            }
        }
    }

    fun submitComment(
        postId: String,
        content: String,
        parentId: String? = null,
        replyToUserId: String? = null,
        onDone: () -> Unit
    ) {
        requireAuthThen("登录后参与讨论") {
            if (content.isBlank()) {
                showToast("请输入评论内容", isError = true)
                return@requireAuthThen
            }
            viewModelScope.launch {
                _uiState.update { it.copy(actionBusy = true) }
                runCatching { api.createComment(postId, content.trim(), parentId, replyToUserId) }
                    .onSuccess {
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast("评论已发送")
                        loadPostDetail(postId)
                        loadPosts()
                        onDone()
                    }
                    .onFailure { err ->
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast(err.message ?: "评论发送失败", isError = true)
                    }
            }
        }
    }

    fun toggleCommentLike(postId: String, commentId: String) {
        requireAuthThen("登录后可点赞评论") {
            viewModelScope.launch {
                runCatching { api.toggleCommentLike(commentId) }
                    .onSuccess { loadPostDetail(postId) }
                    .onFailure { err -> showToast(err.message ?: "操作失败", isError = true) }
            }
        }
    }

    // --- Messages ---

    fun loadMessageThreads() {
        if (!_uiState.value.isLoggedIn) return
        viewModelScope.launch {
            _uiState.update { it.copy(threadsLoading = true) }
            runCatching { api.messageThreads() }
                .onSuccess { res ->
                    _uiState.update { it.copy(threadsLoading = false, threads = res.threads) }
                }
                .onFailure {
                    _uiState.update { it.copy(threadsLoading = false) }
                }
        }
    }

    fun loadChatMessages(peerId: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(chatLoading = true) }
            runCatching { api.threadMessages(peerId) }
                .onSuccess { res ->
                    _uiState.update {
                        it.copy(chatLoading = false, chatPeer = res.peer, chatMessages = res.messages)
                    }
                    loadMessageThreads()
                    loadMineOverview()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(chatLoading = false) }
                    showToast(err.message ?: "对话加载失败", isError = true)
                }
        }
    }

    fun sendTextMessage(peerId: String, content: String, onDone: () -> Unit) {
        if (content.isBlank()) return
        viewModelScope.launch {
            _uiState.update { it.copy(actionBusy = true) }
            runCatching { api.sendMessage(peerId, kind = "text", content = content.trim()) }
                .onSuccess {
                    _uiState.update { it.copy(actionBusy = false) }
                    loadChatMessages(peerId)
                    onDone()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast(err.message ?: "发送失败", isError = true)
                }
        }
    }

    fun sendImageMessage(peerId: String, resolver: ContentResolver, uri: Uri) {
        viewModelScope.launch {
            _uiState.update { it.copy(actionBusy = true) }
            runCatching {
                val uploaded = uploadUriInternal(resolver, uri)
                api.sendMessage(peerId, kind = "image", content = "[图片]", mediaUrl = uploaded.url)
            }
                .onSuccess {
                    _uiState.update { it.copy(actionBusy = false) }
                    loadChatMessages(peerId)
                }
                .onFailure { err ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast(err.message ?: "图片发送失败", isError = true)
                }
        }
    }

    // --- Mine, Shelf, Certs, Mentors ---

    fun setMineShelfTab(index: Int) {
        _uiState.update { it.copy(mineShelfTab = index) }
    }

    fun loadMineOverview() {
        if (!_uiState.value.isLoggedIn) return
        viewModelScope.launch {
            _uiState.update { it.copy(mineLoading = true) }
            runCatching { api.meOverview() }
                .onSuccess { res ->
                    _uiState.update {
                        it.copy(
                            mineLoading = false,
                            mineOverview = res,
                            currentUser = res.user,
                            studentVerified = res.user.studentVerified,
                            verifiedBadge = res.user.verifiedBadge,
                            verifiedLabel = res.user.verifiedLabel
                        )
                    }
                }
                .onFailure {
                    _uiState.update { it.copy(mineLoading = false) }
                }
        }
    }

    fun loadMyShelfData() {
        if (!_uiState.value.isLoggedIn) return
        viewModelScope.launch {
            runCatching { api.meShelfWorks("works") }
                .onSuccess { res -> _uiState.update { it.copy(myWorks = res.items) } }
            runCatching { api.meShelfArticles() }
                .onSuccess { res -> _uiState.update { it.copy(myArticles = res.items) } }
        }
    }

    fun loadShelfDetail(kind: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(shelfDetailLoading = true) }
            runCatching { api.meShelfWorks(kind) }
                .onSuccess { res ->
                    _uiState.update { it.copy(shelfDetailLoading = false, shelfDetailWorks = res.items) }
                }
                .onFailure { err ->
                    _uiState.update { it.copy(shelfDetailLoading = false) }
                    showToast(err.message ?: "货架加载失败", isError = true)
                }
        }
    }

    fun loadCertifications() {
        if (!_uiState.value.isLoggedIn) return
        viewModelScope.launch {
            _uiState.update { it.copy(certsLoading = true) }
            runCatching { api.certificationsMe() }
                .onSuccess { res ->
                    _uiState.update {
                        it.copy(
                            certsLoading = false,
                            studentVerified = res.studentVerified,
                            verifiedBadge = res.verifiedBadge,
                            verifiedLabel = res.verifiedLabel,
                            certApplications = res.applications
                        )
                    }
                }
                .onFailure { err ->
                    _uiState.update { it.copy(certsLoading = false) }
                    showToast(err.message ?: "认证状态加载失败", isError = true)
                }
        }
    }

    fun submitCertification(kind: String, orgName: String, unitName: String, remark: String, onDone: () -> Unit) {
        if (orgName.isBlank() || unitName.isBlank()) {
            showToast("请填写学校/机构和院系/部门", isError = true)
            return
        }
        viewModelScope.launch {
            _uiState.update { it.copy(actionBusy = true) }
            runCatching { api.submitCertification(kind, orgName.trim(), unitName.trim(), remark.trim()) }
                .onSuccess {
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast("认证申请已提交，等待管理员审核")
                    loadCertifications()
                    loadMineOverview()
                    onDone()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast(err.message ?: "提交认证失败", isError = true)
                }
        }
    }

    fun loadMentorCandidates() {
        viewModelScope.launch {
            _uiState.update { it.copy(mentorsLoading = true) }
            runCatching { api.mentorCandidates() }
                .onSuccess { res ->
                    _uiState.update { it.copy(mentorsLoading = false, mentorCandidates = res.items) }
                }
                .onFailure { err ->
                    _uiState.update { it.copy(mentorsLoading = false, mentorCandidates = emptyList()) }
                    showToast(err.message ?: "候选夹仅面向导师/认证教职工开放", isError = true)
                }
        }
    }

    // --- Publish Work & Compose Post (with local drafts & image upload) ---

    fun updateWorkDraft(draft: WorkDraft) {
        sessionStore.saveWorkDraft(draft)
        _uiState.update { it.copy(workDraft = draft) }
    }

    fun clearWorkDraft() {
        sessionStore.clearWorkDraft()
        _uiState.update { it.copy(workDraft = WorkDraft()) }
    }

    fun updatePostDraft(draft: PostDraft) {
        sessionStore.savePostDraft(draft)
        _uiState.update { it.copy(postDraft = draft) }
    }

    fun clearPostDraft() {
        sessionStore.clearPostDraft()
        _uiState.update { it.copy(postDraft = PostDraft()) }
    }

    fun uploadImageUri(resolver: ContentResolver, uri: Uri, onUploaded: (String) -> Unit) {
        viewModelScope.launch {
            _uiState.update { it.copy(actionBusy = true) }
            runCatching { uploadUriInternal(resolver, uri) }
                .onSuccess { res ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast("图片上传成功")
                    onUploaded(res.url)
                }
                .onFailure { err ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast(err.message ?: "图片上传失败", isError = true)
                }
        }
    }

    private suspend fun uploadUriInternal(resolver: ContentResolver, uri: Uri) = withContext(Dispatchers.IO) {
        val mime = resolver.getType(uri) ?: "image/jpeg"
        val ext = when {
            mime.contains("png") -> "png"
            mime.contains("webp") -> "webp"
            mime.contains("gif") -> "gif"
            else -> "jpg"
        }
        val bytes = resolver.openInputStream(uri)?.use { it.readBytes() }
            ?: throw ApiException(0, "无法读取所选图片")
        if (bytes.size > 5 * 1024 * 1024) {
            throw ApiException(413, "单张图片不能超过 5MB")
        }
        api.uploadImage(bytes, "upload_${System.currentTimeMillis()}.$ext", mime)
    }

    fun publishWork(draft: WorkDraft) {
        if (draft.title.isBlank() || draft.shortDesc.isBlank() || draft.description.isBlank() || draft.entryUrl.isBlank()) {
            showToast("请填写作品名称、简介、详细说明与体验地址", isError = true)
            return
        }
        val tags = draft.tagsText.split(",", "，", " ", "#")
            .map { it.trim() }
            .filter { it.isNotEmpty() }
            .distinct()
            .take(10)
        val payload = mapOf<String, Any>(
            "title" to draft.title.trim(),
            "shortDesc" to draft.shortDesc.trim(),
            "description" to draft.description.trim(),
            "college" to draft.college,
            "workType" to draft.workType,
            "taskScene" to draft.taskScene.trim(),
            "delivery" to draft.delivery,
            "entryUrl" to draft.entryUrl.trim(),
            "coverKey" to draft.coverKey,
            "coverUrl" to draft.coverUrl.trim(),
            "tags" to tags,
            "version" to draft.version.ifBlank { "1.0" },
            "changelog" to draft.changelog.ifBlank { "首个版本发布" }
        )
        viewModelScope.launch {
            _uiState.update { it.copy(actionBusy = true) }
            runCatching { api.createWork(payload) }
                .onSuccess {
                    clearWorkDraft()
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast("作品已提交审核，可在「我的-作品」查看状态")
                    popScreen()
                    loadHomeFeed()
                    loadPlazaWorks()
                    loadMineOverview()
                    loadMyShelfData()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast(err.message ?: "作品发布失败", isError = true)
                }
        }
    }

    fun publishPost(draft: PostDraft) {
        if (draft.title.isBlank() || draft.content.isBlank()) {
            showToast("请填写帖子标题与正文", isError = true)
            return
        }
        viewModelScope.launch {
            _uiState.update { it.copy(actionBusy = true) }
            runCatching {
                api.createPost(
                    kind = draft.kind,
                    title = draft.title.trim(),
                    content = draft.content.trim(),
                    refWorkId = draft.refWorkId,
                    photos = draft.photos
                )
            }
                .onSuccess {
                    clearPostDraft()
                    _uiState.update { it.copy(actionBusy = false, activeTab = MainTab.FORUM, forumSubTab = ForumSubTab.COMMUNITY) }
                    showToast("帖子发布成功")
                    popScreen()
                    loadPosts()
                    loadMineOverview()
                    loadMyShelfData()
                }
                .onFailure { err ->
                    _uiState.update { it.copy(actionBusy = false) }
                    showToast(err.message ?: "发帖失败", isError = true)
                }
        }
    }

    fun submitReport(targetType: String, targetId: String, reason: String, detail: String, onDone: () -> Unit) {
        requireAuthThen("登录后提交举报") {
            viewModelScope.launch {
                _uiState.update { it.copy(actionBusy = true) }
                runCatching { api.submitReport(targetType, targetId, reason, detail.trim()) }
                    .onSuccess {
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast("举报已提交，运营团队将尽快核查")
                        onDone()
                    }
                    .onFailure { err ->
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast(err.message ?: "举报提交失败", isError = true)
                    }
            }
        }
    }

    fun submitOpinion(category: String, content: String, contact: String, onDone: () -> Unit) {
        requireAuthThen("登录后提交平台意见") {
            if (content.trim().length < 2) {
                showToast("请输入意见内容", isError = true)
                return@requireAuthThen
            }
            viewModelScope.launch {
                _uiState.update { it.copy(actionBusy = true) }
                runCatching { api.submitOpinion(category, content.trim(), contact.trim()) }
                    .onSuccess {
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast("感谢反馈，平台意见已收录")
                        onDone()
                    }
                    .onFailure { err ->
                        _uiState.update { it.copy(actionBusy = false) }
                        showToast(err.message ?: "提交失败", isError = true)
                    }
            }
        }
    }
}
