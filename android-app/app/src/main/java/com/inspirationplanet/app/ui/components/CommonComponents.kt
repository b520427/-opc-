package com.inspirationplanet.app.ui.components

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.annotation.DrawableRes
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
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
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.outlined.ChatBubbleOutline
import androidx.compose.material.icons.outlined.Explore
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.MailOutline
import androidx.compose.material.icons.outlined.SentimentSatisfied
import androidx.compose.material.icons.rounded.Add
import androidx.compose.material.icons.rounded.ChatBubble
import androidx.compose.material.icons.rounded.Check
import androidx.compose.material.icons.rounded.Explore
import androidx.compose.material.icons.rounded.Home
import androidx.compose.material.icons.rounded.LocalFireDepartment
import androidx.compose.material.icons.rounded.SentimentSatisfiedAlt
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Fill
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.data.AssetResolver
import com.inspirationplanet.app.data.WorkItem
import com.inspirationplanet.app.state.MainTab
import com.inspirationplanet.app.ui.theme.PlanetColors
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs

private object BitmapMemoryCache {
    private val maxKb = (Runtime.getRuntime().maxMemory() / 1024L).toInt()
    private val cache = object : LruCache<String, Bitmap>((maxKb / 10).coerceAtLeast(4096)) {
        override fun sizeOf(key: String, value: Bitmap): Int = value.byteCount / 1024
    }

    fun get(url: String): Bitmap? = cache.get(url)
    fun put(url: String, bitmap: Bitmap) {
        cache.put(url, bitmap)
    }
}

@Composable
fun RemoteOrDrawableImage(
    httpClient: OkHttpClient,
    remoteUrl: String?,
    @DrawableRes fallbackRes: Int,
    contentDescription: String?,
    modifier: Modifier = Modifier,
    contentScale: ContentScale = ContentScale.Crop
) {
    var loadedBitmap by remember(remoteUrl) {
        mutableStateOf(remoteUrl?.let { BitmapMemoryCache.get(it) })
    }

    LaunchedEffect(remoteUrl) {
        if (remoteUrl.isNullOrBlank()) {
            loadedBitmap = null
            return@LaunchedEffect
        }
        val cached = BitmapMemoryCache.get(remoteUrl)
        if (cached != null) {
            loadedBitmap = cached
            return@LaunchedEffect
        }
        val fetched = withContext(Dispatchers.IO) {
            runCatching {
                val request = Request.Builder().url(remoteUrl).build()
                httpClient.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) return@use null
                    val bytes = response.body?.bytes() ?: return@use null
                    BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
                }
            }.getOrNull()
        }
        if (fetched != null) {
            BitmapMemoryCache.put(remoteUrl, fetched)
            loadedBitmap = fetched
        }
    }

    val bitmap = loadedBitmap
    if (bitmap != null) {
        Image(
            bitmap = bitmap.asImageBitmap(),
            contentDescription = contentDescription,
            modifier = modifier,
            contentScale = contentScale
        )
    } else {
        Image(
            painter = painterResource(id = fallbackRes),
            contentDescription = contentDescription,
            modifier = modifier,
            contentScale = contentScale
        )
    }
}

fun parseHexColor(hex: String?, fallback: Color = PlanetColors.PrimaryBlue): Color {
    val cleaned = hex?.trim().orEmpty()
    if (cleaned.isEmpty()) return fallback
    return runCatching { Color(android.graphics.Color.parseColor(cleaned)) }.getOrDefault(fallback)
}

fun formatCount(value: Int): String {
    return when {
        value >= 10000 -> String.format(Locale.US, "%.1f万", value / 10000.0)
        else -> value.toString()
    }
}

fun formatRelativeTime(timestampMs: Long): String {
    if (timestampMs <= 0L) return "刚刚"
    val diff = System.currentTimeMillis() - timestampMs
    return when {
        diff < 60_000L -> "刚刚"
        diff < 3_600_000L -> "${(diff / 60_000L).coerceAtLeast(1)}分钟前"
        diff < 86_400_000L -> "${diff / 3_600_000L}小时前"
        diff < 7 * 86_400_000L -> "${diff / 86_400_000L}天前"
        else -> SimpleDateFormat("MM-dd HH:mm", Locale.CHINA).format(Date(timestampMs))
    }
}

