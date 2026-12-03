package com.inspirationplanet.app.ui.screens

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.OpenInNew
import androidx.compose.material.icons.outlined.BookmarkBorder
import androidx.compose.material.icons.outlined.FavoriteBorder
import androidx.compose.material.icons.outlined.Flag
import androidx.compose.material.icons.outlined.MailOutline
import androidx.compose.material.icons.outlined.School
import androidx.compose.material.icons.rounded.Bookmark
import androidx.compose.material.icons.rounded.Favorite
import androidx.compose.material.icons.rounded.Star
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.data.AssetResolver
import com.inspirationplanet.app.data.WorkItem
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.AuthorAvatar
import com.inspirationplanet.app.ui.components.BlueVerifiedBadge
import com.inspirationplanet.app.ui.components.RemoteOrDrawableImage
import com.inspirationplanet.app.ui.components.ReportDialog
import com.inspirationplanet.app.ui.components.TopSubBar
import com.inspirationplanet.app.ui.components.formatCount
import com.inspirationplanet.app.ui.components.formatRelativeTime
import com.inspirationplanet.app.ui.theme.PlanetColors
import okhttp3.OkHttpClient

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun WorkDetailScreen(
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onBack: () -> Unit,
    onToggleLike: (String) -> Unit,
    onToggleSave: (String) -> Unit,
    onRecordTrial: (String) -> Unit,
    onToggleMentor: (WorkItem) -> Unit,
    onMessageAuthor: (peerId: String, peerName: String) -> Unit,
    onSubmitReview: (workId: String, rating: Int, content: String, onDone: () -> Unit) -> Unit,
    onSubmitFeedback: (workId: String, summary: String, actualOutput: String, onDone: () -> Unit) -> Unit,
    onSubmitReport: (targetId: String, reason: String, detail: String, onDone: () -> Unit) -> Unit,
    onShowToast: (String, Boolean) -> Unit
) {
    val context = LocalContext.current
    val work = state.currentWorkDetail
    var reviewRating by remember { mutableIntStateOf(5) }
    var reviewText by remember { mutableStateOf("") }
    var feedbackSummary by remember { mutableStateOf("") }
    var showReportDialog by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
    ) {
        TopSubBar(
            title = work?.title ?: "作品详情",
            onBack = onBack,
            trailing = {
                if (work != null) {
                    IconButton(onClick = { showReportDialog = true }) {
                        Icon(Icons.Outlined.Flag, contentDescription = "举报作品", tint = PlanetColors.InkSecondary)
                    }
                }
            }
        )

        if (state.workDetailLoading && work == null) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(color = PlanetColors.PrimaryBlue)
            }
            return
        }
        if (work == null) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("作品不存在或暂不可见", color = PlanetColors.InkMuted)
            }
            return
        }

        Box(modifier = Modifier.weight(1f)) {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(horizontal = 16.dp, vertical = 14.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                // Cover + Core Title Card
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(20.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                    ) {
                        Column {
                            RemoteOrDrawableImage(
                                httpClient = httpClient,
                                remoteUrl = AssetResolver.resolveMediaUrl(state.baseUrl, work.coverUrl),
                                fallbackRes = AssetResolver.coverDrawable(work.coverKey),
                                contentDescription = work.title,
                                contentScale = ContentScale.Crop,
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .aspectRatio(1.65f)
                                    .clip(RoundedCornerShape(topStart = 20.dp, topEnd = 20.dp))
                            )
                            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    DetailPill(work.workType, PlanetColors.PrimaryBlueSoft, PlanetColors.PrimaryBlue)
                                    DetailPill(work.college, PlanetColors.SurfaceSubtle, PlanetColors.InkSecondary)
                                    DetailPill("v${work.version}", PlanetColors.SurfaceSubtle, PlanetColors.InkSecondary)
                                }
                                Text(work.title, fontSize = 20.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                                Text(work.shortDesc, fontSize = 14.sp, color = PlanetColors.InkSecondary, lineHeight = 20.sp)

                                HorizontalDivider(color = PlanetColors.BorderHairline, modifier = Modifier.padding(vertical = 4.dp))

                                // Author row + DM button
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
                                        AuthorAvatar(work.author.initial, work.author.avatarColor, size = 36.dp, fontSizeSp = 14)
                                        Column {
                                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                                                Text(work.author.name, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                                BlueVerifiedBadge(work.author.verifiedBadge, work.author.verifiedLabel)
                                            }
                                            Text(work.author.school, fontSize = 12.sp, color = PlanetColors.InkMuted)
                                        }
                                    }
                                    if (state.currentUser?.id != work.author.id) {
                                        Surface(
                                            onClick = { onMessageAuthor(work.author.id, work.author.name) },
                                            color = PlanetColors.PrimaryBlueSoft,
                                            shape = RoundedCornerShape(999.dp)
                                        ) {
                                            Row(
                                                modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                                                verticalAlignment = Alignment.CenterVertically,
                                                horizontalArrangement = Arrangement.spacedBy(4.dp)
                                            ) {
                                                Icon(Icons.Outlined.MailOutline, contentDescription = null, tint = PlanetColors.PrimaryBlue, modifier = Modifier.size(14.dp))
                                                Text("联系作者", fontSize = 12.sp, color = PlanetColors.PrimaryBlue, fontWeight = FontWeight.Medium)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // Metrics card
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(16.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                    ) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(vertical = 14.dp, horizontal = 12.dp),
                            horizontalArrangement = Arrangement.SpaceEvenly
                        ) {
                            MetricCell("30日试用", formatCount(work.metrics.users30d))
                            MetricCell("7日热度", formatCount(work.metrics.heat7d))
                            MetricCell("综合评分", if (work.metrics.ratingCount > 0) "${work.metrics.ratingAvg}" else "暂无")
                            MetricCell("点赞", work.metrics.likes.toString())
                        }
                    }
                }

                // Description & Fact dossier (strictly without redundant 输入样例 / 预期输出)
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(16.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                    ) {
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text("作品说明", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                            Text(work.description, fontSize = 14.sp, lineHeight = 22.sp, color = PlanetColors.InkSecondary)

                            if (work.tags.isNotEmpty()) {
                                FlowRow(
                                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                                    verticalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    work.tags.forEach { tag ->
                                        DetailPill("#$tag", PlanetColors.SurfaceSubtle, PlanetColors.InkSecondary)
                                    }
                                }
                            }

                            HorizontalDivider(color = PlanetColors.BorderHairline)
                            FactRow("交付形态", if (work.delivery == "android") "安卓原生应用" else "网页在线体验")
                            if (work.taskScene.isNotBlank()) FactRow("适用场景", work.taskScene)
                            if (work.sourceNote.isNotBlank()) FactRow("数据与方法", work.sourceNote)
                            if (work.licenseNote.isNotBlank()) FactRow("复用协议", work.licenseNote)
                            if (work.limitsNote.isNotBlank()) FactRow("使用边界", work.limitsNote)
                            if (work.changelog.isNotBlank()) FactRow("更新记录", "v${work.version} · ${work.changelog}")
                        }
                    }
                }

                // Reviews & Rating section
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(16.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                    ) {
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text("使用评价 (${work.reviews.size})", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text("打分：", fontSize = 13.sp, color = PlanetColors.InkSecondary)
                                (1..5).forEach { star ->
                                    Icon(
                                        imageVector = Icons.Rounded.Star,
                                        contentDescription = "${star}星",
                                        tint = if (star <= reviewRating) Color(0xFFFFB224) else Color(0xFFDCE3ED),
                                        modifier = Modifier
                                            .size(24.dp)
                                            .clickable { reviewRating = star }
                                    )
                                }
                            }
                            OutlinedTextField(
                                value = reviewText,
                                onValueChange = { reviewText = it },
                                placeholder = { Text("写下你的试用体验与改进建议...", fontSize = 13.sp) },
                                shape = RoundedCornerShape(12.dp),
                                maxLines = 3,
                                modifier = Modifier.fillMaxWidth()
                            )
                            Button(
                                enabled = !state.actionBusy && reviewText.isNotBlank(),
                                onClick = {
                                    onSubmitReview(work.id, reviewRating, reviewText) { reviewText = "" }
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                                shape = RoundedCornerShape(10.dp)
                            ) {
                                Text("发布评价", fontSize = 13.sp)
                            }

                            work.reviews.forEach { rev ->
                                HorizontalDivider(color = PlanetColors.BorderHairline)
                                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.SpaceBetween
                                    ) {
                                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                            AuthorAvatar(rev.authorInitial, rev.authorColor, size = 24.dp, fontSizeSp = 11)
                                            Text(rev.authorName, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                            Text("★ ${rev.rating}", fontSize = 12.sp, color = PlanetColors.FlameGold, fontWeight = FontWeight.SemiBold)
                                        }
                                        Text(formatRelativeTime(rev.createdAt), fontSize = 11.sp, color = PlanetColors.InkMuted)
                                    }
                                    Text(rev.content, fontSize = 13.sp, color = PlanetColors.InkSecondary, lineHeight = 19.sp)
                                }
                            }
                        }
                    }
                }

                // Retest Feedback section
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(16.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                    ) {
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text("复测反馈 (${work.feedbacks.size})", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                            OutlinedTextField(
                                value = feedbackSummary,
                                onValueChange = { feedbackSummary = it },
                                placeholder = { Text("提交版本实测问题或边界情况反馈...", fontSize = 13.sp) },
                                shape = RoundedCornerShape(12.dp),
                                maxLines = 3,
                                modifier = Modifier.fillMaxWidth()
                            )
                            Button(
                                enabled = !state.actionBusy && feedbackSummary.isNotBlank(),
                                onClick = {
                                    onSubmitFeedback(work.id, feedbackSummary, "") { feedbackSummary = "" }
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.SurfaceSubtle, contentColor = PlanetColors.PrimaryBlue),
                                shape = RoundedCornerShape(10.dp),
                                elevation = ButtonDefaults.buttonElevation(0.dp)
                            ) {
                                Text("提交复测记录", fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                            }
                            work.feedbacks.forEach { fb ->
                                HorizontalDivider(color = PlanetColors.BorderHairline)
                                Text("${fb.authorName} · v${fb.version}", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                Text(fb.summary, fontSize = 13.sp, color = PlanetColors.InkSecondary)
                            }
                        }
                    }
                }

                item { Spacer(modifier = Modifier.height(16.dp)) }
            }
        }

        // Bottom Action Bar
        Surface(
            color = PlanetColors.SurfaceWhite,
            shadowElevation = 6.dp,
            border = BorderStroke(0.8.dp, PlanetColors.BorderHairline)
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .navigationBarsPadding()
                    .padding(horizontal = 16.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                IconButton(onClick = { onToggleLike(work.id) }) {
                    Icon(
                        imageVector = if (work.viewer.liked) Icons.Rounded.Favorite else Icons.Outlined.FavoriteBorder,
                        contentDescription = "点赞",
                        tint = if (work.viewer.liked) PlanetColors.DangerRed else PlanetColors.InkSecondary
                    )
                }
                IconButton(onClick = { onToggleSave(work.id) }) {
                    Icon(
                        imageVector = if (work.viewer.saved) Icons.Rounded.Bookmark else Icons.Outlined.BookmarkBorder,
                        contentDescription = "收藏",
                        tint = if (work.viewer.saved) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary
                    )
                }
                val canMentor = state.currentUser?.let { it.role == "mentor" || it.role == "admin" || it.verifiedBadge == "school" } == true
                if (canMentor) {
                    IconButton(onClick = { onToggleMentor(work) }) {
                        Icon(
                            imageVector = Icons.Outlined.School,
                            contentDescription = "导师候选",
                            tint = if (work.viewer.inCandidates) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary
                        )
                    }
                }
                Button(
                    onClick = {
                        onRecordTrial(work.id)
                        val target = work.entryUrl.trim()
                        if (target.startsWith("http://") || target.startsWith("https://")) {
                            runCatching {
                                context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(target)))
                            }.onFailure {
                                onShowToast("未找到可打开体验链接的应用", true)
                            }
                        } else {
                            onShowToast("该作品暂未配置有效体验地址", true)
                        }
                    },
                    shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                    modifier = Modifier
                        .weight(1f)
                        .height(46.dp)
                ) {
                    Icon(Icons.AutoMirrored.Rounded.OpenInNew, contentDescription = null, modifier = Modifier.size(18.dp))
                    Spacer(modifier = Modifier.width(6.dp))
                    Text("立即体验作品", fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }
    }

    if (showReportDialog && work != null) {
        ReportDialog(
            title = "举报作品",
            busy = state.actionBusy,
            onDismiss = { showReportDialog = false },
            onSubmit = { reason, detail ->
                onSubmitReport(work.id, reason, detail) { showReportDialog = false }
            }
        )
    }
}

@Composable
private fun DetailPill(text: String, bg: Color, fg: Color) {
    Surface(color = bg, shape = RoundedCornerShape(8.dp)) {
        Text(
            text = text,
            color = fg,
            fontSize = 11.sp,
            fontWeight = FontWeight.Medium,
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp)
        )
    }
}

@Composable
private fun MetricCell(label: String, value: String) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(value, fontSize = 16.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
        Spacer(modifier = Modifier.height(2.dp))
        Text(label, fontSize = 11.sp, color = PlanetColors.InkMuted)
    }
}

@Composable
private fun FactRow(label: String, value: String) {
    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(label, fontSize = 13.sp, color = PlanetColors.InkMuted, modifier = Modifier.width(72.dp))
        Text(value, fontSize = 13.sp, color = PlanetColors.InkPrimary, modifier = Modifier.weight(1f))
    }
}
