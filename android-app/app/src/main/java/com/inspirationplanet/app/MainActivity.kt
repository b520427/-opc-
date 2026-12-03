package com.inspirationplanet.app

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.inspirationplanet.app.state.AppScreen
import com.inspirationplanet.app.state.MainTab
import com.inspirationplanet.app.state.PlanetViewModel
import com.inspirationplanet.app.ui.components.CenterComposeSheet
import com.inspirationplanet.app.ui.components.CurvedFloatingBottomDock
import com.inspirationplanet.app.ui.components.ServerConfigDialog
import com.inspirationplanet.app.ui.screens.AuthScreen
import com.inspirationplanet.app.ui.screens.CertificationScreen
import com.inspirationplanet.app.ui.screens.ChatScreen
import com.inspirationplanet.app.ui.screens.ComposePostScreen
import com.inspirationplanet.app.ui.screens.ForumScreen
import com.inspirationplanet.app.ui.screens.HomeScreen
import com.inspirationplanet.app.ui.screens.MentorCandidatesScreen
import com.inspirationplanet.app.ui.screens.MineScreen
import com.inspirationplanet.app.ui.screens.OpinionScreen
import com.inspirationplanet.app.ui.screens.PlazaScreen
import com.inspirationplanet.app.ui.screens.PostDetailScreen
import com.inspirationplanet.app.ui.screens.PublishWorkScreen
import com.inspirationplanet.app.ui.screens.SettingsScreen
import com.inspirationplanet.app.ui.screens.ShelfDetailScreen
import com.inspirationplanet.app.ui.screens.WorkDetailScreen
import com.inspirationplanet.app.ui.theme.InspirationPlanetTheme
import com.inspirationplanet.app.ui.theme.PlanetColors
import kotlinx.coroutines.delay

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            InspirationPlanetTheme {
                InspirationPlanetRoot()
            }
        }
    }
}

