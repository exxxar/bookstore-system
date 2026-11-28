package ru.bookstore.mobile.data

import com.google.gson.annotations.SerializedName

data class Author(val id:Int, @SerializedName("full_name") val fullName:String, val biography:String?=null)
data class Category(val id:Int, val name:String, val slug:String, val description:String?=null)
data class Book(val id:Int, val isbn:String?=null, val title:String, val subtitle:String?=null, val description:String?=null,
    @SerializedName("publication_year") val year:Int?=null, val pages:Int?=null, val language:String="Русский",
    @SerializedName("cover_url") val coverUrl:String?=null, val price:Double, @SerializedName("stock_quantity") val stock:Int=0,
    @SerializedName("is_active") val active:Boolean=true, val authors:List<Author> = emptyList(), val categories:List<Category> = emptyList())
data class User(val id:Int, val email:String, @SerializedName("first_name") val firstName:String="", @SerializedName("last_name") val lastName:String="", val phone:String?=null, val roles:List<String> = emptyList())
data class TokenResponse(@SerializedName("access_token") val token:String, @SerializedName("expires_in") val expiresIn:Int, val user:User)
data class BooksPage(val items:List<Book>, val total:Int, val page:Int, @SerializedName("page_size") val pageSize:Int, val pages:Int)
data class FavoriteItem(val id:Int, val book:Book)
data class FavoritesResponse(val items:List<FavoriteItem>, val total:Int)
data class CartLine(val id:Int, @SerializedName("book_id") val bookId:Int, val quantity:Int, val book:Book, @SerializedName("line_total") val lineTotal:Double)
data class CartResponse(val items:List<CartLine>, @SerializedName("item_count") val itemCount:Int, val subtotal:Double)
data class CartAddRequest(@SerializedName("book_id") val bookId:Int, val quantity:Int=1)
data class CartUpdateRequest(val quantity:Int)
data class OrderItem(@SerializedName("title_snapshot") val title:String, val quantity:Int, @SerializedName("line_total") val lineTotal:Double)
data class Order(val id:Int, @SerializedName("order_number") val number:String, val status:String, val total:Double, @SerializedName("delivery_fee") val deliveryFee:Double=0.0, @SerializedName("delivery_distance_km") val deliveryDistanceKm:Double?=null, val items:List<OrderItem> = emptyList(), @SerializedName("created_at") val createdAt:String="", @SerializedName("delivery_method") val deliveryMethod:String="courier", @SerializedName("pickup_point_id") val pickupPointId:Int?=null, @SerializedName("delivery_confirmation_code") val deliveryConfirmationCode:String?=null)
data class OrdersPage(val items:List<Order>, val total:Int)
data class CheckoutRequest(@SerializedName("customer_name") val name:String, val phone:String, val email:String, @SerializedName("delivery_address") val address:String, val comment:String?=null, @SerializedName("payment_method") val paymentMethod:String="upon_receipt", @SerializedName("promo_code") val promoCode:String?=null, @SerializedName("delivery_method") val deliveryMethod:String="courier", @SerializedName("pickup_point_id") val pickupPointId:Int?=null, @SerializedName("delivery_fee") val deliveryFee:Double=0.0, @SerializedName("delivery_distance_km") val deliveryDistanceKm:Double?=null, @SerializedName("delivery_latitude") val deliveryLatitude:Double?=null, @SerializedName("delivery_longitude") val deliveryLongitude:Double?=null)
data class ApiMessage(val message:String?=null, val status:String?=null)


data class RegisterRequest(val email:String, val password:String, @SerializedName("first_name") val firstName:String, @SerializedName("last_name") val lastName:String)
data class ProfileUpdateRequest(@SerializedName("first_name") val firstName:String, @SerializedName("last_name") val lastName:String, val phone:String?)
data class PasswordChangeRequest(@SerializedName("current_password") val currentPassword:String, @SerializedName("new_password") val newPassword:String)
data class ReviewAuthor(@SerializedName("first_name") val firstName:String="", @SerializedName("last_name") val lastName:String="")
data class Review(val id:Int, @SerializedName("book_id") val bookId:Int, val rating:Int, val title:String?=null, val body:String, val status:String="approved", @SerializedName("verified_purchase") val verifiedPurchase:Boolean=false, val author:ReviewAuthor?=null, @SerializedName("created_at") val createdAt:String="")
data class ReviewsPage(val items:List<Review>, val total:Int, @SerializedName("average_rating") val averageRating:Double?=null, @SerializedName("rating_count") val ratingCount:Int=0)
data class ReviewCreateRequest(val rating:Int, val title:String?=null, val body:String)

