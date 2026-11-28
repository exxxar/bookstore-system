package ru.bookstore.mobile

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items as gridItems
import androidx.compose.foundation.verticalScroll
import androidx.compose.ui.window.Dialog
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import coil.compose.AsyncImage
import coil.request.ImageRequest
import androidx.compose.ui.platform.LocalContext
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.google.gson.Gson
import com.google.gson.reflect.TypeToken
import kotlinx.coroutines.launch
import kotlinx.coroutines.delay
import ru.bookstore.mobile.data.*
import ru.bookstore.mobile.ui.OsmMapPicker
import ru.bookstore.mobile.ui.OsmRoutePreview
import ru.bookstore.mobile.ui.CustomerTrackingDialog

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { BookstoreApp(Store(this), this) }
    }
}

private enum class Page { HOME, FAVORITES, CART, CHECKOUT, ORDER_SUCCESS, ORDERS, COURIER, NOTIFICATIONS, PROFILE, SETTINGS, DEBUG }
private data class DemoCart(val bookId: Int, val quantity: Int)
private val ink = Color(0xFF15263D)
private val accent = Color(0xFF2E8B78)
private val canvas = Color(0xFFF4F6F8)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BookstoreApp(store: Store, activity: MainActivity) {
    val scope = rememberCoroutineScope()
    var demo by remember { mutableStateOf(store.demo) }
    var online by remember { mutableStateOf(store.token != null && !store.demo) }
    var page by remember { mutableStateOf(Page.HOME) }
    var books by remember { mutableStateOf(emptyList<Book>()) }
    var favorites by remember { mutableStateOf(setOf<Int>()) }
    var cart by remember { mutableStateOf(emptyMap<Int, Int>()) }
    var orders by remember { mutableStateOf(emptyList<Order>()) }
    var courierDeliveries by remember { mutableStateOf(emptyList<CourierAssignment>()) }
    var trackingOrder by remember { mutableStateOf<Order?>(null) }
    var selectedBook by remember { mutableStateOf<Book?>(null) }
    var query by remember { mutableStateOf("") }
    var selectedCategory by remember { mutableStateOf("Все") }
    var sortMode by remember { mutableStateOf("Рекомендуемые") }
    var apiUrl by remember { mutableStateOf(store.apiUrl.ifBlank { BuildConfig.DEFAULT_API_URL }) }
    var email by remember { mutableStateOf("reader@bookstore.local") }
    var password by remember { mutableStateOf("Reader123!") }
    var customerName by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var address by remember { mutableStateOf("") }
    var promoCode by remember { mutableStateOf("") }
    var user by remember { mutableStateOf<User?>(null) }
    var savedAddresses by remember { mutableStateOf(parseSavedAddresses(store.savedAddresses)) }
    var notifications by remember { mutableStateOf(emptyList<UserNotificationDto>()) }
    var unreadNotifications by remember { mutableIntStateOf(0) }
    var savedAddressItems by remember { mutableStateOf(emptyList<SavedAddressDto>()) }
    var bookReviews by remember { mutableStateOf<ReviewsPage?>(null) }
    var deliveryType by remember { mutableStateOf("courier") }
    var pickupPoint by remember { mutableStateOf("") }
    var pickupPointId by remember { mutableStateOf<Int?>(null) }
    var pickupLocation by remember { mutableStateOf<GeoPoint?>(null) }
    var pickupPoints by remember { mutableStateOf(emptyList<PickupPointDto>()) }
    var deliveryZones by remember { mutableStateOf(emptyList<DeliveryZoneDto>()) }
    var deliveryPoint by remember { mutableStateOf(store.deliveryLat?.let { lat -> store.deliveryLon?.let { GeoPoint(lat, it) } }?.safeOrNull()) }
    var storeOriginPoint by remember { mutableStateOf(store.storeLat?.let { lat -> store.storeLon?.let { GeoPoint(lat, it) } }?.safeOrNull()) }
    var deliveryQuote by remember { mutableStateOf<DeliveryQuote?>(null) }
    var showMapPicker by remember { mutableStateOf(false) }
    var mapTarget by remember { mutableStateOf("delivery") }
    var storeOriginAddress by remember { mutableStateOf(store.getStoreOriginAddress()) }
    var deliveryBaseFeeText by remember { mutableStateOf(store.deliveryBaseFee.toString()) }
    var deliveryPerKmText by remember { mutableStateOf(store.deliveryPerKm.toString()) }
    var deliveryMinFeeText by remember { mutableStateOf(store.deliveryMinFee.toString()) }
    var paymentMethod by remember { mutableStateOf("upon_receipt") }
    var checkoutComment by remember { mutableStateOf("") }
    var completedOrder by remember { mutableStateOf<Order?>(null) }
    var message by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var api by remember { mutableStateOf<BookstoreApi?>(null) }

    fun demoCart(): Map<Int, Int> = try {
        Gson().fromJson<List<DemoCart>?>(store.cart, object : TypeToken<List<DemoCart>>() {}.type).orEmpty().filterNotNull()
            .filter { it.bookId > 0 && it.quantity > 0 }.associate { it.bookId to it.quantity }
    } catch (_: Exception) { emptyMap() }

    fun saveCart(value: Map<Int, Int>) {
        store.cart = Gson().toJson(value.map { DemoCart(it.key, it.value) })
    }

    fun saveFavorites(value: Set<Int>) { store.favorites = Gson().toJson(value.toList()) }
    fun requireApi(): BookstoreApi = api ?: throw IllegalStateException("API не подключен. Проверьте адрес сервера и повторите подключение.")
    fun errorText(error: Throwable, fallback: String): String = error.message?.trim()?.takeIf { it.isNotEmpty() } ?: fallback
    fun connect() {
        val normalized = ApiFactory.normalizeBaseUrl(apiUrl)
        apiUrl = normalized
        api = ApiFactory.create(normalized) { store.token?.takeIf { it.isNotBlank() } }
    }

    fun loadData() {
        scope.launch {
            busy = true
            try {
                if (demo) {
                    books = store.loadDemoBooks(activity).map { it.safe() }
                    favorites = try { Gson().fromJson<List<Int>?>(store.favorites, object : TypeToken<List<Int>>() {}.type).orEmpty().filterNotNull().toSet() } catch (_: Exception) { emptySet() }
                    orders = try { Gson().fromJson<List<Order>?>(store.demoOrders, object : TypeToken<List<Order>>() {}.type).orEmpty().filterNotNull().map { it.safe() } } catch (_: Exception) { emptyList() }
                    cart = demoCart()
                    user = User(0, "demo@bookstore.local", "Демо", "Пользователь")
                    store.log("Demo data loaded (${books.size} books)")
                } else {
                    connect()
                    books = requireApi().searchBooks(query.ifBlank { null }).items.orEmpty().filterNotNull().map { it.safe() }
                    user = requireApi().me()?.safe() ?: throw IllegalStateException("Сервер не вернул данные пользователя")
                    courierDeliveries = if (user?.roles.orEmpty().contains("courier")) try { requireApi().courierDeliveries().items.orEmpty().filterNotNull() } catch (_:Exception) { emptyList() } else emptyList()
                    try { val n=requireApi().notifications(); notifications=n.items.orEmpty(); unreadNotifications=n.unread } catch (_:Exception) { notifications=emptyList(); unreadNotifications=0 }
                    favorites = requireApi().favorites().safe().items.map { it.book.id }.toSet()
                    cart = requireApi().cart().safe().items.filter { it.bookId > 0 && it.quantity > 0 }.associate { it.bookId to it.quantity }
                    orders = requireApi().orders().items.orEmpty().filterNotNull().map { it.safe() }
                    pickupPoints = try { requireApi().pickupPoints().items.orEmpty().filterNotNull() } catch (_: Exception) { emptyList() }
                    deliveryZones = try { requireApi().deliverySettings().zones.orEmpty().filterNotNull().filter { it.enabled } } catch (_: Exception) { emptyList() }
                    savedAddressItems = try { requireApi().savedAddresses().items.orEmpty().filterNotNull() } catch (_: Exception) { emptyList() }; savedAddresses = savedAddressItems.map { it.address.trim() }.filter { it.isNotBlank() }.distinct()
                    store.log("Online sync successful")
                }
                message = ""
            } catch (e: Exception) {
                message = "Ошибка загрузки: ${e.message?.takeIf { it.isNotBlank() } ?: e.javaClass.simpleName}"
                store.log(message)
            } finally { busy = false }
        }
    }

    LaunchedEffect(Unit) { if (online || demo) loadData() }
    LaunchedEffect(online, demo, page) { if(online && !demo) { while(true) { delay(60_000); try { val n=requireApi().notifications(); notifications=n.items.orEmpty(); unreadNotifications=n.unread } catch(_:Exception){} } } }

    MaterialTheme(colorScheme = lightColorScheme(primary = ink, secondary = accent, background = canvas, surface = Color.White)) {
        if (!demo && !online) {
            ModeChooser(
                apiUrl = apiUrl, onApiUrl = { apiUrl = it }, email = email, onEmail = { email = it },
                password = password, onPassword = { password = it }, busy = busy, message = message,
                onDemo = { demo = true; online = true; store.demo = true; loadData() },
                onRegister = { first, last ->
                    scope.launch {
                        busy = true
                        try {
                            store.apiUrl = apiUrl; store.demo = false; connect()
                            if (email.trim().isBlank() || !email.contains("@") || password.length < 8 || first.trim().isBlank() || last.trim().isBlank()) throw IllegalArgumentException("Заполните имя, фамилию, корректный email и пароль не короче 8 символов")
                            val result = requireApi().register(RegisterRequest(email.trim(), password, first.trim(), last.trim()))
                            store.token = result.token?.takeIf { it.isNotBlank() } ?: throw IllegalStateException("Сервер не вернул токен авторизации"); user = result.user?.safe() ?: throw IllegalStateException("Сервер не вернул пользователя"); demo = false; online = true
                            customerName = "${first} ${last}".trim(); loadData()
                        } catch (e: Exception) { message = "Регистрация не выполнена: ${errorText(e, e.javaClass.simpleName)}"; store.log(message) }
                        finally { busy = false }
                    }
                },
                onLogin = {
                    scope.launch {
                        busy = true
                        try {
                            store.apiUrl = apiUrl
                            store.demo = false
                            connect()
                            if (email.trim().isBlank() || !email.contains("@") || password.isBlank()) throw IllegalArgumentException("Введите корректный email и пароль")
                            val result = requireApi().login(mapOf("email" to email.trim(), "password" to password))
                            store.token = result.token?.takeIf { it.isNotBlank() } ?: throw IllegalStateException("Сервер не вернул токен авторизации")
                            user = result.user?.safe() ?: throw IllegalStateException("Сервер не вернул пользователя")
                            demo = false
                            online = true
                            loadData()
                        } catch (e: Exception) {
                            message = "Вход не выполнен: ${errorText(e, e.javaClass.simpleName)}"
                            store.log(message)
                        } finally { busy = false }
                    }
                }
            )
        } else {
            Scaffold(
                topBar = {
                    TopAppBar(
                        title = { Column {
                            Text("BOOKSTORE", fontWeight = FontWeight.Black)
                            Text(if (demo) "ДЕМО • локальные данные" else "Онлайн", fontSize = 11.sp, color = accent)
                        } },
                        actions = { if(!demo && online) { IconButton(onClick = { page = Page.NOTIFICATIONS; scope.launch { try { val n=requireApi().notifications(); notifications=n.items.orEmpty(); unreadNotifications=n.unread } catch(e:Exception) { message=errorText(e,"Не удалось загрузить уведомления") } } }) { BadgedBox(badge={ if(unreadNotifications>0) Badge { Text(unreadNotifications.coerceAtMost(99).toString()) } }) { Icon(Icons.Default.Notifications, "Уведомления") } } }; IconButton(onClick = { page = Page.SETTINGS }) { Icon(Icons.Default.Settings, "Настройки") } }
                    )
                },
                bottomBar = {
                    NavigationBar {
                        (listOf(Page.HOME, Page.FAVORITES, Page.CART, Page.ORDERS) + (if (user?.roles.orEmpty().contains("courier") && !demo) listOf(Page.COURIER) else emptyList()) + listOf(Page.PROFILE)).forEach { p ->
                            NavigationBarItem(
                                selected = page == p,
                                onClick = { page = p },
                                icon = {
                                    Icon(when (p) {
                                        Page.HOME -> Icons.Default.Home
                                        Page.FAVORITES -> Icons.Default.Favorite
                                        Page.CART -> Icons.Default.ShoppingCart
                                        Page.ORDERS -> Icons.Default.ReceiptLong
                                        Page.COURIER -> Icons.Default.LocalShipping
                                        else -> Icons.Default.Person
                                    }, null)
                                },
                                label = { Text(when (p) {
                                    Page.HOME -> "Каталог"
                                    Page.FAVORITES -> "Избранное"
                                    Page.CART -> "Корзина"
                                    Page.ORDERS -> "Заказы"
                                    Page.COURIER -> "Доставка"
                                    else -> "Профиль"
                                }) }
                            )
                        }
                    }
                }
            ) { padding ->
                Column(Modifier.fillMaxSize().background(canvas).padding(padding)) {
                    when (page) {
                        Page.HOME -> CatalogScreen(
                            books = books, query = query, onQuery = { query = it }, selectedCategory = selectedCategory, onCategory = { selectedCategory = it }, sortMode = sortMode, onSort = { sortMode = it }, busy = busy,
                            onRefresh = { loadData() }, favorites = favorites,
                            onOpen = { selectedBook = it },
                            onFavorite = { book ->
                                scope.launch {
                                    try {
                                        if (demo) {
                                            favorites = if (book.id in favorites) favorites - book.id else favorites + book.id
                                            saveFavorites(favorites)
                                        } else {
                                            if (book.id in favorites) requireApi().removeFavorite(book.id) else requireApi().addFavorite(book.id)
                                            favorites = requireApi().favorites().safe().items.map { it.book.id }.toSet()
                                        }
                                    } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка избранного" }
                                }
                            },
                            onAdd = { book ->
                                scope.launch {
                                    try {
                                        if (demo) {
                                            cart = cart + (book.id to ((cart[book.id] ?: 0) + 1)); saveCart(cart)
                                        } else {
                                            cart = requireApi().addCart(CartAddRequest(book.id)).safe().items.associate { it.bookId to it.quantity }
                                        }
                                        message = "Добавлено в корзину"
                                    } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка корзины" }
                                }
                            }
                        )
                        Page.FAVORITES -> FavoritesScreen(
                            books = books.filter { it.id in favorites }, onOpen = { selectedBook = it },
                            onRemove = { book ->
                                scope.launch {
                                    try { if (!demo) requireApi().removeFavorite(book.id) } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка" }
                                    favorites = favorites - book.id; saveFavorites(favorites)
                                }
                            },
                            onAdd = { book -> scope.launch {
                                try {
                                    if (demo) { cart = cart + (book.id to ((cart[book.id] ?: 0) + 1)); saveCart(cart) }
                                    else cart = requireApi().addCart(CartAddRequest(book.id)).safe().items.associate { it.bookId to it.quantity }
                                } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка" }
                            } }
                        )
                        Page.CART -> CartScreen(
                            books = books.filter { it.id in cart }, cart = cart, demo = demo,
                            onQuantity = { id, quantity ->
                                scope.launch {
                                    if (demo) { cart = if (quantity <= 0) cart - id else cart + (id to quantity); saveCart(cart) }
                                    else try {
                                        val item = requireApi().cart().safe().items.firstOrNull { it.bookId == id }
                                        if (item != null) {
                                            if (quantity <= 0) requireApi().deleteCart(item.id) else requireApi().updateCart(item.id, CartUpdateRequest(quantity))
                                            cart = requireApi().cart().safe().items.filter { it.bookId > 0 && it.quantity > 0 }.associate { it.bookId to it.quantity }
                                        }
                                    } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка корзины" }
                                }
                            },
                            onCheckout = { code ->
                                promoCode = code
                                page = Page.CHECKOUT
                            }
                        )
                        Page.CHECKOUT -> CheckoutScreen(
                            books = books.filter { it.id in cart }, cart = cart, customerName = customerName, onName = { customerName = it },
                            phone = phone, onPhone = { phone = it }, email = user?.email?.takeIf { it.isNotBlank() } ?: email,
                            address = address, onAddress = { address = it; deliveryPoint = null; deliveryQuote = null }, savedAddresses = savedAddresses, savedAddressItems = savedAddressItems, onSelectSavedAddress = { item -> address = item.address; deliveryPoint = if (item.latitude != null && item.longitude != null) GeoPoint(item.latitude, item.longitude).safeOrNull() else null; deliveryQuote = null },
                            deliveryType = deliveryType, onDeliveryType = { deliveryType = it }, pickupPoint = pickupPoint, onPickupPoint = { pickupPoint = it; pickupPointId = null; pickupLocation = null }, pickupPointId = pickupPointId, onSelectPickup = { point -> pickupPoint = "${point.name} — ${point.address}"; pickupPointId = point.id; pickupLocation = GeoPoint(point.latitude, point.longitude).safeOrNull() }, pickupLocation = pickupLocation, pickupPoints = pickupPoints, deliveryPoint = deliveryPoint, deliveryQuote = deliveryQuote, routeOrigin = storeOriginPoint, onMap = { showMapPicker = true; mapTarget = "delivery" }, onPickupMap = { showMapPicker = true; mapTarget = "pickup" }, onCalculateDelivery = {
                                scope.launch {
                                    var origin = storeOriginPoint
                                    var destination = deliveryPoint
                                    if (storeOriginAddress.trim().length < 3 && origin == null) { message = "Задайте адрес или координаты магазина в Настройках"; return@launch }
                                    if (address.trim().length < 3 && destination == null) { message = "Укажите адрес или выберите точку на карте"; return@launch }
                                    busy = true
                                    try {
                                        if (destination == null) { val result = OsmDeliveryService.geocode(address) ?: throw IllegalStateException("Адрес доставки не найден"); destination = result.point; deliveryPoint = destination; if (address.length < 5) address = result.displayName }
                                        if (demo) {
                                            if (origin == null) { origin = OsmDeliveryService.geocode(storeOriginAddress)?.point ?: throw IllegalStateException("Задайте адрес магазина в Демо-настройках"); storeOriginPoint = origin; store.storeLat = origin.latitude; store.storeLon = origin.longitude }
                                            val localRoute = OsmDeliveryService.route(origin!!, destination!!)
                                            deliveryQuote = OsmDeliveryService.quote(localRoute, store.deliveryBaseFee, store.deliveryPerKm, store.deliveryMinFee)
                                            message = "Демо-расчёт: ${deliveryQuote?.fee} ₽, ${deliveryQuote?.distanceKm?.let { String.format(java.util.Locale.getDefault(), "%.1f", it) }} км"
                                        } else {
                                            val deliveryApi = requireApi()
                                            val serverSettings = deliveryApi.deliverySettings()
                                            if (!serverSettings.configured || serverSettings.originLatitude == null || serverSettings.originLongitude == null) throw IllegalStateException("Администратор должен задать координаты магазина в настройках доставки")
                                            origin = GeoPoint(serverSettings.originLatitude, serverSettings.originLongitude).safeOrNull() ?: throw IllegalStateException("Сервер вернул некорректные координаты магазина")
                                            storeOriginPoint = origin; store.storeLat = origin.latitude; store.storeLon = origin.longitude
                                            val subtotal = books.filter { it.id in cart }.sumOf { it.price * (cart[it.id] ?: 0) }
                                            val quote = deliveryApi.deliveryQuote(DeliveryQuoteRequest(destination!!.latitude, destination!!.longitude, subtotal))
                                            if (quote.available != true) throw IllegalStateException(quote.message ?: "Доставка недоступна по этому адресу")
                                            deliveryQuote = DeliveryQuote(quote.distanceKm ?: 0.0, quote.fee ?: 0.0, quote.routeSource ?: "estimate", quote.message, quote.durationMinutes, quote.zoneName, quote.routeGeometry?.coordinates)
                                            message = "Стоимость доставки рассчитана сервером: ${deliveryQuote?.fee} ₽, ${deliveryQuote?.distanceKm?.let { String.format(java.util.Locale.getDefault(), "%.1f", it) }} км"
                                        }
                                        store.log("Delivery quote ${deliveryQuote?.distanceKm} km / ${deliveryQuote?.fee} (${deliveryQuote?.routeSource})")
                                    } catch(e: Exception) { message = "Расчёт доставки не выполнен: ${e.message?.take(120)}" } finally { busy = false }
                                }
                            },
                            paymentMethod = paymentMethod, onPaymentMethod = { paymentMethod = it }, comment = checkoutComment, onComment = { checkoutComment = it }, promoCode = promoCode,
                            onSaveAddress = { value ->
                                savedAddresses = (savedAddresses.orEmpty() + value.trim().takeIf { it.isNotBlank() }).filterNotNull().distinct(); store.savedAddresses = Gson().toJson(savedAddresses)
                                if (!demo) scope.launch { try { val item=requireApi().saveAddress(SavedAddressPayload(label="Адрес", address=value.trim(), latitude=deliveryPoint?.latitude, longitude=deliveryPoint?.longitude)); savedAddressItems=savedAddressItems+item; message="Адрес сохранён в аккаунте" } catch(e:Exception) { message="Адрес сохранён локально, синхронизация не выполнена: ${e.message?.take(100)}" } }
                            },
                            onSubmit = {
                                scope.launch {
                                    if (busy) return@launch
                                    if (customerName.trim().length < 2 || phone.trim().length < 5 || cart.isEmpty()) { message = "Проверьте ФИО, телефон и корзину"; return@launch }
                                    if (deliveryType == "courier" && address.trim().length < 5) { message = "Укажите адрес доставки"; return@launch }
                                    if (deliveryType == "courier" && (deliveryPoint == null || deliveryQuote == null)) { message = "Выберите точку на карте и рассчитайте доставку"; return@launch }
                                    if (deliveryType == "pickup" && pickupPointId == null && pickupPoint.trim().length < 5) { message = "Выберите пункт выдачи или укажите адрес вручную"; return@launch }
                                    busy = true
                                    try {
                                        val deliveryLabel = if (deliveryType == "courier") "Курьерская доставка" else "Самовывоз"
                                        val fullAddress = if (deliveryType == "courier") address.trim() else "Самовывоз: ${pickupPoint.ifBlank { "Пункт выдачи не выбран" }}"
                                        val quoteComment = if (deliveryType == "courier") deliveryQuote?.let { "Расстояние: ${String.format(java.util.Locale.getDefault(), "%.2f", it.distanceKm)} км; доставка: ${it.fee} ₽" } else null
                                        val fullComment = listOf("Способ доставки: $deliveryLabel", quoteComment, checkoutComment.trim().takeIf { it.isNotBlank() }).filterNotNull().joinToString(". ")
                                        val order = if (demo) {
                                            val total = books.filter { it.id in cart }.sumOf { it.price * (cart[it.id] ?: 0) }
                                            val demoOrder = Order(orders.size + 1, "DEMO-${orders.size + 1}", "new", total + (if (deliveryType == "courier") deliveryQuote?.fee ?: 0.0 else 0.0), deliveryFee = if (deliveryType == "courier") deliveryQuote?.fee ?: 0.0 else 0.0, deliveryDistanceKm = if (deliveryType == "courier") deliveryQuote?.distanceKm else null,
                                                items = books.filter { it.id in cart }.map { OrderItem(it.title, cart[it.id] ?: 0, it.price * (cart[it.id] ?: 0)) }, deliveryMethod = deliveryType)
                                            orders = orders + demoOrder; store.demoOrders = Gson().toJson(orders); demoOrder
                                        } else {
                                            requireApi().checkout(CheckoutRequest(customerName.trim(), phone.trim(), user?.email?.takeIf { it.isNotBlank() } ?: email.trim(), fullAddress,
                                                comment = fullComment, paymentMethod = paymentMethod, promoCode = promoCode.ifBlank { null }, deliveryMethod = deliveryType, pickupPointId = if (deliveryType == "pickup") pickupPointId else null, deliveryFee = if (deliveryType == "courier") deliveryQuote?.fee ?: 0.0 else 0.0, deliveryDistanceKm = if (deliveryType == "courier") deliveryQuote?.distanceKm else null, deliveryLatitude = if (deliveryType == "courier") deliveryPoint?.latitude else null, deliveryLongitude = if (deliveryType == "courier") deliveryPoint?.longitude else null))
                                        }
                                        val safeOrder = order?.safe() ?: throw IllegalStateException("Сервер не вернул созданный заказ")
                                        completedOrder = safeOrder
                                        if (!demo) orders = requireApi().orders().items.orEmpty().filterNotNull().map { it.safe() }
                                        cart = emptyMap(); saveCart(cart); page = Page.ORDER_SUCCESS
                                        message = "Заказ ${safeOrder.number} оформлен"
                                    } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка оформления заказа" }
                                    finally { busy = false }
                                }
                            }, onBack = { page = Page.CART }
                        )
                        Page.ORDER_SUCCESS -> OrderSuccessScreen(order = completedOrder, onOrders = { page = Page.ORDERS }, onCatalog = { page = Page.HOME })
                        Page.NOTIFICATIONS -> NotificationsScreen(
                            items = notifications,
                            onRefresh = {
                                scope.launch {
                                    try {
                                        val result = requireApi().notifications()
                                        notifications = result.items.orEmpty()
                                        unreadNotifications = result.unread
                                    } catch (e: Exception) { message = errorText(e, "Не удалось обновить уведомления") }
                                }
                            },
                            onRead = { id ->
                                scope.launch {
                                    try {
                                        requireApi().markNotificationRead(id)
                                        val result = requireApi().notifications()
                                        notifications = result.items.orEmpty()
                                        unreadNotifications = result.unread
                                    } catch (e: Exception) { message = errorText(e, "Не удалось отметить уведомление") }
                                }
                            }
                        )
                        Page.COURIER -> CourierScreen(deliveries=courierDeliveries, trackingApiUrl=apiUrl, trackingToken=store.token.orEmpty(), onSendLocation={assignment -> try { if (androidx.core.content.ContextCompat.checkSelfPermission(activity, android.Manifest.permission.ACCESS_FINE_LOCATION) != android.content.pm.PackageManager.PERMISSION_GRANTED && androidx.core.content.ContextCompat.checkSelfPermission(activity, android.Manifest.permission.ACCESS_COARSE_LOCATION) != android.content.pm.PackageManager.PERMISSION_GRANTED) { activity.requestPermissions(arrayOf(android.Manifest.permission.ACCESS_FINE_LOCATION, android.Manifest.permission.ACCESS_COARSE_LOCATION), 611); message="Разрешите геолокацию и нажмите кнопку передачи ещё раз" } else { val lm=activity.getSystemService(android.content.Context.LOCATION_SERVICE) as android.location.LocationManager; val loc=lm.getLastKnownLocation(android.location.LocationManager.GPS_PROVIDER) ?: lm.getLastKnownLocation(android.location.LocationManager.NETWORK_PROVIDER); if(loc==null) message="Последняя геопозиция не получена. Включите GPS и попробуйте снова" else scope.launch { try { requireApi().courierUpdateLocation(assignment.assignmentId,CourierLocationPayload(loc.latitude,loc.longitude,loc.accuracy,loc.bearing.takeIf { loc.hasBearing() },loc.speed.takeIf { loc.hasSpeed() })); message="Геопозиция передана" } catch(e:Exception) { message=errorText(e,"Не удалось передать координаты") } } } } catch(e:Exception) { message=e.message ?: "Ошибка геолокации" } }, onRefresh={scope.launch { try { courierDeliveries=requireApi().courierDeliveries().items.orEmpty();message="Доставки обновлены" } catch(e:Exception){message=errorText(e,"Не удалось обновить доставки")} }}, onStatus={assignment,status,code -> scope.launch { busy=true; try { requireApi().courierUpdateStatus(assignment.assignmentId,CourierStatusPayload(status,code)); courierDeliveries=requireApi().courierDeliveries().items.orEmpty(); message="Статус доставки обновлён" } catch(e:Exception){message=errorText(e,"Не удалось изменить статус")} finally{busy=false} }})
                        Page.ORDERS -> OrdersScreen(orders, demo = demo, onTracking = { order -> trackingOrder=order }, onCancel = { order ->
                            scope.launch {
                                try {
                                    if (demo) {
                                        orders = orders.map { if (it.id == order.id) it.copy(status = "cancelled") else it }
                                        store.demoOrders = Gson().toJson(orders)
                                    } else {
                                        requireApi().cancelOrder(order.id); orders = requireApi().orders().items.orEmpty().filterNotNull().map { it.safe() }
                                    }
                                    message = "Заказ ${order.number} отменён"
                                } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Не удалось отменить заказ" }
                            }
                        })
                        Page.PROFILE -> ProfileScreen(
                            user = user, demo = demo, customerName = customerName, onName = { customerName = it },
                            phone = phone, onPhone = { phone = it }, address = address, onAddress = { address = it }, promoCode = promoCode,
                            savedAddresses = savedAddresses, onSaveAddress = { value ->
                                savedAddresses = (savedAddresses.orEmpty() + value.trim().takeIf { it.isNotBlank() }).filterNotNull().distinct(); store.savedAddresses = Gson().toJson(savedAddresses)
                            }, onDeleteAddress = { value -> savedAddresses = savedAddresses.orEmpty().filterNot { it == value }.also { store.savedAddresses = Gson().toJson(it) } },
                            onUpdateProfile = { first, last, newPhone ->
                                scope.launch {
                                    try { user = if (demo) user?.copy(firstName=first,lastName=last,phone=newPhone) else requireApi().updateProfile(ProfileUpdateRequest(first,last,newPhone)); message = "Профиль сохранён" }
                                    catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Не удалось сохранить профиль" }
                                }
                            }, onChangePassword = { current, new ->
                                scope.launch { try { requireApi().changePassword(PasswordChangeRequest(current,new)); message = "Пароль изменён" } catch(e:Exception){ message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка смены пароля" } }
                            },
                            onCheckout = { page = Page.CHECKOUT },
                            onLogout = { store.token = null; demo = false; online = false; store.demo = false; page = Page.HOME }
                        )
                        Page.SETTINGS -> SettingsScreen(
                            apiUrl = apiUrl, onApiUrl = { apiUrl = it }, version = BuildConfig.VERSION_NAME, storeOriginAddress = storeOriginAddress, onStoreOriginAddress = { storeOriginAddress = it; storeOriginPoint = null; store.storeLat = null; store.storeLon = null }, storeOriginPoint = storeOriginPoint, onPickStoreOrigin = { showMapPicker = true; mapTarget = "store" }, deliveryBaseFeeText = deliveryBaseFeeText, onDeliveryBaseFeeText = { deliveryBaseFeeText = it }, deliveryPerKmText = deliveryPerKmText, onDeliveryPerKmText = { deliveryPerKmText = it }, deliveryMinFeeText = deliveryMinFeeText, onDeliveryMinFeeText = { deliveryMinFeeText = it },
                            onSave = { try {
                                store.apiUrl = ApiFactory.normalizeBaseUrl(apiUrl); apiUrl = store.apiUrl
                                val base = deliveryBaseFeeText.toDoubleOrNull()?.takeIf { it.isFinite() && it >= 0 } ?: throw IllegalArgumentException("Базовая стоимость доставки должна быть числом >= 0")
                                val rate = deliveryPerKmText.toDoubleOrNull()?.takeIf { it.isFinite() && it >= 0 } ?: throw IllegalArgumentException("Цена за км должна быть числом >= 0")
                                val minimum = deliveryMinFeeText.toDoubleOrNull()?.takeIf { it.isFinite() && it >= 0 } ?: throw IllegalArgumentException("Минимальная доставка должна быть числом >= 0")
                                store.deliveryBaseFee = base; store.deliveryPerKm = rate; store.deliveryMinFee = minimum; store.storeOriginAddress = storeOriginAddress
                                message = "Настройки сохранены" 
                            } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Некорректные настройки" } },
                            onDebug = { page = Page.DEBUG }, onSync = { loadData() }, onTestConnection = {
                                scope.launch { busy = true; try { val testApi = ApiFactory.create(apiUrl) { store.token }; val result = testApi.health(); message = "Сервер доступен: ${result["status"]?.toString()?.takeIf { it.isNotBlank() } ?: "OK"}"; store.log("API health check OK") } catch (e: Exception) { message = "Проверка API не пройдена: ${e.message?.takeIf { it.isNotBlank() } ?: e.javaClass.simpleName}"; store.log(message) } finally { busy = false } }
                            },
                            onDemo = { demo = true; online = true; store.demo = true; store.token = null; loadData() }
                        )
                        Page.DEBUG -> DebugScreen(store.logs, onClear = { store.logs = "" }, onBack = { page = Page.SETTINGS })
                    }
                    if (message.isNotBlank()) Text(message, color = accent, modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp))
                }
            }
            trackingOrder?.let { selectedTracking ->
                if (!demo && api != null) CustomerTrackingDialog(order=selectedTracking, api=requireApi(), onDismiss={trackingOrder=null})
                else AlertDialog(onDismissRequest={trackingOrder=null}, title={Text("Отслеживание")}, text={Text("Карта отслеживания доступна в онлайн-режиме после назначения курьера.")}, confirmButton={TextButton(onClick={trackingOrder=null}){Text("Закрыть")}})
            }
            if (showMapPicker) {
                OsmMapPicker(initialPoint = if (mapTarget == "store") storeOriginPoint else if (mapTarget == "pickup") pickupLocation else deliveryPoint, initialQuery = if (mapTarget == "store") storeOriginAddress else if (mapTarget == "pickup") pickupPoint else address, originPoint = if (mapTarget == "delivery") storeOriginPoint else null, zones = if (mapTarget == "delivery") deliveryZones else emptyList(), pickupPoints = pickupPoints,
                    onSelect = { point, resolvedAddress ->
                        if (mapTarget == "store") { storeOriginPoint = point; store.storeLat = point.latitude; store.storeLon = point.longitude; storeOriginAddress = resolvedAddress; store.setStoreOriginAddress(resolvedAddress); deliveryQuote = null; message = "Координаты магазина сохранены" }
                        else if (mapTarget == "pickup") { pickupPoint = "Пункт выдачи на карте: $resolvedAddress"; pickupPointId = null; pickupLocation = point; message = "Точка самовывоза выбрана на карте" }
                        else { deliveryPoint = point; store.deliveryLat = point.latitude; store.deliveryLon = point.longitude; address = resolvedAddress; deliveryQuote = null; message = "Адрес доставки выбран" }
                    }, onDismiss = { showMapPicker = false })
            }
            selectedBook?.let { book ->
                BookDetail(book, reviews = bookReviews, demo = demo, onLoadReviews = {
                    scope.launch { try { bookReviews = if (demo) ReviewsPage(emptyList(),0,null,0) else requireApi().reviews(book.id).safe() } catch(e:Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка загрузки отзывов" } }
                }, onSubmitReview = { rating, title, body ->
                    scope.launch { try { if (!demo) requireApi().createReview(book.id, ReviewCreateRequest(rating,title.ifBlank{null},body)); message = "Отзыв отправлен на модерацию"; bookReviews = if(demo) bookReviews else requireApi().reviews(book.id).safe() } catch(e:Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Не удалось отправить отзыв" } }
                }, onClose = { selectedBook = null; bookReviews = null }, onAdd = {
                    scope.launch {
                        try {
                            if (demo) { cart = cart + (it.id to ((cart[it.id] ?: 0) + 1)); saveCart(cart) }
                            else cart = requireApi().addCart(CartAddRequest(it.id)).safe().items.associate { line -> line.bookId to line.quantity }
                            selectedBook = null
                        } catch (e: Exception) { message = e.message?.takeIf { it.isNotBlank() } ?: "Ошибка" }
                    }
                })
            }
        }
    }
}
}

@Composable private fun ModeChooser(apiUrl: String, onApiUrl: (String) -> Unit, email: String, onEmail: (String) -> Unit,
    password: String, onPassword: (String) -> Unit, busy: Boolean, message: String, onDemo: () -> Unit, onRegister: (String,String) -> Unit, onLogin: () -> Unit) {
    Column(Modifier.fillMaxSize().background(canvas).padding(24.dp), verticalArrangement = Arrangement.Center) {
        Text("BOOKSTORE", fontSize = 30.sp, fontWeight = FontWeight.Black, color = ink)
        Text("Мобильная библиотека", color = accent, fontSize = 16.sp)
        Spacer(Modifier.height(24.dp)); Text("Выберите режим", fontWeight = FontWeight.Bold, fontSize = 22.sp)
        Card(Modifier.fillMaxWidth().padding(top = 12.dp), shape = RoundedCornerShape(20.dp)) {
            Column(Modifier.padding(18.dp)) {
                Text("Демо-режим", fontWeight = FontWeight.Bold)
                Text("Каталог и корзина работают на локальных данных без подключения.", color = Color.Gray)
                Button(onClick = onDemo, Modifier.fillMaxWidth().padding(top = 12.dp)) { Text("Открыть демо") }
            }
        }
        Card(Modifier.fillMaxWidth().padding(top = 12.dp), shape = RoundedCornerShape(20.dp)) {
            Column(Modifier.padding(18.dp)) {
                Text("Подключение к серверу", fontWeight = FontWeight.Bold)
                OutlinedTextField(apiUrl, onApiUrl, label = { Text("API URL") }, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(email, onEmail, label = { Text("Email") }, modifier = Modifier.fillMaxWidth())
                var registerMode by remember { mutableStateOf(false) }
                var firstName by remember { mutableStateOf("") }; var lastName by remember { mutableStateOf("") }
                OutlinedTextField(password, onPassword, label = { Text("Пароль (минимум 8 символов)") }, modifier = Modifier.fillMaxWidth())
                if (registerMode) {
                    OutlinedTextField(firstName, { firstName = it }, label = { Text("Имя") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(lastName, { lastName = it }, label = { Text("Фамилия") }, modifier = Modifier.fillMaxWidth())
                    Button(onClick = { onRegister(firstName,lastName) }, enabled = !busy && email.isNotBlank() && password.length >= 8, Modifier.fillMaxWidth().padding(top = 12.dp)) { Text("Создать аккаунт") }
                } else Button(onClick = onLogin, enabled = !busy && email.contains("@") && password.isNotBlank(), Modifier.fillMaxWidth().padding(top = 12.dp)) { Text("Войти") }
                TextButton(onClick = { registerMode = !registerMode }) { Text(if(registerMode) "Уже есть аккаунт? Войти" else "Регистрация нового пользователя") }
            }
        }
        if (message.isNotBlank()) Text(message, color = Color.Red, modifier = Modifier.padding(top = 12.dp))
        if (busy) CircularProgressIndicator(Modifier.padding(top = 12.dp))
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable private fun CourierScreen(deliveries:List<CourierAssignment>, trackingApiUrl:String, trackingToken:String, onSendLocation:(CourierAssignment)->Unit, onRefresh:()->Unit, onStatus:(CourierAssignment,String,String?)->Unit) {
    val uriHandler=androidx.compose.ui.platform.LocalUriHandler.current
    val context=LocalContext.current
    var confirmationCodes by remember { mutableStateOf(mapOf<Int,String>()) }
    // Background foreground-service tracking: visible system notification, active jobs only.
    LaunchedEffect(deliveries.map { it.assignmentId to it.assignmentStatus }, trackingApiUrl, trackingToken) {
        val activeIds = deliveries.filter { it.assignmentStatus in listOf("accepted","picked_up","out_for_delivery") }.map { it.assignmentId }
        while (true) {
            val fine=androidx.core.content.ContextCompat.checkSelfPermission(context,android.Manifest.permission.ACCESS_FINE_LOCATION)==android.content.pm.PackageManager.PERMISSION_GRANTED
            val coarse=androidx.core.content.ContextCompat.checkSelfPermission(context,android.Manifest.permission.ACCESS_COARSE_LOCATION)==android.content.pm.PackageManager.PERMISSION_GRANTED
            if (activeIds.isNotEmpty() && (fine||coarse) && trackingApiUrl.isNotBlank() && trackingToken.isNotBlank()) {
                try { CourierTrackingService.start(context,activeIds,trackingApiUrl,trackingToken) } catch (_:Exception) {}
                break
            }
            if (activeIds.isEmpty()) { CourierTrackingService.stop(context); break }
            delay(5_000)
        }
    }
    Column(Modifier.fillMaxSize().padding(12.dp)) {
        Row(verticalAlignment=Alignment.CenterVertically,modifier=Modifier.fillMaxWidth()) {
            Column(Modifier.weight(1f)) { Text("Мои доставки",fontSize=22.sp,fontWeight=FontWeight.Bold); Text("Заказов: ${deliveries.size} · порядок остановок из диспетчерского маршрута · фоновое GPS",color=Color.Gray) }
            OutlinedButton(onClick=onRefresh){Text("Обновить")}
        }
        if(deliveries.isEmpty()) Box(Modifier.fillMaxSize(),contentAlignment=Alignment.Center){Text("Назначенных доставок пока нет")}
        else LazyColumn(verticalArrangement=Arrangement.spacedBy(10.dp),contentPadding=PaddingValues(bottom=20.dp)) {
            items(deliveries,key={it.assignmentId}) { d ->
                Card(Modifier.fillMaxWidth(),colors=CardDefaults.cardColors(containerColor=Color.White)) {
                    Column(Modifier.padding(14.dp),verticalArrangement=Arrangement.spacedBy(8.dp)) {
                        Row(verticalAlignment=Alignment.CenterVertically){Text(d.routeSequence?.let { "${it}. · ${d.orderNumber}" } ?: d.orderNumber, fontWeight=FontWeight.Bold,fontSize=18.sp,modifier=Modifier.weight(1f));AssistChip(onClick={},label={Text(courierStatusLabel(d.assignmentStatus))})}
                        Text(d.customerName, fontWeight=FontWeight.SemiBold)
                        Text("Телефон: ${d.customerPhone}")
                        Text(d.deliveryAddress)
                        if(d.assignmentStatus in listOf("accepted","picked_up","out_for_delivery")) Text("Фоновое отслеживание включается при разрешённой геолокации. Системное уведомление показывает, что доставка активна.",fontSize=12.sp,color=Color.Gray)
                        Text("Сумма заказа: ${d.total.toInt()} ₽ · ${d.distanceKm?.let { String.format(java.util.Locale.getDefault(),"%.1f км",it) } ?: "расстояние не указано"}${d.durationMinutes?.let { " · $it мин" } ?: ""}",color=accent)
                        if(d.items.orEmpty().isNotEmpty()) Text(d.items.orEmpty().joinToString("\n"){ "• ${it.title.orEmpty()} × ${it.quantity}" },fontSize=13.sp)
                        if(d.assignmentStatus in listOf("accepted","picked_up","out_for_delivery")) OutlinedButton(onClick={onSendLocation(d)},modifier=Modifier.fillMaxWidth()){Icon(Icons.Default.MyLocation,null);Spacer(Modifier.width(6.dp));Text("Передать текущую геопозицию")}
                        if(d.latitude!=null&&d.longitude!=null) OutlinedButton(onClick={uriHandler.openUri("https://www.openstreetmap.org/?mlat=${d.latitude}&mlon=${d.longitude}#map=17/${d.latitude}/${d.longitude}")},modifier=Modifier.fillMaxWidth()){Icon(Icons.Default.Map,null);Spacer(Modifier.width(6.dp));Text("Открыть точку на карте")}
                        when(d.assignmentStatus){
                            "assigned" -> Button(onClick={onStatus(d,"accepted",null)},modifier=Modifier.fillMaxWidth()){Text("Принять доставку")}
                            "accepted" -> Button(onClick={onStatus(d,"picked_up",null)},modifier=Modifier.fillMaxWidth()){Text("Забрал заказ")}
                            "picked_up" -> Button(onClick={onStatus(d,"out_for_delivery",null)},modifier=Modifier.fillMaxWidth()){Text("Начать доставку")}
                            "out_for_delivery" -> { OutlinedTextField(value=confirmationCodes[d.assignmentId].orEmpty(),onValueChange={confirmationCodes=confirmationCodes+(d.assignmentId to it.filter { ch -> ch.isDigit() }.take(8))},label={Text("Код от получателя")},singleLine=true,modifier=Modifier.fillMaxWidth());Button(onClick={onStatus(d,"delivered",confirmationCodes[d.assignmentId])},modifier=Modifier.fillMaxWidth(),enabled=confirmationCodes[d.assignmentId].orEmpty().length>=4){Text("Подтвердить доставку")}}
                            "delivered" -> Text("Доставка завершена",color=accent,fontWeight=FontWeight.Bold)
                        }
                    }
                }
            }
        }
    }
}
private fun courierStatusLabel(status:String)=when(status){"assigned"->"Назначена";"accepted"->"Принята";"picked_up"->"Забрана";"out_for_delivery"->"В пути";"delivered"->"Доставлена";else->status}

@Composable private fun CatalogScreen(books: List<Book>, query: String, onQuery: (String) -> Unit, selectedCategory: String, onCategory: (String) -> Unit,
    sortMode: String, onSort: (String) -> Unit, busy: Boolean, onRefresh: () -> Unit,
    favorites: Set<Int>, onOpen: (Book) -> Unit, onFavorite: (Book) -> Unit, onAdd: (Book) -> Unit) {
    Column {
        Card(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp), shape = RoundedCornerShape(22.dp), colors = CardDefaults.cardColors(containerColor = ink)) {
            Column(Modifier.padding(18.dp)) {
                Text("КНИГИ, КОТОРЫЕ\nОСТАЮТСЯ С ВАМИ", color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Black, lineHeight = 24.sp)
                Text("Откройте новые истории и найдите следующую любимую книгу", color = Color(0xFFD9E5EF), fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp))
                Row(Modifier.padding(top = 10.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.AutoStories, null, tint = Color(0xFF83D5B7))
                    Text("  ${books.size} книг в каталоге", color = Color(0xFF83D5B7), fontWeight = FontWeight.SemiBold)
                }
            }
        }
        Row(Modifier.padding(horizontal = 12.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(query, onQuery, Modifier.weight(1f), placeholder = { Text("Название, автор, ISBN") }, leadingIcon = { Icon(Icons.Default.Search, null) }, singleLine = true)
            IconButton(onClick = onRefresh) { Icon(Icons.Default.Refresh, "Обновить") }
        }
        val categories = listOf("Все") + books.flatMap { it.categories }.map { it.name }.distinct().sorted()
        Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            categories.forEach { category -> FilterChip(selected = selectedCategory == category, onClick = { onCategory(category) }, label = { Text(category) }) }
        }
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("${books.size} книг", color = Color.Gray, modifier = Modifier.weight(1f))
            var expanded by remember { mutableStateOf(false) }
            Box {
                TextButton(onClick = { expanded = true }) { Icon(Icons.Default.Sort, null); Text(sortMode) }
                DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
                    listOf("Рекомендуемые", "Сначала дешевле", "Сначала дороже", "По названию").forEach { mode ->
                        DropdownMenuItem(text = { Text(mode) }, onClick = { onSort(mode); expanded = false })
                    }
                }
            }
        }
        if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())
        val filtered = books.filter { book ->
            (query.isBlank() || book.title.orEmpty().contains(query, true) || book.authors.orEmpty().any { author -> author.fullName.orEmpty().contains(query, true) } || (book.isbn?.contains(query, true) == true)) &&
            (selectedCategory == "Все" || book.categories.orEmpty().any { it.name.orEmpty() == selectedCategory })
        }.let { list -> when (sortMode) {
            "Сначала дешевле" -> list.sortedBy { it.price }
            "Сначала дороже" -> list.sortedByDescending { it.price }
            "По названию" -> list.sortedBy { it.title.lowercase() }
            else -> list
        } }
        if (filtered.isEmpty()) EmptyState("Ничего не найдено", "Попробуйте изменить запрос или категорию")
        else LazyVerticalGrid(columns = GridCells.Fixed(2), contentPadding = PaddingValues(10.dp), horizontalArrangement = Arrangement.spacedBy(10.dp), verticalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.weight(1f)) {
            gridItems(filtered) { book -> GridBookCard(book, book.id in favorites, onOpen = { onOpen(book) }, onFavorite = { onFavorite(book) }, onAdd = { onAdd(book) }) }
        }
    }
}

@Composable private fun FavoritesScreen(books: List<Book>, onOpen: (Book) -> Unit, onRemove: (Book) -> Unit, onAdd: (Book) -> Unit) {
    if (books.isEmpty()) EmptyState("Избранное пусто", "Сохраняйте понравившиеся книги")
    else LazyColumn(contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        items(books) { book -> BookCard(book, true, { onOpen(book) }, { onRemove(book) }, { onAdd(book) }) }
    }
}

@Composable private fun CartScreen(books: List<Book>, cart: Map<Int, Int>, demo: Boolean, onQuantity: (Int, Int) -> Unit, onCheckout: (String) -> Unit) {
    val subtotal = books.sumOf { it.price * (cart[it.id] ?: 0) }
    val total = subtotal + if (deliveryType == "courier") deliveryQuote?.fee ?: 0.0 else 0.0
    var promo by remember { mutableStateOf("") }
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        if (books.isEmpty()) EmptyState("Корзина пока пустая", "Добавьте книги из каталога")
        else {
            LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(books) { book ->
                    Card {
                        Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) { Text(book.title.orEmpty(), fontWeight = FontWeight.Bold); Text("${book.price} ₽", color = Color.Gray) }
                            IconButton(onClick = { onQuantity(book.id, (cart[book.id] ?: 1) - 1) }) { Icon(Icons.Default.Remove, "Уменьшить") }
                            Text("${cart[book.id]}")
                            IconButton(onClick = { onQuantity(book.id, (cart[book.id] ?: 0) + 1) }) { Icon(Icons.Default.Add, "Увеличить") }
                            IconButton(onClick = { onQuantity(book.id, 0) }) { Icon(Icons.Default.Delete, "Удалить") }
                        }
                    }
                }
            }
            OutlinedTextField(promo, { promo = it.uppercase() }, label = { Text("Промокод (если есть)") }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp), singleLine = true)
            Text("Итого: ${"%.2f".format(total)} ₽", fontSize = 22.sp, fontWeight = FontWeight.Bold)
            Button(onClick = { onCheckout(promo.trim()) }, Modifier.fillMaxWidth().padding(top = 12.dp)) { Text(if (demo) "Оформить демо-заказ" else "Перейти к оформлению") }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable private fun CheckoutScreen(
    books: List<Book>, cart: Map<Int, Int>, customerName: String, onName: (String) -> Unit, phone: String, onPhone: (String) -> Unit,
    email: String, address: String, onAddress: (String) -> Unit, savedAddresses: List<String>, savedAddressItems: List<SavedAddressDto>, onSelectSavedAddress: (SavedAddressDto) -> Unit,
    deliveryType: String, onDeliveryType: (String) -> Unit, pickupPoint: String, onPickupPoint: (String) -> Unit, pickupPointId: Int?, onSelectPickup: (PickupPointDto) -> Unit, pickupLocation: GeoPoint?, pickupPoints: List<PickupPointDto>, deliveryPoint: GeoPoint?, deliveryQuote: DeliveryQuote?, routeOrigin: GeoPoint?, onMap: () -> Unit, onPickupMap: () -> Unit, onCalculateDelivery: () -> Unit,
    paymentMethod: String, onPaymentMethod: (String) -> Unit, comment: String, onComment: (String) -> Unit, promoCode: String,
    onSaveAddress: (String) -> Unit, onSubmit: () -> Unit, onBack: () -> Unit
) {
    val subtotal = books.sumOf { it.price * (cart[it.id] ?: 0) }
    val total = subtotal + if (deliveryType == "courier") deliveryQuote?.fee ?: 0.0 else 0.0
    var showAddressMenu by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) { IconButton(onClick=onBack){Icon(Icons.Default.ArrowBack,"Назад")}; Text("Оформление заказа",fontSize=22.sp,fontWeight=FontWeight.Bold) }
        Card { Column(Modifier.padding(14.dp)) {
            Text("Получатель",fontWeight=FontWeight.Bold)
            OutlinedTextField(customerName,onName,label={Text("ФИО")},modifier=Modifier.fillMaxWidth(),singleLine=true)
            OutlinedTextField(phone,onPhone,label={Text("Телефон")},modifier=Modifier.fillMaxWidth(),singleLine=true)
            Text(email,color=Color.Gray,fontSize=13.sp)
        } }
        Card { Column(Modifier.padding(14.dp)) {
            Text("Способ доставки",fontWeight=FontWeight.Bold)
            Row(verticalAlignment=Alignment.CenterVertically) { RadioButton(selected=deliveryType=="courier",onClick={onDeliveryType("courier")}); Column { Text("Курьер") ; Text("Доставка по адресу",fontSize=12.sp,color=Color.Gray) } }
            Row(verticalAlignment=Alignment.CenterVertically) { RadioButton(selected=deliveryType=="pickup",onClick={onDeliveryType("pickup")}); Column { Text("Самовывоз"); Text("Забрать в пункте выдачи",fontSize=12.sp,color=Color.Gray) } }
            if(deliveryType=="courier") {
                OutlinedTextField(address,onAddress,label={Text("Адрес доставки")},modifier=Modifier.fillMaxWidth(),minLines=2)
                OutlinedButton(onClick=onMap, modifier=Modifier.fillMaxWidth()) { Text(if (deliveryPoint == null) "Выбрать адрес на карте OSM" else "Изменить точку на карте") }
                deliveryPoint?.let { Text("Координаты: %.5f, %.5f".format(java.util.Locale.getDefault(), it.latitude, it.longitude), fontSize=12.sp, color=Color.Gray) }
                Button(onClick=onCalculateDelivery, enabled=address.trim().length >= 3, modifier=Modifier.fillMaxWidth()) { Text("Рассчитать доставку") }
                deliveryQuote?.let { quote ->
                    Card(colors=CardDefaults.cardColors(containerColor=Color(0xFFEAF5F1))) { Column(Modifier.padding(12.dp)) {
                        Text("Расстояние: %.2f км".format(java.util.Locale.getDefault(), quote.distanceKm), fontWeight=FontWeight.SemiBold)
                        quote.durationMinutes?.let { Text("В пути примерно $it мин", fontSize=12.sp) }
                        quote.zoneName?.let { Text("Зона доставки: $it", fontSize=12.sp) }
                        Text("Стоимость доставки: ${quote.fee} ₽", fontSize=18.sp, fontWeight=FontWeight.Bold, color=accent)
                        Text(if (quote.routeSource.equals("osrm", true)) "Дорожный маршрут OSRM" else "Расстояние оценочное", fontSize=11.sp, color=Color.Gray)
                        quote.message?.let { Text(it, fontSize=12.sp, color=Color(0xFFB26A00)) }
                        OsmRoutePreview(routeOrigin, deliveryPoint, quote.routeCoordinates)
                    } }
                }
                if(savedAddressItems.isNotEmpty()) { Text("Адреса аккаунта",fontSize=13.sp,color=Color.Gray); savedAddressItems.forEach { item -> TextButton(onClick={onSelectSavedAddress(item)}) { Text("${item.label}: ${item.address}${if(item.latitude!=null&&item.longitude!=null) " · точка сохранена" else ""}") } } } else if(savedAddresses.isNotEmpty()) { Text("Сохранённые адреса",fontSize=13.sp,color=Color.Gray); savedAddresses.forEach { a -> TextButton(onClick={onAddress(a)}){Text(a)} } }
                if(address.isNotBlank()) TextButton(onClick={onSaveAddress(address.trim())}) { Text("Сохранить адрес") }
            } else {
                if (pickupPoints.isNotEmpty()) {
                    Text("Выберите пункт выдачи", fontWeight=FontWeight.SemiBold, modifier=Modifier.padding(top=6.dp))
                    pickupPoints.forEach { point ->
                        Card(modifier=Modifier.fillMaxWidth().clickable { onSelectPickup(point) }, colors=CardDefaults.cardColors(containerColor=if (pickupPointId == point.id) Color(0xFFEAF5F1) else MaterialTheme.colorScheme.surfaceVariant)) {
                            Column(Modifier.padding(10.dp)) {
                                Text(point.name, fontWeight=FontWeight.SemiBold)
                                Text(point.address, fontSize=13.sp)
                                point.openingHours?.takeIf { it.isNotBlank() }?.let { Text("Часы работы: $it", fontSize=12.sp, color=Color.Gray) }
                                point.phone?.takeIf { it.isNotBlank() }?.let { Text("Телефон: $it", fontSize=12.sp, color=Color.Gray) }
                                Text("${point.latitude}, ${point.longitude}", fontSize=11.sp, color=Color.Gray)
                            }
                        }
                    }
                    pickupLocation?.let { Text("Выбран ПВЗ: %.6f, %.6f".format(java.util.Locale.US,it.latitude,it.longitude),fontSize=12.sp,color=accent) }
                    OutlinedButton(onClick=onPickupMap,modifier=Modifier.fillMaxWidth()) { Text("Показать пункты выдачи на карте OSM") }
                } else {
                    OutlinedTextField(pickupPoint,onPickupPoint,label={Text("Пункт выдачи / адрес")},modifier=Modifier.fillMaxWidth(),minLines=2)
                    Text("Список ПВЗ пока не загружен. Можно указать пункт вручную.",fontSize=12.sp,color=Color.Gray)
                }
            }
        } }
        Card { Column(Modifier.padding(14.dp)) {
            Text("Оплата",fontWeight=FontWeight.Bold)
            Row(verticalAlignment=Alignment.CenterVertically) { RadioButton(selected=paymentMethod=="upon_receipt",onClick={onPaymentMethod("upon_receipt")}); Text("При получении") }
            Row(verticalAlignment=Alignment.CenterVertically) { RadioButton(selected=paymentMethod=="online_placeholder",onClick={onPaymentMethod("online_placeholder")}); Text("Онлайн-оплата") }
            if(paymentMethod=="online_placeholder") Text("Онлайн-оплата пока не подключена. Заказ будет создан без проведения платежа.",color=Color(0xFFB26A00),fontSize=12.sp)
        } }
        OutlinedTextField(comment,onComment,label={Text("Комментарий к заказу")},modifier=Modifier.fillMaxWidth(),minLines=2)
        Card { Column(Modifier.padding(14.dp)) {
            Text("Ваш заказ",fontWeight=FontWeight.Bold)
            books.forEach { b -> Text("${b.title} × ${cart[b.id] ?: 0}  —  ${"%.2f".format(b.price*(cart[b.id]?:0))} ₽",fontSize=13.sp) }
            if(promoCode.isNotBlank()) Text("Промокод: $promoCode",color=accent)
            Text("Товары: ${"%.2f".format(subtotal)} ₽",fontSize=14.sp)
            if (deliveryType == "courier") Text("Доставка: ${deliveryQuote?.fee?.let { "%.2f".format(it) } ?: "не рассчитана"} ₽",fontSize=14.sp)
            Divider(Modifier.padding(vertical=8.dp)); Text("Итого: ${"%.2f".format(total)} ₽",fontSize=22.sp,fontWeight=FontWeight.Bold)
        } }
        Button(onClick=onSubmit,enabled=customerName.trim().length>=2&&phone.trim().length>=5&&((deliveryType=="courier"&&address.trim().length>=5&&deliveryPoint!=null&&deliveryQuote!=null)||(deliveryType=="pickup"&&(pickupPointId!=null||pickupPoint.trim().length>=5)))&&books.isNotEmpty(),modifier=Modifier.fillMaxWidth()) { Text("Подтвердить заказ") }
        Text("Стоимость доставки рассчитывается сервером и повторно проверяется при оформлении. Онлайн-платёж пока не подключён.",fontSize=11.sp,color=Color.Gray)
    }
}

@Composable private fun OrderSuccessScreen(order: Order?, onOrders: () -> Unit, onCatalog: () -> Unit) {
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(24.dp),horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.Center) {
        Icon(Icons.Default.CheckCircle,contentDescription=null,tint=accent,modifier=Modifier.size(72.dp))
        Text("Заказ оформлен!",fontSize=26.sp,fontWeight=FontWeight.Bold,modifier=Modifier.padding(top=12.dp))
        order?.let {
            Text(it.number,fontSize=18.sp,fontWeight=FontWeight.SemiBold,modifier=Modifier.padding(top=8.dp))
            Text("Сумма: ${it.total} ₽",modifier=Modifier.padding(top=4.dp))
            if (it.deliveryFee > 0) Text("Включена доставка: ${it.deliveryFee} ₽", fontSize=13.sp, color=accent)
            it.deliveryDistanceKm?.let { km -> Text("Расстояние доставки: %.2f км".format(java.util.Locale.getDefault(), km), fontSize=12.sp, color=Color.Gray) }
            Text("Покажите номер заказа при получении.",color=Color.Gray,modifier=Modifier.padding(top=8.dp))
            OrderQr(orderNumber=it.number)
            if(it.items.isNotEmpty()) { Text("Состав заказа",fontWeight=FontWeight.Bold,modifier=Modifier.padding(top=8.dp)); it.items.forEach { line -> Text("${line.title} × ${line.quantity}",fontSize=13.sp) } }
        }
        Button(onClick=onOrders,modifier=Modifier.fillMaxWidth().padding(top=20.dp)){Text("Мои заказы")}
        OutlinedButton(onClick=onCatalog,modifier=Modifier.fillMaxWidth()){Text("Вернуться в каталог")}
    }
}

