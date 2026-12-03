package com.inspirationplanet.app.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.DeleteOutline
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.Tune
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.InboxActionButton
import com.inspirationplanet.app.ui.components.MascotEmptyState
import com.inspirationplanet.app.ui.components.PlazaFilterSheet
import com.inspirationplanet.app.ui.components.WorkGridCard
import com.inspirationplanet.app.ui.theme.PlanetColors
import okhttp3.OkHttpClient

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PlazaScreen(
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onEditingSearchChange: (Boolean) -> Unit,
    onSubmitSearch: (String) -> Unit,
    onClearHistory: () -> Unit,
    onWorkTypeChange: (String) -> Unit,
    onSortChange: (String) -> Unit,
    onDaysChange: (Int) -> Unit,
    onApplyFilters: (college: String, delivery: String) -> Unit,
    onOpenInbox: () -> Unit,
    onOpenWork: (String) -> Unit
) {
    var draftQuery by remember(state.plazaQuery) { mutableStateOf(state.plazaQuery) }
    var showFilterSheet by remember { mutableStateOf(false) }
    val activeFilterCount = (if (state.plazaCollege.isNotBlank()) 1 else 0) + (if (state.plazaDelivery.isNotBlank()) 1 else 0)

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.TopAuraBrush)
    ) {
        if (state.plazaEditingSearch) {
            // Dedicated search input view with hot tags and local search history
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .background(PlanetColors.CanvasBg)
                    .statusBarsPadding()
                    .padding(horizontal = 16.dp, vertical = 10.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    IconButton(onClick = { onEditingSearchChange(false) }, modifier = Modifier.size(40.dp)) {
                        Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "返回广场", tint = PlanetColors.InkPrimary)
                    }
                    Surface(
                        color = Color.White,
                        shape = RoundedCornerShape(12.dp),
                        border = BorderStroke(1.dp, PlanetColors.PrimaryBlue.copy(alpha = 0.4f)),
                        modifier = Modifier
                            .weight(1f)
                            .height(42.dp)
                    ) {
                        Row(
                            modifier = Modifier
                                .fillMaxSize()
                                .padding(horizontal = 12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(Icons.Rounded.Search, contentDescription = null, tint = PlanetColors.InkMuted, modifier = Modifier.size(18.dp))
                            Spacer(modifier = Modifier.width(8.dp))
                            Box(modifier = Modifier.weight(1f), contentAlignment = Alignment.CenterStart) {
                                if (draftQuery.isEmpty()) {
                                    Text("搜索作品、作者或关键词", color = PlanetColors.InkMuted, fontSize = 14.sp)
                                }
                                BasicTextField(
                                    value = draftQuery,
                                    onValueChange = { draftQuery = it },
                                    singleLine = true,
                                    textStyle = TextStyle(color = PlanetColors.InkPrimary, fontSize = 14.sp),
                                    cursorBrush = SolidColor(PlanetColors.PrimaryBlue),
                                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                                    keyboardActions = KeyboardActions(onSearch = { onSubmitSearch(draftQuery) }),
                                    modifier = Modifier.fillMaxWidth()
                                )
                            }
                            if (draftQuery.isNotEmpty()) {
                                Icon(
                                    imageVector = Icons.Rounded.Close,
                                    contentDescription = "清空",
                                    tint = PlanetColors.InkMuted,
                                    modifier = Modifier
                                        .size(18.dp)
                                        .clickable { draftQuery = "" }
                                )
                            }
                        }
                    }
                    TextButton(onClick = { onSubmitSearch(draftQuery) }) {
                        Text("搜索", color = PlanetColors.PrimaryBlue, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                    }
                }

                if (state.searchHistory.isNotEmpty()) {
                    Spacer(modifier = Modifier.height(18.dp))
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text("最近搜索", fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            modifier = Modifier.clickable(onClick = onClearHistory)
                        ) {
                            Icon(Icons.Rounded.DeleteOutline, contentDescription = "清空历史", tint = PlanetColors.InkMuted, modifier = Modifier.size(15.dp))
                            Spacer(modifier = Modifier.width(2.dp))
                            Text("清空", fontSize = 12.sp, color = PlanetColors.InkMuted)
                        }
                    }
                    Spacer(modifier = Modifier.height(10.dp))
                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        state.searchHistory.forEach { term ->
                            Surface(
                                onClick = {
                                    draftQuery = term
                                    onSubmitSearch(term)
                                },
                                color = Color.White,
                                shape = RoundedCornerShape(999.dp),
                                border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                            ) {
                                Text(term, fontSize = 13.sp, color = PlanetColors.InkPrimary, modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp))
                            }
                        }
                    }
                }

                if (state.hotKeywords.isNotEmpty()) {
                    Spacer(modifier = Modifier.height(22.dp))
                    Text("校园热搜", fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                    Spacer(modifier = Modifier.height(10.dp))
                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        state.hotKeywords.forEach { kw ->
                            Surface(
                                onClick = {
                                    draftQuery = kw
                                    onSubmitSearch(kw)
                                },
                                color = PlanetColors.PrimaryBlueSoft,
                                shape = RoundedCornerShape(999.dp)
                            ) {
                                Text(kw, fontSize = 13.sp, color = PlanetColors.PrimaryBlue, fontWeight = FontWeight.Medium, modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp))
                            }
                        }
                    }
                }
            }
        } else {
            LazyColumn(
                modifier = Modifier
                    .fillMaxSize()
                    .statusBarsPadding(),
                contentPadding = PaddingValues(bottom = 100.dp)
            ) {
                // Search bar + inbox button
                item {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Surface(
                            onClick = { onEditingSearchChange(true) },
                            color = Color.White.copy(alpha = 0.96f),
                            shape = RoundedCornerShape(999.dp),
                            border = BorderStroke(1.dp, PlanetColors.BorderHairline),
                            shadowElevation = 1.dp,
                            modifier = Modifier
                                .weight(1f)
                                .height(42.dp)
                        ) {
                            Row(
                                modifier = Modifier
                                    .fillMaxSize()
                                    .padding(horizontal = 14.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Icon(Icons.Rounded.Search, contentDescription = "搜索", tint = PlanetColors.InkMuted, modifier = Modifier.size(18.dp))
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = state.plazaQuery.ifBlank { "搜索作品、作者或关键词" },
                                    color = if (state.plazaQuery.isBlank()) PlanetColors.InkMuted else PlanetColors.InkPrimary,
                                    fontSize = 14.sp,
                                    modifier = Modifier.weight(1f)
                                )
                                if (state.plazaQuery.isNotBlank()) {
                                    Icon(
                                        imageVector = Icons.Rounded.Close,
                                        contentDescription = "清除搜索",
                                        tint = PlanetColors.InkMuted,
                                        modifier = Modifier
                                            .size(18.dp)
                                            .clickable {
                                                draftQuery = ""
                                                onSubmitSearch("")
                                            }
                                    )
                                }
                            }
                        }
                        InboxActionButton(unreadCount = state.unreadMessagesCount, onClick = onOpenInbox)
                    }
                }

                // Underline work type tabs
                item {
                    val types = listOf("" to "全部") + state.meta.workTypes.map { it to it }
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState())
                            .padding(horizontal = 16.dp, vertical = 4.dp),
                        horizontalArrangement = Arrangement.spacedBy(20.dp)
                    ) {
                        types.forEach { (key, label) ->
                            val active = state.plazaWorkType == key
                            Column(
                                horizontalAlignment = Alignment.CenterHorizontally,
                                modifier = Modifier
                                    .clickable { onWorkTypeChange(key) }
                                    .padding(vertical = 4.dp)
                            ) {
                                Text(
                                    text = label,
                                    fontSize = 14.sp,
                                    fontWeight = if (active) FontWeight.Bold else FontWeight.Normal,
                                    color = if (active) PlanetColors.InkPrimary else PlanetColors.InkSecondary
                                )
                                Spacer(modifier = Modifier.height(5.dp))
                                Box(
                                    modifier = Modifier
                                        .width(20.dp)
                                        .height(2.5.dp)
                                        .clip(RoundedCornerShape(999.dp))
                                        .background(if (active) PlanetColors.PrimaryBlue else Color.Transparent)
                                )
                            }
                        }
                    }
                }

                // Sort segmented bar + Filter button
                item {
                    Column(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 6.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Surface(color = Color(0xFFEBF1F8), shape = RoundedCornerShape(10.dp)) {
                                Row(modifier = Modifier.padding(3.dp), horizontalArrangement = Arrangement.spacedBy(2.dp)) {
                listOf("hot" to "人气", "rise" to "上升", "new" to "最新").forEach { (key, label) ->
                                        val active = state.plazaSort == key
                                        Surface(
                                            onClick = { onSortChange(key) },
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
                                onClick = { showFilterSheet = true },
                                color = if (activeFilterCount > 0) PlanetColors.PrimaryBlueSoft else Color.White,
                                shape = RoundedCornerShape(10.dp),
                                border = BorderStroke(
                                    1.dp,
                                    if (activeFilterCount > 0) PlanetColors.PrimaryBlue else PlanetColors.BorderHairline
                                )
                            ) {
                                Row(
                                    modifier = Modifier.padding(horizontal = 11.dp, vertical = 6.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(4.dp)
                                ) {
                                    Icon(
                                        imageVector = Icons.Rounded.Tune,
                                        contentDescription = "筛选",
                                        tint = if (activeFilterCount > 0) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary,
                                        modifier = Modifier.size(15.dp)
                                    )
                                    Text(
                                        text = if (activeFilterCount > 0) "筛选 ($activeFilterCount)" else "筛选",
                                        fontSize = 12.sp,
                                        fontWeight = FontWeight.Medium,
                                        color = if (activeFilterCount > 0) PlanetColors.PrimaryBlue else PlanetColors.InkPrimary
                                    )
                                }
                            }
                        }

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Surface(color = Color(0xFFEBF1F8), shape = RoundedCornerShape(10.dp)) {
                                Row(modifier = Modifier.padding(3.dp), horizontalArrangement = Arrangement.spacedBy(2.dp)) {
                                    listOf(7 to "近 7 天", 30 to "近 30 天").forEach { (d, label) ->
                                        val active = state.plazaDays == d
                                        Surface(
                                            onClick = { onDaysChange(d) },
                                            color = if (active) Color.White else Color.Transparent,
                                            shape = RoundedCornerShape(8.dp),
                                            shadowElevation = if (active) 1.dp else 0.dp
                                        ) {
                                            Text(
                                                text = label,
                                                fontSize = 12.sp,
                                                fontWeight = if (active) FontWeight.SemiBold else FontWeight.Normal,
                                                color = if (active) PlanetColors.InkPrimary else PlanetColors.InkSecondary,
                                                modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                                            )
                                        }
                                    }
                                }
                            }
                            Text(
                                text = "共 ${state.plazaTotal} 件作品",
                                fontSize = 12.sp,
                                color = PlanetColors.InkMuted
                            )
                        }
                    }
                }

                if (state.plazaLoading && state.plazaWorks.isEmpty()) {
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
                } else if (state.plazaWorks.isEmpty()) {
                    item {
                        MascotEmptyState(
                            mascotRes = R.drawable.pose_empty_search,
                            title = "没有找到匹配的作品",
                            subtitle = "试试更换关键词或重置学院与形态筛选",
                            actionLabel = "重置全部条件",
                            onAction = {
                                draftQuery = ""
                                onSubmitSearch("")
                                onWorkTypeChange("")
                                onApplyFilters("", "")
                            }
                        )
                    }
                } else {
                    val rows = state.plazaWorks.chunked(2)
                    items(rows.size) { rowIdx ->
                        val pair = rows[rowIdx]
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
    }

    if (showFilterSheet) {
        PlazaFilterSheet(
            colleges = state.meta.colleges,
            selectedCollege = state.plazaCollege,
            selectedDelivery = state.plazaDelivery,
            onDismiss = { showFilterSheet = false },
            onApply = { col, del ->
                showFilterSheet = false
                onApplyFilters(col, del)
            }
        )
    }
}
