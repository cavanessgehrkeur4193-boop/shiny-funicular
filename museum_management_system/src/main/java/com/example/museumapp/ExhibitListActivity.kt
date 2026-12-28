package com.example.museumapp

import android.os.Bundle
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ListView
import android.widget.TextView
import android.app.Activity
import android.app.AlertDialog
import org.json.JSONArray

class ExhibitListActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_exhibit_list)
        val hallId = intent.getIntExtra("hallId", 0)
        val hallName = intent.getStringExtra("hallName") ?: ""
        val tvTitle = findViewById<TextView>(R.id.tvTitle)
        val tvStatus = findViewById<TextView>(R.id.tvStatus)
        val lv = findViewById<ListView>(R.id.lvExhibits)
        val etQuery = findViewById<EditText>(R.id.etQuery)
        val etDynasty = findViewById<EditText>(R.id.etDynasty)

        tvTitle.text = if (hallId > 0) "Зал: $hallName / 展厅展品" else "Все экспонаты / 全部展品"

        fun render(arr: JSONArray, extra: String = "") {
            val items = ArrayList<Exhibit>(arr.length())
            val labels = ArrayList<String>()
            for (i in 0 until arr.length()) {
                val e = Exhibit.fromJson(arr.getJSONObject(i))
                items.add(e)
                labels.add("${e.name} — ${e.dynasty}")
            }
            lv.adapter = ArrayAdapter(this, android.R.layout.simple_list_item_1, labels)
            tvStatus.text = "Экспонатов: ${items.size} / 共 ${items.size} 件 $extra"
            lv.setOnItemClickListener { _, _, pos, _ ->
                val e = items[pos]
                val box = LinearLayout(this).apply {
                    orientation = LinearLayout.VERTICAL
                    setPadding(24, 12, 24, 12)
                }
                val img = ImageView(this).apply {
                    setImageResource(R.drawable.default_exhibit)
                    adjustViewBounds = true
                    scaleType = ImageView.ScaleType.FIT_CENTER
                }
                val desc = TextView(this).apply {
                    text = "${e.hallName}\n${e.dynasty}\n\n${e.description}"
                    textSize = 14f
                    setPadding(0, 12, 0, 0)
                }
                box.addView(img)
                box.addView(desc)
                AlertDialog.Builder(this)
                    .setTitle(e.name)
                    .setView(box)
                    .setPositiveButton("OK", null)
                    .show()
            }
        }

        fun load() {
            tvStatus.text = "Загрузка... / 加载中..."
            val q = etQuery.text.toString().trim()
            val path = if (q.isNotEmpty()) {
                "/api/search/?q=$q"
            } else {
                val parts = ArrayList<String>()
                if (hallId > 0) parts.add("hall_id=$hallId")
                val dynasty = etDynasty.text.toString().trim()
                if (dynasty.isNotEmpty()) parts.add("dynasty=$dynasty")
                if (parts.isEmpty()) "/api/exhibits/" else "/api/exhibits/?" + parts.joinToString("&")
            }
            ApiClient.get(path) { result ->
                result.onSuccess { resp ->
                    if (q.isNotEmpty()) {
                        val data = resp.getJSONObject("data")
                        val hallCount = data.getJSONArray("halls").length()
                        render(data.getJSONArray("exhibits"), "(залов: $hallCount)")
                    } else {
                        render(resp.getJSONArray("data"))
                    }
                }.onFailure {
                    tvStatus.text = it.message ?: "Ошибка / 加载失败"
                }
            }
        }

        findViewById<Button>(R.id.btnSearch).setOnClickListener { load() }
        load()
    }
}
