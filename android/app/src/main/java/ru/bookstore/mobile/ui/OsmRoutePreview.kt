package ru.bookstore.mobile.ui

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import org.osmdroid.config.Configuration
import org.osmdroid.tileprovider.tilesource.TileSourceFactory
import org.osmdroid.util.GeoPoint as OsmPoint
import org.osmdroid.views.MapView
import org.osmdroid.views.overlay.Marker
import org.osmdroid.views.overlay.Polyline
import ru.bookstore.mobile.data.GeoPoint

@Composable
fun OsmRoutePreview(origin: GeoPoint?, destination: GeoPoint?, routeCoordinates: List<List<Double>>?) {
    if (origin == null || destination == null) return
    val context = androidx.compose.ui.platform.LocalContext.current
    val map = remember(context) {
        Configuration.getInstance().userAgentValue = context.packageName
        MapView(context).apply { setTileSource(TileSourceFactory.MAPNIK); setMultiTouchControls(true); controller.setZoom(12.0); controller.setCenter(OsmPoint(origin.latitude,origin.longitude)) }
    }
    AndroidView(
        modifier = Modifier.fillMaxWidth().height(230.dp),
        factory = { map },
        update = { m ->
        m.overlays.removeAll { it is Marker || it is Polyline }
        val valid=routeCoordinates.orEmpty().mapNotNull { c -> if(c.size>=2&&c[0].isFinite()&&c[1].isFinite()&&c[0] in -180.0..180.0&&c[1] in -90.0..90.0) OsmPoint(c[1],c[0]) else null }
        val routePoints=if(valid.size>=2) valid else listOf(OsmPoint(origin.latitude,origin.longitude),OsmPoint(destination.latitude,destination.longitude))
        val line=Polyline(m).apply { setPoints(routePoints); outlinePaint.color=android.graphics.Color.rgb(46,139,120); outlinePaint.strokeWidth=7f }
        m.overlays.add(line)
        Marker(m).apply{position=OsmPoint(origin.latitude,origin.longitude);title="Магазин";setAnchor(Marker.ANCHOR_CENTER,Marker.ANCHOR_BOTTOM);m.overlays.add(this)}
        Marker(m).apply{position=OsmPoint(destination.latitude,destination.longitude);title="Доставка";setAnchor(Marker.ANCHOR_CENTER,Marker.ANCHOR_BOTTOM);m.overlays.add(this)}
        m.controller.setCenter(OsmPoint((origin.latitude+destination.latitude)/2,(origin.longitude+destination.longitude)/2))
        val bounds=org.osmdroid.util.BoundingBox(routePoints.maxOf{it.latitude},routePoints.maxOf{it.longitude},routePoints.minOf{it.latitude},routePoints.minOf{it.longitude})
        m.post { m.zoomToBoundingBox(bounds,true,48) };m.invalidate()
    })
    DisposableEffect(map){map.onResume();onDispose{map.onPause();map.onDetach()}}
    Text("© OpenStreetMap contributors",style=MaterialTheme.typography.labelSmall,color=MaterialTheme.colorScheme.onSurfaceVariant)
}