/** Defensive normalization for payloads where the server or Gson may supply explicit nulls. */
fun Author.safe(): Author = copy(fullName = fullName.orEmpty(), biography = biography?.takeIf { it.isNotBlank() })
fun Category.safe(): Category = copy(name = name.orEmpty(), slug = slug.orEmpty(), description = description?.takeIf { it.isNotBlank() })
fun Book.safe(): Book = copy(
    title = title.orEmpty(), subtitle = subtitle?.takeIf { it.isNotBlank() }, description = description?.takeIf { it.isNotBlank() },
    language = language?.takeIf { it.isNotBlank() } ?: "Русский", coverUrl = coverUrl?.takeIf { it.isNotBlank() },
    authors = authors.orEmpty().map { it.safe() }, categories = categories.orEmpty().map { it.safe() }
)
fun User.safe(): User = copy(email = email.orEmpty(), firstName = firstName.orEmpty(), lastName = lastName.orEmpty(), phone = phone?.takeIf { it.isNotBlank() }, roles = roles.orEmpty())
fun Order.safe(): Order = copy(number = number.orEmpty(), status = status.orEmpty().ifBlank { "unknown" }, deliveryMethod = deliveryMethod.orEmpty().ifBlank { "courier" }, items = items.orEmpty().filterNotNull().map { it.copy(title = it.title.orEmpty()) })
fun ReviewAuthor.safe(): ReviewAuthor = copy(firstName = firstName.orEmpty(), lastName = lastName.orEmpty())
fun Review.safe(): Review = copy(rating = rating.coerceIn(1, 5), title = title?.takeIf { it.isNotBlank() }, body = body.orEmpty(), author = author?.safe(), createdAt = createdAt.orEmpty())
fun ReviewsPage.safe(): ReviewsPage = copy(items = items.orEmpty().filterNotNull().map { it.safe() }, total = total.coerceAtLeast(0), ratingCount = ratingCount.coerceAtLeast(0))
fun CartLine.safe(): CartLine = copy(quantity = quantity.coerceAtLeast(0), book = book.safe())
fun CartResponse.safe(): CartResponse = copy(items = items.orEmpty().filterNotNull().filter { it.book != null }.map { it.safe() }, itemCount = itemCount.coerceAtLeast(0), subtotal = subtotal.coerceAtLeast(0.0))
fun FavoritesResponse.safe(): FavoritesResponse = copy(items = items.orEmpty().filterNotNull().filter { it.book != null }.map { it.copy(book = it.book.safe()) }, total = total.coerceAtLeast(0))
fun <T> List<T>?.safeList(): List<T> = this.orEmpty()

data class DeliveryQuoteRequest(val latitude:Double, val longitude:Double, val subtotal:Double)
data class DeliveryRouteGeometry(val type:String?="LineString", val coordinates:List<List<Double>>?=emptyList())
data class DeliveryServerQuote(val available:Boolean?=false, val fee:Double?=0.0, @SerializedName("distance_km") val distanceKm:Double?=0.0, @SerializedName("direct_distance_km") val directDistanceKm:Double?=null, @SerializedName("duration_minutes") val durationMinutes:Int?=null, @SerializedName("free_delivery") val freeDelivery:Boolean?=false, @SerializedName("free_delivery_threshold") val freeDeliveryThreshold:Double?=0.0, @SerializedName("route_source") val routeSource:String?="estimate", @SerializedName("route_geometry") val routeGeometry:DeliveryRouteGeometry?=null, @SerializedName("zone_name") val zoneName:String?=null, val message:String?=null, val origin:DeliveryCoordinates?=null)
data class DeliveryPublicSettings(val enabled:Boolean=true, @SerializedName("origin_latitude") val originLatitude:Double?=null, @SerializedName("origin_longitude") val originLongitude:Double?=null, @SerializedName("max_radius_km") val maxRadiusKm:Double=0.0, @SerializedName("free_delivery_over") val freeDeliveryOver:Double=0.0, val configured:Boolean=false, val zones:List<DeliveryZoneDto> = emptyList())
data class DeliveryCoordinates(val latitude:Double, val longitude:Double)

