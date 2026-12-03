package com.inspirationplanet.app.ui.screens

import androidx.annotation.DrawableRes
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.AuthorAvatar
import com.inspirationplanet.app.ui.components.BlueVerifiedBadge
import com.inspirationplanet.app.ui.components.EditProfileDialog
import com.inspirationplanet.app.ui.components.MascotEmptyState
import com.inspirationplanet.app.ui.components.WorkGridCard
import com.inspirationplanet.app.ui.components.formatRelativeTime
import com.inspirationplanet.app.ui.theme.PlanetColors
import okhttp3.OkHttpClient

@Composable
fun MineScreen(
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onOpenAuth: () -> Unit,
    onOpenSettings: () -> Unit,
    onUpdateProfile: (name: String, school: String, bio: String, onDone: () -> Unit) -> Unit,
    onOpenMentors: () -> Unit,
    onOpenInbox: () -> Unit,
    onOpenCertifications: () -> Unit,
    onOpenShelfDetail: (kind: String, title: String) -> Unit,
    onSelectShelfTab: (Int) -> Unit,
    onOpenWork: (String) -> Unit,
    onOpenPost: (String) -> Unit,
    onPublishWork: () -> Unit,
    onComposePost: () -> Unit
) {
    var showEditProfile by remember { mutableStateOf(false) }
    val user = state.currentUser
    val stats = state.mineOverview?.stats
    val counts = state.mineOverview?.counts

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.TopAuraBrush)
    ) {
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding(),
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 104.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            // Hero Profile Banner Card with 3D mascot companion
            item {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(22.dp))
                        .background(Color.White)
                ) {
                    Image(
                        painter = painterResource(id = R.drawable.bg_mine_banner),
                        contentDescription = null,
                        contentScale = ContentScale.Crop,
                        modifier = Modifier.matchParentSize(),
                        alpha = 0.45f
                    )
                    Column(modifier = Modifier.padding(16.dp)) {
                        if (!state.isLoggedIn || user == null) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Text("登录灵感星球", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                                    Text("管理你的 AI 作品、校园认证、点赞收藏与私信", fontSize = 12.sp, color = PlanetColors.InkSecondary)
                                    Spacer(modifier = Modifier.height(4.dp))
                                    Button(
                                        onClick = onOpenAuth,
                                        shape = RoundedCornerShape(999.dp),
                                        colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                                        contentPadding = PaddingValues(horizontal = 18.dp, vertical = 8.dp)
                                    ) {
                                        Text("立即登录 / 注册", fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                                    }
                                }
                                IconButton(onClick = onOpenSettings) {
                                    Icon(Icons.Outlined.Settings, contentDescription = "设置", tint = PlanetColors.InkPrimary)
                                }
                            }
                        } else {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                AuthorAvatar(user.initial, user.avatarColor, size = 50.dp, fontSizeSp = 20)
                                Spacer(modifier = Modifier.width(12.dp))
                                Column(modifier = Modifier.weight(1f)) {
                                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                                        Text(user.name, fontSize = 18.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                                        BlueVerifiedBadge(user.verifiedBadge, user.verifiedLabel, showSchoolPill = false)
                                    }
                                    Text(
                                        text = user.verifiedLabel.ifBlank { user.school.ifBlank { "校园创作者" } },
                                        fontSize = 12.sp,
                                        color = PlanetColors.InkSecondary
                                    )
                                }
                                Surface(
                                    onClick = { showEditProfile = true },
                                    color = Color.White.copy(alpha = 0.92f),
                                    shape = RoundedCornerShape(999.dp),
                                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                                ) {
                                    Row(
                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                                    ) {
                                        Icon(Icons.Outlined.Edit, contentDescription = null, tint = PlanetColors.PrimaryBlue, modifier = Modifier.size(13.dp))
                                        Text("编辑资料", fontSize = 12.sp, color = PlanetColors.InkPrimary, fontWeight = FontWeight.Medium)
                                    }
                                }
                                IconButton(onClick = onOpenSettings, modifier = Modifier.size(36.dp)) {
                                    Icon(Icons.Outlined.Settings, contentDescription = "设置", tint = PlanetColors.InkSecondary, modifier = Modifier.size(20.dp))
                                }
                            }

                            Spacer(modifier = Modifier.height(16.dp))
                            Row(
                                horizontalArrangement = Arrangement.spacedBy(18.dp),
                                verticalAlignment = Alignment.Bottom
                            ) {
                                ProfileMetricInline(stats?.works ?: 0, "作品")
                                ProfileMetricInline(stats?.articles ?: 0, "文章")
                                ProfileMetricInline(stats?.receivedLikes ?: 0, "获赞")
                            }
                        }
                    }

                    Image(
                        painter = painterResource(id = R.drawable.pose_mine_companion),
                        contentDescription = null,
                        contentScale = ContentScale.Fit,
                        modifier = Modifier
                            .size(78.dp)
                            .align(Alignment.BottomEnd)
                            .offset(x = (-6).dp, y = 4.dp)
                    )
                }
            }

            // 2-col 3D Quick Action Cards (导师候选夹 / 我的私信)
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Quick3DCard(
                        iconRes = R.drawable.icon3d_mentors,
                        title = "导师候选夹",
                        subtitle = "${counts?.candidates ?: 0} 件作品",
                        onClick = onOpenMentors,
                        modifier = Modifier.weight(1f)
                    )
                    Quick3DCard(
                        iconRes = R.drawable.icon3d_inbox,
                        title = "我的私信",
                        subtitle = "${counts?.threads ?: 0} 个会话",
                        badgeCount = counts?.unreadMessages ?: 0,
                        onClick = onOpenInbox,
                        modifier = Modifier.weight(1f)
                    )
                }
            }

            // Certification Card with 3D Shield Icon
            item {
                Surface(
                    onClick = onOpenCertifications,
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(0.9.dp, PlanetColors.BorderHairline),
                    shadowElevation = 1.dp,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Image(
                            painter = painterResource(id = R.drawable.icon3d_cert),
                            contentDescription = "身份认证",
                            modifier = Modifier.size(38.dp),
                            contentScale = ContentScale.Fit
                        )
                        Column(modifier = Modifier.weight(1f)) {
                            Text("身份认证", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                            Text(
                                text = when {
                                    state.verifiedBadge == "school" || state.verifiedBadge == "company" ->
                                        "已获得官方蓝标认证 · ${state.verifiedLabel}"
                                    state.studentVerified ->
                                        "已完成校园身份认证，可发布作品"
                                    else ->
                                        "完成校园认证，解锁作品发布"
                                },
                                fontSize = 12.sp,
                                color = PlanetColors.InkSecondary,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                        Surface(
                            color = if (state.studentVerified) PlanetColors.SuccessSoft else PlanetColors.PrimaryBlueSoft,
                            shape = RoundedCornerShape(999.dp)
                        ) {
                            Text(
                                text = if (state.studentVerified) "查看" else "去认证",
                                color = if (state.studentVerified) PlanetColors.SuccessGreen else PlanetColors.PrimaryBlue,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                                modifier = Modifier.padding(horizontal = 11.dp, vertical = 5.dp)
                            )
                        }
                    }
                }
            }

            // 3-col 3D Shelf Shortcuts (我的点赞 / 我的收藏 / 浏览足迹)
            item {
                Surface(
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(0.9.dp, PlanetColors.BorderHairline),
                    shadowElevation = 1.dp,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 14.dp, horizontal = 8.dp),
                        horizontalArrangement = Arrangement.SpaceEvenly
                    ) {
                        Shelf3DShortcut(
                            iconRes = R.drawable.icon3d_liked,
                            title = "我的点赞",
                            countText = "${counts?.liked ?: 0} 件",
                            onClick = { onOpenShelfDetail("liked", "我的点赞") },
                            modifier = Modifier.weight(1f)
                        )
                        Shelf3DShortcut(
                            iconRes = R.drawable.icon3d_saved,
                            title = "我的收藏",
                            countText = "${counts?.saved ?: 0} 件",
                            onClick = { onOpenShelfDetail("saved", "我的收藏") },
                            modifier = Modifier.weight(1f)
                        )
                        Shelf3DShortcut(
                            iconRes = R.drawable.icon3d_recent,
                            title = "浏览足迹",
                            countText = "${counts?.recent ?: 0} 条",
                            onClick = { onOpenShelfDetail("recent", "浏览足迹") },
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
            }

            // Content Shelf Card (作品 / 文章 / 草稿) with 3D mascot empty state
            item {
                Surface(
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(20.dp),
                    border = BorderStroke(0.9.dp, PlanetColors.BorderHairline),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(modifier = Modifier.padding(14.dp)) {
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            listOf(
                                Triple(0, "作品", state.myWorks.size),
                                Triple(1, "文章", state.myArticles.size),
                                Triple(2, "草稿", state.draftCount)
                            ).forEach { (idx, label, count) ->
                                val active = state.mineShelfTab == idx
                                Surface(
                                    onClick = { onSelectShelfTab(idx) },
                                    color = if (active) PlanetColors.PrimaryBlueSoft else Color.Transparent,
                                    shape = RoundedCornerShape(999.dp)
                                ) {
                                    Text(
                                        text = "$label $count",
                                        color = if (active) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary,
                                        fontSize = 13.sp,
                                        fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp)
                                    )
                                }
                            }
                        }

                        Spacer(modifier = Modifier.height(10.dp))

                        when (state.mineShelfTab) {
                            0 -> {
                                if (state.myWorks.isEmpty()) {
                                    MascotEmptyState(
                                        mascotRes = R.drawable.pose_empty_works,
                                        title = "暂无作品",
                                        subtitle = "发布你的校园 AI 作品，让同学体验与交流",
                                        actionLabel = "去发布作品 >",
                                        onAction = onPublishWork
                                    )
                                } else {
                                    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                        state.myWorks.chunked(2).forEach { pair ->
                                            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                                WorkGridCard(
                                                    work = pair[0],
                                                    baseUrl = state.baseUrl,
                                                    httpClient = httpClient,
                                                    showTypeOverlay = true,
                                                    onClick = { onOpenWork(pair[0].id) },
                                                    modifier = Modifier.weight(1f)
                                                )
                                                if (pair.size > 1) {
                                                    WorkGridCard(
                                                        work = pair[1],
                                                        baseUrl = state.baseUrl,
                                                        httpClient = httpClient,
                                                        showTypeOverlay = true,
                                                        onClick = { onOpenWork(pair[1].id) },
                                                        modifier = Modifier.weight(1f)
                                                    )
                                                } else {
                                                    Spacer(modifier = Modifier.weight(1f))
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                            1 -> {
                                if (state.myArticles.isEmpty()) {
                                    MascotEmptyState(
                                        mascotRes = R.drawable.pose_listen,
                                        title = "暂无帖子",
                                        subtitle = "去论坛分享创作思路或发起比赛组队",
                                        actionLabel = "去发帖讨论 >",
                                        onAction = onComposePost
                                    )
                                } else {
                                    Column {
                                        state.myArticles.forEachIndexed { idx, article ->
                                            if (idx > 0) HorizontalDivider(color = PlanetColors.BorderHairline)
                                            Row(
                                                modifier = Modifier
                                                    .fillMaxWidth()
                                                    .clickable { onOpenPost(article.id) }
                                                    .padding(vertical = 12.dp),
                                                verticalAlignment = Alignment.CenterVertically
                                            ) {
                                                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                                    Text(article.title, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                                    Text("${article.kind} · ${formatRelativeTime(article.createdAt)}", fontSize = 11.sp, color = PlanetColors.InkMuted)
                                                }
                                                Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, contentDescription = null, tint = PlanetColors.InkMuted)
                                            }
                                        }
                                    }
                                }
                            }
                            else -> {
                                if (state.draftCount == 0) {
                                    MascotEmptyState(
                                        mascotRes = R.drawable.pose_empty_works,
                                        title = "暂无本地草稿",
                                        subtitle = "发布作品或发帖时会自动保存草稿到本机"
                                    )
                                } else {
                                    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                        if (state.workDraft.isNotEmpty) {
                                            DraftItemRow(
                                                badge = "作品草稿",
                                                title = state.workDraft.title.ifBlank { "未命名作品草稿" },
                                                timeMs = state.workDraft.updatedAt,
                                                onClick = onPublishWork
                                            )
                                        }
                                        if (state.postDraft.isNotEmpty) {
                                            DraftItemRow(
                                                badge = "帖子草稿",
                                                title = state.postDraft.title.ifBlank { "未命名帖子草稿" },
                                                timeMs = state.postDraft.updatedAt,
                                                onClick = onComposePost
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (showEditProfile && user != null) {
        EditProfileDialog(
            initialName = user.name,
            initialSchool = user.school,
            initialBio = user.bio,
            colleges = state.meta.colleges,
            busy = state.actionBusy,
            onDismiss = { showEditProfile = false },
            onSave = { name, school, bio ->
                onUpdateProfile(name, school, bio) { showEditProfile = false }
            }
        )
    }
}

@Composable
private fun ProfileMetricInline(count: Int, label: String) {
    Row(verticalAlignment = Alignment.Bottom, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(count.toString(), fontSize = 16.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
        Text(label, fontSize = 12.sp, color = PlanetColors.InkSecondary)
    }
}

@Composable
private fun Quick3DCard(
    @DrawableRes iconRes: Int,
    title: String,
    subtitle: String,
    badgeCount: Int = 0,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        onClick = onClick,
        color = PlanetColors.SurfaceWhite,
        shape = RoundedCornerShape(18.dp),
        border = BorderStroke(0.9.dp, PlanetColors.BorderHairline),
        shadowElevation = 1.dp,
        modifier = modifier
    ) {
        Row(
            modifier = Modifier.padding(13.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Box {
                Image(
                    painter = painterResource(id = iconRes),
                    contentDescription = title,
                    modifier = Modifier.size(36.dp),
                    contentScale = ContentScale.Fit
                )
                if (badgeCount > 0) {
                    Box(
                        modifier = Modifier
                            .align(Alignment.TopEnd)
                            .size(9.dp)
                            .clip(CircleShape)
                            .background(PlanetColors.DangerRed)
                    )
                }
            }
            Column {
                Text(title, fontSize = 14.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                Text(subtitle, fontSize = 11.sp, color = PlanetColors.InkMuted)
            }
        }
    }
}

@Composable
private fun Shelf3DShortcut(
    @DrawableRes iconRes: Int,
    title: String,
    countText: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(12.dp))
            .clickable(onClick = onClick)
            .padding(vertical = 4.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(5.dp)
    ) {
        Image(
            painter = painterResource(id = iconRes),
            contentDescription = title,
            modifier = Modifier.size(38.dp),
            contentScale = ContentScale.Fit
        )
        Text(title, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
        Text(countText, fontSize = 11.sp, color = PlanetColors.InkMuted)
    }
}

@Composable
private fun DraftItemRow(
    badge: String,
    title: String,
    timeMs: Long,
    onClick: () -> Unit
) {
    Surface(
        onClick = onClick,
        color = PlanetColors.SurfaceSubtle,
        shape = RoundedCornerShape(14.dp),
        modifier = Modifier.fillMaxWidth()
    ) {
        Row(
            modifier = Modifier.padding(12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Surface(color = PlanetColors.PrimaryBlueSoft, shape = RoundedCornerShape(8.dp)) {
                Text(badge, fontSize = 11.sp, color = PlanetColors.PrimaryBlue, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp))
            }
            Column(modifier = Modifier.weight(1f)) {
                Text(title, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text("保存于 ${formatRelativeTime(timeMs)}", fontSize = 11.sp, color = PlanetColors.InkMuted)
            }
            Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, contentDescription = null, tint = PlanetColors.InkMuted)
        }
    }
}
