package com.inspirationplanet.app.data

import android.content.Context
import android.os.Build
import com.google.gson.Gson
import com.google.gson.reflect.TypeToken

class SessionStore(context: Context) {
    private val prefs = context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
    private val gson = Gson()

    fun getAccessToken(): String = prefs.getString(KEY_TOKEN, "") ?: ""

    fun saveAccessToken(token: String) {
        prefs.edit().putString(KEY_TOKEN, token).apply()
    }

    fun clearSession() {
        prefs.edit().remove(KEY_TOKEN).apply()
    }

    fun getBaseUrl(): String {
        val saved = prefs.getString(KEY_BASE_URL, null)?.trim().orEmpty()
        if (saved.isNotBlank()) return saved.trimEnd('/')
        return defaultBaseUrl()
    }

    fun saveBaseUrl(url: String) {
        val normalized = normalizeUrl(url)
        prefs.edit().putString(KEY_BASE_URL, normalized).apply()
    }

    fun getSearchHistory(): List<String> {
        val raw = prefs.getString(KEY_SEARCH_HISTORY, null) ?: return emptyList()
        return runCatching {
            val type = object : TypeToken<List<String>>() {}.type
            gson.fromJson<List<String>>(raw, type) ?: emptyList()
        }.getOrDefault(emptyList())
    }

    fun addSearchHistory(query: String) {
        val trimmed = query.trim()
        if (trimmed.isEmpty()) return
        val updated = (listOf(trimmed) + getSearchHistory().filterNot { it == trimmed }).take(10)
        prefs.edit().putString(KEY_SEARCH_HISTORY, gson.toJson(updated)).apply()
    }

    fun clearSearchHistory() {
        prefs.edit().remove(KEY_SEARCH_HISTORY).apply()
    }

    fun getWorkDraft(): WorkDraft {
        val raw = prefs.getString(KEY_WORK_DRAFT, null) ?: return WorkDraft()
        return runCatching { gson.fromJson(raw, WorkDraft::class.java) ?: WorkDraft() }.getOrDefault(WorkDraft())
    }

    fun saveWorkDraft(draft: WorkDraft) {
        val toSave = draft.copy(updatedAt = System.currentTimeMillis())
        prefs.edit().putString(KEY_WORK_DRAFT, gson.toJson(toSave)).apply()
    }

    fun clearWorkDraft() {
        prefs.edit().remove(KEY_WORK_DRAFT).apply()
    }

    fun getPostDraft(): PostDraft {
        val raw = prefs.getString(KEY_POST_DRAFT, null) ?: return PostDraft()
        return runCatching { gson.fromJson(raw, PostDraft::class.java) ?: PostDraft() }.getOrDefault(PostDraft())
    }

    fun savePostDraft(draft: PostDraft) {
        val toSave = draft.copy(updatedAt = System.currentTimeMillis())
        prefs.edit().putString(KEY_POST_DRAFT, gson.toJson(toSave)).apply()
    }

    fun clearPostDraft() {
        prefs.edit().remove(KEY_POST_DRAFT).apply()
    }

    companion object {
        private const val PREFS_NAME = "inspiration_planet_native"
        private const val KEY_TOKEN = "access_token"
        private const val KEY_BASE_URL = "api_base_url"
        private const val KEY_SEARCH_HISTORY = "search_history"
        private const val KEY_WORK_DRAFT = "work_draft_v1"
        private const val KEY_POST_DRAFT = "post_draft_v1"

        fun defaultBaseUrl(): String {
            val isEmulator = Build.FINGERPRINT.startsWith("generic") ||
                Build.FINGERPRINT.startsWith("unknown") ||
                Build.MODEL.contains("google_sdk") ||
                Build.MODEL.contains("Emulator") ||
                Build.MODEL.contains("Android SDK built for x86") ||
                Build.PRODUCT.contains("sdk_gphone") ||
                Build.BRAND.startsWith("generic")
            return if (isEmulator) "http://10.0.2.2:8000" else "http://127.0.0.1:8000"
        }

        fun normalizeUrl(raw: String): String {
            val trimmed = raw.trim().trimEnd('/')
            if (trimmed.isEmpty()) return defaultBaseUrl()
            return if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
                trimmed
            } else {
                "http://$trimmed"
            }
        }
    }
}