@Composable
fun AuthorAvatar(
    initial: String,
    colorHex: String,
    size: Dp = 32.dp,
    fontSizeSp: Int = 13
) {
    val bg = parseHexColor(colorHex, Color(0xFFCCE0FF))
    val textColor = if ((bg.red * 0.299f + bg.green * 0.587f + bg.blue * 0.114f) > 0.65f) {
        PlanetColors.InkPrimary
    } else {
        Color.White
    }
    Box(
        modifier = Modifier
            .size(size)
            .clip(CircleShape)
            .background(bg),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = initial.ifBlank { "星" }.take(1),
            color = textColor,
            fontSize = fontSizeSp.sp,
            fontWeight = FontWeight.SemiBold
        )
    }
}

@Composable
fun BlueVerifiedBadge(
    verifiedBadge: String,
    verifiedLabel: String = "",
    showSchoolPill: Boolean = true
) {
    if (verifiedBadge != "school" && verifiedBadge != "company") return
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Box(
            modifier = Modifier
                .size(16.dp)
                .clip(CircleShape)
                .background(PlanetColors.BadgeBlue),
            contentAlignment = Alignment.Center
        ) {
            Icon(
                imageVector = Icons.Rounded.Check,
                contentDescription = "官方认证",
                tint = Color.White,
                modifier = Modifier.size(11.dp)
            )
        }
        if (showSchoolPill && verifiedLabel.isNotBlank()) {
            Surface(
                color = Color(0xFFEAF3FF),
                shape = RoundedCornerShape(6.dp),
                border = BorderStroke(0.8.dp, Color(0xFFC9DFFD))
            ) {
                Text(
                    text = verifiedLabel,
                    color = Color(0xFF1D5BC6),
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Medium,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp)
                )
            }
        }
    }
}

@Composable
fun AnimatedHotFlame(modifier: Modifier = Modifier) {
    val infinite = rememberInfiniteTransition(label = "hot_flame")
    val flicker by infinite.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 780, easing = FastOutSlowInEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "flame_flicker"
    )
    val sparkPhase by infinite.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1500, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "spark_phase"
    )

    Canvas(modifier = modifier.size(20.dp)) {
        val width = size.width
        val height = size.height
        val sway = (flicker - 0.5f) * width * 0.08f
        val tipLift = flicker * height * 0.06f

        val outerPath = Path().apply {
            moveTo(width * 0.50f, height * 0.94f)
            cubicTo(
                width * 0.14f, height * 0.88f,
                width * 0.14f, height * 0.52f,
                width * 0.34f, height * 0.34f
            )
            cubicTo(
                width * 0.36f, height * 0.44f,
                width * 0.43f, height * 0.36f,
                width * 0.52f + sway, height * 0.14f - tipLift
            )
            cubicTo(
                width * 0.72f, height * 0.30f,
                width * 0.86f, height * 0.54f,
                width * 0.80f, height * 0.78f
            )
            cubicTo(
                width * 0.75f, height * 0.90f,
                width * 0.62f, height * 0.95f,
                width * 0.50f, height * 0.94f
            )
            close()
        }
        drawPath(
            path = outerPath,
            brush = Brush.verticalGradient(
                colors = listOf(PlanetColors.FlameGold, PlanetColors.FlameOrange, PlanetColors.FlameCore)
            ),
            style = Fill
        )

        val innerPath = Path().apply {
            moveTo(width * 0.50f, height * 0.88f)
            cubicTo(
                width * 0.32f, height * 0.82f,
                width * 0.34f, height * 0.60f,
                width * 0.50f - sway * 0.6f, height * 0.44f - tipLift * 0.5f
            )
            cubicTo(
                width * 0.66f, height * 0.58f,
                width * 0.68f, height * 0.82f,
                width * 0.50f, height * 0.88f
            )
            close()
        }
        drawPath(
            path = innerPath,
            color = Color(0xFFFFE57F),
            style = Fill
        )

        // Two restrained glowing embers inside the tight icon bounds
        val p1 = sparkPhase
        val alpha1 = (1f - abs(p1 - 0.45f) * 2.1f).coerceIn(0f, 0.95f)
        drawCircle(
            color = PlanetColors.FlameOrange.copy(alpha = alpha1),
            radius = width * 0.065f * (1f - p1 * 0.4f),
            center = Offset(width * (0.36f + p1 * 0.10f), height * (0.34f - p1 * 0.28f))
        )
        val p2 = (sparkPhase + 0.5f) % 1f
        val alpha2 = (1f - abs(p2 - 0.45f) * 2.1f).coerceIn(0f, 0.9f)
        drawCircle(
            color = PlanetColors.FlameGold.copy(alpha = alpha2),
            radius = width * 0.055f * (1f - p2 * 0.4f),
            center = Offset(width * (0.68f - p2 * 0.08f), height * (0.38f - p2 * 0.28f))
        )
    }
}

