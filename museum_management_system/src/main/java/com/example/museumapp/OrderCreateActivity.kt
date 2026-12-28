package com.example.museumapp

import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import android.widget.Toast
import android.app.Activity
import org.json.JSONObject

class OrderCreateActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_order_create)
        val etHall = findViewById<EditText>(R.id.etHallId)
        val etExhibition = findViewById<EditText>(R.id.etExhibitionId)
        val etTicket = findViewById<EditText>(R.id.etTicketId)
        val exId = intent.getIntExtra("exhibitionId", 0)
        val tkId = intent.getIntExtra("ticketId", 0)
        if (exId > 0) etExhibition.setText(exId.toString())
        if (tkId > 0) etTicket.setText(tkId.toString())
        val etDate = findViewById<EditText>(R.id.etDate)
        val etSlot = findViewById<EditText>(R.id.etSlot)
        val etTicketType = findViewById<EditText>(R.id.etTicketType)
        val etQty = findViewById<EditText>(R.id.etQty)
        val tvStatus = findViewById<TextView>(R.id.tvStatus)

        findViewById<Button>(R.id.btnSubmit).setOnClickListener {
            val payload = JSONObject().apply {
                put("hall_id", etHall.text.toString().trim().toIntOrNull() ?: 1)
                val ex = etExhibition.text.toString().trim().toIntOrNull() ?: 0
                val tk = etTicket.text.toString().trim().toIntOrNull() ?: 0
                if (ex > 0) put("exhibition_id", ex)
                if (tk > 0) put("ticket_id", tk)
                put("visit_date", etDate.text.toString().trim())
                put("time_slot", etSlot.text.toString().trim())
                put("ticket_type", etTicketType.text.toString().trim())
                put("quantity", etQty.text.toString().trim().toIntOrNull() ?: 1)
            }
            tvStatus.text = "Создание заказа... / 提交中..."
            ApiClient.post("/api/orders/", payload) { result ->
                result.onSuccess { resp ->
                    val o = resp.getJSONObject("data")
                    tvStatus.text = "Заказ #${o.optInt("id")} создан / 订单创建成功"
                    Toast.makeText(this, "Заказ #${o.optInt("id")}", Toast.LENGTH_SHORT).show()
                }.onFailure {
                    tvStatus.text = it.message ?: "Ошибка / 下单失败"
                }
            }
        }
    }
}
