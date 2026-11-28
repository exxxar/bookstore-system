package ru.bookstore.mobile.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.viewinterop.AndroidView
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.osmdroid.config.Configuration
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.GeoPoint as OsmPoint
import org.osmdroid.views.MapView
import org.osmdroid.views.overlay.Marker
import org.osmdroid.views.overlay.Polyline
import ru.bookstore.mobile.data.*
import java.net.HttpURLConnection
import java.net.URL
import com.google.gson.JsonParser

@Composable
fun CustomerTrackingDialog(order: Order, api: BookstoreApi, onDismiss: () -> Unit) {
    var tracking by remember(order.id) { mutableStateOf<CustomerTracking?>(null) }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    suspend fun refresh() { try { tracking = api.orderTracking(order.id); error = null } catch (e: Exception) { error = e.message ?: "Не удалось обновить отслеживание" } finally { loading = false } }
    LaunchedEffect(order.id) { while (true) { refresh(); delay(15_000) } }
    Dialog(onDismissRequest=onDismiss) {
        Surface(shape=MaterialTheme.shapes.large, modifier=Modifier.fillMaxWidth().fillMaxHeight(.92f)) {
            Column(Modifier.padding(14.dp)) {
                Row(verticalAlignment= androidx.compose.ui.Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text("Отслеживание заказа",style=MaterialTheme.typography.titleLarge); Text(order.number,color=MaterialTheme.colorScheme.primary) }; IconButton(onClick={scope.launch{loading=true;refresh()}}){Icon(Icons.Default.Refresh,"Обновить")} }
                if (loading && tracking==null) LinearProgressIndicator(Modifier.fillMaxWidth())
                error?.let { Text(it,color=MaterialTheme.colorScheme.error) }
                tracking?.let { t ->
                    Card(Modifier.fillMaxWidth().padding(vertical=6.dp)) { Column(Modifier.padding(12.dp)) {
                        Text(statusTitle(t.status),style=MaterialTheme.typography.titleMedium)
                        t.courierName?.let { Text("Курьер: $it") }
                        t.etaMinutes?.let { Text("Ориентировочно: $it мин.",color=MaterialTheme.colorScheme.primary) }
                        t.location?.recordedAt?.let { Text("GPS обновлён: $it",style=MaterialTheme.typography.labelSmall) }
                    } }
                    TrackingMap(t,Modifier.fillMaxWidth().height(245.dp))
                    Text("События доставки",style=MaterialTheme.typography.titleMedium,modifier=Modifier.padding(top=8.dp))
                    LazyColumn(Modifier.weight(1f)) { items(t.events) { event -> Row(Modifier.fillMaxWidth().padding(vertical=5.dp)) { Text("●",color=MaterialTheme.colorScheme.primary,modifier=Modifier.padding(end=8.dp)); Column { Text(eventTitle(event.type),style=MaterialTheme.typography.bodyMedium); event.note?.takeIf{it.isNotBlank()}?.let{Text(it,style=MaterialTheme.typography.bodySmall)}; Text(event.at.orEmpty(),style=MaterialTheme.typography.labelSmall,color=MaterialTheme.colorScheme.onSurfaceVariant) } } } }
                    if(!t.trackingAvailable) Text("Координаты курьера появятся после первого GPS-обновления.",style=MaterialTheme.typography.bodySmall)
                }
                TextButton(onClick=onDismiss,Modifier.fillMaxWidth()) { Text("Закрыть") }
            }
        }
    }
}

@Composable private fun TrackingMap(t:CustomerTracking, modifier:Modifier=Modifier) {
    val context= androidx.compose.ui.platform.LocalContext.current
    val map= remember(context) { Configuration.getInstance().userAgentValue=context.packageName; MapView(context).apply { setTileSource(TileSourceFactory.MAPNIK); setMultiTouchControls(true); controller.setZoom(13.0) } }
    var route by remember { mutableStateOf<List<OsmPoint>>(emptyList()) }
    LaunchedEffect(t.location?.latitude,t.location?.longitude,t.destination?.latitude,t.destination?.longitude) {
        val a=t.location; val d=t.destination
        if(a!=null&&d?.latitude!=null&&d.longitude!=null) route=fetchRoadRoute(a.longitude,a.latitude,d.longitude,d.latitude)
    }
    AndroidView(modifier=modifier,factory={map},update={m->
        m.overlays.removeAll{it is Marker || it is Polyline}
        val pts=mutableListOf<OsmPoint>()
        t.location?.let { loc -> val p=OsmPoint(loc.latitude,loc.longitude);pts.add(p);Marker(m).apply{position=p;title="Курьер";snippet=t.courierName;setAnchor(Marker.ANCHOR_CENTER,Marker.ANCHOR_BOTTOM);m.overlays.add(this)} }
        t.destination?.let { dest -> if(dest.latitude!=null&&dest.longitude!=null){val p=OsmPoint(dest.latitude,dest.longitude);pts.add(p);Marker(m).apply{position=p;title="Адрес доставки";snippet=dest.address;setAnchor(Marker.ANCHOR_CENTER,Marker.ANCHOR_BOTTOM);m.overlays.add(this)} } }
        if(route.size>1) m.overlays.add(Polyline(m).apply{setPoints(route);outlinePaint.color=android.graphics.Color.rgb(46,139,120);outlinePaint.strokeWidth=8f})
        if(pts.isNotEmpty()){m.controller.setCenter(pts.first());if(pts.size>1)m.zoomToBoundingBox(org.osmdroid.util.BoundingBox.fromGeoPoints(route.ifEmpty{pts}),true,36)}
        m.invalidate()
    })
    DisposableEffect(map){map.onResume();onDispose{map.onPause();map.onDetach()}}
}
private suspend fun fetchRoadRoute(lon1:Double,lat1:Double,lon2:Double,lat2:Double):List<OsmPoint> = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
    try { val c=URL("https://router.project-osrm.org/route/v1/driving/$lon1,$lat1;$lon2,$lat2?overview=full&geometries=geojson").openConnection() as HttpURLConnection;c.connectTimeout=7000;c.readTimeout=9000;c.setRequestProperty("User-Agent","BookstoreMobile/1.0");try { val json=JsonParser.parseString(c.inputStream.bufferedReader().use{it.readText()});val coords=json.asJsonObject.getAsJsonArray("routes")?.firstOrNull()?.asJsonObject?.getAsJsonObject("geometry")?.getAsJsonArray("coordinates") ?: return@withContext emptyList();coords.mapNotNull{v->if(v.isJsonArray&&v.asJsonArray.size()>=2)OsmPoint(v.asJsonArray[1].asDouble,v.asJsonArray[0].asDouble)else null} }finally{c.disconnect()} }catch(_:Exception){emptyList()}
}
private fun statusTitle(s:String?)=when(s){"assigned"->"Курьер назначен";"accepted"->"Курьер принял заказ";"picked_up"->"Заказ забран";"out_for_delivery"->"Заказ в пути";"delivered"->"Доставлено";else->"Ожидается назначение курьера"}
private fun eventTitle(s:String)=when(s){"assigned"->"Назначен курьер";"accepted"->"Курьер принял заказ";"picked_up"->"Заказ забран";"out_for_delivery"->"Курьер отправился к вам";"delivered"->"Доставка завершена";else->s.replace('_',' ').replaceFirstChar{it.uppercase()}}