@Composable
fun InboxActionButton(
    unreadCount: Int,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Box(modifier = modifier) {
        Surface(
            onClick = onClick,
            color = PlanetColors.SurfaceWhite.copy(alpha = 0.94f),
            shape = RoundedCornerShape(12.dp),
            border = BorderStroke(1.dp, PlanetColors.BorderHairline),
            shadowElevation = 1.dp,
            modifier = Modifier.size(38.dp)
        ) {
            Box(contentAlignment = Alignment.Center) {
                Icon(
                    imageVector = Icons.Outlined.MailOutline,
                    contentDescription = "我的私信",
                    tint = PlanetColors.InkPrimary,
                    modifier = Modifier.size(19.dp)
                )
            }
        }
        if (unreadCount > 0) {
            Box(
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .offset(x = 2.dp, y = (-2).dp)
                    .size(9.dp)
                    .clip(CircleShape)
                    .background(PlanetColors.DangerRed)
                    .border(1.5.dp, Color.White, CircleShape)
            )
        }
    }
}

@Composable
fun TopSubBar(
    title: String,
    onBack: () -> Unit,
    trailing: @Composable () -> Unit = {}
) {
    Surface(
        color = PlanetColors.SurfaceWhite.copy(alpha = 0.96f),
        shadowElevation = 0.5.dp
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(54.dp)
                .padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(
                onClick = onBack,
                modifier = Modifier.size(44.dp)
            ) {
                Icon(
                    imageVector = Icons.AutoMirrored.Rounded.ArrowBack,
                    contentDescription = "返回",
                    tint = PlanetColors.InkPrimary
                )
            }
            Text(
                text = title,
                color = PlanetColors.InkPrimary,
                fontSize = 17.sp,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier
                    .weight(1f)
                    .padding(horizontal = 4.dp)
            )
            trailing()
        }
    }
}

