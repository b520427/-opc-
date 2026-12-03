package com.inspirationplanet.app.ui.screens

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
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
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.automirrored.rounded.Send
import androidx.compose.material.icons.outlined.Image
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.inspirationplanet.app.R
import com.inspirationplanet.app.data.AssetResolver
import com.inspirationplanet.app.data.ChatMessageItem
import com.inspirationplanet.app.state.PlanetUiState
import com.inspirationplanet.app.ui.components.AuthorAvatar
import com.inspirationplanet.app.ui.components.BlueVerifiedBadge
import com.inspirationplanet.app.ui.components.RemoteOrDrawableImage
import com.inspirationplanet.app.ui.components.formatRelativeTime
import com.inspirationplanet.app.ui.theme.PlanetColors
import okhttp3.OkHttpClient

@Composable
fun ChatScreen(
    peerId: String,
    fallbackPeerName: String,
    state: PlanetUiState,
    httpClient: OkHttpClient,
    onBack: () -> Unit,
    onSendText: (String, () -> Unit) -> Unit,
    onSendImage: (Uri) -> Unit
) {
    var draftText by remember { mutableStateOf("") }
    val listState = rememberLazyListState()
    val peer = state.chatPeer

    val photoPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia()
    ) { uri ->
        if (uri != null) onSendImage(uri)
    }

    LaunchedEffect(state.chatMessages.size) {
        if (state.chatMessages.isNotEmpty()) {
            listState.animateScrollToItem(state.chatMessages.lastIndex)
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PlanetColors.CanvasBg)
            .statusBarsPadding()
            .imePadding()
    ) {
        // Clean chat header: back + peer name + blue badge & school name ONLY (no extra "高校认证" or "发作品" button)
        Surface(
            color = PlanetColors.SurfaceWhite,
            shadowElevation = 0.8.dp
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(58.dp)
                    .padding(horizontal = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                IconButton(onClick = onBack, modifier = Modifier.size(44.dp)) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "返回", tint = PlanetColors.InkPrimary)
                }
                if (peer != null) {
                    AuthorAvatar(peer.initial, peer.avatarColor, size = 34.dp, fontSizeSp = 14)
                }
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text(
                        text = peer?.name ?: fallbackPeerName.ifBlank { "私信对话" },
                        fontSize = 16.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = PlanetColors.InkPrimary
                    )
                    if (peer != null) {
                        BlueVerifiedBadge(
                            verifiedBadge = peer.verifiedBadge,
                            verifiedLabel = peer.verifiedLabel.ifBlank { peer.school },
                            showSchoolPill = true
                        )
                    }
                }
            }
        }

        if (state.chatLoading && state.chatMessages.isEmpty()) {
            Box(modifier = Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(color = PlanetColors.PrimaryBlue)
            }
        } else {
            LazyColumn(
                state = listState,
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth(),
                contentPadding = PaddingValues(horizontal = 16.dp, vertical = 14.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                items(state.chatMessages, key = { it.id }) { msg ->
                    ChatBubbleRow(
                        message = msg,
                        baseUrl = state.baseUrl,
                        httpClient = httpClient
                    )
                }
            }
        }

        // Bottom message input bar
        Surface(
            color = PlanetColors.SurfaceWhite,
            shadowElevation = 6.dp,
            border = BorderStroke(0.8.dp, PlanetColors.BorderHairline)
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .navigationBarsPadding()
                    .padding(horizontal = 12.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                IconButton(
                    onClick = {
                        photoPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
                    }
                ) {
                    Icon(Icons.Outlined.Image, contentDescription = "发送图片", tint = PlanetColors.InkSecondary)
                }
                OutlinedTextField(
                    value = draftText,
                    onValueChange = { draftText = it },
                    placeholder = { Text("发一条私信...", fontSize = 14.sp) },
                    shape = RoundedCornerShape(14.dp),
                    maxLines = 4,
                    modifier = Modifier.weight(1f)
                )
                Surface(
                    onClick = {
                        if (!state.actionBusy && draftText.isNotBlank()) {
                            onSendText(draftText) { draftText = "" }
                        }
                    },
                    color = if (draftText.isNotBlank()) PlanetColors.PrimaryBlue else PlanetColors.BorderHairline,
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.size(44.dp)
                ) {
                    Box(contentAlignment = Alignment.Center) {
                        Icon(Icons.AutoMirrored.Rounded.Send, contentDescription = "发送", tint = Color.White, modifier = Modifier.size(19.dp))
                    }
                }
            }
        }
    }
}

@Composable
private fun ChatBubbleRow(
    message: ChatMessageItem,
    baseUrl: String,
    httpClient: OkHttpClient
) {
    Column(
        modifier = Modifier.fillMaxWidth(),
        horizontalAlignment = if (message.mine) Alignment.End else Alignment.Start
    ) {
        Surface(
            color = if (message.mine) PlanetColors.PrimaryBlue else PlanetColors.SurfaceWhite,
            shape = RoundedCornerShape(
                topStart = 16.dp,
                topEnd = 16.dp,
                bottomStart = if (message.mine) 16.dp else 4.dp,
                bottomEnd = if (message.mine) 4.dp else 16.dp
            ),
            border = if (message.mine) null else BorderStroke(0.8.dp, PlanetColors.BorderHairline),
            modifier = Modifier.widthIn(max = 276.dp)
        ) {
            if (message.kind == "image" && message.mediaUrl.isNotBlank()) {
                RemoteOrDrawableImage(
                    httpClient = httpClient,
                    remoteUrl = AssetResolver.resolveMediaUrl(baseUrl, message.mediaUrl),
                    fallbackRes = R.drawable.cover_poster,
                    contentDescription = "私信图片",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier
                        .size(188.dp)
                        .clip(RoundedCornerShape(14.dp))
                )
            } else {
                Text(
                    text = message.content,
                    color = if (message.mine) Color.White else PlanetColors.InkPrimary,
                    fontSize = 14.sp,
                    lineHeight = 20.sp,
                    modifier = Modifier.padding(horizontal = 13.dp, vertical = 10.dp)
                )
            }
        }
        Spacer(modifier = Modifier.height(3.dp))
        Text(
            text = formatRelativeTime(message.createdAt),
            fontSize = 10.sp,
            color = PlanetColors.InkMuted
        )
    }
}
