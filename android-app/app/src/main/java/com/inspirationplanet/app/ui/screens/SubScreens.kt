package com.inspirationplanet.app.ui.screens

import androidx.annotation.DrawableRes
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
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
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.BlueVerifiedBadge
import com.inspirationplanet.app.ui.components.MascotEmptyState
import com.inspirationplanet.app.ui.components.TopSubBar
import com.inspirationplanet.app.ui.components.WorkGridCard
import com.inspirationplanet.app.ui.components.formatRelativeTime
import com.inspirationplanet.app.ui.theme.PlanetColors
import okhttp3.OkHttpClient

@Composable
fun CertificationScreen(
    state: PlanetUiState,
    onBack: () -> Unit,
    onSubmit: (kind: String, orgName: String, unitName: String, remark: String, onDone: () -> Unit) -> Unit
) {
    var selectedKind by remember { mutableStateOf("student") }
    var orgName by remember { mutableStateOf("河北地质大学") }
    var unitName by remember { mutableStateOf(state.currentUser?.school?.ifBlank { "信息工程学院" } ?: "信息工程学院") }
    var remark by remember { mutableStateOf("") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
            .imePadding()
    ) {
        TopSubBar(title = "身份认证", onBack = onBack)

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            // Current certification status
            item {
                Surface(
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(16.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Image(
                            painter = painterResource(id = R.drawable.icon3d_cert_badge),
                            contentDescription = "认证状态",
                            modifier = Modifier.size(46.dp),
                            contentScale = ContentScale.Fit
                        )
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text(
                                    text = state.currentUser?.name ?: "当前账号",
                                    fontSize = 16.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = PlanetColors.InkPrimary
                                )
                                BlueVerifiedBadge(state.verifiedBadge, state.verifiedLabel)
                            }
                            Text(
                                text = when {
                                    state.verifiedBadge == "school" || state.verifiedBadge == "company" ->
                                        "已通过官方蓝标认证，同时具备校园作品发布资格"
                                    state.studentVerified ->
                                        "已通过校园学生身份核验，可直接发布作品"
                                    else ->
                                        "尚未认证：学生核验后可发布作品；高校与企业机构可申请官方蓝标"
                                },
                                fontSize = 12.sp,
                                color = PlanetColors.InkSecondary
                            )
                        }
                    }
                }
            }

            // Clean certification track picker (Student basic vs School / Company official blue badge)
            item {
                Surface(
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                ) {
                    Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("选择认证类型", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            CertKindTile(
                                iconRes = R.drawable.icon3d_cert_student,
                                title = "学生身份",
                                desc = "解锁发布作品",
                                selected = selectedKind == "student",
                                onClick = { selectedKind = "student" },
                                modifier = Modifier.weight(1f)
                            )
                            CertKindTile(
                                iconRes = R.drawable.icon3d_cert_school,
                                title = "高校机构",
                                desc = "授予官方蓝标",
                                selected = selectedKind == "school",
                                onClick = { selectedKind = "school" },
                                modifier = Modifier.weight(1f)
                            )
                            CertKindTile(
                                iconRes = R.drawable.icon3d_cert_company,
                                title = "企业团队",
                                desc = "授予官方蓝标",
                                selected = selectedKind == "company",
                                onClick = { selectedKind = "company" },
                                modifier = Modifier.weight(1f)
                            )
                        }

                        OutlinedTextField(
                            value = orgName,
                            onValueChange = { orgName = it },
                            label = { Text(if (selectedKind == "company") "企业 / 工作室名称" else "学校名称") },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = unitName,
                            onValueChange = { unitName = it },
                            label = { Text(if (selectedKind == "company") "所属部门 / 团队" else "学院 / 专业") },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = remark,
                            onValueChange = { remark = it },
                            label = { Text("补充核验说明（如学号/教职工邮箱）") },
                            maxLines = 3,
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.fillMaxWidth()
                        )
                        Button(
                            enabled = !state.actionBusy,
                            onClick = {
                                onSubmit(selectedKind, orgName, unitName, remark) { remark = "" }
                            },
                            shape = RoundedCornerShape(12.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(46.dp)
                        ) {
                            Text(if (state.actionBusy) "提交中..." else "提交认证申请", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                        }
                    }
                }
            }

            if (state.certApplications.isNotEmpty()) {
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(18.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                    ) {
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text("申请记录", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                            state.certApplications.forEachIndexed { idx, app ->
                                if (idx > 0) HorizontalDivider(color = PlanetColors.BorderHairline)
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.SpaceBetween
                                ) {
                                    Column(modifier = Modifier.weight(1f)) {
                                        Text("${app.orgName} · ${app.unitName}", fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                        Text(
                                            text = "${
                                                when (app.kind) {
                                                    "school" -> "高校蓝标认证"
                                                    "company" -> "企业蓝标认证"
                                                    else -> "学生身份核验"
                                                }
                                            } · ${formatRelativeTime(app.createdAt)}",
                                            fontSize = 11.sp,
                                            color = PlanetColors.InkMuted
                                        )
                                    }
                                    val (statusText, bg, fg) = when (app.status) {
                                        "approved" -> Triple("已通过", PlanetColors.SuccessSoft, PlanetColors.SuccessGreen)
                                        "rejected" -> Triple("已驳回", PlanetColors.DangerSoft, PlanetColors.DangerRed)
                                        else -> Triple("审核中", PlanetColors.WarnSoft, PlanetColors.WarnAmber)
                                    }
                                    Surface(color = bg, shape = RoundedCornerShape(8.dp)) {
                                        Text(statusText, color = fg, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp))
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

@Composable
private fun CertKindTile(
    @DrawableRes iconRes: Int,
    title: String,
    desc: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        onClick = onClick,
        color = if (selected) PlanetColors.PrimaryBlueSoft else PlanetColors.SurfaceSubtle,
        shape = RoundedCornerShape(14.dp),
        border = BorderStroke(if (selected) 1.5.dp else 1.dp, if (selected) PlanetColors.PrimaryBlue else PlanetColors.BorderHairline),
        modifier = modifier
    ) {
        Column(
            modifier = Modifier.padding(vertical = 12.dp, horizontal = 6.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(4.dp)
        ) {
            Image(painter = painterResource(id = iconRes), contentDescription = title, modifier = Modifier.size(32.dp))
            Text(title, fontSize = 13.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
            Text(desc, fontSize = 10.sp, color = PlanetColors.InkMuted)
        }
    }
}

@Composable
fun ShelfDetailScreen(
    title: String,
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onBack: () -> Unit,
    onOpenWork: (String) -> Unit
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
    ) {
        TopSubBar(title = title, onBack = onBack)
        if (state.shelfDetailLoading) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(color = PlanetColors.PrimaryBlue)
            }
        } else if (state.shelfDetailWorks.isEmpty()) {
            MascotEmptyState(
                mascotRes = R.drawable.pose_empty_works,
                title = "暂无$title",
                subtitle = "去首页或广场发现更多校园 AI 作品吧"
            )
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                val rows = state.shelfDetailWorks.chunked(2)
                items(rows.size) { idx ->
                    val pair = rows[idx]
                    Row(horizontalArrangement = Arrangement.spacedBy(11.dp)) {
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

@Composable
fun MentorCandidatesScreen(
    state: PlanetUiState,
    onBack: () -> Unit,
    onOpenWork: (String) -> Unit
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
    ) {
        TopSubBar(title = "导师候选夹", onBack = onBack)
        if (state.mentorsLoading) {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(color = PlanetColors.PrimaryBlue)
            }
        } else if (state.mentorCandidates.isEmpty()) {
            MascotEmptyState(
                mascotRes = R.drawable.pose_guide,
                title = "候选夹暂无作品",
                subtitle = "高校认证导师可在作品详情页将潜力作品收入指导清单"
            )
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                items(state.mentorCandidates, key = { it.workId }) { item ->
                    Surface(
                        onClick = { onOpenWork(item.workId) },
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(16.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier.padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(item.title, fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                                Text("${item.college} · ${item.workType}", fontSize = 12.sp, color = PlanetColors.InkMuted)
                                if (item.note.isNotBlank()) {
                                    Text(item.note, fontSize = 12.sp, color = PlanetColors.InkSecondary)
                                }
                            }
                            Surface(color = PlanetColors.PrimaryBlueSoft, shape = RoundedCornerShape(8.dp)) {
                                Text(item.status, fontSize = 11.sp, color = PlanetColors.PrimaryBlue, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp))
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun SettingsScreen(
    state: PlanetUiState,
    onBack: () -> Unit,
    onOpenServerConfig: () -> Unit,
    onOpenOpinion: () -> Unit,
    onChangePassword: (oldPwd: String, newPwd: String, onDone: () -> Unit) -> Unit,
    onLogout: () -> Unit
) {
    var oldPwd by remember { mutableStateOf("") }
    var newPwd by remember { mutableStateOf("") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
            .imePadding()
    ) {
        TopSubBar(title = "应用设置", onBack = onBack)

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                Surface(
                    color = PlanetColors.SurfaceWhite,
                    shape = RoundedCornerShape(18.dp),
                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                ) {
                    Column {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clickable(onClick = onOpenServerConfig)
                                .padding(16.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text("后端 API 地址", fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                Text(
                                    text = "${state.baseUrl} · ${if (state.serverHealthy == true) "在线 v${state.serverVersion}" else "待连接"}",
                                    fontSize = 12.sp,
                                    color = if (state.serverHealthy == true) PlanetColors.SuccessGreen else PlanetColors.InkMuted
                                )
                            }
                            Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, contentDescription = null, tint = PlanetColors.InkMuted)
                        }
                        HorizontalDivider(color = PlanetColors.BorderHairline)
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clickable(onClick = onOpenOpinion)
                                .padding(16.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text("提交平台建议与问题反馈", fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkPrimary)
                                Text("直达后台运营工单系统", fontSize = 12.sp, color = PlanetColors.InkMuted)
                            }
                            Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, contentDescription = null, tint = PlanetColors.InkMuted)
                        }
                    }
                }
            }

            if (state.isLoggedIn) {
                item {
                    Surface(
                        color = PlanetColors.SurfaceWhite,
                        shape = RoundedCornerShape(18.dp),
                        border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                    ) {
                        Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text("修改登录密码", fontSize = 15.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
                            OutlinedTextField(
                                value = oldPwd,
                                onValueChange = { oldPwd = it },
                                label = { Text("当前密码") },
                                visualTransformation = PasswordVisualTransformation(),
                                singleLine = true,
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            )
                            OutlinedTextField(
                                value = newPwd,
                                onValueChange = { newPwd = it },
                                label = { Text("新密码（至少 6 位）") },
                                visualTransformation = PasswordVisualTransformation(),
                                singleLine = true,
                                shape = RoundedCornerShape(12.dp),
                                modifier = Modifier.fillMaxWidth()
                            )
                            Button(
                                enabled = !state.actionBusy && oldPwd.isNotBlank() && newPwd.length >= 6,
                                onClick = {
                                    onChangePassword(oldPwd, newPwd) {
                                        oldPwd = ""
                                        newPwd = ""
                                    }
                                },
                                shape = RoundedCornerShape(12.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue)
                            ) {
                                Text("更新密码", fontSize = 13.sp)
                            }
                        }
                    }
                }

                item {
                    OutlinedButton(
                        onClick = onLogout,
                        shape = RoundedCornerShape(14.dp),
                        border = BorderStroke(1.dp, PlanetColors.DangerRed.copy(alpha = 0.5f)),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = PlanetColors.DangerRed),
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(48.dp)
                    ) {
                        Text("退出当前账号", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun OpinionScreen(
    busy: Boolean,
    onBack: () -> Unit,
    onSubmit: (category: String, content: String, contact: String, onDone: () -> Unit) -> Unit
) {
    val categories = listOf("功能建议", "界面体验", "性能问题", "校园合作")
    var category by remember { mutableStateOf(categories.first()) }
    var content by remember { mutableStateOf("") }
    var contact by remember { mutableStateOf("") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
            .imePadding()
    ) {
        TopSubBar(title = "平台意见反馈", onBack = onBack)
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Surface(
                color = PlanetColors.SurfaceWhite,
                shape = RoundedCornerShape(18.dp),
                border = BorderStroke(1.dp, PlanetColors.BorderHairline)
            ) {
                Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        categories.forEach { cat ->
                            FilterChip(
                                selected = category == cat,
                                onClick = { category = cat },
                                label = { Text(cat, fontSize = 12.sp) }
                            )
                        }
                    }
                    OutlinedTextField(
                        value = content,
                        onValueChange = { content = it },
                        label = { Text("详细描述 *") },
                        minLines = 4,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedTextField(
                        value = contact,
                        onValueChange = { contact = it },
                        label = { Text("联系方式（选填）") },
                        singleLine = true,
                        shape = RoundedCornerShape(12.dp),
                        modifier = Modifier.fillMaxWidth()
                    )
                    Button(
                        enabled = !busy && content.trim().length >= 2,
                        onClick = { onSubmit(category, content, contact) { onBack() } },
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(46.dp)
                    ) {
                        Text(if (busy) "提交中..." else "提交意见", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
        }
    }
}