@Composable
fun MascotEmptyState(
    @DrawableRes mascotRes: Int,
    title: String,
    subtitle: String = "",
    actionLabel: String? = null,
    onAction: (() -> Unit)? = null,
    modifier: Modifier = Modifier
) {
    Column(
        modifier = modifier
            .fillMaxWidth()
            .padding(vertical = 28.dp, horizontal = 24.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Box(
            modifier = Modifier
                .size(104.dp)
                .clip(CircleShape)
                .background(PlanetColors.PrimaryBlueSoft.copy(alpha = 0.72f)),
            contentAlignment = Alignment.Center
        ) {
            Image(
                painter = painterResource(id = mascotRes),
                contentDescription = title,
                modifier = Modifier.size(92.dp),
                contentScale = ContentScale.Fit
            )
        }
        Spacer(modifier = Modifier.height(12.dp))
        Text(
            text = title,
            color = PlanetColors.InkPrimary,
            fontSize = 15.sp,
            fontWeight = FontWeight.SemiBold
        )
        if (subtitle.isNotBlank()) {
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = subtitle,
                color = PlanetColors.InkMuted,
                fontSize = 12.sp,
                textAlign = TextAlign.Center
            )
        }
        if (!actionLabel.isNullOrBlank() && onAction != null) {
            Spacer(modifier = Modifier.height(14.dp))
            Button(
                onClick = onAction,
                shape = RoundedCornerShape(999.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = PlanetColors.PrimaryBlueSoft,
                    contentColor = PlanetColors.PrimaryBlue
                ),
                elevation = ButtonDefaults.buttonElevation(defaultElevation = 0.dp),
                contentPadding = PaddingValues(horizontal = 18.dp, vertical = 8.dp)
            ) {
                Text(text = actionLabel, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
            }
        }
    }
}

@Composable
fun WorkGridCard(
    work: WorkItem,
    baseUrl: String,
    httpClient: OkHttpClient,
    showTypeOverlay: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val remoteCover = AssetResolver.resolveMediaUrl(baseUrl, work.coverUrl)
    val fallbackCover = AssetResolver.coverDrawable(work.coverKey)

    Surface(
        onClick = onClick,
        color = PlanetColors.SurfaceWhite,
        shape = RoundedCornerShape(18.dp),
        border = BorderStroke(0.8.dp, PlanetColors.BorderHairline),
        shadowElevation = 2.dp,
        modifier = modifier.fillMaxWidth()
    ) {
        Column {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .aspectRatio(1.06f)
                    .clip(RoundedCornerShape(topStart = 18.dp, topEnd = 18.dp))
                    .background(PlanetColors.SurfaceSubtle)
            ) {
                RemoteOrDrawableImage(
                    httpClient = httpClient,
                    remoteUrl = remoteCover,
                    fallbackRes = fallbackCover,
                    contentDescription = work.title,
                    modifier = Modifier.fillMaxSize(),
                    contentScale = ContentScale.Crop
                )
                if (showTypeOverlay && work.workType.isNotBlank()) {
                    Surface(
                        color = Color(0x991C2A3A),
                        shape = RoundedCornerShape(999.dp),
                        modifier = Modifier
                            .align(Alignment.TopStart)
                            .padding(8.dp)
                    ) {
                        Text(
                            text = work.workType,
                            color = Color.White,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Medium,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp)
                        )
                    }
                }
            }

            Column(modifier = Modifier.padding(horizontal = 11.dp, vertical = 10.dp)) {
                Text(
                    text = work.title,
                    color = PlanetColors.InkPrimary,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Spacer(modifier = Modifier.height(3.dp))
                Text(
                    text = work.shortDesc,
                    color = PlanetColors.InkSecondary,
                    fontSize = 12.sp,
                    lineHeight = 16.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Spacer(modifier = Modifier.height(8.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier.weight(1f)
                    ) {
                        AuthorAvatar(
                            initial = work.author.initial,
                            colorHex = work.author.avatarColor,
                            size = 18.dp,
                            fontSizeSp = 10
                        )
                        Spacer(modifier = Modifier.width(5.dp))
                        Text(
                            text = if (showTypeOverlay) work.author.name else "${work.author.name} · ${work.workType}",
                            color = PlanetColors.InkMuted,
                            fontSize = 11.sp,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    if (showTypeOverlay) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                imageVector = Icons.Rounded.LocalFireDepartment,
                                contentDescription = null,
                                tint = PlanetColors.PrimaryBlue,
                                modifier = Modifier.size(13.dp)
                            )
                            Spacer(modifier = Modifier.width(2.dp))
                            Text(
                                text = formatCount(work.metrics.heat7d.coerceAtLeast(work.metrics.users30d)),
                                color = PlanetColors.InkSecondary,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.SemiBold
                            )
                        }
                    }
                }
                if (!showTypeOverlay) {
                    Spacer(modifier = Modifier.height(8.dp))
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(
                            text = "${formatCount(work.metrics.users30d.coerceAtLeast(work.metrics.heat7d))} 人试用",
                            color = PlanetColors.InkSecondary,
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Medium
                        )
                        Surface(
                            color = PlanetColors.PrimaryBlueSoft,
                            shape = RoundedCornerShape(999.dp)
                        ) {
                            Text(
                                text = "试用 →",
                                color = PlanetColors.PrimaryBlue,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.SemiBold,
                                modifier = Modifier.padding(horizontal = 9.dp, vertical = 3.dp)
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun CurvedFloatingBottomDock(
    activeTab: MainTab,
    unreadCount: Int,
    onSelectTab: (MainTab) -> Unit,
    onCenterPublish: () -> Unit,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .fillMaxWidth()
            .navigationBarsPadding()
            .height(74.dp),
        contentAlignment = Alignment.BottomCenter
    ) {
        // Smooth white curved bar matching frozen UI dock
        Canvas(
            modifier = Modifier
                .fillMaxWidth()
                .height(62.dp)
                .align(Alignment.BottomCenter)
        ) {
            val w = size.width
            val h = size.height
            val center = w / 2f
            val bumpHalf = 52.dp.toPx()
            val bumpTop = -12.dp.toPx()
            val barTop = 2.dp.toPx()

            val dockPath = Path().apply {
                moveTo(0f, barTop)
                lineTo(center - bumpHalf, barTop)
                cubicTo(
                    center - bumpHalf * 0.55f, barTop,
                    center - bumpHalf * 0.42f, bumpTop,
                    center, bumpTop
                )
                cubicTo(
                    center + bumpHalf * 0.42f, bumpTop,
                    center + bumpHalf * 0.55f, barTop,
                    center + bumpHalf, barTop
                )
                lineTo(w, barTop)
                lineTo(w, h)
                lineTo(0f, h)
                close()
            }
            drawPath(path = dockPath, color = Color.White)
            drawLine(
                color = PlanetColors.BorderHairline,
                start = Offset(0f, barTop),
                end = Offset(center - bumpHalf, barTop),
                strokeWidth = 1.dp.toPx()
            )
            drawLine(
                color = PlanetColors.BorderHairline,
                start = Offset(center + bumpHalf, barTop),
                end = Offset(w, barTop),
                strokeWidth = 1.dp.toPx()
            )
        }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(60.dp)
                .align(Alignment.BottomCenter)
                .padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            DockNavButton(
                tab = MainTab.HOME,
                selected = activeTab == MainTab.HOME,
                showDot = false,
                onClick = { onSelectTab(MainTab.HOME) },
                modifier = Modifier.weight(1f)
            )
            DockNavButton(
                tab = MainTab.PLAZA,
                selected = activeTab == MainTab.PLAZA,
                showDot = false,
                onClick = { onSelectTab(MainTab.PLAZA) },
                modifier = Modifier.weight(1f)
            )
            Spacer(modifier = Modifier.width(74.dp))
            DockNavButton(
                tab = MainTab.FORUM,
                selected = activeTab == MainTab.FORUM,
                showDot = unreadCount > 0,
                onClick = { onSelectTab(MainTab.FORUM) },
                modifier = Modifier.weight(1f)
            )
            DockNavButton(
                tab = MainTab.MINE,
                selected = activeTab == MainTab.MINE,
                showDot = false,
                onClick = { onSelectTab(MainTab.MINE) },
                modifier = Modifier.weight(1f)
            )
        }

        // Centered elevated blue '+' button
        Box(
            modifier = Modifier
                .align(Alignment.TopCenter)
                .offset(y = 2.dp)
                .size(54.dp)
                .shadow(10.dp, CircleShape, ambientColor = PlanetColors.PrimaryBlue, spotColor = PlanetColors.PrimaryBlue)
                .clip(CircleShape)
                .background(
                    Brush.linearGradient(
                        colors = listOf(Color(0xFF478BFF), PlanetColors.PrimaryBlue)
                    )
                )
                .clickable(onClick = onCenterPublish),
            contentAlignment = Alignment.Center
        ) {
            Icon(
                imageVector = Icons.Rounded.Add,
                contentDescription = "发布作品或发帖",
                tint = Color.White,
                modifier = Modifier.size(30.dp)
            )
        }
    }
}

@Composable
private fun DockNavButton(
    tab: MainTab,
    selected: Boolean,
    showDot: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    val icon = when (tab) {
        MainTab.HOME -> if (selected) Icons.Rounded.Home else Icons.Outlined.Home
        MainTab.PLAZA -> if (selected) Icons.Rounded.Explore else Icons.Outlined.Explore
        MainTab.FORUM -> if (selected) Icons.Rounded.ChatBubble else Icons.Outlined.ChatBubbleOutline
        MainTab.MINE -> if (selected) Icons.Rounded.SentimentSatisfiedAlt else Icons.Outlined.SentimentSatisfied
    }
    val tint = if (selected) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary
    Column(
        modifier = modifier
            .height(56.dp)
            .clickable(onClick = onClick),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center
    ) {
        Box {
            Icon(
                imageVector = icon,
                contentDescription = tab.label,
                tint = tint,
                modifier = Modifier.size(22.dp)
            )
            if (showDot) {
                Box(
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .offset(x = 3.dp, y = (-2).dp)
                        .size(7.dp)
                        .clip(CircleShape)
                        .background(PlanetColors.DangerRed)
                )
            }
        }
        Spacer(modifier = Modifier.height(2.dp))
        Text(
            text = tab.label,
            color = tint,
            fontSize = 11.sp,
            fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Normal
        )
    }
}
