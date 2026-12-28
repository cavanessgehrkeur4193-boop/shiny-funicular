package com.example.museumapp

import android.os.Bundle
import android.widget.ArrayAdapter
import android.widget.ListView
import android.widget.TextView
import android.app.Activity

class OrderListActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_order_list)
        val lv = findViewById<ListView>(R.id.lvOrders)
        val tvStatus = findViewById<TextView>(R.id.tvStatus)
        tvStatus.text = "Загрузка... / 加载中..."

        ApiClient.get("/api/orders/") { result ->
            result.onSuccess { resp ->
                val arr = resp.getJSONArray("data")
                val labels = ArrayList<String>()
                for (i in 0 until arr.length()) {
                    val o = OrderItem.fromJson(arr.getJSONObject(i))
                    val reason = if (o.rejectReason.isEmpty()) "" else " | Причина / 理由: ${o.rejectReason}"
                    labels.add("#${o.id} ${o.hallName} ${o.exhibitionName} | ${o.visitDate} ${o.timeSlot} | ${o.ticketType} x${o.quantity} | ${o.status}$reason")
                }
                lv.adapter = ArrayAdapter(this, android.R.layout.simple_list_item_1, labels)
                tvStatus.text = "Заказов: ${labels.size} / 共 ${labels.size} 条订单"
            }.onFailure {
                tvStatus.text = it.message ?: "Ошибка / 加载失败"
            }
        }
    }
}
