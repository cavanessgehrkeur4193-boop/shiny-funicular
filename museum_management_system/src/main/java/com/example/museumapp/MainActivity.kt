package com.example.museumapp

import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.TextView
import android.app.Activity

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        findViewById<TextView>(R.id.tvWelcome).text =
            "Привет, ${ApiClient.username} / 你好，${ApiClient.username}"

        findViewById<Button>(R.id.btnExhibitions).setOnClickListener {
            startActivity(Intent(this, ExhibitionListActivity::class.java))
        }
        findViewById<Button>(R.id.btnHalls).setOnClickListener {
            startActivity(Intent(this, HallListActivity::class.java))
        }
        findViewById<Button>(R.id.btnExhibits).setOnClickListener {
            startActivity(Intent(this, ExhibitListActivity::class.java).putExtra("hallId", 0))
        }
        findViewById<Button>(R.id.btnOrder).setOnClickListener {
            startActivity(Intent(this, OrderCreateActivity::class.java))
        }
        findViewById<Button>(R.id.btnOrders).setOnClickListener {
            startActivity(Intent(this, OrderListActivity::class.java))
        }
        findViewById<Button>(R.id.btnMap).setOnClickListener {
            startActivity(Intent(this, MapActivity::class.java))
        }
        findViewById<Button>(R.id.btnProfile).setOnClickListener {
            startActivity(Intent(this, ProfileActivity::class.java))
        }
        findViewById<Button>(R.id.btnLogout).setOnClickListener {
            AppState.clear(this)
            startActivity(Intent(this, LoginActivity::class.java))
            finish()
        }
    }
}
