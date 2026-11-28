# API: каталог и управление ассортиментом (этап 1.3)

Все административные запросы требуют `Authorization: Bearer <access_token>` и роли `admin` или `manager`.

## Книги
- `GET /api/v1/catalog/books` — публичный список; фильтры `q`, `category_id`, `author_id`, `min_price`, `max_price`, `in_stock`, `year_from`, `year_to`; сортировка `sort=title|price|year|stock|created`, `order=asc|desc`; `limit`, `offset`.
- `GET /api/v1/catalog/books/search` — пагинация (`page`, `page_size`), возвращает `items`, `total`, `page`, `page_size`, `pages`.
- `GET /api/v1/catalog/books/{id}` — карточка книги.
- `POST /api/v1/catalog/books` — создание книги, включая авторов, категории, издательство.
- `PATCH /api/v1/catalog/books/{id}` — частичное обновление.
- `DELETE /api/v1/catalog/books/{id}` — мягкое удаление (is_active=false, запись сохранена).
- `POST /api/v1/catalog/books/{id}/cover` — загрузка JPG/PNG/WEBP, до 5 МБ; URL возвращается в `cover_url`.
- `POST /api/v1/catalog/books/{id}/stock` — изменение остатка: `{ "delta": 5, "reason": "Поступление" }`. Нельзя получить отрицательный остаток.
- `GET /api/v1/catalog/books/{id}/stock-history` — история движения (admin/manager).

ISBN-10 и ISBN-13 проверяются по контрольной сумме.

## Справочники
Authors, categories, publishers поддерживают GET/POST/PATCH/DELETE. Удаление справочника запрещено, если он связан с книгами.

## Примеры
```json
{
  "title": "Пример книги",
  "price": 650,
  "stock_quantity": 12,
  "author_ids": [1],
  "category_ids": [1],
  "publisher_id": 1,
  "isbn": "9780306406157"
}
```

```json
{ "delta": -2, "reason": "Списание поврежденных экземпляров" }
```
