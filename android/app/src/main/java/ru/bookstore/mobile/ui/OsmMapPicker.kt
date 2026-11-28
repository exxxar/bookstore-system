package ru.bookstore.mobile.ui

import android.Manifest
import android.content.Context
import android.location.LocationManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.compose.ui.window.Dialog
import kotlinx.coroutines.launch
import org.osmdroid.config.Configuration
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.GeoPoint as OsmGeoPoint
import org.osmdroid.views.MapView
import org.osmdroid.views.overlay.Marker
import org.osmdroid.views.overlay.MapEventsOverlay
import org.osmdroid.views.overlay.Polygon
import org.osmdroid.events.MapEventsReceiver
import ru.bookstore.mobile.data.GeoPoint
import ru.bookstore.mobile.data.OsmDeliveryService

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun OsmMapPicker(initialPoint: GeoPoint?, initialQuery: String, originPoint: GeoPoint? = null, zones: List<ru.bookstore.mobile.data.DeliveryZoneDto> = emptyList(), pickupPoints: List<ru.bookstore.mobile.data.PickupPointDto> = emptyList(), onSelect: (GeoPoint, String) -> Unit, onDismiss: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var search by remember { mutableStateOf(initialQuery) }
    var selected by remember { mutableStateOf(initialPoint) }
    var address by remember { mutableStateOf("") }
    var status by remember { mutableStateOf("Найдите адрес или коснитесь карты") }
    var searching by remember { mutableStateOf(false) }
    val currentMapCallback by rememberUpdatedState<(GeoPoint) -> Unit>({ point -> selected = point; status = "Точка выбрана. Определяем адрес…"; scope.launch { try { address = OsmDeliveryService.reverse(point).orEmpty(); status = address.ifBlank { "Адрес не определён" } } catch (e: Exception) { status = "Координаты выбраны, адрес не определён" } } })
    val mapView = remember(context) {
        Configuration.getInstance().userAgentValue = context.packageName
        MapView(context).apply {
            setTileSource(TileSourceFactory.MAPNIK)
            setMultiTouchControls(true)
            setBuiltInZoomControls(true)
            controller.setZoom(if (initialPoint != null) 15.0 else 3.0)
            controller.setCenter(initialPoint?.let { OsmGeoPoint(it.latitude, it.longitude) } ?: OsmGeoPoint(20.0, 0.0))
            overlays.add(MapEventsOverlay(context, object : MapEventsReceiver {
                override fun singleTapConfirmedHelper(p: OsmGeoPoint): Boolean { currentMapCallback(GeoPoint(p.latitude, p.longitude)); return true }
                override fun longPressHelper(p: OsmGeoPoint): Boolean { currentMapCallback(GeoPoint(p.latitude, p.longitude)); return true }
            }))
        }
    }
    fun moveTo(point: GeoPoint) { mapView.controller.setZoom(15.0); mapView.controller.setCenter(OsmGeoPoint(point.latitude, point.longitude)) }
    val locationPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { grants ->
        if (grants[Manifest.permission.ACCESS_FINE_LOCATION] == true || grants[Manifest.permission.ACCESS_COARSE_LOCATION] == true) {
            try {
                val lm = context.getSystemService(Context.LOCATION_SERVICE) as LocationManager
                val loc = listOf(LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER).mapNotNull { provider -> try { lm.getLastKnownLocation(provider) } catch (_: SecurityException) { null } }.maxByOrNull { it.time }
                if (loc != null) currentMapCallback(GeoPoint(loc.latitude, loc.longitude)).also { moveTo(GeoPoint(loc.latitude, loc.longitude)) } else status = "Нет сохранённого местоположения. Выберите точку на карте."
            } catch (_: Exception) { status = "Не удалось получить местоположение" }
        } else status = "Разрешение на геолокацию не предоставлено"
    }
    Dialog(onDismissRequest = onDismiss) {
        Surface(shape = MaterialTheme.shapes.large, color = MaterialTheme.colorScheme.surface, modifier = Modifier.fillMaxWidth().fillMaxHeight(0.92f)) {
            Column(Modifier.padding(12.dp)) {
                Text("Карта доставки", style = MaterialTheme.typography.titleLarge)
                Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                    OutlinedTextField(search, { search = it }, label = { Text("Адрес / город") }, modifier = Modifier.weight(1f), singleLine = true)
                    IconButton(onClick = {
                        if (search.trim().length < 3) { status = "Введите не менее 3 символов"; return@IconButton }
                        scope.launch {
                            searching = true
                            try {
                                val result = OsmDeliveryService.geocode(search)
                                if (result == null) status = "Адрес не найден" else { selected = result.point; address = result.displayName; status = result.displayName; moveTo(result.point) }
                            } catch (e: Exception) { status = "Ошибка поиска: ${e.message?.take(120).orEmpty()}" }
                            finally { searching = false }
                        }
                    }) { Icon(Icons.Default.Search, "Найти") }
                }
                TextButton(onClick = { locationPermission.launch(arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)) }) { Icon(Icons.Default.LocationOn, null); Text("Моё местоположение") }
                AndroidView(modifier = Modifier.weight(1f).fillMaxWidth(), factory = { mapView }, update = { map ->
                    map.overlays.removeAll { it is Marker || it is Polygon }
                    zones.filter { it.enabled && it.polygon.size >= 3 }.forEach { zone ->
                        val polygon = Polygon(map)
                        polygon.points = zone.polygon.mapNotNull { pair ->
                            if (pair.size >= 2 && pair[0].isFinite() && pair[1].isFinite() && pair[0] in -180.0..180.0 && pair[1] in -90.0..90.0) OsmGeoPoint(pair[1], pair[0]) else null
                        }
                        polygon.title = zone.name
                        polygon.fillPaint.color = android.graphics.Color.argb(48, 46, 139, 120)
                        polygon.outlinePaint.color = android.graphics.Color.argb(180, 46, 139, 120)
                        polygon.outlinePaint.strokeWidth = 3f
                        if (polygon.points.size >= 3) map.overlays.add(polygon)
                    }
                    originPoint?.let { point -> Marker(map).apply { position = OsmGeoPoint(point.latitude, point.longitude); setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_BOTTOM); title = "Магазин / отправление"; snippet = "Точка отправления"; map.overlays.add(this) } }
                    pickupPoints.forEach { pickup -> Marker(map).apply { position = OsmGeoPoint(pickup.latitude, pickup.longitude); setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_BOTTOM); title = pickup.name; snippet = pickup.address; map.overlays.add(this) } }
                    selected?.let { point -> Marker(map).apply { position = OsmGeoPoint(point.latitude, point.longitude); setAnchor(Marker.ANCHOR_CENTER, Marker.ANCHOR_BOTTOM); title = "Выбранная точка"; snippet = "Точка назначения"; map.overlays.add(this) } }
                    map.invalidate()
                })
                if (originPoint != null) Text("Маркер магазина/отправления отображается на карте", style = MaterialTheme.typography.labelSmall)
                Text(status, style = MaterialTheme.typography.bodySmall, maxLines = 3)
                Text("Карта: © OpenStreetMap contributors. Адрес и координаты при поиске/маршруте передаются внешним сервисам OSM Nominatim и OSRM.", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                selected?.let { Text("${it.latitude.formatCoord()}, ${it.longitude.formatCoord()}", style = MaterialTheme.typography.bodySmall) }
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                    TextButton(onClick = onDismiss) { Text("Отмена") }
                    Button(enabled = selected != null && !searching, onClick = { onSelect(selected!!, address.ifBlank { "${selected!!.latitude}, ${selected!!.longitude}" }); onDismiss() }) { Text("Выбрать точку") }
                }
            }
        }
    }
    DisposableEffect(mapView) { mapView.onResume(); onDispose { mapView.onPause(); mapView.onDetach() } }
}
private fun Double.formatCoord() = String.format(java.util.Locale.US, "%.6f", this)
