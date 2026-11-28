package ru.bookstore.mobile.data

import com.google.gson.Gson
import com.google.gson.JsonObject
import okhttp3.OkHttpClient
import okhttp3.Request
import java.io.IOException
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.delay
import kotlinx.coroutines.sync.Mutex
import kotlin.math.* 

data class GeoPoint(val latitude: Double, val longitude: Double) {
    fun safeOrNull(): GeoPoint? = if (latitude.isFinite() && longitude.isFinite() && latitude in -90.0..90.0 && longitude in -180.0..180.0) this else null
}
data class GeoResult(val point: GeoPoint, val displayName: String)
data class RouteResult(val distanceMeters: Double, val durationSeconds: Double, val source: String)
data class DeliveryQuote(val distanceKm: Double, val fee: Double, val routeSource: String, val message: String? = null, val durationMinutes: Int? = null, val zoneName: String? = null, val routeCoordinates: List<List<Double>>? = null)

object OsmDeliveryService {
    private val client = OkHttpClient.Builder().connectTimeout(12, TimeUnit.SECONDS).readTimeout(18, TimeUnit.SECONDS).build()
    private val gson = Gson()
    private const val USER_AGENT = "BookstoreLibrarySystemAndroid/0.6 (OpenStreetMap/Nominatim client)"
    private val nominatimMutex = Mutex()
    private var lastNominatimStart = 0L
    private val geocodeCache = mutableMapOf<String, GeoResult?>()
    private val reverseCache = mutableMapOf<String, String?>()
    private suspend fun respectNominatimRate() {
        nominatimMutex.lock()
        try {
            val now = System.currentTimeMillis()
            val wait = (1100L - (now - lastNominatimStart)).coerceAtLeast(0L)
            if (wait > 0) delay(wait)
            lastNominatimStart = System.currentTimeMillis()
        } finally {
            nominatimMutex.unlock()
        }
    }

    suspend fun geocode(query: String): GeoResult? = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
        val clean = query.trim().take(180)
        if (clean.length < 3) return@withContext null
        geocodeCache[clean.lowercase()]?.let { return@withContext it }
        respectNominatimRate()
        val url = "https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q=${java.net.URLEncoder.encode(clean, "UTF-8")}"
        val request = Request.Builder().url(url).header("User-Agent", USER_AGENT).header("Accept-Language", "ru,en").build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) throw IOException("Поиск адреса: HTTP ${response.code}")
            val text = response.body?.string().orEmpty()
            val arr = gson.fromJson(text, com.google.gson.JsonArray::class.java) ?: return@withContext null
            if (arr.size() == 0) return@withContext null
            val obj = arr[0].asJsonObject
            val lat = obj.get("lat")?.asString?.toDoubleOrNull() ?: return@withContext null
            val lon = obj.get("lon")?.asString?.toDoubleOrNull() ?: return@withContext null
            val name = obj.get("display_name")?.asString.orEmpty()
            GeoResult(GeoPoint(lat, lon).safeOrNull() ?: return@withContext null, name).also { geocodeCache[clean.lowercase()] = it }
        }
    }

    suspend fun reverse(point: GeoPoint): String? = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
        val p = point.safeOrNull() ?: return@withContext null
        val cacheKey = "${String.format(java.util.Locale.US, "%.5f", p.latitude)},${String.format(java.util.Locale.US, "%.5f", p.longitude)}"
        if (reverseCache.containsKey(cacheKey)) return@withContext reverseCache[cacheKey]
        respectNominatimRate()
        val url = "https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${p.latitude}&lon=${p.longitude}"
        val request = Request.Builder().url(url).header("User-Agent", USER_AGENT).header("Accept-Language", "ru,en").build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) throw IOException("Определение адреса: HTTP ${response.code}")
            val obj = gson.fromJson(response.body?.string().orEmpty(), JsonObject::class.java)
            obj?.get("display_name")?.takeIf { it.isJsonPrimitive }?.asString?.takeIf { it.isNotBlank() }.also { reverseCache[cacheKey] = it }
        }
    }

    suspend fun route(origin: GeoPoint, destination: GeoPoint): RouteResult = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
        val a = origin.safeOrNull() ?: throw IllegalArgumentException("Некорректные координаты магазина")
        val b = destination.safeOrNull() ?: throw IllegalArgumentException("Некорректные координаты доставки")
        val url = "https://router.project-osrm.org/route/v1/driving/${a.longitude},${a.latitude};${b.longitude},${b.latitude}?overview=false"
        try {
            val request = Request.Builder().url(url).header("User-Agent", USER_AGENT).build()
            client.newCall(request).execute().use { response ->
                if (!response.isSuccessful) throw IOException("Маршрутизация: HTTP ${response.code}")
                val obj = gson.fromJson(response.body?.string().orEmpty(), JsonObject::class.java)
                val routes = obj?.getAsJsonArray("routes")
                if (routes == null || routes.size() == 0) throw IOException("Маршрут не найден")
                val r = routes[0].asJsonObject
                RouteResult(r.get("distance")?.asDouble ?: throw IOException("Нет длины маршрута"), r.get("duration")?.asDouble ?: 0.0, "OSRM")
            }
        } catch (e: Exception) {
            // A straight-line fallback is explicitly marked as approximate, never presented as a road route.
            val km = haversineKm(a, b) * 1.25 // approximate road-distance factor; shown as fallback
            RouteResult(km * 1000.0, 0.0, "straight-line-fallback")
        }
    }

    fun haversineKm(a: GeoPoint, b: GeoPoint): Double {
        val earth = 6371.0
        val dLat = Math.toRadians(b.latitude - a.latitude)
        val dLon = Math.toRadians(b.longitude - a.longitude)
        val lat1 = Math.toRadians(a.latitude)
        val lat2 = Math.toRadians(b.latitude)
        val h = sin(dLat / 2).pow(2) + cos(lat1) * cos(lat2) * sin(dLon / 2).pow(2)
        return 2 * earth * asin(sqrt(h.coerceIn(0.0, 1.0)))
    }

    fun quote(route: RouteResult, baseFee: Double, perKm: Double, minimum: Double): DeliveryQuote {
        val km = (route.distanceMeters / 1000.0).coerceAtLeast(0.0)
        val safeBase = baseFee.takeIf { it.isFinite() && it >= 0 } ?: 0.0
        val safeRate = perKm.takeIf { it.isFinite() && it >= 0 } ?: 0.0
        val safeMinimum = minimum.takeIf { it.isFinite() && it >= 0 } ?: 0.0
        val amount = max(safeMinimum, safeBase + km * safeRate).roundToInt().toDouble()
        val fallback = route.source != "OSRM"
        return DeliveryQuote(km, amount, route.source, if (fallback) "Маршрутный сервис недоступен; расстояние оценено по прямой с коэффициентом 1,25 и может отличаться от дорожного маршрута." else null, route.durationSeconds.takeIf { it > 0 }?.let { (it / 60.0).roundToInt() })
    }
}
