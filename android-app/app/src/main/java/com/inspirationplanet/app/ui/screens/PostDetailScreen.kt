package com.inspirationplanet.app.ui.screens

import androidx.compose.foundation.BorderStroke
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
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material.icons.automirrored.rounded.Send
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material.icons.outlined.FavoriteBorder
import androidx.compose.material.icons.outlined.Flag
import androidx.compose.material.icons.rounded.Bookmark
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.Favorite
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.data.AssetResolver
import com.inspirationplanet.app.data.CommentItem
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.AuthorAvatar
import com.inspirationplanet.app.ui.components.BlueVerifiedBadge
import com.inspirationplanet.app.ui.components.RemoteOrDrawableImage
import com.inspirationplanet.app.ui.components.ReportDialog
import com.inspirationplanet.app.ui.components.TopSubBar
import com.inspirationplanet.app.ui.components.formatRelativeTime
import com.inspirationplanet.app.ui.theme.PlanetColors
import okhttp3.OkHttpClient

private data class ReplyTarget(
    val parentId: String,
    val replyToUserId: String,
    val replyToName: String
)

@Composable
fun PostDetailScreen(
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onBack: () -> Unit,
    onOpenWork: (String) -> Unit,
    onTogglePostLike: (String) -> Unit,
    onTogglePostSave: (String) -> Unit,
    onToggleCommentLike: (postId: String, commentId: String) -> Unit,
    onSubmitComment: (postId: String, content: String, parentId: String?, replyToUserId: String?, onDone: () -> Unit) -> Unit,
    onSubmitReport: (targetId: String, reason: String, detail: String, onDone: () -> Unit) -> Unit
) {
    val post = state.currentPostDetail
    var commentText by remember { mutableStateOf("") }
    var replyTarget by remember { mutableStateOf<ReplyTarget?>(null) }
    var showReport by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
            .imePadding()
    ) {
        TopSubBar(
            title = "帖子详情",
            onBack = onBack,
            trailing = {
                if (post != null) {
                    IconButton(onClick = { showReport = true }) {
                        Icon(Icons.Outlined.Flag, contentDescription = "举报帖子", tint = PlanetColors.InkSecondary)
                    }
                }
            }
        )

        if (state.postDetailLoading && post == null) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(color = PlanetColors.PrimaryBlue)
            }
            return
        }
        if (post == null) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("帖子不存在", color = PlanetColors.InkMuted)
            }
            return
        }

        LazyColumn(
            modifier = Modifier.weight(1f),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                Surface(
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            AuthorAvatar(post.author.initial, post.author.avatarColor, size = 38.dp, fontSizeSp = 15)
                            Column(modifier = Modifier.weight(1f)) {
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                                    Text(post.author.name, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                    BlueVerifiedBadge(post.author.verifiedBadge, post.author.verifiedLabel)
                                }
                                Text("${post.author.school} · ${formatRelativeTime(post.createdAt)}", fontSize = 12.sp, color = PlanetColors.InkMuted)
                            }
                            Surface(color = PlanetColors.PrimaryBlueSoft, shape = RoundedCornerShape(8.dp)) {
                                Text(post.kind, fontSize = 11.sp, color = PlanetColors.PrimaryBlue, modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp))
                            }
                        }

                        Text(post.title, fontSize = 18.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary, lineHeight = 25.sp)
                        Text(post.content, fontSize = 15.sp, color = PlanetColors.InkSecondary, lineHeight = 23.sp)

                        if (post.photos.isNotEmpty()) {
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                post.photos.take(3).forEach { photo ->
                                    RemoteOrDrawableImage(
                                        httpClient = httpClient,
                                        remoteUrl = AssetResolver.resolveMediaUrl(state.baseUrl, photo),
                                        fallbackRes = R.drawable.cover_poster,
                                        contentDescription = "帖子配图",
                                        contentScale = ContentScale.Crop,
                                        modifier = Modifier
                                            .weight(1f)
                                            .height(104.dp)
                                            .clip(RoundedCornerShape(12.dp))
                                    )
                                }
                            }
                        }

                        post.refWork?.let { ref ->
                            Surface(
                                onClick = { onOpenWork(ref.id) },
                                color = PlanetColors.SurfaceSubtle,
                                shape = RoundedCornerShape(12.dp),
                                border = BorderStroke(0.8.dp, PlanetColors.BorderHairline)
                            ) {
                                Row(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .padding(10.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                                ) {
                                    RemoteOrDrawableImage(
                                        httpClient = httpClient,
                                        remoteUrl = AssetResolver.resolveMediaUrl(state.baseUrl, ref.coverUrl),
                                        fallbackRes = AssetResolver.coverDrawable(ref.coverKey),
                                        contentDescription = ref.title,
                                        modifier = Modifier
                                            .size(46.dp)
                                            .clip(RoundedCornerShape(9.dp))
                                    )
                                    Column(modifier = Modifier.weight(1f)) {
                                        Text(ref.title, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                        Text("${ref.workType} · ${ref.college}", fontSize = 12.sp, color = PlanetColors.InkMuted)
                                    }
                                    Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, contentDescription = null, tint = PlanetColors.InkMuted)
                                }
                            }
                        }

                        HorizontalDivider(color = PlanetColors.BorderHairline)
                        Row(horizontalArrangement = Arrangement.spacedBy(18.dp)) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(5.dp),
                                modifier = Modifier.clickable { onTogglePostLike(post.id) }
                            ) {
                                Icon(
                                    imageVector = if (post.viewer.liked) Icons.Rounded.Favorite else Icons.Outlined.FavoriteBorder,
                                    contentDescription = "点赞",
                                    tint = if (post.viewer.liked) PlanetColors.DangerRed else PlanetColors.InkSecondary,
                                    modifier = Modifier.size(19.dp)
                                )
                                Text("${post.likes} 赞", fontSize = 13.sp, color = PlanetColors.InkSecondary)
                            }
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(5.dp),
                                modifier = Modifier.clickable { onTogglePostSave(post.id) }
                            ) {
                                Icon(
                                    imageVector = if (post.viewer.saved) Icons.Rounded.Bookmark else Icons.Outlined.BookmarkBorder,
                                    contentDescription = "收藏",
                                    tint = if (post.viewer.saved) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary,
                                    modifier = Modifier.size(19.dp)
                                )
                                Text("${post.saves} 收藏", fontSize = 13.sp, color = PlanetColors.InkSecondary)
                            }
                        }
                    }
                }
            }

            item {
                Text(
                    text = "全部评论 (${post.commentCount})",
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Bold,
                    color = PlanetColors.InkPrimary,
                    modifier = Modifier.padding(top = 4.dp)
                )
            }

            if (post.comments.isEmpty()) {
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(16.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(
                            text = "还没有同学评论，抢先发一条友善回复吧",
                            color = PlanetColors.InkMuted,
                            fontSize = 13.sp,
                            modifier = Modifier.padding(20.dp)
                        )
                    }
                }
            } else {
                items(post.comments, key = { it.id }) { comment ->
                    CommentThreadCard(
                        comment = comment,
                        onLike = { cid -> onToggleCommentLike(post.id, cid) },
                        onReply = { parentId, targetUser ->
                            replyTarget = ReplyTarget(parentId, targetUser.id, targetUser.name)
                        }
                    )
                }
            }
        }

        // Sticky reply composer
        Surface(
            color = PlanetColors.SurfaceWhite,
            shadowElevation = 6.dp,
            border = BorderStroke(0.8.dp, PlanetColors.BorderHairline)
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .navigationBarsPadding()
                    .padding(horizontal = 14.dp, vertical = 8.dp)
            ) {
                replyTarget?.let { target ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(bottom = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text("正在回复 @${target.replyToName}", fontSize = 12.sp, color = PlanetColors.PrimaryBlue, fontWeight = FontWeight.Medium)
                        Icon(
                            imageVector = Icons.Rounded.Close,
                            contentDescription = "取消回复",
                            tint = PlanetColors.InkMuted,
                            modifier = Modifier
                                .size(16.dp)
                                .clickable { replyTarget = null }
                        )
                    }
                }
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    OutlinedTextField(
                        value = commentText,
                        onValueChange = { commentText = it },
                        placeholder = {
                            Text(
                                text = replyTarget?.let { "回复 @${it.replyToName}..." } ?: "发表你的想法或建议...",
                                fontSize = 13.sp
                            )
                        },
                        shape = RoundedCornerShape(14.dp),
                        maxLines = 3,
                        modifier = Modifier.weight(1f)
                    )
                    Surface(
                        onClick = {
                            if (!state.actionBusy && commentText.isNotBlank()) {
                                onSubmitComment(
                                    post.id,
                                    commentText,
                                    replyTarget?.parentId,
                                    replyTarget?.replyToUserId
                                ) {
                                    commentText = ""
                                    replyTarget = null
                                }
                            }
                        },
                        color = if (commentText.isNotBlank()) PlanetColors.PrimaryBlue else PlanetColors.BorderHairline,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.size(44.dp)
                    ) {
                        Box(contentAlignment = Alignment.Center) {
                            Icon(Icons.AutoMirrored.Rounded.Send, contentDescription = "发送评论", tint = Color.White, modifier = Modifier.size(19.dp))
                        }
                    }
                }
            }
        }
    }

    if (showReport && post != null) {
        ReportDialog(
            title = "举报帖子",
            busy = state.actionBusy,
            onDismiss = { showReport = false },
            onSubmit = { reason, detail ->
                onSubmitReport(post.id, reason, detail) { showReport = false }
            }
        )
    }
}

