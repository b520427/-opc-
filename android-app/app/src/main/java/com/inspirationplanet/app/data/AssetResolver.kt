package com.inspirationplanet.app.data

import androidx.annotation.DrawableRes
import com.inspirationplanet.app.R

object AssetResolver {
    @DrawableRes
    fun coverDrawable(coverKey: String?): Int {
        return when (coverKey?.lowercase()?.trim()) {
            "field" -> R.drawable.cover_field
            "poster" -> R.drawable.cover_poster
            "voice" -> R.drawable.cover_voice
            "index" -> R.drawable.cover_index
            "bench" -> R.drawable.cover_bench
            "grid" -> R.drawable.cover_grid
            "campus-ai", "campus_ai" -> R.drawable.cover_campus_ai
            "image-studio", "image_studio" -> R.drawable.cover_image_studio
            "focus-timer", "focus_timer" -> R.drawable.cover_focus_timer
            "folder" -> R.drawable.cover_folder
            "lookup" -> R.drawable.cover_lookup
            "reader" -> R.drawable.cover_reader
            "scribe" -> R.drawable.cover_scribe
            else -> R.drawable.cover_campus_ai
        }
    }

    @DrawableRes
    fun announcementArtDrawable(artKey: String?): Int {
        return when (artKey?.lowercase()?.trim()) {
            "hero" -> R.drawable.art_hero
            "pose-guide", "guide" -> R.drawable.pose_guide
            "pose-wave", "wave" -> R.drawable.pose_wave
            "pose-cheer", "cheer" -> R.drawable.pose_cheer
            "discussion" -> R.drawable.art_discussion
            "campus-ai", "campus_ai" -> R.drawable.cover_campus_ai
            else -> R.drawable.art_hero
        }
    }

    fun resolveMediaUrl(baseUrl: String, rawUrl: String?): String? {
        val cleaned = rawUrl?.trim().orEmpty()
        if (cleaned.isEmpty()) return null
        if (cleaned.startsWith("http://") || cleaned.startsWith("https://")) return cleaned
        if (cleaned.startsWith("/")) return "${baseUrl.trimEnd('/')}$cleaned"
        return "${baseUrl.trimEnd('/')}/$cleaned"
    }

    val coverOptions: List<Pair<String, String>> = listOf(
        "campus-ai" to "校园智能助手",
        "image-studio" to "图像风格工坊",
        "focus-timer" to "学习专注计时",
        "field" to "石迹手记",
        "poster" to "社团印刷室",
        "voice" to "回声磁带",
        "index" to "引文夹",
        "bench" to "薄片灯箱",
        "grid" to "空堂本"
    )
}
