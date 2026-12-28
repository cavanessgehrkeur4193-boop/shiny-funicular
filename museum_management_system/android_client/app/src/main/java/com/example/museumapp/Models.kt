package com.example.museumapp

import org.json.JSONObject

data class Hall(
    val id: Int, val name: String, val floor: String,
    val description: String, val imageUrl: String
) {
    companion object {
        fun fromJson(o: JSONObject) = Hall(
            o.optInt("id"),
            o.optString("name"),
            o.optString("floor"),
            o.optString("description"),
            o.optString("image_url")
        )
    }
}

data class Exhibit(
    val id: Int, val hallId: Int, val hallName: String,
    val name: String, val dynasty: String, val description: String,
    val imageUrl: String
) {
    companion object {
        fun fromJson(o: JSONObject) = Exhibit(
            o.optInt("id"),
            o.optInt("hall_id"),
            o.optString("hall_name"),
            o.optString("name"),
            o.optString("dynasty"),
            o.optString("description"),
            o.optString("image_url")
        )
    }
}

data class Exhibition(
    val id: Int, val name: String, val category: String, val hallName: String,
    val description: String, val startDate: String, val endDate: String,
    val isFeatured: Boolean
) {
    companion object {
        fun fromJson(o: JSONObject) = Exhibition(
            o.optInt("id"),
            o.optString("name"),
            o.optString("category"),
            o.optString("hall_name"),
            o.optString("description"),
            o.optString("start_date"),
            o.optString("end_date"),
            o.optBoolean("is_featured")
        )
    }
}

data class OrderItem(
    val id: Int, val hallName: String, val exhibitionName: String,
    val visitDate: String, val timeSlot: String, val ticketType: String,
    val quantity: Int, val status: String, val rejectReason: String
) {
    companion object {
        fun fromJson(o: JSONObject) = OrderItem(
            o.optInt("id"),
            o.optString("hall_name"),
            o.optString("exhibition_name"),
            o.optString("visit_date"),
            o.optString("time_slot"),
            o.optString("ticket_type", "adult"),
            o.optInt("quantity"),
            o.optString("status"),
            o.optString("reject_reason")
        )
    }
}