@Composable
private fun CommentThreadCard(
    comment: CommentItem,
    onLike: (String) -> Unit,
    onReply: (parentId: String, targetUser: com.inspirationplanet.app.data.UserBrief) -> Unit
) {
    Surface(
        color = PlanetColors.SurfaceWhite,
        shape = RoundedCornerShape(16.dp),
        border = BorderStroke(0.9.dp, PlanetColors.BorderHairline),
        modifier = Modifier.fillMaxWidth()
    ) {
        Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                AuthorAvatar(comment.author.initial, comment.author.avatarColor, size = 30.dp, fontSizeSp = 12)
                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                            Text(comment.author.name, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                            BlueVerifiedBadge(comment.author.verifiedBadge, comment.author.verifiedLabel, showSchoolPill = false)
                        }
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(3.dp),
                            modifier = Modifier.clickable { onLike(comment.id) }
                        ) {
                            Icon(
                                imageVector = if (comment.viewerLiked) Icons.Rounded.Favorite else Icons.Outlined.FavoriteBorder,
                                contentDescription = "点赞评论",
                                tint = if (comment.viewerLiked) PlanetColors.DangerRed else PlanetColors.InkMuted,
                                modifier = Modifier.size(15.dp)
                            )
                            Text(comment.likes.toString(), fontSize = 11.sp, color = PlanetColors.InkMuted)
                        }
                    }
                    Text(comment.content, fontSize = 14.sp, color = PlanetColors.InkPrimary, lineHeight = 20.sp)
                    Row(horizontalArrangement = Arrangement.spacedBy(14.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(formatRelativeTime(comment.createdAt), fontSize = 11.sp, color = PlanetColors.InkMuted)
                        Text(
                            text = "回复",
                            fontSize = 12.sp,
                            fontWeight = FontWeight.Medium,
                            color = PlanetColors.PrimaryBlue,
                            modifier = Modifier.clickable { onReply(comment.id, comment.author) }
                        )
                    }
                }
            }

            // Nested level-2 replies (Douyin / Weibo style)
            if (comment.replies.isNotEmpty()) {
                Surface(
                    color = PlanetColors.SurfaceSubtle,
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(start = 38.dp)
                ) {
                    Column(modifier = Modifier.padding(10.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        comment.replies.forEach { reply ->
                            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.SpaceBetween
                                ) {
                                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                        Text(reply.author.name, fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                        if (reply.replyTo != null && reply.replyTo.id != reply.author.id) {
                                            Text("回复 ${reply.replyTo.name}", fontSize = 11.sp, color = PlanetColors.InkMuted)
                                        }
                                    }
                                    Row(
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(3.dp),
                                        modifier = Modifier.clickable { onLike(reply.id) }
                                    ) {
                                        Icon(
                                            imageVector = if (reply.viewerLiked) Icons.Rounded.Favorite else Icons.Outlined.FavoriteBorder,
                                            contentDescription = "点赞回复",
                                            tint = if (reply.viewerLiked) PlanetColors.DangerRed else PlanetColors.InkMuted,
                                            modifier = Modifier.size(13.dp)
                                        )
                                        Text(reply.likes.toString(), fontSize = 11.sp, color = PlanetColors.InkMuted)
                                    }
                                }
                                Text(reply.content, fontSize = 13.sp, color = PlanetColors.InkSecondary, lineHeight = 18.sp)
                                Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                                    Text(formatRelativeTime(reply.createdAt), fontSize = 10.sp, color = PlanetColors.InkMuted)
                                    Text(
                                        text = "回复",
                                        fontSize = 11.sp,
                                        color = PlanetColors.PrimaryBlue,
                                        fontWeight = FontWeight.Medium,
                                        modifier = Modifier.clickable { onReply(comment.id, reply.author) }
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
