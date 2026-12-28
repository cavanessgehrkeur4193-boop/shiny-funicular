package com.example.museumapp

import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import android.widget.Toast
import android.app.Activity
import org.json.JSONObject

class ProfileActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_profile)
        val tvUserInfo = findViewById<TextView>(R.id.tvUserInfo)
        val tvStatus = findViewById<TextView>(R.id.tvStatus)
        val etPhone = findViewById<EditText>(R.id.etPhone)
        val etEmail = findViewById<EditText>(R.id.etEmail)

        ApiClient.get("/api/profile/") { result ->
            result.onSuccess { resp ->
                val d = resp.getJSONObject("data")
                tvUserInfo.text = "${d.optString("username")} | ${d.optString("role")}"
                etPhone.setText(d.optString("phone"))
                etEmail.setText(d.optString("email"))
                tvStatus.text = "Права / 权限: ${d.optJSONArray("permissions")}"
            }.onFailure {
                tvStatus.text = it.message ?: "Ошибка / 加载失败"
            }
        }

        findViewById<Button>(R.id.btnSaveProfile).setOnClickListener {
            val payload = JSONObject().apply {
                put("phone", etPhone.text.toString().trim())
                put("email", etEmail.text.toString().trim())
            }
            ApiClient.post("/api/profile/", payload) { result ->
                result.onSuccess {
                    tvStatus.text = "Сохранено / 已保存"
                    Toast.makeText(this, "OK", Toast.LENGTH_SHORT).show()
                }.onFailure {
                    tvStatus.text = it.message ?: "Ошибка / 保存失败"
                }
            }
        }
    }
}
