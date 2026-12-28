package com.example.museumapp

import android.content.Intent
import android.os.Bundle
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.ListView
import android.widget.TextView
import android.app.Activity
import android.app.AlertDialog
import org.json.JSONArray

class ExhibitionListActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_exhibition_list)
        val lv = findViewById<ListView>(R.id.lvExhibitions)
        val tvStatus = findViewById<TextView>(R.id.tvStatus)
        val etCategory = findViewById<EditText>(R.id.etCategory)
        var items = ArrayList<Exhibition>()

        fun load() {
            tvStatus.text = "Загрузка... / 加载中..."
            val cat = etCategory.text.toString().trim()
            val path = if (cat.isEmpty()) "/api/exhibitions/" else
                "/api/exhibitions/?category=$cat"
            ApiClient.get(path) { result ->
                result.onSuccess { resp ->
                    val arr = resp.getJSONArray("data")
                    items = ArrayList<Exhibition>(arr.length())
                    val labels = ArrayList<String>()
                    for (i in 0 until arr.length()) {
                        val x = Exhibition.fromJson(arr.getJSONObject(i))
                        items.add(x)
                        labels.add("${x.name}\n${x.category} · ${x.hallName}")
                    }
                    lv.adapter = ArrayAdapter(this, android.R.layout.simple_list_item_1, labels)
                    tvStatus.text = "Выставок: ${items.size} / 共 ${items.size} 场展览"
                }.onFailure {
                    tvStatus.text = it.message ?: "Ошибка / 加载失败"
                }
            }
        }

        lv.setOnItemClickListener { _, _, pos, _ ->
            val x = items[pos]
            ApiClient.get("/api/exhibitions/${x.id}/") { r1 ->
                r1.onSuccess { detail ->
                    val d = detail.getJSONObject("data")
                    val tickets = d.getJSONArray("tickets")
                    val sb = StringBuilder()
                    sb.append("${x.hallName} · ${x.startDate} — ${x.endDate}\n${x.description}\n\nБилеты / 票种:\n")
                    var firstTicket = 0
                    for (i in 0 until tickets.length()) {
                        val t = tickets.getJSONObject(i)
                        if (firstTicket == 0) firstTicket = t.optInt("id")
                        sb.append("• ${t.optString("name")} — ${t.optString("price")}\n")
                    }
                    ApiClient.get("/api/reviews/?exhibition_id=${x.id}") { r2 ->
                        val reviews = if (r2.isSuccess) r2.getOrThrow().getJSONArray("data") else JSONArray()
                        sb.append("\nОтзывы / 评价: ${reviews.length()}")
                        for (i in 0 until minOf(reviews.length(), 2)) {
                            val rv = reviews.getJSONObject(i)
                            sb.append("\n★${rv.optInt("rating")} ${rv.optString("comment")}")
                        }
                        val exId = x.id
                        val tkId = firstTicket
                        AlertDialog.Builder(this)
                            .setTitle(x.name)
                            .setMessage(sb.toString())
                            .setPositiveButton("Купить билет / 购票") { _, _ ->
                                startActivity(Intent(this, OrderCreateActivity::class.java)
                                    .putExtra("exhibitionId", exId)
                                    .putExtra("ticketId", tkId))
                            }
                            .setNegativeButton("Закрыть / 关闭", null)
                            .show()
                    }
                }.onFailure {
                    tvStatus.text = it.message ?: "Ошибка / 加载失败"
                }
            }
        }

        findViewById<Button>(R.id.btnFilter).setOnClickListener { load() }
        load()
    }
}