@Composable private fun OrderQr(orderNumber: String) {
    val bitmap = remember(orderNumber) { try {
        val matrix = com.google.zxing.MultiFormatWriter().encode("BOOKSTORE_ORDER:$orderNumber",com.google.zxing.BarcodeFormat.QR_CODE,320,320)
        android.graphics.Bitmap.createBitmap(320,320,android.graphics.Bitmap.Config.ARGB_8888).also { bmp ->
            for(x in 0 until 320) for(y in 0 until 320) bmp.setPixel(x,y,if(matrix[x,y]) android.graphics.Color.BLACK else android.graphics.Color.WHITE)
        }
    } catch (_:Exception) { null } }
    bitmap?.let { androidx.compose.foundation.Image(bitmap=it.asImageBitmap(),contentDescription="QR заказа $orderNumber",modifier=Modifier.size(220.dp).padding(12.dp)) }
}

@Composable private fun OrdersScreen(orders: List<Order>, demo: Boolean, onTracking:(Order)->Unit, onCancel: (Order) -> Unit) {
    if (orders.isEmpty()) EmptyState("Заказов пока нет", "После оформления они появятся здесь")
    else LazyColumn(contentPadding = PaddingValues(12.dp)) { items(orders) { OrderCard(it, canCancel = it.status.lowercase() in listOf("new","pending"), onCancel = { onCancel(it) }, onTracking={onTracking(it)}) } }
}

