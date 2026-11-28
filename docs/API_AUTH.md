# Authentication API

Base: `/api/v1`

## Register
`POST /auth/register`
```json
{"email":"new@example.com","password":"Password123","first_name":"Имя","last_name":"Фамилия"}
```
Creates a customer account and returns a bearer access token.

## Login
`POST /auth/login`
```json
{"email":"reader@bookstore.local","password":"Reader123!"}
```

## Current user
`GET /auth/me` — requires `Authorization: Bearer <token>`

## Profile update
`PATCH /auth/me`
```json
{"first_name":"Имя","last_name":"Фамилия","phone":"+7 900 000-00-00"}
```

## Password change
`POST /auth/change-password`
```json
{"current_password":"old-password","new_password":"new-password"}
```

## Demo accounts
`GET /auth/demo-accounts` returns local demo credentials only when `DEMO_MODE=true`.

Roles: `admin`, `manager`, `customer`.
Admin may manage user statuses and role assignment. Admin/manager can list users.
