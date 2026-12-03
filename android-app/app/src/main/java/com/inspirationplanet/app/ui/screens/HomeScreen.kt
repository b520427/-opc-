package com.inspirationplanet.app.ui.screens

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.SizeTransform
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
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
import com.inspirationplanet.app.data.AnnouncementItem
import com.inspirationplanet.app.data.AssetResolver
import com.inspirationplanet.app.data.HotDiscussionItem
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.AnimatedHotFlame
import com.inspirationplanet.app.ui.components.InboxActionButton
import com.inspirationplanet.app.ui.components.MascotEmptyState
import com.inspirationplanet.app.ui.components.RemoteOrDrawableImage
import com.inspirationplanet.app.ui.components.WorkGridCard
import com.inspirationplanet.app.ui.theme.PlanetColors
import kotlinx.coroutines.delay
import okhttp3.OkHttpClient

@Composable
fun HomeScreen(
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onModeChange: (String) -> Unit,
    onRankChange: (String) -> Unit,
    onDaysChange: (Int) -> Unit,
    onOpenInbox: () -> Unit,
    onAnnouncementClick: (AnnouncementItem) -> Unit,
    onOpenForum: () -> Unit,
    onOpenPost: (String) -> Unit,
    onOpenWork: (String) -> Unit,
    onRetry: () -> Unit,
    onOpenServerConfig: () -> Unit
) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.TopAuraBrush)
    ) {
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding(),
            contentPadding = PaddingValues(bottom = 100.dp)
        ) {
            // Centered top tabs (推荐 / 最新 / 排行) + right inbox icon (no home filter or search)
            item {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 10.dp)
                ) {
                    Row(
                        modifier = Modifier.align(Alignment.Center),
                        horizontalArrangement = Arrangement.spacedBy(26.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                    listOf("hot" to "推荐", "new" to "最新", "rank" to "排行").forEach { (key, label) ->
                            val active = state.homeMode == key
                            Column(
                                horizontalAlignment = Alignment.CenterHorizontally,
                                modifier = Modifier
                                    .clickable { onModeChange(key) }
                                    .padding(vertical = 4.dp)
                            ) {
                                Text(
                                    text = label,
                                    fontSize = if (active) 17.sp else 16.sp,
                                    fontWeight = if (active) FontWeight.Bold else FontWeight.Medium,
                                    color = if (active) PlanetColors.InkPrimary else PlanetColors.InkSecondary
                                )
                                Spacer(modifier = Modifier.height(4.dp))
                                Box(
                                    modifier = Modifier
                                        .width(22.dp)
                                        .height(3.dp)
                                        .clip(RoundedCornerShape(999.dp))
                                        .background(if (active) PlanetColors.PrimaryBlue else Color.Transparent)
                                )
                            }
                        }
                    }
                    InboxActionButton(
                        unreadCount = state.unreadMessagesCount,
                        onClick = onOpenInbox,
                        modifier = Modifier.align(Alignment.CenterEnd)
                    )
                }
            }

            // Announcement Hero Carousel (auto-rotates every 5s, dots inside card, no play/pause)
            if (state.announcements.isNotEmpty()) {
                item {
                    AnnouncementCarousel(
                        items = state.announcements,
                        baseUrl = state.baseUrl,
                        httpClient = httpClient,
                        onAction = onAnnouncementClick,
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp)
                    )
                }
            }

            // Hot Discussions Card (animated flickering flame + 3s vertical ticker)
            if (state.hotDiscussions.isNotEmpty()) {
                item {
                    HotDiscussionTickerCard(
                        items = state.hotDiscussions,
                        onOpenForum = onOpenForum,
                        onOpenPost = onOpenPost,
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp)
                    )
                }
            }

            // Rank segmented toolbar when 排行 tab is active
            if (state.homeMode == "rank") {
                item {
                    HomeRankToolbar(
                        rank = state.homeRank,
                        days = state.homeDays,
                        onRankChange = onRankChange,
                        onDaysChange = onDaysChange,
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp)
                    )
                }
            }

            // Loading / Error / 2-column works grid
            if (state.homeLoading && state.homeWorks.isEmpty()) {
                item {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 48.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        CircularProgressIndicator(color = PlanetColors.PrimaryBlue, strokeWidth = 2.5.dp)
                    }
                }
            } else if (state.homeError != null && state.homeWorks.isEmpty()) {
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(18.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline),
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 12.dp)
                    ) {
                        Column(
                            modifier = Modifier.padding(20.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Text("暂时无法连接灵感星球后端", fontSize = 15.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                            Text(state.homeError, fontSize = 12.sp, color = PlanetColors.InkSecondary)
                            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                                Button(
                                    onClick = onRetry,
                                    colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                                    shape = RoundedCornerShape(10.dp)
                                ) {
                                    Icon(Icons.Rounded.Refresh, contentDescription = null, modifier = Modifier.size(16.dp))
                                    Spacer(modifier = Modifier.width(4.dp))
                                    Text("重试连接", fontSize = 13.sp)
                                }
                                Surface(
                                    onClick = onOpenServerConfig,
                                    color = PlanetColors.PrimaryBlueSoft,
                                    shape = RoundedCornerShape(10.dp)
                                ) {
                                    Text(
                                        "修改后端地址",
                                        color = PlanetColors.PrimaryBlue,
                                        fontSize = 13.sp,
                                        fontWeight = FontWeight.Medium,
                                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp)
                                    )
                                }
                            }
                        }
                    }
                }
            } else if (state.homeWorks.isEmpty()) {
                item {
                    MascotEmptyState(
                        mascotRes = R.drawable.pose_empty_works,
                        title = "暂无可展示的作品",
                        subtitle = "下拉或点击刷新，探索同学们的新创作",
                        actionLabel = "刷新列表",
                        onAction = onRetry
                    )
                }
            } else {
                val rows = state.homeWorks.chunked(2)
                items(rows.size) { rowIndex ->
                    val pair = rows[rowIndex]
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 6.dp),
                        horizontalArrangement = Arrangement.spacedBy(11.dp)
                    ) {
                        WorkGridCard(
                            work = pair[0],
                            baseUrl = state.baseUrl,
                            httpClient = httpClient,
                            showTypeOverlay = false,
                            onClick = { onOpenWork(pair[0].id) },
                            modifier = Modifier.weight(1f)
                        )
                        if (pair.size > 1) {
                            WorkGridCard(
                                work = pair[1],
                                baseUrl = state.baseUrl,
                                httpClient = httpClient,
                                showTypeOverlay = false,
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
}

@Composable
private fun AnnouncementCarousel(
    items: List<AnnouncementItem>,
    baseUrl: String,
    httpClient: OkHttpClient,
    onAction: (AnnouncementItem) -> Unit,
    modifier: Modifier = Modifier
) {
    val pagerState = rememberPagerState(pageCount = { items.size })

    LaunchedEffect(items.size) {
        if (items.size <= 1) return@LaunchedEffect
        while (true) {
            delay(5000L)
            val next = (pagerState.currentPage + 1) % items.size
            pagerState.animateScrollToPage(next)
        }
    }

    Box(
        modifier = modifier
            .fillMaxWidth()
            .height(174.dp)
            .clip(RoundedCornerShape(22.dp))
    ) {
        HorizontalPager(
            state = pagerState,
            modifier = Modifier.fillMaxSize()
        ) { index ->
            val ann = items[index]
            val cardBrush = when (ann.theme) {
                "create" -> PlanetColors.HeroCreateBrush
                "discuss" -> PlanetColors.HeroDiscussBrush
                else -> PlanetColors.HeroCardBrush
            }
            val remoteArt = AssetResolver.resolveMediaUrl(baseUrl, ann.coverUrl)
            val fallbackArt = AssetResolver.announcementArtDrawable(ann.artKey)

            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(cardBrush)
                    .border(1.dp, Color.White.copy(alpha = 0.7f), RoundedCornerShape(22.dp))
                    .clickable { onAction(ann) }
                    .padding(start = 18.dp, top = 16.dp, end = 12.dp, bottom = 18.dp)
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth(0.58f)
                        .align(Alignment.CenterStart),
                    verticalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    Text(
                        text = ann.line1.ifBlank { ann.title },
                        fontSize = 21.sp,
                        lineHeight = 25.sp,
                        fontWeight = FontWeight.ExtraBold,
                        color = PlanetColors.InkPrimary,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    if (ann.line2.isNotBlank()) {
                        Text(
                            text = ann.line2,
                            fontSize = 21.sp,
                            lineHeight = 25.sp,
                            fontWeight = FontWeight.ExtraBold,
                            color = PlanetColors.PrimaryBlue,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    if (ann.copyLines.isNotEmpty()) {
                        Text(
                            text = ann.copyLines.joinToString(" · "),
                            fontSize = 12.sp,
                            color = PlanetColors.InkSecondary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    Spacer(modifier = Modifier.height(6.dp))
                    Surface(
                        onClick = { onAction(ann) },
                        color = PlanetColors.PrimaryBlue,
                        shape = RoundedCornerShape(999.dp),
                        shadowElevation = 2.dp
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 13.dp, vertical = 7.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(4.dp)
                        ) {
                            Text(
                                text = ann.actionLabel.ifBlank { "探索精选作品" },
                                color = Color.White,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold
                            )
                            Box(
                                modifier = Modifier
                                    .size(16.dp)
                                    .clip(CircleShape)
                                    .background(Color.White.copy(alpha = 0.25f)),
                                contentAlignment = Alignment.Center
                            ) {
                                Icon(
                                    imageVector = Icons.Rounded.PlayArrow,
                                    contentDescription = null,
                                    tint = Color.White,
                                    modifier = Modifier.size(11.dp)
                                )
                            }
                        }
                    }
                }

                RemoteOrDrawableImage(
                    httpClient = httpClient,
                    remoteUrl = remoteArt,
                    fallbackRes = fallbackArt,
                    contentDescription = ann.title,
                    contentScale = ContentScale.Fit,
                    modifier = Modifier
                        .size(142.dp)
                        .align(Alignment.BottomEnd)
                        .offset(x = 4.dp, y = 8.dp)
                )
            }
        }

        // In-card bottom pagination dots (no play/pause button)
        if (items.size > 1) {
            Row(
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(bottom = 10.dp),
                horizontalArrangement = Arrangement.spacedBy(5.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                repeat(items.size) { dotIdx ->
                    val active = pagerState.currentPage == dotIdx
                    Box(
                        modifier = Modifier
                            .height(5.dp)
                            .width(if (active) 16.dp else 5.dp)
                            .clip(CircleShape)
                            .background(
                                if (active) PlanetColors.PrimaryBlue
                                else PlanetColors.PrimaryBlue.copy(alpha = 0.28f)
                            )
                    )
                }
            }
        }
    }
}

@Composable
private fun HotDiscussionTickerCard(
    items: List<HotDiscussionItem>,
    onOpenForum: () -> Unit,
    onOpenPost: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    var activeIndex by remember(items) { mutableIntStateOf(0) }
    LaunchedEffect(items) {
        if (items.size <= 1) return@LaunchedEffect
        while (true) {
            delay(3000L)
            activeIndex = (activeIndex + 1) % items.size
        }
    }
    val current = items[activeIndex % items.size]

    Surface(
        color = PlanetColors.SurfaceWhite,
        shape = RoundedCornerShape(18.dp),
        border = BorderStroke(0.9.dp, PlanetColors.BorderHairline),
        shadowElevation = 2.dp,
        modifier = modifier.fillMaxWidth()
    ) {
        Column(modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    AnimatedHotFlame()
                    Text(
                        text = "正在热议",
                        fontSize = 14.sp,
                        fontWeight = FontWeight.Bold,
                        color = PlanetColors.InkPrimary
                    )
                }
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    modifier = Modifier.clickable(onClick = onOpenForum)
                ) {
                    Text(
                        text = "去看看",
                        fontSize = 12.sp,
                        color = PlanetColors.InkMuted
                    )
                    Icon(
                        imageVector = Icons.AutoMirrored.Rounded.KeyboardArrowRight,
                        contentDescription = "进入论坛",
                        tint = PlanetColors.InkMuted,
                        modifier = Modifier.size(16.dp)
                    )
                }
            }

            Spacer(modifier = Modifier.height(10.dp))

            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable { onOpenPost(current.id) },
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(modifier = Modifier.width(68.dp).height(30.dp)) {
                    listOf(R.drawable.avatar_1, R.drawable.avatar_2, R.drawable.avatar_3).forEachIndexed { idx, resId ->
                        Image(
                            painter = painterResource(id = resId),
                            contentDescription = null,
                            contentScale = ContentScale.Crop,
                            modifier = Modifier
                                .offset(x = (idx * 18).dp)
                                .size(28.dp)
                                .clip(CircleShape)
                                .border(1.5.dp, Color.White, CircleShape)
                        )
                    }
                }
                Spacer(modifier = Modifier.width(8.dp))
                AnimatedContent(
                    targetState = current,
                    transitionSpec = {
                        (slideInVertically { height -> -height } + fadeIn()) togetherWith
                            (slideOutVertically { height -> height } + fadeOut()) using
                            SizeTransform(clip = true)
                    },
                    label = "hot_ticker",
                    modifier = Modifier.weight(1f)
                ) { item ->
                    Column {
                        Text(
                            text = item.title,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.SemiBold,
                            color = PlanetColors.InkPrimary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Spacer(modifier = Modifier.height(2.dp))
                        Text(
                            text = "${item.kind.ifBlank { "校园讨论" }} · ${item.likesBase} 人关注",
                            fontSize = 11.sp,
                            color = PlanetColors.InkMuted,
                            maxLines = 1
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun HomeRankToolbar(
    rank: String,
    days: Int,
    onRankChange: (String) -> Unit,
    onDaysChange: (Int) -> Unit,
    modifier: Modifier = Modifier
) {
    Row(
        modifier = modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Surface(
            color = Color(0xFFEBF1F8),
            shape = RoundedCornerShape(10.dp)
        ) {
            Row(modifier = Modifier.padding(3.dp), horizontalArrangement = Arrangement.spacedBy(2.dp)) {
                listOf("hot" to "人气", "rise" to "上升", "new" to "新作").forEach { (key, label) ->
                    val active = rank == key
                    Surface(
                        onClick = { onRankChange(key) },
                        color = if (active) Color.White else Color.Transparent,
                        shape = RoundedCornerShape(8.dp),
                        shadowElevation = if (active) 1.dp else 0.dp
                    ) {
                        Text(
                            text = label,
                            fontSize = 12.sp,
                            fontWeight = if (active) FontWeight.SemiBold else FontWeight.Normal,
                            color = if (active) PlanetColors.InkPrimary else PlanetColors.InkSecondary,
                            modifier = Modifier.padding(horizontal = 12.dp, vertical = 5.dp)
                        )
                    }
                }
            }
        }

        Surface(
            color = Color(0xFFEBF1F8),
            shape = RoundedCornerShape(10.dp)
        ) {
            Row(modifier = Modifier.padding(3.dp), horizontalArrangement = Arrangement.spacedBy(2.dp)) {
                listOf(7 to "近 7 天", 30 to "近 30 天").forEach { (dayVal, label) ->
                    val active = days == dayVal
                    Surface(
                        onClick = { onDaysChange(dayVal) },
                        color = if (active) Color.White else Color.Transparent,
                        shape = RoundedCornerShape(8.dp),
                        shadowElevation = if (active) 1.dp else 0.dp
                    ) {
                        Text(
                            text = label,
                            fontSize = 12.sp,
                            fontWeight = if (active) FontWeight.SemiBold else FontWeight.Normal,
                            color = if (active) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary,
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 5.dp)
                        )
                    }
                }
            }
        }
    }
}
