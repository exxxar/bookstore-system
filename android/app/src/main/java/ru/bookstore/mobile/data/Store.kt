package ru.bookstore.mobile.data

import android.content.Context
import com.google.gson.Gson
import com.google.gson.reflect.TypeToken

class Store(context:Context) {
    private val prefs=context.getSharedPreferences("bookstore",Context.MODE_PRIVATE)
    var token:String? get()=prefs.getString("token",null)?.takeIf { it.isNotBlank() }; set(value){prefs.edit().putString("token",value?.takeIf { it.isNotBlank() }).apply()}
    var apiUrl:String get()=prefs.getString("api_url", "") ?: ""; set(value){prefs.edit().putString("api_url",value.trim()).apply()}
    var demo:Boolean get()=prefs.getBoolean("demo",false); set(value){prefs.edit().putBoolean("demo",value).apply()}
    var userJson:String? get()=prefs.getString("user",null); set(value){prefs.edit().putString("user",value).apply()}
    var favorites:String get()=prefs.getString("favorites","[]") ?: "[]"; set(value){prefs.edit().putString("favorites",value).apply()}
    var cart:String get()=prefs.getString("cart","[]") ?: "[]"; set(value){prefs.edit().putString("cart",value).apply()}
    var logs:String get()=prefs.getString("logs","") ?: ""; set(value){prefs.edit().putString("logs",value.takeLast(12000)).apply()}
    var demoOrders:String get()=prefs.getString("demo_orders","[]") ?: "[]"; set(value){prefs.edit().putString("demo_orders",value).apply()}
    var savedAddresses:String get()=prefs.getString("addresses","[]") ?: "[]"; set(value){prefs.edit().putString("addresses",value).apply()}
    var deliveryLat:Double? get()=prefs.getString("delivery_lat",null)?.toDoubleOrNull(); set(value){prefs.edit().putString("delivery_lat",value?.takeIf { it.isFinite() }?.toString()).apply()}
    var deliveryLon:Double? get()=prefs.getString("delivery_lon",null)?.toDoubleOrNull(); set(value){prefs.edit().putString("delivery_lon",value?.takeIf { it.isFinite() }?.toString()).apply()}
    var storeLat:Double? get()=prefs.getString("store_lat",null)?.toDoubleOrNull(); set(value){prefs.edit().putString("store_lat",value?.takeIf { it.isFinite() }?.toString()).apply()}
    var storeLon:Double? get()=prefs.getString("store_lon",null)?.toDoubleOrNull(); set(value){prefs.edit().putString("store_lon",value?.takeIf { it.isFinite() }?.toString()).apply()}
    var storeOriginAddress:String get()=prefs.getString("store_origin_address","") ?: ""; set(value){prefs.edit().putString("store_origin_address",value.trim()).apply()}
    fun getStoreOriginAddress():String = storeOriginAddress
    fun setStoreOriginAddress(value:String){storeOriginAddress=value}
    var deliveryBaseFee:Double get()=prefs.getString("delivery_base_fee","100")?.toDoubleOrNull()?.takeIf { it.isFinite() && it >= 0 } ?: 100.0; set(value){prefs.edit().putString("delivery_base_fee",value.takeIf { it.isFinite() && it >= 0 }?.toString() ?: "100").apply()}
    var deliveryPerKm:Double get()=prefs.getString("delivery_per_km","25")?.toDoubleOrNull()?.takeIf { it.isFinite() && it >= 0 } ?: 25.0; set(value){prefs.edit().putString("delivery_per_km",value.takeIf { it.isFinite() && it >= 0 }?.toString() ?: "25").apply()}
    var deliveryMinFee:Double get()=prefs.getString("delivery_min_fee","100")?.toDoubleOrNull()?.takeIf { it.isFinite() && it >= 0 } ?: 100.0; set(value){prefs.edit().putString("delivery_min_fee",value.takeIf { it.isFinite() && it >= 0 }?.toString() ?: "100").apply()}
    fun log(message:String){logs=(logs+"\n[${java.text.SimpleDateFormat("HH:mm:ss",java.util.Locale.getDefault()).format(java.util.Date())}] $message").takeLast(12000)}
    fun loadDemoBooks(context:Context):List<Book>{ return try { val json=context.assets.open("demo_books.json").bufferedReader().use{it.readText()}; Gson().fromJson<List<Book>?>(json,object:TypeToken<List<Book>>(){}.type).orEmpty().filter { it.id > 0 }.map { it.safe() } } catch (_:Exception) { emptyList() } }
}
