# Stage 1.4 — Cart, checkout and order management

## Scope
- Persistent user cart (add/update/remove/clear).
- Cart summary, quantity and subtotal.
- Checkout with contact and delivery data.
- Stock validation and stock reservation at checkout.
- Order and order-item snapshots: title, ISBN, price, quantity and line total.
- Order lifecycle: `new -> confirmed -> processing -> shipped -> completed`; cancellation allowed from `new`, `confirmed`, `processing`.
- Customer can cancel only a `new` order; manager/admin can change allowed statuses.
- Cancellation restores stock and logs stock movement.
- Customer sees only their own orders. Admin/manager can view all orders and filter by status.

## Demo accounts
- Customer: `reader@bookstore.local` / `Reader123!`
- Manager: `manager@bookstore.local` / `Manager123!`
- Admin: `admin@bookstore.local` / `Admin123!`

## API
- `GET /api/v1/orders/cart`
- `POST /api/v1/orders/cart/items` — `{book_id, quantity}`
- `PATCH /api/v1/orders/cart/items/{item_id}` — `{quantity}`
- `DELETE /api/v1/orders/cart/items/{item_id}`
- `DELETE /api/v1/orders/cart`
- `POST /api/v1/orders/checkout` — contact, address, optional comment/payment method
- `GET /api/v1/orders?page=1&page_size=20&status=new`
- `GET /api/v1/orders/{order_id}`
- `POST /api/v1/orders/{order_id}/cancel`
- `PATCH /api/v1/orders/{order_id}/status` — manager/admin only

## Stock behavior
Checkout validates all items before creating the order and reserves inventory by decrementing the stock quantity. The reservation is reflected in the stock movement log. Cancelling an order restores quantities and logs compensating movements. Prices are copied into order item snapshots, so later catalog price changes do not affect past orders.

## Status transitions
- `new -> confirmed | cancelled`
- `confirmed -> processing | cancelled`
- `processing -> shipped | cancelled`
- `shipped -> completed`
- `completed` and `cancelled` are terminal.

## Apply migration
Run `scripts/migrate.bat` (Windows) or `scripts/migrate.sh` after updating the project.
