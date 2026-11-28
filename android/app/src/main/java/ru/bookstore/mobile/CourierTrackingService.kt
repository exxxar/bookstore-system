package ru.bookstore.mobile

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Build
import android.os.IBinder
import android.os.Looper
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch
import ru.bookstore.mobile.data.ApiFactory
import ru.bookstore.mobile.data.CourierLocationPayload

/** Background GPS is limited to active courier assignments and runs with a visible notification. */
class CourierTrackingService : Service(), LocationListener {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var locationManager: LocationManager? = null
    private var assignmentIds: List<Int> = emptyList()
    private var apiUrl: String = ""
    private var token: String = ""
    private var lastSentAt = 0L

    override fun onCreate() {
        super.onCreate()
        createChannel()
        locationManager = getSystemService(Context.LOCATION_SERVICE) as LocationManager
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) { stopTracking(); stopSelf(); return START_NOT_STICKY }
        assignmentIds = intent?.getIntegerArrayListExtra(EXTRA_ASSIGNMENTS)?.toList().orEmpty().distinct()
        apiUrl = intent?.getStringExtra(EXTRA_API_URL).orEmpty()
        token = intent?.getStringExtra(EXTRA_TOKEN).orEmpty()
        if (assignmentIds.isEmpty() || apiUrl.isBlank() || token.isBlank()) { stopSelf(); return START_NOT_STICKY }
        startForeground(NOTIFICATION_ID, notification(assignmentIds.size))
        startTracking()
        return START_STICKY
    }

    private fun startTracking() {
        val lm = locationManager ?: return
        val fine = ContextCompat.checkSelfPermission(this, android.Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        val coarse = ContextCompat.checkSelfPermission(this, android.Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED
        if (!fine && !coarse) { stopSelf(); return }
        try {
            if (fine && lm.isProviderEnabled(LocationManager.GPS_PROVIDER)) lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 20_000L, 20f, this, Looper.getMainLooper())
            if (lm.isProviderEnabled(LocationManager.NETWORK_PROVIDER)) lm.requestLocationUpdates(LocationManager.NETWORK_PROVIDER, 25_000L, 30f, this, Looper.getMainLooper())
            val last = try { lm.getLastKnownLocation(LocationManager.GPS_PROVIDER) } catch (_: Exception) { null }
                ?: try { lm.getLastKnownLocation(LocationManager.NETWORK_PROVIDER) } catch (_: Exception) { null }
            last?.let { onLocationChanged(it) }
        } catch (_: SecurityException) { stopSelf() }
    }

    override fun onLocationChanged(location: Location) {
        val now = System.currentTimeMillis()
        if (now - lastSentAt < 15_000L) return
        lastSentAt = now
        val api = try { ApiFactory.create(apiUrl) { token } } catch (_: Exception) { return }
        assignmentIds.forEach { assignmentId ->
            scope.launch {
                try {
                    api.courierUpdateLocation(assignmentId, CourierLocationPayload(
                        location.latitude, location.longitude, location.accuracy,
                        location.bearing.takeIf { location.hasBearing() }, location.speed.takeIf { location.hasSpeed() }
                    ))
                } catch (_: Exception) { /* Retry on the next GPS update; avoid noisy notifications. */ }
            }
        }
    }

    private fun notification(count: Int): Notification = NotificationCompat.Builder(this, CHANNEL_ID)
        .setSmallIcon(android.R.drawable.ic_menu_mylocation)
        .setContentTitle("Bookstore · доставка активна")
        .setContentText("Передаём GPS для $count активных заказов")
        .setOngoing(true)
        .setCategory(NotificationCompat.CATEGORY_SERVICE)
        .setPriority(NotificationCompat.PRIORITY_LOW)
        .build()

    private fun createChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(CHANNEL_ID, "Отслеживание доставки", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        }
    }

    private fun stopTracking() { try { locationManager?.removeUpdates(this) } catch (_: Exception) {} }
    override fun onDestroy() { stopTracking(); scope.cancel(); super.onDestroy() }
    override fun onBind(intent: Intent?): IBinder? = null

    companion object {
        const val ACTION_START = "ru.bookstore.mobile.courier.START_TRACKING"
        const val ACTION_STOP = "ru.bookstore.mobile.courier.STOP_TRACKING"
        const val EXTRA_ASSIGNMENTS = "assignment_ids"
        const val EXTRA_API_URL = "api_url"
        const val EXTRA_TOKEN = "auth_token"
        private const val CHANNEL_ID = "courier_tracking"
        private const val NOTIFICATION_ID = 6201

        fun start(context: Context, ids: List<Int>, apiUrl: String, token: String) {
            val intent = Intent(context, CourierTrackingService::class.java).apply {
                action = ACTION_START
                putIntegerArrayListExtra(EXTRA_ASSIGNMENTS, ArrayList(ids))
                putExtra(EXTRA_API_URL, apiUrl)
                putExtra(EXTRA_TOKEN, token)
            }
            ContextCompat.startForegroundService(context, intent)
        }
        fun stop(context: Context) { context.startService(Intent(context, CourierTrackingService::class.java).setAction(ACTION_STOP)) }
    }
}
