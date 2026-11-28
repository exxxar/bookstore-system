package ru.bookstore.mobile.data

import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.*

interface BookstoreApi {
    @GET("health") suspend fun health():Map<String,Any?>
    @POST("auth/login") suspend fun login(@Body body:Map<String,String>):TokenResponse
    @POST("auth/register") suspend fun register(@Body body:RegisterRequest):TokenResponse
    @PATCH("auth/me") suspend fun updateProfile(@Body body:ProfileUpdateRequest):User
    @POST("auth/change-password") suspend fun changePassword(@Body body:PasswordChangeRequest):ApiMessage
    @GET("auth/me") suspend fun me():User
    @GET("catalog/books/search") suspend fun searchBooks(@Query("q") q:String?=null, @Query("page") page:Int=1, @Query("page_size") pageSize:Int=50):BooksPage
    @GET("catalog/books/{id}") suspend fun book(@Path("id") id:Int):Book
    @GET("catalog/books/{id}/reviews") suspend fun reviews(@Path("id") id:Int, @Query("page") page:Int=1, @Query("page_size") size:Int=30):ReviewsPage
    @POST("catalog/books/{id}/reviews") suspend fun createReview(@Path("id") id:Int, @Body body:ReviewCreateRequest):Map<String,Any>
    @GET("favorites") suspend fun favorites():FavoritesResponse
    @POST("favorites/{bookId}") suspend fun addFavorite(@Path("bookId") bookId:Int):Map<String,Any>
    @DELETE("favorites/{bookId}") suspend fun removeFavorite(@Path("bookId") bookId:Int):Map<String,Any>
    @GET("orders/cart") suspend fun cart():CartResponse
    @POST("orders/cart/items") suspend fun addCart(@Body body:CartAddRequest):CartResponse
    @PATCH("orders/cart/items/{itemId}") suspend fun updateCart(@Path("itemId") itemId:Int, @Body body:CartUpdateRequest):CartResponse
    @DELETE("orders/cart/items/{itemId}") suspend fun deleteCart(@Path("itemId") itemId:Int):CartResponse
    @GET("orders/delivery/addresses") suspend fun savedAddresses():SavedAddressesResponse
    @POST("orders/delivery/addresses") suspend fun saveAddress(@Body body:SavedAddressPayload):SavedAddressDto
    @DELETE("orders/delivery/addresses/{addressId}") suspend fun deleteAddress(@Path("addressId") addressId:Int):Map<String,Any>
    @GET("orders/delivery/pickup-points") suspend fun pickupPoints():PickupPointsResponse
    @GET("orders/delivery/settings") suspend fun deliverySettings():DeliveryPublicSettings
    @POST("orders/delivery/quote") suspend fun deliveryQuote(@Body body:DeliveryQuoteRequest):DeliveryServerQuote
    @POST("orders/checkout") suspend fun checkout(@Body body:CheckoutRequest):Order
    @GET("orders") suspend fun orders(@Query("page") page:Int=1, @Query("page_size") size:Int=30):OrdersPage
    @POST("orders/{orderId}/cancel") suspend fun cancelOrder(@Path("orderId") orderId:Int):Map<String,Any>
    @GET("courier/deliveries") suspend fun courierDeliveries():CourierDeliveriesResponse
    @POST("courier/deliveries/{assignmentId}/location") suspend fun courierUpdateLocation(@Path("assignmentId") assignmentId:Int,@Body body:CourierLocationPayload):CourierLocationResponse
    @GET("orders/{orderId}/tracking") suspend fun orderTracking(@Path("orderId") orderId:Int):CustomerTracking
    @GET("notifications") suspend fun notifications(@Query("page_size") pageSize:Int=50):NotificationsResponse
    @PATCH("notifications/{notificationId}/read") suspend fun markNotificationRead(@Path("notificationId") notificationId:Int):Map<String,Any>
    @PATCH("courier/deliveries/{assignmentId}/status") suspend fun courierUpdateStatus(@Path("assignmentId") assignmentId:Int,@Body body:CourierStatusPayload):CourierAssignment
}
object ApiFactory {
    fun normalizeBaseUrl(raw:String):String {
        val value = raw.trim().trimEnd('/')
        if (value.isBlank()) throw IllegalArgumentException("Укажите адрес API")
        if (!value.startsWith("http://", true) && !value.startsWith("https://", true))
            throw IllegalArgumentException("Адрес API должен начинаться с http:// или https://")
        if (value.any { it.isWhitespace() }) throw IllegalArgumentException("Адрес API содержит пробелы")
        val uri = try { java.net.URI(value) } catch (_:Exception) { throw IllegalArgumentException("Некорректный адрес API") }
        if (uri.host.isNullOrBlank() || uri.rawQuery != null || uri.rawFragment != null)
            throw IllegalArgumentException("Укажите адрес сервера без query-параметров и фрагментов")
        val normalized = if (value.endsWith("/api/v1", true)) value else "$value/api/v1"
        return "$normalized/"
    }
    fun create(baseUrl:String, tokenProvider:()->String?):BookstoreApi {
        val client=okhttp3.OkHttpClient.Builder().addInterceptor { chain ->
            val request=chain.request().newBuilder().apply { tokenProvider()?.let { header("Authorization","Bearer $it") } }.build()
            chain.proceed(request)
        }.build()
        return Retrofit.Builder().baseUrl(normalizeBaseUrl(baseUrl))
            .client(client).addConverterFactory(GsonConverterFactory.create()).build().create(BookstoreApi::class.java)
    }
}
