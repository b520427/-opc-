package com.inspirationplanet.app.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.ui.theme.PlanetColors

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CenterComposeSheet(
    onDismiss: () -> Unit,
    onPublishWork: () -> Unit,
    onComposePost: () -> Unit
) {
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = PlanetColors.SurfaceWhite,
        shape = RoundedCornerShape(topStart = 24.dp, topEnd = 24.dp)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .navigationBarsPadding()
                .padding(horizontal = 20.dp, vertical = 8.dp)
        ) {
            Text(
                text = "开始校园创作",
                color = PlanetColors.InkPrimary,
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold
            )
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = "分享你的 AI 作品给同学体验，或在校园论坛发起讨论与组队",
                color = PlanetColors.InkSecondary,
                fontSize = 13.sp
            )
            Spacer(modifier = Modifier.height(16.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                ComposeOptionCard(
                    imageRes = R.drawable.compose_work,
                    title = "发布作品",
                    subtitle = "智能体 / 网页 / 工作流 / 安卓",
                    accentBg = Color(0xFFEAF3FF),
                    onClick = onPublishWork,
                    modifier = Modifier.weight(1f)
                )
                ComposeOptionCard(
                    imageRes = R.drawable.compose_article,
                    title = "发帖讨论",
                    subtitle = "观点评价 / 比赛组队 / 经验",
                    accentBg = Color(0xFFF0F6FF),
                    onClick = onComposePost,
                    modifier = Modifier.weight(1f)
                )
            }
            Spacer(modifier = Modifier.height(22.dp))
        }
    }
}

@Composable
private fun ComposeOptionCard(
    imageRes: Int,
    title: String,
    subtitle: String,
    accentBg: Color,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        onClick = onClick,
        color = accentBg,
        shape = RoundedCornerShape(18.dp),
        border = BorderStroke(1.dp, PlanetColors.BorderHairline),
        modifier = modifier
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Image(
                painter = painterResource(id = imageRes),
                contentDescription = title,
                modifier = Modifier.size(64.dp),
                contentScale = ContentScale.Fit
            )
            Spacer(modifier = Modifier.height(10.dp))
            Text(
                text = title,
                color = PlanetColors.InkPrimary,
                fontSize = 15.sp,
                fontWeight = FontWeight.Bold
            )
            Spacer(modifier = Modifier.height(4.dp))
            Text(
                text = subtitle,
                color = PlanetColors.InkSecondary,
                fontSize = 11.sp,
                lineHeight = 15.sp
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun PlazaFilterSheet(
    colleges: List<String>,
    selectedCollege: String,
    selectedDelivery: String,
    onDismiss: () -> Unit,
    onApply: (college: String, delivery: String) -> Unit
) {
    var tempCollege by remember(selectedCollege) { mutableStateOf(selectedCollege) }
    var tempDelivery by remember(selectedDelivery) { mutableStateOf(selectedDelivery) }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = PlanetColors.SurfaceWhite,
        shape = RoundedCornerShape(topStart = 24.dp, topEnd = 24.dp)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .navigationBarsPadding()
                .padding(horizontal = 20.dp, vertical = 8.dp)
        ) {
            Text("筛选广场作品", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = PlanetColors.InkPrimary)
            Spacer(modifier = Modifier.height(14.dp))

            Text("所属学院", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkSecondary)
            Spacer(modifier = Modifier.height(8.dp))
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                val options = listOf("" to "全部学院") + colleges.map { it to it }
                options.forEach { (value, label) ->
                    FilterChip(
                        selected = tempCollege == value,
                        onClick = { tempCollege = value },
                        label = { Text(label, fontSize = 12.sp) },
                        colors = FilterChipDefaults.filterChipColors(
                            selectedContainerColor = PlanetColors.PrimaryBlueSoft,
                            selectedLabelColor = PlanetColors.PrimaryBlue
                        )
                    )
                }
            }

            Spacer(modifier = Modifier.height(14.dp))
            Text("交付形态", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = PlanetColors.InkSecondary)
            Spacer(modifier = Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("" to "全部形态", "web" to "网页体验", "android" to "安卓应用").forEach { (value, label) ->
                    FilterChip(
                        selected = tempDelivery == value,
                        onClick = { tempDelivery = value },
                        label = { Text(label, fontSize = 12.sp) },
                        colors = FilterChipDefaults.filterChipColors(
                            selectedContainerColor = PlanetColors.PrimaryBlueSoft,
                            selectedLabelColor = PlanetColors.PrimaryBlue
                        )
                    )
                }
            }

            Spacer(modifier = Modifier.height(20.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                OutlinedButton(
                    onClick = {
                        tempCollege = ""
                        tempDelivery = ""
                        onApply("", "")
                    },
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("重置筛选")
                }
                Button(
                    onClick = { onApply(tempCollege, tempDelivery) },
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                    modifier = Modifier.weight(1.4f)
                ) {
                    Text("应用条件")
                }
            }
            Spacer(modifier = Modifier.height(18.dp))
        }
    }
}