@Composable private fun ProfileScreen(user: User?, demo: Boolean, customerName: String, onName: (String) -> Unit, phone: String, onPhone: (String) -> Unit,
    address: String, onAddress: (String) -> Unit, promoCode: String, savedAddresses: List<String>, onSaveAddress: (String) -> Unit, onDeleteAddress: (String) -> Unit,
    onUpdateProfile: (String,String,String?) -> Unit, onChangePassword: (String,String) -> Unit, onCheckout: () -> Unit, onLogout: () -> Unit) {
    var firstName by remember(user?.id) { mutableStateOf(user?.firstName ?: "") }; var lastName by remember(user?.id) { mutableStateOf(user?.lastName ?: "") }
    var currentPassword by remember { mutableStateOf("") }; var newPassword by remember { mutableStateOf("") }
    var newAddress by remember { mutableStateOf("") }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp)) {
        Card { Column(Modifier.padding(20.dp)) {
            Text("Личный кабинет", fontSize = 22.sp, fontWeight = FontWeight.Bold)
            Text(user?.let { u -> "${u.firstName} ${u.lastName}".trim().ifBlank { u.email } } ?: "Пользователь")
            Text(user?.email.orEmpty(), color = Color.Gray); Text("Режим: ${if (demo) "демо" else "онлайн"}", color = accent)
        } }
        if (!demo) {
            Text("Данные профиля", fontWeight = FontWeight.Bold, modifier = Modifier.padding(top=14.dp))
            OutlinedTextField(firstName, { firstName=it }, label={Text("Имя")}, modifier=Modifier.fillMaxWidth())
            OutlinedTextField(lastName, { lastName=it }, label={Text("Фамилия")}, modifier=Modifier.fillMaxWidth())
            OutlinedTextField(phone, onPhone, label={Text("Телефон")}, modifier=Modifier.fillMaxWidth())
            Button(onClick={ onUpdateProfile(firstName,lastName,phone.ifBlank{null}) }, modifier=Modifier.fillMaxWidth()) { Text("Сохранить профиль") }
            Divider(Modifier.padding(vertical=12.dp)); Text("Адреса доставки",fontWeight=FontWeight.Bold)
            savedAddresses.forEach { saved -> Row(verticalAlignment=Alignment.CenterVertically) { Text(saved,Modifier.weight(1f),fontSize=13.sp); TextButton(onClick={onAddress(saved)}){Text("Выбрать")}; IconButton(onClick={onDeleteAddress(saved)}){Icon(Icons.Default.Delete,null)} } }
            OutlinedTextField(newAddress,{newAddress=it},label={Text("Новый адрес")},modifier=Modifier.fillMaxWidth())
            Button(onClick={if(newAddress.isNotBlank()) {onSaveAddress(newAddress.trim()); onAddress(newAddress.trim()); newAddress=""}},modifier=Modifier.fillMaxWidth()) {Text("Сохранить адрес")}
            Divider(Modifier.padding(vertical=12.dp)); Text("Изменение пароля",fontWeight=FontWeight.Bold)
            OutlinedTextField(currentPassword,{currentPassword=it},label={Text("Текущий пароль")},modifier=Modifier.fillMaxWidth(),visualTransformation=androidx.compose.ui.text.input.PasswordVisualTransformation())
            OutlinedTextField(newPassword,{newPassword=it},label={Text("Новый пароль (8+ символов)")},modifier=Modifier.fillMaxWidth(),visualTransformation=androidx.compose.ui.text.input.PasswordVisualTransformation())
            Button(onClick={onChangePassword(currentPassword,newPassword); currentPassword=""; newPassword=""},enabled=currentPassword.isNotBlank()&&newPassword.length>=8,modifier=Modifier.fillMaxWidth()) {Text("Изменить пароль")}
            Divider(Modifier.padding(vertical=12.dp)); Text("Оформление заказа",fontWeight=FontWeight.Bold)
            OutlinedTextField(customerName, onName, label = { Text("ФИО получателя") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(address, onAddress, label = { Text("Адрес доставки") }, modifier = Modifier.fillMaxWidth())
            if (promoCode.isNotBlank()) Text("Промокод: $promoCode", color = accent, modifier = Modifier.padding(top = 8.dp))
            Button(onClick = onCheckout, enabled = customerName.isNotBlank() && phone.isNotBlank() && address.isNotBlank(), Modifier.fillMaxWidth().padding(top = 12.dp)) { Text("Оформить заказ") }
        } else Text("В демо-режиме редактирование профиля и адресов локально ограничено.", color=Color.Gray, modifier=Modifier.padding(top=12.dp))
        Button(onClick = onLogout, Modifier.fillMaxWidth().padding(top = 12.dp), colors = ButtonDefaults.buttonColors(containerColor = Color.DarkGray)) { Text("Выйти") }
    }
}

@Composable private fun SettingsScreen(apiUrl: String, onApiUrl: (String) -> Unit, version: String, storeOriginAddress: String, onStoreOriginAddress: (String) -> Unit, storeOriginPoint: GeoPoint?, onPickStoreOrigin: () -> Unit, deliveryBaseFeeText: String, onDeliveryBaseFeeText: (String) -> Unit, deliveryPerKmText: String, onDeliveryPerKmText: (String) -> Unit, deliveryMinFeeText: String, onDeliveryMinFeeText: (String) -> Unit, onSave: () -> Unit, onDebug: () -> Unit, onSync: () -> Unit, onTestConnection: () -> Unit, onDemo: () -> Unit) {
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp)) {
        Text("Настройки", fontSize = 24.sp, fontWeight = FontWeight.Bold)
        OutlinedTextField(apiUrl, onApiUrl, label = { Text("Адрес API") }, modifier = Modifier.fillMaxWidth())
        Button(onClick = onSave, Modifier.fillMaxWidth().padding(top = 10.dp)) { Text("Сохранить") }
        Divider(Modifier.padding(vertical = 12.dp))
        Text("Магазин / точка отправления", fontWeight = FontWeight.Bold)
        OutlinedTextField(storeOriginAddress, onStoreOriginAddress, label = { Text("Адрес магазина") }, modifier = Modifier.fillMaxWidth(), minLines = 2)
        OutlinedButton(onClick = onPickStoreOrigin, modifier = Modifier.fillMaxWidth()) { Text("Указать точку магазина на карте OSM") }
        storeOriginPoint?.let { Text("Координаты отправления: %.5f, %.5f".format(java.util.Locale.getDefault(), it.latitude, it.longitude), fontSize = 12.sp) }
        Text("Тариф доставки", fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 8.dp))
        OutlinedTextField(deliveryBaseFeeText, onDeliveryBaseFeeText, label = { Text("Базовая стоимость, ₽") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
        OutlinedTextField(deliveryPerKmText, onDeliveryPerKmText, label = { Text("Стоимость за км, ₽") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
        OutlinedTextField(deliveryMinFeeText, onDeliveryMinFeeText, label = { Text("Минимальная доставка, ₽") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
        Text("Начальные значения тестовые. Сохраните настройки, чтобы применять тариф в расчётах.", fontSize = 12.sp, color = Color.Gray)
        Text("Версия: $version", modifier = Modifier.padding(top = 14.dp))
        Button(onClick = onDebug, Modifier.fillMaxWidth()) { Text("Журнал отладки") }
        Button(onClick = onTestConnection, Modifier.fillMaxWidth()) { Text("Проверить подключение") }
        Button(onClick = onSync, Modifier.fillMaxWidth()) { Text("Синхронизировать") }
        Button(onClick = onDemo, Modifier.fillMaxWidth()) { Text("Переключить на демо") }
    }
}

@Composable private fun DebugScreen(logs: String, onClear: () -> Unit, onBack: () -> Unit) {
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Text("Debug log", fontSize = 24.sp, fontWeight = FontWeight.Bold)
        Text(logs, Modifier.weight(1f).fillMaxWidth().padding(top = 10.dp))
        Button(onClick = onClear, Modifier.fillMaxWidth()) { Text("Очистить журнал") }
        Button(onClick = onBack, Modifier.fillMaxWidth()) { Text("Назад") }
    }
}

@Composable private fun BookCard(book: Book, isFavorite: Boolean, onOpen: () -> Unit, onFavorite: () -> Unit, onAdd: () -> Unit) {
    Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth()) {
        Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(76.dp, 106.dp).background(Color(0xFFE3E9EF), RoundedCornerShape(10.dp)), contentAlignment = Alignment.Center) {
                if (!book.coverUrl.isNullOrBlank()) {
                    AsyncImage(model = ImageRequest.Builder(LocalContext.current).data(book.coverUrl).crossfade(true).build(), contentDescription = "Обложка: ${book.title.orEmpty()}", modifier = Modifier.fillMaxSize())
                } else Icon(Icons.Default.Book, null, tint = ink, modifier = Modifier.size(34.dp))
            }
            Column(Modifier.weight(1f).padding(start = 12.dp)) {
                Text(book.title.orEmpty(), fontWeight = FontWeight.Bold, fontSize = 16.sp)
                Text(book.authors.orEmpty().joinToString { it.fullName.orEmpty() }.ifBlank { "Автор не указан" }, fontSize = 12.sp, color = Color.Gray)
                Text(book.categories.orEmpty().joinToString { it.name.orEmpty() }, fontSize = 12.sp, color = accent)
                Text("${book.price} ₽", fontSize = 18.sp, fontWeight = FontWeight.Bold, color = ink)
                Text(if (book.stock > 0) "В наличии: ${book.stock}" else "Нет в наличии", fontSize = 12.sp, color = if (book.stock > 0) accent else Color.Red)
                Row {
                    TextButton(onClick = onOpen) { Text("Подробнее") }
                    IconButton(onClick = onFavorite) { Icon(if (isFavorite) Icons.Default.Favorite else Icons.Default.FavoriteBorder, null, tint = Color(0xFFD95C64)) }
                    IconButton(onClick = onAdd, enabled = book.stock > 0) { Icon(Icons.Default.AddShoppingCart, null, tint = accent) }
                }
            }
        }
    }
}

