package com.example.museumapp

import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.io.OutputStream
import java.net.HttpURLConnection
import java.net.URL

/**
 * Минимальный HTTP-клиент на HttpURLConnection (без сторонних библиотек).
 * 最基础的 HttpURLConnection 客户端，零第三方依赖。
 */
object ApiClient {
    // Эмулятор Android -> хост-машина / 模拟器访问宿主机
    private const val BASE_URL = "http://10.0.2.2:8000"

    var token: String = ""
    var username: String = ""

    fun get(path: String, cb: (Result<JSONObject>) -> Unit) {
        request("GET", path, null, cb)
    }

    fun post(path: String, payload: JSONObject, cb: (Result<JSONObject>) -> Unit) {
        request("POST", path, payload, cb)
    }

    private fun request(
        method: String,
        path: String,
        payload: JSONObject?,
        cb: (Result<JSONObject>) -> Unit
    ) {
        Thread {
            val result = try {
                val conn = URL(BASE_URL + path).openConnection() as HttpURLConnection
                conn.requestMethod = method
                conn.connectTimeout = 8000
                conn.readTimeout = 8000
                conn.setRequestProperty("Accept", "application/json")
                if (token.isNotEmpty()) {
                    conn.setRequestProperty("Authorization", "Token $token")
                }
                if (payload != null) {
                    conn.doOutput = true
                    conn.setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    val out: OutputStream = conn.outputStream
                    out.write(payload.toString().toByteArray(Charsets.UTF_8))
                    out.flush()
                    out.close()
                }
                val code = conn.responseCode
                val stream = if (code in 200..299) conn.inputStream else conn.errorStream
                val body = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() } ?: "{}"
                conn.disconnect()
                val json = JSONObject(body)
                if (json.optInt("code", -1) != 0) {
                    Result.failure(Exception(json.optString("message", "HTTP $code")))
                } else {
                    Result.success(json)
                }
            } catch (e: Exception) {
                Result.failure(e)
            }
            Handler(Looper.getMainLooper()).post { cb(result) }
        }.start()
    }
}
