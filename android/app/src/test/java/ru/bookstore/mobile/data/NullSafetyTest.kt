package ru.bookstore.mobile.data

import com.google.gson.Gson
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class NullSafetyTest {
    @Test
    fun baseUrlNormalizationAddsApiPrefixAndTrailingSlash() {
        assertEquals("https://example.org/api/v1/", ApiFactory.normalizeBaseUrl(" https://example.org "))
        assertEquals("https://example.org/api/v1/", ApiFactory.normalizeBaseUrl("https://example.org/api/v1/"))
    }

    @Test(expected = IllegalArgumentException::class)
    fun blankBaseUrlIsRejected() { ApiFactory.normalizeBaseUrl("  ") }

    @Test(expected = IllegalArgumentException::class)
    fun unsupportedSchemeIsRejected() { ApiFactory.normalizeBaseUrl("ftp://example.org") }

    @Test
    fun bookPayloadWithExplicitNullsIsNormalized() {
        val broken = Gson().fromJson("""{"id":7,"title":null,"authors":null,"categories":null,"price":0,"stock_quantity":null}""", Book::class.java)
        val safe = broken.safe()
        assertEquals("", safe.title)
        assertTrue(safe.authors.isEmpty())
        assertTrue(safe.categories.isEmpty())
    }

    @Test
    fun userNullStringsAreNormalized() {
        val broken = Gson().fromJson("""{"id":1,"email":null,"first_name":null,"last_name":null,"roles":null}""", User::class.java)
        val safe = broken.safe()
        assertEquals("", safe.email)
        assertEquals("", safe.firstName)
        assertTrue(safe.roles.isEmpty())
    }
}
