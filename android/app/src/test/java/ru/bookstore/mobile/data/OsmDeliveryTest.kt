package ru.bookstore.mobile.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class OsmDeliveryTest {
    @Test fun invalidCoordinatesAreRejected() {
        assertEquals(null, GeoPoint(91.0, 0.0).safeOrNull())
        assertEquals(null, GeoPoint(0.0, 181.0).safeOrNull())
        assertEquals(null, GeoPoint(Double.NaN, 0.0).safeOrNull())
    }

    @Test fun haversineDistanceIsReasonable() {
        val km = OsmDeliveryService.haversineKm(GeoPoint(0.0, 0.0), GeoPoint(0.0, 1.0))
        assertTrue(km in 110.0..112.0)
    }

    @Test fun deliveryQuoteHonorsMinimumAndTariff() {
        val quote = OsmDeliveryService.quote(RouteResult(5000.0, 900.0, "OSRM"), 100.0, 25.0, 150.0)
        assertEquals(5.0, quote.distanceKm, 0.001)
        assertEquals(225.0, quote.fee, 0.001)
        val minimumQuote = OsmDeliveryService.quote(RouteResult(1000.0, 100.0, "OSRM"), 10.0, 1.0, 100.0)
        assertEquals(100.0, minimumQuote.fee, 0.001)
    }

    @Test fun fallbackRouteIsMarkedApproximate() {
        val quote = OsmDeliveryService.quote(RouteResult(1250.0, 0.0, "straight-line-fallback"), 100.0, 20.0, 100.0)
        assertEquals("straight-line-fallback", quote.routeSource)
        assertTrue(quote.message?.contains("прямой") == true)
    }
}