@Composable private fun GridBookCard(book: Book, isFavorite: Boolean, onOpen: () -> Unit, onFavorite: () -> Unit, onAdd: () -> Unit) {
    Card(shape = RoundedCornerShape(18.dp), modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(10.dp)) {
            Box(Modifier.fillMaxWidth().height(190.dp).background(Color(0xFFE8EDF2), RoundedCornerShape(12.dp)), contentAlignment = Alignment.Center) {
                if (!book.coverUrl.isNullOrBlank()) AsyncImage(model = ImageRequest.Builder(LocalContext.current).data(book.coverUrl).crossfade(true).build(), contentDescription = book.title, modifier = Modifier.fillMaxSize())
                else Icon(Icons.Default.Book, null, tint = ink, modifier = Modifier.size(54.dp))
                IconButton(onClick = onFavorite, modifier = Modifier.align(Alignment.TopEnd).background(Color.White.copy(alpha = .9f), RoundedCornerShape(50))) {
                    Icon(if (isFavorite) Icons.Default.Favorite else Icons.Default.FavoriteBorder, null, tint = Color(0xFFD95C64))
                }
            }
            Text(book.title.orEmpty(), fontWeight = FontWeight.Bold, maxLines = 2, fontSize = 14.sp, modifier = Modifier.padding(top = 8.dp))
            Text(book.authors.orEmpty().joinToString { it.fullName.orEmpty() }.ifBlank { "Автор не указан" }, maxLines = 1, fontSize = 11.sp, color = Color.Gray)
            Text("${book.price} ₽", fontSize = 17.sp, fontWeight = FontWeight.Bold, color = ink, modifier = Modifier.padding(top = 4.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(if (book.stock > 0) "В наличии" else "Нет", fontSize = 10.sp, color = if (book.stock > 0) accent else Color.Red, modifier = Modifier.weight(1f))
                IconButton(onClick = onOpen) { Icon(Icons.Default.Info, "Подробнее", tint = ink) }
                IconButton(onClick = onAdd, enabled = book.stock > 0) { Icon(Icons.Default.AddShoppingCart, "В корзину", tint = accent) }
            }
        }
    }
}

