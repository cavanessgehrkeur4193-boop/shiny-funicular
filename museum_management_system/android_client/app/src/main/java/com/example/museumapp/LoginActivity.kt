package com.example.museumapp

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import android.widget.Toast
import android.app.Activity
import org.json.JSONObject

class LoginActivity : Activity() {
    private var isRegister = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_login)
        AppState.load(this)

        val etUser = findViewById<EditText>(R.id.etUsername)
        val etPass = findViewById<EditText>(R.id.etPassword)
        val etPhone = findViewById<EditText>(R.id.etPhone)
        val btnLogin = findViewById<Button>(R.id.btnLogin)
        val btnSwitch = findViewById<Button>(R.id.btnSwitch)
        val tvStatus = findViewById<TextView>(R.id.tvStatus)

        if (ApiClient.token.isNotEmpty()) {
            startActivity(Intent(this, MainActivity::class.java))
            finish()
            return
        }

        btnLogin.setOnClickListener {
            val user = etUser.text.toString().trim()
            val pass = etPass.text.toString()
            if (user.isEmpty() || pass.isEmpty()) {
                tvStatus.text = "Введите логин и пароль / 请填写用户名和密码"
                return@setOnClickListener
            }
            tvStatus.text = "Запрос... / 请求中..."
            val payload = JSONObject().apply {
                put("username", user)
                put("password", pass)
                if (isRegister) put("phone", etPhone.text.toString().trim())
            }
            val path = if (isRegister) "/api/register/" else "/api/login/"
            ApiClient.post(path, payload) { result ->
                result.onSuccess { resp ->
                    val data = resp.getJSONObject("data")
                    AppState.save(this, data.getString("token"), user)
                    startActivity(Intent(this, MainActivity::class.java))
                    finish()
                }.onFailure {
                    tvStatus.text = it.message ?: "Ошибка / 请求失败"
                }
            }
        }

        btnSwitch.setOnClickListener {
            isRegister = !isRegister
            etPhone.visibility = if (isRegister) View.VISIBLE else View.GONE
            btnLogin.text = if (isRegister) "Зарегистрироваться / 注册" else "Войти / 登录"
            btnSwitch.text = if (isRegister) "Вход / 切回登录" else "Регистрация / 切换到注册"
        }
    }
}