data class SavedAddressDto(val id:Int, val label:String="Адрес", val address:String, val latitude:Double?=null, val longitude:Double?=null, val comment:String?=null)
data class SavedAddressPayload(val label:String="Адрес", val address:String, val latitude:Double?=null, val longitude:Double?=null, val comment:String?=null)
data class SavedAddressesResponse(val items:List<SavedAddressDto> = emptyList(), val total:Int=0)
data class PickupPointDto(val id:Int, val name:String, val address:String, val latitude:Double, val longitude:Double, @SerializedName("opening_hours") val openingHours:String?=null, val phone:String?=null, val comment:String?=null)
data class PickupPointsResponse(val items:List<PickupPointDto> = emptyList(), val total:Int=0)
data class DeliveryZoneDto(val id:String, val name:String, val enabled:Boolean=true, val polygon:List<List<Double>> = emptyList())

data class CourierAssignment(
    @SerializedName("assignment_id") val assignmentId:Int,
    @SerializedName("order_id") val orderId:Int,
    @SerializedName("order_number") val orderNumber:String,
    @SerializedName("assignment_status") val assignmentStatus:String,
    @SerializedName("route_sequence") val routeSequence:Int?=null,
    @SerializedName("route_batch_id") val routeBatchId:String?=null,
    @SerializedName("customer_name") val customerName:String,
    @SerializedName("customer_phone") val customerPhone:String,
    @SerializedName("delivery_address") val deliveryAddress:String,
    val total:Double,
    @SerializedName("distance_km") val distanceKm:Double?=null,
    @SerializedName("duration_minutes") val durationMinutes:Int?=null,
    val latitude:Double?=null,
    val longitude:Double?=null,
    val items:List<CourierItem> = emptyList()
)
data class CourierItem(val title:String, val quantity:Int)
data class CourierDeliveriesResponse(val items:List<CourierAssignment> = emptyList(), val total:Int=0)
data class CourierStatusPayload(val status:String, @SerializedName("confirmation_code") val confirmationCode:String?=null, val note:String?=null, val latitude:Double?=null, val longitude:Double?=null)

data class CourierLocationPayload(val latitude:Double,val longitude:Double,val accuracy_m:Float?=null,val heading:Float?=null,val speed_mps:Float?=null)
data class CourierLocationResponse(val ok:Boolean=true,val recorded_at:String?=null,val latitude:Double?=null,val longitude:Double?=null)

data class TrackingLocation(val latitude:Double,val longitude:Double,val accuracy_m:Double?=null,val heading:Double?=null,val speed_mps:Double?=null,@SerializedName("recorded_at") val recordedAt:String?=null)
data class TrackingDestination(val latitude:Double?=null,val longitude:Double?=null,val address:String?=null)
data class TrackingEvent(val type:String,val note:String?=null,val at:String?=null)
data class CustomerTracking(@SerializedName("tracking_available") val trackingAvailable:Boolean=false,val status:String?=null,@SerializedName("assignment_id") val assignmentId:Int?=null,@SerializedName("courier_name") val courierName:String?=null,val location:TrackingLocation?=null,val destination:TrackingDestination?=null,@SerializedName("eta_minutes") val etaMinutes:Int?=null,val events:List<TrackingEvent> = emptyList())


data class UserNotificationDto(val id:Int,val kind:String,val title:String,val message:String,@SerializedName("assignment_id") val assignmentId:Int?=null,@SerializedName("read_at") val readAt:String?=null,@SerializedName("created_at") val createdAt:String?=null)
data class NotificationsResponse(val items:List<UserNotificationDto> = emptyList(),val total:Int=0,val unread:Int=0)