@Composable
fun ServerConfigDialog(
    currentUrl: String,
    onDismiss: () -> Unit,
    onSave: (String) -> Unit
) {
    var urlInput by remember(currentUrl) { mutableStateOf(currentUrl) }
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = PlanetColors.SurfaceWhite,
        title = { Text("后端 API 服务地址", fontSize = 17.sp, fontWeight = FontWeight.Bold) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(
                    text = "模拟器默认连接 10.0.2.2:8000；真机 USB 调试可执行 adb reverse tcp:8000 tcp:8000 后连接 127.0.0.1:8000，或填入局域网 IP。",
                    fontSize = 12.sp,
                    color = PlanetColors.InkSecondary
                )
                OutlinedTextField(
                    value = urlInput,
                    onValueChange = { urlInput = it },
                    label = { Text("Base URL") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Surface(
                        onClick = { urlInput = "http://10.0.2.2:8000" },
                        color = PlanetColors.SurfaceSubtle,
                        shape = RoundedCornerShape(8.dp)
                    ) {
                        Text(
                            "模拟器 10.0.2.2",
                            fontSize = 11.sp,
                            color = PlanetColors.InkPrimary,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 5.dp)
                        )
                    }
                    Surface(
                        onClick = { urlInput = "http://127.0.0.1:8000" },
                        color = PlanetColors.SurfaceSubtle,
                        shape = RoundedCornerShape(8.dp)
                    ) {
                        Text(
                            "ADB 回环 127.0.0.1",
                            fontSize = 11.sp,
                            color = PlanetColors.InkPrimary,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 5.dp)
                        )
                    }
                }
            }
        },
        confirmButton = {
            Button(
                onClick = { onSave(urlInput) },
                colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue)
            ) {
                Text("保存并重连")
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("取消") }
        }
    )
}

@Composable
fun EditProfileDialog(
    initialName: String,
    initialSchool: String,
    initialBio: String,
    colleges: List<String>,
    busy: Boolean,
    onDismiss: () -> Unit,
    onSave: (name: String, school: String, bio: String) -> Unit
) {
    var name by remember { mutableStateOf(initialName) }
    var school by remember { mutableStateOf(initialSchool) }
    var bio by remember { mutableStateOf(initialBio) }

    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = PlanetColors.SurfaceWhite,
        title = { Text("编辑个人资料", fontSize = 17.sp, fontWeight = FontWeight.Bold) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(
                    value = name,
                    onValueChange = { name = it },
                    label = { Text("昵称") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                OutlinedTextField(
                    value = school,
                    onValueChange = { school = it },
                    label = { Text("学院 / 学校") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                OutlinedTextField(
                    value = bio,
                    onValueChange = { bio = it },
                    label = { Text("个人简介") },
                    maxLines = 3,
                    modifier = Modifier.fillMaxWidth()
                )
            }
        },
        confirmButton = {
            Button(
                enabled = !busy && name.isNotBlank(),
                onClick = { onSave(name, school, bio) },
                colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue)
            ) {
                Text(if (busy) "保存中..." else "保存")
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("取消") }
        }
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ReportDialog(
    title: String,
    busy: Boolean,
    onDismiss: () -> Unit,
    onSubmit: (reason: String, detail: String) -> Unit
) {
    val reasons = listOf("链接失效或违规", "抄袭/侵权内容", "广告垃圾信息", "不当言论", "其他问题")
    var selectedReason by remember { mutableStateOf(reasons.first()) }
    var detail by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = PlanetColors.SurfaceWhite,
        title = { Text(title, fontSize = 17.sp, fontWeight = FontWeight.Bold) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    reasons.forEach { reason ->
                        FilterChip(
                            selected = selectedReason == reason,
                            onClick = { selectedReason = reason },
                            label = { Text(reason, fontSize = 12.sp) }
                        )
                    }
                }
                OutlinedTextField(
                    value = detail,
                    onValueChange = { detail = it },
                    label = { Text("补充说明（选填）") },
                    maxLines = 3,
                    modifier = Modifier.fillMaxWidth()
                )
            }
        },
        confirmButton = {
            Button(
                enabled = !busy,
                onClick = { onSubmit(selectedReason, detail) },
                colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.DangerRed)
            ) {
                Text(if (busy) "提交中..." else "提交举报")
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("取消") }
        }
    )
}
