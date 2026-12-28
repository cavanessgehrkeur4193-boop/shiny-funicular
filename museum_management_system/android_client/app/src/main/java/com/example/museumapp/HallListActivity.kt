package com.example.museumapp

import android.content.Intent
import android.os.Bundle
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.ListView
import android.widget.TextView
import android.widget.Toast
import android.app.Activity
import org.json.JSONArray

class HallListActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_hall_list)
        val lv = findViewById<ListView>(R.id.lvHalls)
        val tvStatus = findViewById<TextView>(R.id.tvStatus)
        tvStatus.text = "Загрузка... / 加载中..."

        ApiClient.get("/api/halls/") { result ->
            result.onSuccess { resp ->
                val arr = resp.getJSONArray("data")
                val halls = ArrayList<Hall>(arr.length())
                val labels = ArrayList<String>()
                for (i in 0 until arr.length()) {
                    val h = Hall.fromJson(arr.getJSONObject(i))
                    halls.add(h)
                    labels.add("${h.id}. ${h.name} (${h.floor})")
                }
                lv.adapter = ArrayAdapter(this, android.R.layout.simple_list_item_1, labels)
                tvStatus.text = "Залов: ${halls.size} / 共 ${halls.size} 个展厅"
                lv.onItemClickListener = AdapterView.OnItemClickListener { _, _, pos, _ ->
                    startActivity(Intent(this, ExhibitListActivity::class.java)
                        .putExtra("hallId", halls[pos].id)
                        .putExtra("hallName", halls[pos].name))
                }
            }.onFailure {
                tvStatus.text = it.message ?: "Ошибка / 加载失败"
            }
        }
    }
}
