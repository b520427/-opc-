package com.inspirationplanet.app.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.outlined.CloudQueue
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.School
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.ui.theme.PlanetColors

@Composable
fun AuthScreen(
    hint: String,
    baseUrl: String,
    serverHealthy: Boolean?,
    busy: Boolean,
    onBack: () -> Unit,
    onOpenServerConfig: () -> Unit,
    onLogin: (username: String, password: String) -> Unit,
    onRegister: (username: String, password: String, name: String, school: String) -> Unit
) {
    var isRegister by remember { mutableStateOf(false) }
    var username by remember { mutableStateOf("xiaoman") }
    var password by remember { mutableStateOf("student123") }
    var displayName by remember { mutableStateOf("") }
    var school by remember { mutableStateOf("信息工程学院") }

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.TopAuraBrush)
            .statusBarsPadding()
            .imePadding()
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 10.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                IconButton(onClick = onBack, modifier = Modifier.size(44.dp)) {
                    Icon(
                        imageVector = Icons.AutoMirrored.Rounded.ArrowBack,
                        contentDescription = "返回",
                        tint = PlanetColors.InkPrimary
                    )
                }
                Surface(
                    onClick = onOpenServerConfig,
                    color = PlanetColors.SurfaceWhite.copy(alpha = 0.92f),
                    shape = RoundedCornerShape(999.dp),
                    border = BorderStroke(1.dp, PlanetColors.BorderHairline)
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(5.dp)
                    ) {
                        Icon(
                            imageVector = Icons.Outlined.CloudQueue,
                            contentDescription = null,
                            tint = if (serverHealthy == true) PlanetColors.SuccessGreen else PlanetColors.PrimaryBlue,
                            modifier = Modifier.size(14.dp)
                        )
                        Text(
                            text = baseUrl.removePrefix("http://").removePrefix("https://"),
                            fontSize = 11.sp,
                            color = PlanetColors.InkSecondary
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(6.dp))

            Column(
                modifier = Modifier.fillMaxWidth(),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Image(
                    painter = painterResource(id = R.drawable.pose_login_welcome),
                    contentDescription = "灵感星球吉祥物欢迎",
                    modifier = Modifier.size(136.dp),
                    contentScale = ContentScale.Fit
                )
                Spacer(modifier = Modifier.height(6.dp))
                Text(
                    text = if (isRegister) "加入灵感星球" else "欢迎回到灵感星球",
                    fontSize = 22.sp,
                    fontWeight = FontWeight.Bold,
                    color = PlanetColors.InkPrimary
                )
                Spacer(modifier = Modifier.height(4.dp))
                Text(
                    text = hint.ifBlank { "校园 AI 作品交流、试用与协作社区" },
                    fontSize = 13.sp,
                    color = PlanetColors.InkSecondary
                )
            }

            Spacer(modifier = Modifier.height(20.dp))

            Surface(
                color = PlanetColors.SurfaceWhite,
                shape = RoundedCornerShape(22.dp),
                border = BorderStroke(1.dp, PlanetColors.BorderHairline),
                shadowElevation = 3.dp,
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .background(PlanetColors.SurfaceSubtle, RoundedCornerShape(12.dp))
                            .padding(4.dp)
                    ) {
                        listOf(false to "账号登录", true to "新用户注册").forEach { (regMode, label) ->
                            val active = isRegister == regMode
                            Surface(
                                onClick = { isRegister = regMode },
                                color = if (active) Color.White else Color.Transparent,
                                shape = RoundedCornerShape(9.dp),
                                shadowElevation = if (active) 1.dp else 0.dp,
                                modifier = Modifier.weight(1f)
                            ) {
                                Box(
                                    modifier = Modifier.padding(vertical = 8.dp),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text(
                                        text = label,
                                        fontSize = 14.sp,
                                        fontWeight = if (active) FontWeight.SemiBold else FontWeight.Normal,
                                        color = if (active) PlanetColors.PrimaryBlue else PlanetColors.InkSecondary
                                    )
                                }
                            }
                        }
                    }

                    val fieldColors = OutlinedTextFieldDefaults.colors(
                        focusedBorderColor = PlanetColors.PrimaryBlue,
                        unfocusedBorderColor = PlanetColors.BorderHairline,
                        focusedContainerColor = Color(0xFFFAFBFD),
                        unfocusedContainerColor = Color(0xFFFAFBFD)
                    )

                    OutlinedTextField(
                        value = username,
                        onValueChange = { username = it },
                        label = { Text("用户名") },
                        leadingIcon = { Icon(Icons.Outlined.Person, contentDescription = null) },
                        singleLine = true,
                        shape = RoundedCornerShape(12.dp),
                        colors = fieldColors,
                        modifier = Modifier.fillMaxWidth()
                    )

                    OutlinedTextField(
                        value = password,
                        onValueChange = { password = it },
                        label = { Text("密码") },
                        leadingIcon = { Icon(Icons.Outlined.Lock, contentDescription = null) },
                        visualTransformation = PasswordVisualTransformation(),
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                        singleLine = true,
                        shape = RoundedCornerShape(12.dp),
                        colors = fieldColors,
                        modifier = Modifier.fillMaxWidth()
                    )

                    if (isRegister) {
                        OutlinedTextField(
                            value = displayName,
                            onValueChange = { displayName = it },
                            label = { Text("校园昵称") },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )
                        OutlinedTextField(
                            value = school,
                            onValueChange = { school = it },
                            label = { Text("学院 / 组织") },
                            leadingIcon = { Icon(Icons.Outlined.School, contentDescription = null) },
                            singleLine = true,
                            shape = RoundedCornerShape(12.dp),
                            colors = fieldColors,
                            modifier = Modifier.fillMaxWidth()
                        )
                    }

                    Button(
                        enabled = !busy,
                        onClick = {
                            if (isRegister) onRegister(username, password, displayName, school)
                            else onLogin(username, password)
                        },
                        shape = RoundedCornerShape(14.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = PlanetColors.PrimaryBlue),
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(48.dp)
                    ) {
                        Text(
                            text = when {
                                busy -> "正在提交..."
                                isRegister -> "注册并进入星球"
                                else -> "立即登录"
                            },
                            fontSize = 15.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }

                    if (!isRegister) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.Center,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("演示体验：", fontSize = 12.sp, color = PlanetColors.InkMuted)
                            TextButton(
                                onClick = {
                                    username = "xiaoman"
                                    password = "student123"
                                }
                            ) {
                                Text("学生 小满", fontSize = 12.sp, color = PlanetColors.PrimaryBlue)
                            }
                            Spacer(modifier = Modifier.width(4.dp))
                            TextButton(
                                onClick = {
                                    username = "admin"
                                    password = "admin123456"
                                }
                            ) {
                                Text("平台运营官", fontSize = 12.sp, color = PlanetColors.PrimaryBlue)
                            }
                        }
                    }
                }
            }
            Spacer(modifier = Modifier.height(24.dp))
        }
    }
}
