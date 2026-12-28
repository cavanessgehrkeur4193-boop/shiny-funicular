package com.example.museumapp

import android.content.Context

/** Сохранение токена в SharedPreferences / 用 SharedPreferences 保存令牌 */
object AppState {
    private const val PREF = "museum_prefs"
    private const val KEY_TOKEN = "token"
    private const val KEY_USER = "username"

    fun save(context: Context, token: String, username: String) {
        ApiClient.token = token
        ApiClient.username = username
        context.getSharedPreferences(PREF, Context.MODE_PRIVATE)
            .edit()
            .putString(KEY_TOKEN, token)
            .putString(KEY_USER, username)
            .apply()
    }

    fun load(context: Context) {
        val p = context.getSharedPreferences(PREF, Context.MODE_PRIVATE)
        ApiClient.token = p.getString(KEY_TOKEN, "") ?: ""
        ApiClient.username = p.getString(KEY_USER, "") ?: ""
    }

    fun clear(context: Context) {
        ApiClient.token = ""
        ApiClient.username = ""
        context.getSharedPreferences(PREF, Context.MODE_PRIVATE).edit().clear().apply()
    }
}
