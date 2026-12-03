package com.inspirationplanet.app.ui.screens

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AddPhotoAlternate
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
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
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.data.AssetResolver
import com.inspirationplanet.app.data.PostDraft
import com.inspirationplanet.app.data.WorkDraft
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.RemoteOrDrawableImage
import com.inspirationplanet.app.ui.components.TopSubBar
import com.inspirationplanet.app.ui.theme.PlanetColors
import okhttp3.OkHttpClient

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PublishWorkScreen(
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onBack: () -> Unit,
    onDraftChange: (WorkDraft) -> Unit,
    onClearDraft: () -> Unit,
    onUploadCover: (Uri, (String) -> Unit) -> Unit,
    onSubmit: (WorkDraft) -> Unit,
    onOpenCert: () -> Unit
) {
    var draft by remember(state.workDraft.updatedAt) { mutableStateOf(state.workDraft) }
    fun update(block: (WorkDraft) -> WorkDraft) {
        val next = block(draft)
        draft = next
        onDraftChange(next)
    }

    val coverPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia()
    ) { uri ->
        if (uri != null) {
            onUploadCover(uri) { uploadedUrl ->
                update { it.copy(coverUrl = uploadedUrl) }
            }
        }
    }

    val fieldColors = OutlinedTextFieldDefaults.colors(
        focusedBorderColor = PlanetColors.PrimaryBlue,
        unfocusedBorderColor = PlanetColors.BorderHairline,
        focusedContainerColor = Color(0xFFFAFBFD),
        unfocusedContainerColor = Color(0xFFFAFBFD)
    )

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
            .imePadding()
    ) {
        TopSubBar(
            title = "发布作品",
            onBack = onBack,
            trailing = {
                if (draft.isNotEmpty) {
                    TextButton(onClick = {
                        draft = WorkDraft()
                        onClearDraft()
                    }) {
                        Text("清空草稿", fontSize = 12.sp, color = PlanetColors.InkMuted)
                    }
                }
            }
        )

        LazyColumn(
            modifier = Modifier.weight(1f),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            if (!state.studentVerified) {
                item {
                    Surface(
                        onClick = onOpenCert,
                        color = PlanetColors.WarnSoft,
                        shape = RoundedCornerShape(14.dp),
                        border = BorderStroke(1.dp, Color(0xFFFDE68A)),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier.padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                text = "完成校园身份认证后即可提交作品，当前可先编辑并自动保存草稿。",
                                fontSize = 12.sp,
                                color = PlanetColors.WarnAmber,
                                modifier = Modifier.weight(1f)
                            )
                            Text("去认证 >", fontSize = 12.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.PrimaryBlue)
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
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        FormSectionHeader("基本信息", "草稿自动保存在本机")
                        OutlinedTextField(
                            value = draft.title,
                            onValueChange = { v -> update { it.copy(title = v) } },
                            label = { Text("作品名称 *") },
                            placeholder = { Text("如：地质标本识别助手") },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = draft.shortDesc,
                            onValueChange = { v -> update { it.copy(shortDesc = v) } },
                            label = { Text("一句话介绍 *") },
                            placeholder = { Text("用一句话说明它解决什么校园问题") },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = draft.description,
                            onValueChange = { v -> update { it.copy(description = v) } },
                            label = { Text("详细说明 *") },
                            placeholder = { Text("介绍使用流程、技术亮点与适用场景...") },
                            minLines = 3,
                            maxLines = 6,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = draft.entryUrl,
                            onValueChange = { v -> update { it.copy(entryUrl = v) } },
                            label = { Text("体验或下载地址 (HTTPS) *") },
                            placeholder = { Text("https://example.edu.cn/my-ai-work") },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )
                    }
                }
            }

            item {
                Surface(
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        FormSectionHeader("分类与属性", "用于首页推荐与广场检索")
                        Text("作品类型", fontSize = 13.sp, fontWeight = FontWeight.Medium, color = PlanetColors.InkSecondary)
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            state.meta.workTypes.forEach { t ->
                                FilterChip(
                                    selected = draft.workType == t,
                                    onClick = { update { it.copy(workType = t) } },
                                    label = { Text(t, fontSize = 12.sp) },
                                    colors = FilterChipDefaults.filterChipColors(
                                        selectedContainerColor = PlanetColors.PrimaryBlueSoft,
                                        selectedLabelColor = PlanetColors.PrimaryBlue
                                    )
                                )
                            }
                        }

                        Text("所属学院", fontSize = 13.sp, fontWeight = FontWeight.Medium, color = PlanetColors.InkSecondary)
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            state.meta.colleges.forEach { c ->
                                FilterChip(
                                    selected = draft.college == c,
                                    onClick = { update { it.copy(college = c) } },
                                    label = { Text(c, fontSize = 12.sp) },
                                    colors = FilterChipDefaults.filterChipColors(
                                        selectedContainerColor = PlanetColors.PrimaryBlueSoft,
                                        selectedLabelColor = PlanetColors.PrimaryBlue
                                    )
                                )
                            }
                        }

                        Text("交付形态", fontSize = 13.sp, fontWeight = FontWeight.Medium, color = PlanetColors.InkSecondary)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            listOf("web" to "网页在线体验", "android" to "安卓原生应用").forEach { (k, label) ->
                                FilterChip(
                                    selected = draft.delivery == k,
                                    onClick = { update { it.copy(delivery = k) } },
                                    label = { Text(label, fontSize = 12.sp) },
                                    colors = FilterChipDefaults.filterChipColors(
                                        selectedContainerColor = PlanetColors.PrimaryBlueSoft,
                                        selectedLabelColor = PlanetColors.PrimaryBlue
                                    )
                                )
                            }
                        }

                        OutlinedTextField(
                            value = draft.tagsText,
                            onValueChange = { v -> update { it.copy(tagsText = v) } },
                            label = { Text("关键词标签（逗号或空格分隔）") },
                            placeholder = { Text("地质, 实习, 智能体") },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )
                    }
                }
            }

            item {
                Surface(
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        FormSectionHeader("作品封面", "可从相册上传或选用预设封面")
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(12.dp)
                        ) {
                            RemoteOrDrawableImage(
                                httpClient = httpClient,
                                remoteUrl = AssetResolver.resolveMediaUrl(state.baseUrl, draft.coverUrl),
                                fallbackRes = AssetResolver.coverDrawable(draft.coverKey),
                                contentDescription = "封面预览",
                                modifier = Modifier
                                    .size(72.dp)
                                    .clip(RoundedCornerShape(14.dp))
                            )
                            Surface(
                                onClick = {
                                    coverPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                                },
                                color = PlanetColors.PrimaryBlueSoft,
                                shape = RoundedCornerShape(12.dp)
                            ) {
                                Row(
                                    modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                                ) {
                                    Icon(Icons.Outlined.AddPhotoAlternate, contentDescription = null, tint = PlanetColors.PrimaryBlue, modifier = Modifier.size(18.dp))
                                    Text("从相册上传封面", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.PrimaryBlue)
                                }
                            }
                        }

                        Row(
                            modifier = Modifier.horizontalScroll(rememberScrollState()),
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            AssetResolver.coverOptions.forEach { (key, label) ->
                                val selected = draft.coverUrl.isBlank() && draft.coverKey == key
                                Column(
                                    horizontalAlignment = Alignment.CenterHorizontally,
                                    modifier = Modifier
                                        .clip(RoundedCornerShape(12.dp))
                                        .border(
                                            width = if (selected) 2.dp else 1.dp,
                                            color = if (selected) PlanetColors.PrimaryBlue else PlanetColors.BorderHairline,
                                            shape = RoundedCornerShape(12.dp)
                                        )
                                        .clickable { update { it.copy(coverKey = key, coverUrl = "") } }
                                        .padding(4.dp)
                                ) {
                                    Image(
                                        painter = painterResource(id = AssetResolver.coverDrawable(key)),
                                        contentDescription = label,
                                        contentScale = ContentScale.Crop,
                                        modifier = Modifier
                                            .size(52.dp)
                                            .clip(RoundedCornerShape(8.dp))
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        Surface(
            color = PlanetColors.SurfaceWhite,
            shadowElevation = 6.dp,
            border = BorderStroke(0.8.dp, PlanetColors.BorderHairline)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .navigationBarsPadding()
                    .padding(horizontal = 16.dp, vertical = 10.dp)
            ) {
                Button(
                    enabled = !state.actionBusy,
                    onClick = { onSubmit(draft) },
                    shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(48.dp)
                ) {
                    Text(if (state.actionBusy) "正在提交..." else "提交作品进入审核", fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ComposePostScreen(
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onBack: () -> Unit,
    onDraftChange: (PostDraft) -> Unit,
    onClearDraft: () -> Unit,
    onUploadPhoto: (Uri, (String) -> Unit) -> Unit,
    onSubmit: (PostDraft) -> Unit
) {
    var draft by remember(state.postDraft.updatedAt) { mutableStateOf(state.postDraft) }
    fun update(block: (PostDraft) -> PostDraft) {
        val next = block(draft)
        draft = next
        onDraftChange(next)
    }

    val photoPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia()
    ) { uri ->
        if (uri != null && draft.photos.size < 3) {
            onUploadPhoto(uri) { uploadedUrl ->
                update { it.copy(photos = (it.photos + uploadedUrl).take(3)) }
            }
        }
    }

    val fieldColors = OutlinedTextFieldDefaults.colors(
        focusedBorderColor = PlanetColors.PrimaryBlue,
        unfocusedBorderColor = PlanetColors.BorderHairline,
        focusedContainerColor = Color(0xFFFAFBFD),
        unfocusedContainerColor = Color(0xFFFAFBFD)
    )

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
            .imePadding()
    ) {
        TopSubBar(
            title = "发帖讨论",
            onBack = onBack,
            trailing = {
                if (draft.isNotEmpty) {
                    TextButton(onClick = {
                        draft = PostDraft()
                        onClearDraft()
                    }) {
                        Text("清空草稿", fontSize = 12.sp, color = PlanetColors.InkMuted)
                    }
                }
            }
        )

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
                        FormSectionHeader("讨论内容", "草稿自动保存在本机")
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            state.meta.postKinds.forEach { k ->
                                FilterChip(
                                    selected = draft.kind == k,
                                    onClick = { update { it.copy(kind = k) } },
                                    label = { Text(k, fontSize = 12.sp) },
                                    colors = FilterChipDefaults.filterChipColors(
                                        selectedContainerColor = PlanetColors.PrimaryBlueSoft,
                                        selectedLabelColor = PlanetColors.PrimaryBlue
                                    )
                                )
                            }
                        }

                        OutlinedTextField(
                            value = draft.title,
                            onValueChange = { v -> update { it.copy(title = v) } },
                            label = { Text("标题 *") },
                            placeholder = { Text("提出你的问题、观点或组队需求") },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = draft.content,
                            onValueChange = { v -> update { it.copy(content = v) } },
                            label = { Text("正文 *") },
                            placeholder = { Text("写清背景细节，更容易收到同学的实用回复...") },
                            minLines = 5,
                            maxLines = 10,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )

                        FormSectionHeader("配图 (${draft.photos.size} / 3)", "支持 PNG / JPG / WEBP")
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                            draft.photos.forEachIndexed { idx, photoUrl ->
                                Box(modifier = Modifier.size(76.dp)) {
                                    RemoteOrDrawableImage(
                                        httpClient = httpClient,
                                        remoteUrl = AssetResolver.resolveMediaUrl(state.baseUrl, photoUrl),
                                        fallbackRes = R.drawable.cover_poster,
                                        contentDescription = "配图",
                                        modifier = Modifier
                                            .fillMaxSize()
                                            .clip(RoundedCornerShape(12.dp))
                                    )
                                    Box(
                                        modifier = Modifier
                                            .align(Alignment.TopEnd)
                                            .padding(3.dp)
                                            .size(20.dp)
                                            .clip(CircleShape)
                                            .background(Color(0xBB000000))
                                            .clickable {
                                                update { it.copy(photos = it.photos.filterIndexed { i, _ -> i != idx }) }
                                            },
                                        contentAlignment = Alignment.Center
                                    ) {
                                        Icon(Icons.Rounded.Close, contentDescription = "删除图片", tint = Color.White, modifier = Modifier.size(13.dp))
                                    }
                                }
                            }
                            if (draft.photos.size < 3) {
                                Surface(
                                    onClick = {
                                        photoPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                                    },
                                    color = PlanetColors.SurfaceSubtle,
                                    shape = RoundedCornerShape(12.dp),
                                    border = BorderStroke(1.dp, PlanetColors.BorderHairline),
                                    modifier = Modifier.size(76.dp)
                                ) {
                                    Column(
                                        verticalArrangement = Arrangement.Center,
                                        horizontalAlignment = Alignment.CenterHorizontally
                                    ) {
                                        Icon(Icons.Outlined.AddPhotoAlternate, contentDescription = "添加配图", tint = PlanetColors.InkMuted)
                                        Text("添加图片", fontSize = 10.sp, color = PlanetColors.InkMuted)
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // Optional reference work selector
            if (state.homeWorks.isNotEmpty()) {
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(18.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                    ) {
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            FormSectionHeader("关联作品（选填）", "方便同学一键直达体验")
                            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                FilterChip(
                                    selected = draft.refWorkId.isBlank(),
                                    onClick = { update { it.copy(refWorkId = "") } },
                                    label = { Text("不关联", fontSize = 12.sp) }
                                )
                                state.homeWorks.take(8).forEach { w ->
                                    FilterChip(
                                        selected = draft.refWorkId == w.id,
                                        onClick = { update { it.copy(refWorkId = w.id) } },
                                        label = { Text(w.title, fontSize = 12.sp) },
                                        colors = FilterChipDefaults.filterChipColors(
                                            selectedContainerColor = PlanetColors.PrimaryBlueSoft,
                                            selectedLabelColor = PlanetColors.PrimaryBlue
                                        )
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        Surface(
            color = PlanetColors.SurfaceWhite,
            shadowElevation = 6.dp,
            border = BorderStroke(0.8.dp, PlanetColors.BorderHairline)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .navigationBarsPadding()
                    .padding(horizontal = 16.dp, vertical = 10.dp)
            ) {
                Button(
                    enabled = !state.actionBusy,
                    onClick = { onSubmit(draft) },
                    shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(48.dp)
                ) {
                    Text(if (state.actionBusy) "发布中..." else "立即发布帖子", fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }
    }
}

@Composable
private fun FormSectionHeader(title: String, hint: String) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(title, fontSize = 14.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
        Text(hint, fontSize = 11.sp, color = PlanetColors.InkMuted)
    }
}
