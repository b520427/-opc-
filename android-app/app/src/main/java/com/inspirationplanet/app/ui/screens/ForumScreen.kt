package com.inspirationplanet.app.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material.icons.outlined.ChatBubbleOutline
import androidx.compose.material.icons.outlined.Create
import androidx.compose.material.icons.outlined.FavoriteBorder
import androidx.compose.material.icons.outlined.Share
import androidx.compose.material.icons.rounded.Bookmark
import androidx.compose.material.icons.rounded.Favorite
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.data.AssetResolver
import com.inspirationplanet.app.data.MessageThreadItem
import com.inspirationplanet.app.data.PostItem
import com.inspirationplanet.app.state.ForumSubTab
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.AuthorAvatar
import com.inspirationplanet.app.ui.components.BlueVerifiedBadge
import com.inspirationplanet.app.ui.components.MascotEmptyState
import com.inspirationplanet.app.ui.components.RemoteOrDrawableImage
import com.inspirationplanet.app.ui.components.formatRelativeTime
import com.inspirationplanet.app.ui.theme.PlanetColors
import okhttp3.OkHttpClient

@Composable
fun ForumScreen(
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onSubTabChange: (ForumSubTab) -> Unit,
    onKindChange: (String) -> Unit,
    onComposePost: () -> Unit,
    onOpenPost: (String) -> Unit,
    onOpenWork: (String) -> Unit,
    onTogglePostLike: (String) -> Unit,
    onTogglePostSave: (String) -> Unit,
    onSharePost: (PostItem) -> Unit,
    onOpenChat: (peerId: String, peerName: String) -> Unit,
    onOpenShelf: (kind: String, title: String) -> Unit
) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.TopAuraBrush)
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding()
        ) {
            // Commercial top segmented switcher (社区 / 私信 / 互动) + solid blue 发帖 CTA
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Surface(
                    color = Color.White.copy(alpha = 0.9f),
                    shape = RoundedCornerShape(999.dp),
                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                ) {
                    Row(
                        modifier = Modifier.padding(4.dp),
                        horizontalArrangement = Arrangement.spacedBy(2.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        ForumSubTab.entries.forEach { tab ->
                            val active = state.forumSubTab == tab
                            Surface(
                                onClick = { onSubTabChange(tab) },
                                color = if (active) Color(0xFFEAF2FF) else Color.Transparent,
                                shape = RoundedCornerShape(999.dp)
                            ) {
                                Row(
                                    modifier = Modifier.padding(horizontal = 13.dp, vertical = 6.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(4.dp)
                                ) {
                                    Text(
                                        text = tab.label,
                                        fontSize = 13.sp,
                                        fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                                        color = if (active) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary
                                    )
                                    if (tab == ForumSubTab.MESSAGES && state.unreadMessagesCount > 0) {
                                        Box(
                                            modifier = Modifier
                                                .clip(CircleShape)
                                                .background(PlanetColors.DangerRed)
                                                .padding(horizontal = 5.dp, vertical = 1.dp),
                                            contentAlignment = Alignment.Center
                                        ) {
                                            Text(
                                                text = state.unreadMessagesCount.coerceAtMost(99).toString(),
                                                color = Color.White,
                                                fontSize = 10.sp,
                                                fontWeight = FontWeight.Bold
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                Surface(
                    onClick = onComposePost,
                    color = PlanetColors.PrimaryBlue,
                    shape = RoundedCornerShape(999.dp),
                    shadowElevation = 2.dp
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 13.dp, vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Icon(Icons.Outlined.Create, contentDescription = null, tint = Color.White, modifier = Modifier.size(15.dp))
                        Text("发帖", color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }

            when (state.forumSubTab) {
                ForumSubTab.COMMUNITY -> {
                    // Kind filter pills
                    val kinds = listOf("" to "全部") + state.meta.postKinds.map { it to it }
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState())
                            .padding(horizontal = 16.dp, vertical = 4.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        kinds.forEach { (key, label) ->
                            val active = state.forumKind == key
                            Surface(
                                onClick = { onKindChange(key) },
                                color = if (active) PlanetColors.InkPrimary else Color.White,
                                shape = RoundedCornerShape(999.dp),
                                border = if (active) null else BorderStroke(1.dp, PlanetColors.BorderHairline)
                            ) {
                                Text(
                                    text = label,
                                    fontSize = 12.sp,
                                    fontWeight = if (active) FontWeight.SemiBold else FontWeight.Normal,
                                    color = if (active) Color.White else PlanetColors.InkSecondary,
                                    modifier = Modifier.padding(horizontal = 13.dp, vertical = 6.dp)
                                )
                            }
                        }
                    }

                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 100.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        if (state.postsLoading && state.posts.isEmpty()) {
                            item {
                                Box(modifier = Modifier.fillMaxWidth().padding(48.dp), contentAlignment = Alignment.Center) {
                                    CircularProgressIndicator(color = PlanetColors.PrimaryBlue)
                                }
                            }
                        } else if (state.posts.isEmpty()) {
                            item {
                                MascotEmptyState(
                                    mascotRes = R.drawable.pose_listen,
                                    title = "暂无社区讨论",
                                    subtitle = "发起第一个话题，和同学们交流校园 AI 创作心得",
                                    actionLabel = "立即发帖",
                                    onAction = onComposePost
                                )
                            }
                        } else {
                            items(state.posts, key = { it.id }) { post ->
                                ForumPostCard(
                                    post = post,
                                    baseUrl = state.baseUrl,
                                    httpClient = httpClient,
                                    onOpenPost = { onOpenPost(post.id) },
                                    onOpenWork = onOpenWork,
                                    onToggleLike = { onTogglePostLike(post.id) },
                                    onToggleSave = { onTogglePostSave(post.id) },
                                    onShare = { onSharePost(post) }
                                )
                            }
                        }
                    }
                }

                ForumSubTab.MESSAGES -> {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 100.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        if (state.threadsLoading && state.threads.isEmpty()) {
                            item {
                                Box(modifier = Modifier.fillMaxWidth().padding(48.dp), contentAlignment = Alignment.Center) {
                                    CircularProgressIndicator(color = PlanetColors.PrimaryBlue)
                                }
                            }
                        } else if (state.threads.isEmpty()) {
                            item {
                                MascotEmptyState(
                                    mascotRes = R.drawable.pose_listen,
                                    title = "暂无私信会话",
                                    subtitle = "在作品详情页点击「联系作者」即可发起私信交流"
                                )
                            }
                        } else {
                            items(state.threads, key = { it.peer.id }) { thread ->
                                MessageThreadCard(
                                    thread = thread,
                                    onClick = { onOpenChat(thread.peer.id, thread.peer.name) }
                                )
                            }
                        }
                    }
                }

                ForumSubTab.ACTIVITY -> {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 100.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        item {
                            Surface(
                                color = PlanetColors.SurfaceWhite,
                                shape = RoundedCornerShape(18.dp),
                                border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                            ) {
                                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                                    Text("我的互动概览", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceEvenly
                                    ) {
                                        ActivityStat("累计获赞", state.mineOverview?.stats?.receivedLikes ?: 0)
                                        ActivityStat("已点赞作品", state.mineOverview?.counts?.liked ?: 0)
                                        ActivityStat("已收藏作品", state.mineOverview?.counts?.saved ?: 0)
                                        ActivityStat("未读私信", state.unreadMessagesCount)
                                    }
                                }
                            }
                        }
                        item {
                            Surface(
                                color = PlanetColors.SurfaceWhite,
                                shape = RoundedCornerShape(18.dp),
                                border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                            ) {
                                Column {
                                    ActivityActionRow("查看我点赞的作品") { onOpenShelf("liked", "我的点赞") }
                                    HorizontalDivider(color = PlanetColors.BorderHairline)
                                    ActivityActionRow("查看我收藏的作品") { onOpenShelf("saved", "我的收藏") }
                                    HorizontalDivider(color = PlanetColors.BorderHairline)
                                    ActivityActionRow("查看最近试用足迹") { onOpenShelf("recent", "浏览足迹") }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ForumPostCard(
    post: PostItem,
    baseUrl: String,
    httpClient: OkHttpClient,
    onOpenPost: () -> Unit,
    onOpenWork: (String) -> Unit,
    onToggleLike: () -> Unit,
    onToggleSave: () -> Unit,
    onShare: () -> Unit
) {
    Surface(
        onClick = onOpenPost,
        color = PlanetColors.SurfaceWhite,
        shape = RoundedCornerShape(18.dp),
        border = BorderStroke(0.9.dp, PlanetColors.BorderHairline),
        shadowElevation = 1.5.dp,
        modifier = Modifier.fillMaxWidth()
    ) {
        Column(modifier = Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            // Header: Avatar + Name + BlueBadge + School + Time + Kind Tag
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    AuthorAvatar(post.author.initial, post.author.avatarColor, size = 34.dp, fontSizeSp = 14)
                    Column {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                            Text(post.author.name, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                            BlueVerifiedBadge(post.author.verifiedBadge, post.author.verifiedLabel)
                        }
                        Text(
                            text = "${post.author.school} · ${formatRelativeTime(post.createdAt)}",
                            fontSize = 11.sp,
                            color = PlanetColors.InkMuted
                        )
                    }
                }
                Surface(
                    color = when (post.kind) {
                        "比赛组队" -> Color(0xFFECFDF3)
                        "经验分享" -> Color(0xFFFFF7ED)
                        else -> PlanetColors.PrimaryBlueSoft
                    },
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Text(
                        text = post.kind,
                        fontSize = 11.sp,
                        fontWeight = FontWeight.Medium,
                        color = when (post.kind) {
                            "比赛组队" -> PlanetColors.SuccessGreen
                            "经验分享" -> PlanetColors.WarnAmber
                            else -> PlanetColors.PrimaryBlue
                        },
                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp)
                    )
                }
            }

            Text(
                text = post.title,
                fontSize = 16.sp,
                fontWeight = FontWeight.Bold,
                color = PlanetColors.InkPrimary,
                lineHeight = 22.sp
            )
            Text(
                text = post.content,
                fontSize = 14.sp,
                color = PlanetColors.InkSecondary,
                lineHeight = 20.sp,
                maxLines = 3,
                overflow = TextOverflow.Ellipsis
            )

            // Attached referenced work card
            post.refWork?.let { ref ->
                Surface(
                    onClick = { onOpenWork(ref.id) },
                    color = PlanetColors.SurfaceSubtle,
                    shape = RoundedCornerShape(12.dp),
                    border = BorderStroke(0.8.dp, PlanetColors.BorderHairline),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(
                        modifier = Modifier.padding(9.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        RemoteOrDrawableImage(
                            httpClient = httpClient,
                            remoteUrl = AssetResolver.resolveMediaUrl(baseUrl, ref.coverUrl),
                            fallbackRes = AssetResolver.coverDrawable(ref.coverKey),
                            contentDescription = ref.title,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier
                                .size(44.dp)
                                .clip(RoundedCornerShape(9.dp))
                        )
                        Column(modifier = Modifier.weight(1f)) {
                            Text(ref.title, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text("${ref.workType} · ${ref.college}", fontSize = 11.sp, color = PlanetColors.InkMuted, maxLines = 1)
                        }
                        Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, contentDescription = null, tint = PlanetColors.InkMuted, modifier = Modifier.size(18.dp))
                    }
                }
            }

            HorizontalDivider(color = PlanetColors.BorderHairline)

            // Footer metrics: Comment count, Like count, Save count, Share (no DM button on post card)
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                PostActionItem(
                    icon = Icons.Outlined.ChatBubbleOutline,
                    label = post.commentCount.toString(),
                    tint = PlanetColors.InkSecondary,
                    onClick = onOpenPost
                )
                PostActionItem(
                    icon = if (post.viewer.liked) Icons.Rounded.Favorite else Icons.Outlined.FavoriteBorder,
                    label = post.likes.toString(),
                    tint = if (post.viewer.liked) PlanetColors.DangerRed else PlanetColors.InkSecondary,
                    onClick = onToggleLike
                )
                PostActionItem(
                    icon = if (post.viewer.saved) Icons.Rounded.Bookmark else Icons.Outlined.BookmarkBorder,
                    label = post.saves.toString(),
                    tint = if (post.viewer.saved) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary,
                    onClick = onToggleSave
                )
                PostActionItem(
                    icon = Icons.Outlined.Share,
                    label = "分享",
                    tint = PlanetColors.InkSecondary,
                    onClick = onShare
                )
            }
        }
    }
}

@Composable
private fun PostActionItem(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    label: String,
    tint: Color,
    onClick: () -> Unit
) {
    Row(
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 8.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Icon(icon, contentDescription = label, tint = tint, modifier = Modifier.size(17.dp))
        Text(label, fontSize = 12.sp, color = tint, fontWeight = FontWeight.Medium)
    }
}

@Composable
private fun MessageThreadCard(
    thread: MessageThreadItem,
    onClick: () -> Unit
) {
    Surface(
        onClick = onClick,
        color = PlanetColors.SurfaceWhite,
        shape = RoundedCornerShape(16.dp),
        border = BorderStroke(0.9.dp, PlanetColors.BorderHairline),
        modifier = Modifier.fillMaxWidth()
    ) {
        Row(
            modifier = Modifier.padding(14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            AuthorAvatar(thread.peer.initial, thread.peer.avatarColor, size = 44.dp, fontSizeSp = 16)
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(
                            text = thread.peer.name,
                            fontSize = 15.sp,
                            fontWeight = FontWeight.SemiBold,
                            color = PlanetColors.InkPrimary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        BlueVerifiedBadge(
                            verifiedBadge = thread.peer.verifiedBadge,
                            verifiedLabel = thread.peer.verifiedLabel.ifBlank { thread.peer.school },
                            showSchoolPill = true
                        )
                    }
                    Text(
                        text = formatRelativeTime(thread.lastMessage.createdAt),
                        fontSize = 11.sp,
                        color = PlanetColors.InkMuted
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text(
                        text = if (thread.lastMessage.kind == "image") "[图片]" else thread.lastMessage.content,
                        fontSize = 13.sp,
                        color = PlanetColors.InkSecondary,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f)
                    )
                    if (thread.unread > 0) {
                        Spacer(modifier = Modifier.width(8.dp))
                        Box(
                            modifier = Modifier
                                .clip(CircleShape)
                                .background(PlanetColors.DangerRed)
                                .padding(horizontal = 6.dp, vertical = 2.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(thread.unread.toString(), color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ActivityStat(label: String, count: Int) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(count.toString(), fontSize = 18.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
        Spacer(modifier = Modifier.height(2.dp))
        Text(label, fontSize = 11.sp, color = PlanetColors.InkMuted)
    }
}

@Composable
private fun ActivityActionRow(title: String, onClick: () -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(title, fontSize = 14.sp, color = PlanetColors.InkPrimary, fontWeight = FontWeight.Medium)
        Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, contentDescription = null, tint = PlanetColors.InkMuted)
    }
}
