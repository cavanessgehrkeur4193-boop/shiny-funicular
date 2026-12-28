package com.example.museumapp

import android.content.Intent
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebView
import android.webkit.WebViewClient
import android.app.Activity
import org.json.JSONArray
import org.json.JSONObject

class MapActivity : Activity() {
    private lateinit var webView: WebView
    private var markersJson: String = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        webView = WebView(this)
        setContentView(webView)
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.settings.builtInZoomControls = false

        // JS -> Kotlin: нажатие на метку зала / 点击展厅头像回调
        webView.addJavascriptInterface(object {
            @JavascriptInterface
            fun onHallClick(hallId: Int, hallName: String) {
                runOnUiThread {
                    startActivity(Intent(this@MapActivity, ExhibitListActivity::class.java)
                        .putExtra("hallId", hallId)
                        .putExtra("hallName", hallName))
                }
            }
        }, "AndroidBridge")

        // Внедрить метки после загрузки страницы / 页面加载完成后注入坐标
        webView.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView?, url: String?) {
                if (markersJson.isNotEmpty()) {
                    view?.evaluateJavascript("window.setHalls($markersJson);", null)
                }
                view?.evaluateJavascript("window.setZoom && window.setZoom(0.55);", null)
            }
        }
        webView.loadUrl("file:///android_asset/map.html")

        // Подтянуть координаты меток из Django API / 从后端读取地图坐标
        ApiClient.get("/api/markers/") { result ->
            result.onSuccess { resp ->
                val src = resp.getJSONArray("data")
                val list = JSONArray()
                for (i in 0 until src.length()) {
                    val m = src.getJSONObject(i)
                    list.put(JSONObject().apply {
                        put("hallId", m.optInt("hall_id"))
                        put("name", m.optString("hall_name").split("/").last().trim())
                        put("x", m.optDouble("x"))
                        put("y", m.optDouble("y"))
                        put("desc", m.optString("short_description"))
                    })
                }
                markersJson = list.toString()
                webView.evaluateJavascript("window.setHalls($markersJson);", null)
            }
        }
    }

    override fun onDestroy() {
        webView.destroy()
        super.onDestroy()
    }
}