@Composable private fun BookDetail(book: Book, reviews:ReviewsPage?, demo:Boolean, onLoadReviews:()->Unit, onSubmitReview:(Int,String,String)->Unit, onClose: () -> Unit, onAdd: (Book) -> Unit) {
    Dialog(onDismissRequest = onClose) {
        Card(shape = RoundedCornerShape(24.dp), modifier = Modifier.fillMaxWidth().heightIn(max = 720.dp)) {
            Column(Modifier.verticalScroll(rememberScrollState()).padding(18.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("О книге", fontSize = 20.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                    IconButton(onClick = onClose) { Icon(Icons.Default.Close, "Закрыть") }
                }
                Box(Modifier.fillMaxWidth().height(260.dp).background(Color(0xFFE8EDF2), RoundedCornerShape(16.dp)), contentAlignment = Alignment.Center) {
                    if (!book.coverUrl.isNullOrBlank()) AsyncImage(model = ImageRequest.Builder(LocalContext.current).data(book.coverUrl).crossfade(true).build(), contentDescription = "Обложка: ${book.title.orEmpty()}", modifier = Modifier.fillMaxHeight())
                    else Icon(Icons.Default.Book, null, tint = ink, modifier = Modifier.size(72.dp))
                }
                Text(book.title.orEmpty(), fontSize = 23.sp, fontWeight = FontWeight.Black, color = ink, modifier = Modifier.padding(top = 14.dp))
                Text(book.authors.orEmpty().joinToString { it.fullName.orEmpty() }.ifBlank { "Автор не указан" }, color = accent, fontSize = 16.sp)
                Text("${book.price} ₽", fontSize = 26.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 8.dp))
                Text(if (book.stock > 0) "В наличии: ${book.stock}" else "Нет в наличии", color = if (book.stock > 0) accent else Color.Red)
                Row(Modifier.padding(vertical = 10.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    book.year?.let { AssistChip(onClick = {}, label = { Text("Год: $it") }) }
                    book.pages?.let { AssistChip(onClick = {}, label = { Text("$it стр.") }) }
                    if (book.language.isNotBlank()) AssistChip(onClick = {}, label = { Text(book.language) })
                }
                Text("Описание", fontWeight = FontWeight.Bold, fontSize = 18.sp)
                Text(book.description?.takeIf { it.isNotBlank() } ?: "Описание отсутствует", modifier = Modifier.padding(top = 5.dp))
                Divider(Modifier.padding(vertical=12.dp)); Text("Отзывы",fontSize=18.sp,fontWeight=FontWeight.Bold)
                if(reviews==null) Button(onClick=onLoadReviews,modifier=Modifier.fillMaxWidth()) { Text("Загрузить отзывы") }
                else { Text(if(reviews.averageRating!=null) "★ ${reviews.averageRating} · ${reviews.ratingCount} отзывов" else "Пока нет оценок",color=accent)
                    reviews.items.forEach { rv -> Card(Modifier.fillMaxWidth().padding(vertical=5.dp)) { Column(Modifier.padding(10.dp)) { Text("★".repeat(rv.rating)+"☆".repeat(5-rv.rating),color=Color(0xFFD69B2D)); rv.title?.let{Text(it,fontWeight=FontWeight.Bold)}; Text(rv.body); Text("${rv.author?.firstName.orEmpty()} ${rv.author?.lastName.orEmpty()}".trim(),fontSize=11.sp,color=Color.Gray) } } }
                }
                if(!demo) { var rating by remember { mutableIntStateOf(5) }; var reviewTitle by remember { mutableStateOf("") }; var reviewBody by remember { mutableStateOf("") }
                    Text("Оставить отзыв",fontWeight=FontWeight.Bold,modifier=Modifier.padding(top=10.dp)); Row { (1..5).forEach { n -> IconButton(onClick={rating=n}) { Text(if(n<=rating) "★" else "☆",fontSize=24.sp,color=Color(0xFFD69B2D)) } } }
                    OutlinedTextField(reviewTitle,{reviewTitle=it},label={Text("Заголовок (необязательно)")},modifier=Modifier.fillMaxWidth())
                    OutlinedTextField(reviewBody,{reviewBody=it},label={Text("Ваш отзыв (от 10 символов)")},modifier=Modifier.fillMaxWidth(),minLines=3)
                    Button(onClick={onSubmitReview(rating,reviewTitle,reviewBody);reviewBody=""},enabled=reviewBody.trim().length>=10,modifier=Modifier.fillMaxWidth()) {Text("Отправить на модерацию")}
                }
                if (book.categories.orEmpty().isNotEmpty()) Text("Категории: ${book.categories.orEmpty().joinToString { it.name.orEmpty() }}", color = Color.Gray, modifier = Modifier.padding(top = 8.dp))
                if (!book.isbn.isNullOrBlank()) Text("ISBN: ${book.isbn}", color = Color.Gray, modifier = Modifier.padding(top = 6.dp))
                Button(onClick = { onAdd(book) }, enabled = book.stock > 0, modifier = Modifier.fillMaxWidth().padding(top = 14.dp)) { Icon(Icons.Default.AddShoppingCart, null); Spacer(Modifier.width(8.dp)); Text("Добавить в корзину") }
            }
        }
    }
}

@Composable private fun OrderCard(order: Order, canCancel:Boolean=false, onCancel:()->Unit={}, onTracking:()->Unit={}) {
    var confirmCancel by remember { mutableStateOf(false) }
    Card(Modifier.fillMaxWidth().padding(vertical = 5.dp)) {
        Column(Modifier.padding(14.dp)) {
            Text(order.number, fontWeight = FontWeight.Bold); Text("Статус: ${orderStatusLabel(order.status)}", color = accent); Text("Способ получения: ${if (order.deliveryMethod == "pickup") "Самовывоз" else "Курьерская доставка"}"); Text("Сумма: ${order.total} ₽", fontWeight = FontWeight.SemiBold); order.deliveryConfirmationCode?.takeIf { it.isNotBlank() }?.let { Text("Код подтверждения доставки: $it",fontWeight=FontWeight.Bold,color=accent) }
            order.items.forEach { Text("• ${it.title} × ${it.quantity}", fontSize = 13.sp) }
            if(order.deliveryMethod=="courier" && order.status.lowercase() in listOf("processing","shipped")) OutlinedButton(onClick=onTracking,modifier=Modifier.fillMaxWidth().padding(top=6.dp)){Text("Отследить курьера")}
            if(canCancel) OutlinedButton(onClick={confirmCancel=true},modifier=Modifier.fillMaxWidth().padding(top=8.dp)) { Text("Отменить заказ") }
        }
    }
    if(confirmCancel) AlertDialog(onDismissRequest={confirmCancel=false},title={Text("Отменить заказ?")},text={Text("Заказ ${order.number} будет отменён. Действие нельзя будет вернуть.")},confirmButton={TextButton(onClick={confirmCancel=false;onCancel()}){Text("Отменить заказ")}},dismissButton={TextButton(onClick={confirmCancel=false}){Text("Оставить")}})
}

private fun orderStatusLabel(status: String): String = when (status.lowercase()) {
    "new", "pending" -> "Новый"
    "confirmed" -> "Подтверждён"
    "processing" -> "В обработке"
    "shipped", "shipping" -> "Отправлен"
    "delivered", "completed" -> "Доставлен"
    "cancelled", "canceled" -> "Отменён"
    else -> status
}

@Composable private fun EmptyState(title: String, subtitle: String) {
    Column(Modifier.fillMaxWidth().padding(48.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(Icons.Default.Inbox, null, tint = Color.Gray, modifier = Modifier.size(48.dp)); Text(title, fontWeight = FontWeight.Bold); Text(subtitle, color = Color.Gray)
    }
}


@Composable private fun NotificationsScreen(items:List<UserNotificationDto>,onRefresh:()->Unit,onRead:(Int)->Unit) {
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween,verticalAlignment=Alignment.CenterVertically) { Text("Уведомления",fontSize=22.sp,fontWeight=FontWeight.Bold); OutlinedButton(onClick=onRefresh){Text("Обновить")} }
        if(items.isEmpty()) EmptyState("Уведомлений пока нет","Здесь будут новости о заказах и доставке")
        else LazyColumn { items(items,key={it.id}) { item -> Card(Modifier.fillMaxWidth().padding(vertical=5.dp),colors=CardDefaults.cardColors(containerColor=if(item.readAt==null) Color(0xFFEAF5F1) else Color.White)) { Column(Modifier.padding(14.dp)) { Row(verticalAlignment=Alignment.CenterVertically) { Text(item.title,fontWeight=FontWeight.Bold,modifier=Modifier.weight(1f)); if(item.readAt==null) Text("НОВОЕ",fontSize=10.sp,color=accent,fontWeight=FontWeight.Bold) }; Text(item.message,modifier=Modifier.padding(top=5.dp)); item.createdAt?.let { Text(it.replace("T"," ").take(16),fontSize=11.sp,color=Color.Gray,modifier=Modifier.padding(top=6.dp)) }; if(item.readAt==null) TextButton(onClick={onRead(item.id)}) { Text("Отметить прочитанным") } } } } }
    }
}

private fun parseSavedAddresses(raw: String): List<String> {
    return try {
        val type = object : TypeToken<List<String>>() {}.type
        (Gson().fromJson<List<String>>(raw, type) ?: emptyList())
            .mapNotNull { it?.trim() }
            .filter { it.isNotBlank() }
            .distinct()
    } catch (_: Exception) { emptyList() }
}