@Composable
private fun InspirationPlanetRoot(vm: PlanetViewModel = viewModel()) {
    val state by vm.uiState.collectAsState()
    val context = LocalContext.current
    val topScreen = state.backStack.lastOrNull()

    BackHandler(enabled = topScreen != null || state.plazaEditingSearch) {
        when {
            topScreen != null -> vm.popScreen()
            state.plazaEditingSearch -> vm.setPlazaEditingSearch(false)
        }
    }

    LaunchedEffect(state.toastMessage) {
        if (state.toastMessage != null) {
            delay(2600L)
            vm.clearToast()
        }
    }

    Box(modifier = Modifier.fillMaxSize()) {
        if (topScreen == null) {
            when (state.activeTab) {
                MainTab.HOME -> HomeScreen(
                    state = state,
                    httpClient = vm.api.httpClient,
                    onModeChange = vm::setHomeMode,
                    onRankChange = vm::setHomeRank,
                    onDaysChange = vm::setHomeDays,
                    onOpenInbox = vm::openInbox,
                    onAnnouncementClick = vm::handleAnnouncementAction,
                    onOpenForum = { vm.selectTab(MainTab.FORUM) },
                    onOpenPost = { postId -> vm.pushScreen(AppScreen.PostDetail(postId)) },
                    onOpenWork = { workId -> vm.pushScreen(AppScreen.WorkDetail(workId)) },
                    onRetry = vm::bootstrap,
                    onOpenServerConfig = { vm.openServerDialog(true) }
                )
                MainTab.PLAZA -> PlazaScreen(
                    state = state,
                    httpClient = vm.api.httpClient,
                    onEditingSearchChange = vm::setPlazaEditingSearch,
                    onSubmitSearch = vm::submitPlazaSearch,
                    onClearHistory = vm::clearSearchHistory,
                    onWorkTypeChange = vm::setPlazaWorkType,
                    onSortChange = vm::setPlazaSort,
                    onDaysChange = vm::setPlazaDays,
                    onApplyFilters = vm::applyPlazaFilters,
                    onOpenInbox = vm::openInbox,
                    onOpenWork = { workId -> vm.pushScreen(AppScreen.WorkDetail(workId)) }
                )
                MainTab.FORUM -> ForumScreen(
                    state = state,
                    httpClient = vm.api.httpClient,
                    onSubTabChange = vm::selectForumSubTab,
                    onKindChange = vm::setForumKind,
                    onComposePost = { vm.requireAuthThen("登录后发帖参与讨论") { vm.pushScreen(AppScreen.ComposePost) } },
                    onOpenPost = { postId -> vm.pushScreen(AppScreen.PostDetail(postId)) },
                    onOpenWork = { workId -> vm.pushScreen(AppScreen.WorkDetail(workId)) },
                    onTogglePostLike = vm::togglePostLike,
                    onTogglePostSave = vm::togglePostSave,
                    onSharePost = { post ->
                        val shareIntent = Intent(Intent.ACTION_SEND).apply {
                            type = "text/plain"
                            putExtra(Intent.EXTRA_TEXT, "【灵感星球】${post.title}\n${post.content.take(120)}")
                        }
                        context.startActivity(Intent.createChooser(shareIntent, "分享帖子"))
                    },
                    onOpenChat = { peerId, peerName -> vm.pushScreen(AppScreen.Chat(peerId, peerName)) },
                    onOpenShelf = { kind, title ->
                        vm.requireAuthThen("登录后查看$title") { vm.pushScreen(AppScreen.ShelfDetail(kind, title)) }
                    }
                )
                MainTab.MINE -> MineScreen(
                    state = state,
                    httpClient = vm.api.httpClient,
                    onOpenAuth = { vm.pushScreen(AppScreen.Auth()) },
                    onOpenSettings = { vm.pushScreen(AppScreen.Settings) },
                    onUpdateProfile = vm::updateProfile,
                    onOpenMentors = {
                        vm.requireAuthThen("登录后查看导师候选夹") { vm.pushScreen(AppScreen.MentorCandidates) }
                    },
                    onOpenInbox = vm::openInbox,
                    onOpenCertifications = {
                        vm.requireAuthThen("登录后管理校园身份认证") { vm.pushScreen(AppScreen.Certifications) }
                    },
                    onOpenShelfDetail = { kind, title ->
                        vm.requireAuthThen("登录后查看$title") { vm.pushScreen(AppScreen.ShelfDetail(kind, title)) }
                    },
                    onSelectShelfTab = vm::setMineShelfTab,
                    onOpenWork = { workId -> vm.pushScreen(AppScreen.WorkDetail(workId)) },
                    onOpenPost = { postId -> vm.pushScreen(AppScreen.PostDetail(postId)) },
                    onPublishWork = { vm.requireAuthThen("登录后发布校园 AI 作品") { vm.pushScreen(AppScreen.PublishWork) } },
                    onComposePost = { vm.requireAuthThen("登录后发帖讨论") { vm.pushScreen(AppScreen.ComposePost) } }
                )
            }

            if (!state.plazaEditingSearch) {
                CurvedFloatingBottomDock(
                    activeTab = state.activeTab,
                    unreadCount = state.unreadMessagesCount,
                    onSelectTab = vm::selectTab,
                    onCenterPublish = { vm.toggleComposeSheet(true) },
                    modifier = Modifier.align(Alignment.BottomCenter)
                )
            }
        } else {
            when (topScreen) {
                is AppScreen.Auth -> AuthScreen(
                    hint = topScreen.hint,
                    baseUrl = state.baseUrl,
                    serverHealthy = state.serverHealthy,
                    busy = state.authBusy,
                    onBack = { vm.popScreen() },
                    onOpenServerConfig = { vm.openServerDialog(true) },
                    onLogin = vm::login,
                    onRegister = vm::register
                )
                is AppScreen.WorkDetail -> WorkDetailScreen(
                    state = state,
                    httpClient = vm.api.httpClient,
                    onBack = { vm.popScreen() },
                    onToggleLike = vm::toggleWorkLike,
                    onToggleSave = vm::toggleWorkSave,
                    onRecordTrial = vm::recordWorkTrial,
                    onToggleMentor = vm::toggleMentorCandidate,
                    onMessageAuthor = { peerId, peerName ->
                        vm.requireAuthThen("登录后给作者发私信") { vm.pushScreen(AppScreen.Chat(peerId, peerName)) }
                    },
                    onSubmitReview = vm::submitWorkReview,
                    onSubmitFeedback = vm::submitWorkFeedback,
                    onSubmitReport = { tid, reason, detail, onDone ->
                        vm.submitReport("work", tid, reason, detail, onDone)
                    },
                    onShowToast = vm::showToast
                )
                is AppScreen.PostDetail -> PostDetailScreen(
                    state = state,
                    httpClient = vm.api.httpClient,
                    onBack = { vm.popScreen() },
                    onOpenWork = { workId -> vm.pushScreen(AppScreen.WorkDetail(workId)) },
                    onTogglePostLike = vm::togglePostLike,
                    onTogglePostSave = vm::togglePostSave,
                    onToggleCommentLike = vm::toggleCommentLike,
                    onSubmitComment = vm::submitComment,
                    onSubmitReport = { tid, reason, detail, onDone ->
                        vm.submitReport("post", tid, reason, detail, onDone)
                    }
                )
                is AppScreen.Chat -> ChatScreen(
                    peerId = topScreen.peerId,
                    fallbackPeerName = topScreen.peerName,
                    state = state,
                    httpClient = vm.api.httpClient,
                    onBack = { vm.popScreen() },
                    onSendText = { text, onDone -> vm.sendTextMessage(topScreen.peerId, text, onDone) },
                    onSendImage = { uri -> vm.sendImageMessage(topScreen.peerId, context.contentResolver, uri) }
                )
                AppScreen.PublishWork -> PublishWorkScreen(
                    state = state,
                    httpClient = vm.api.httpClient,
                    onBack = { vm.popScreen() },
                    onDraftChange = vm::updateWorkDraft,
                    onClearDraft = vm::clearWorkDraft,
                    onUploadCover = { uri, onUploaded -> vm.uploadImageUri(context.contentResolver, uri, onUploaded) },
                    onSubmit = vm::publishWork,
                    onOpenCert = { vm.pushScreen(AppScreen.Certifications) }
                )
                AppScreen.ComposePost -> ComposePostScreen(
                    state = state,
                    httpClient = vm.api.httpClient,
                    onBack = { vm.popScreen() },
                    onDraftChange = vm::updatePostDraft,
                    onClearDraft = vm::clearPostDraft,
                    onUploadPhoto = { uri, onUploaded -> vm.uploadImageUri(context.contentResolver, uri, onUploaded) },
                    onSubmit = vm::publishPost
                )
                AppScreen.Certifications -> CertificationScreen(
                    state = state,
                    onBack = { vm.popScreen() },
                    onSubmit = vm::submitCertification
                )
                is AppScreen.ShelfDetail -> ShelfDetailScreen(
                    title = topScreen.title,
                    state = state,
                    httpClient = vm.api.httpClient,
                    onBack = { vm.popScreen() },
                    onOpenWork = { workId -> vm.pushScreen(AppScreen.WorkDetail(workId)) }
                )
                AppScreen.MentorCandidates -> MentorCandidatesScreen(
                    state = state,
                    onBack = { vm.popScreen() },
                    onOpenWork = { workId -> vm.pushScreen(AppScreen.WorkDetail(workId)) }
                )
                AppScreen.Settings -> SettingsScreen(
                    state = state,
                    onBack = { vm.popScreen() },
                    onOpenServerConfig = { vm.openServerDialog(true) },
                    onOpenOpinion = { vm.pushScreen(AppScreen.Opinion) },
                    onChangePassword = vm::changePassword,
                    onLogout = vm::logout
                )
                AppScreen.Opinion -> OpinionScreen(
                    busy = state.actionBusy,
                    onBack = { vm.popScreen() },
                    onSubmit = vm::submitOpinion
                )
            }
        }

        if (state.showComposeSheet) {
            CenterComposeSheet(
                onDismiss = { vm.toggleComposeSheet(false) },
                onPublishWork = {
                    vm.toggleComposeSheet(false)
                    vm.requireAuthThen("登录后发布校园 AI 作品") { vm.pushScreen(AppScreen.PublishWork) }
                },
                onComposePost = {
                    vm.toggleComposeSheet(false)
                    vm.requireAuthThen("登录后发帖讨论") { vm.pushScreen(AppScreen.ComposePost) }
                }
            )
        }

        if (state.showServerDialog) {
            ServerConfigDialog(
                currentUrl = state.baseUrl,
                onDismiss = { vm.openServerDialog(false) },
                onSave = vm::updateBaseUrl
            )
        }

        // Floating top toast banner
        AnimatedVisibility(
            visible = state.toastMessage != null,
            enter = slideInVertically { -it } + fadeIn(),
            exit = slideOutVertically { -it } + fadeOut(),
            modifier = Modifier
                .align(Alignment.TopCenter)
                .statusBarsPadding()
                .padding(top = 12.dp, start = 20.dp, end = 20.dp)
        ) {
            Surface(
                color = if (state.toastIsError) PlanetColors.DangerRed else PlanetColors.InkPrimary,
                shape = RoundedCornerShape(999.dp),
                shadowElevation = 6.dp
            ) {
                Text(
                    text = state.toastMessage.orEmpty(),
                    color = Color.White,
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Medium,
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 9.dp)
                )
            }
        }
    }
}
