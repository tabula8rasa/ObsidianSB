---
title: "CORS — Origin, SOP и безопасность браузера"
aliases:
  - CORS
  - Cross-Origin Resource Sharing
tags:
  - web
  - http
  - backend
  - security
  - browser
---

# CORS — от сетевых основ до механизма безопасности браузера

**CORS (Cross-Origin Resource Sharing)** — механизм HTTP-заголовков, посредством которого сервер сообщает браузеру, каким сторонним Origin разрешено получать доступ к его ответам.

> [!important] Главная идея
> CORS реализован на прикладном уровне: сервер сообщает разрешения через HTTP-заголовки, а браузер проверяет их и ограничивает доступ JavaScript к ответу. CORS не является механизмом аутентификации, авторизации или фильтрации TCP-соединений.

## Содержание

1. [[#1. Как устроено простое веб-приложение]]
2. [[#2. Что такое Origin]]
3. [[#3. Same-Origin Policy (SOP)]]
4. [[#4. Как работает CORS на уровне HTTP]]
5. [[#5. Почему curl работает, а браузер — нет]]
6. [[#6. Preflight — предварительный OPTIONS-запрос]]
7. [[#7. Основные HTTP-заголовки CORS]]
8. [[#9. Cookie, credentials и связь с CORS]]
---

## 1. Как устроено простое веб-приложение

Представим приложение с двумя серверами:

- `https://frontend.com` — отдаёт HTML, CSS и JavaScript.
- `https://api.com` — принимает HTTP-запросы, выполняет бизнес-логику и возвращает данные.

```mermaid
flowchart TD
    subgraph Browser["Браузер пользователя"]
        Doc["Документ: frontend.com"]
        JS["Исполняемый JavaScript"]
        HTTP["HTTP-клиент браузера"]
        Doc --> JS --> HTTP
    end
    Front["Frontend-сервер<br/>frontend.com"]
    API["Backend-сервер<br/>api.com"]
    DB[("PostgreSQL")]
    Front -->|"HTML + CSS + JS"| Doc
    HTTP -->|"GET /users"| API
    API -->|"HTTP-ответ + JSON"| HTTP
    API <--> DB
```

Последовательность действий:

1. Пользователь открывает `https://frontend.com`.
2. Браузер отправляет HTTP-запрос на frontend-сервер.
3. Frontend возвращает HTML, CSS и JavaScript или ссылки на соответствующие файлы.
4. Браузер строит документ страницы и исполняет JavaScript.
5. JavaScript может вызывать функции браузера для отправки HTTP-запросов, например `fetch()`.
6. Backend обрабатывает запрос, взаимодействует с базой данных и возвращает HTTP-ответ.
7. Браузер решает, предоставить ли JavaScript доступ к ответу.

### JavaScript не управляет сетевым стеком напрямую

При вызове:

```javascript
fetch("https://api.com/users")
```

JavaScript обращается к API браузера. Именно браузер организует HTTP-обмен, управляет cookie, устанавливает необходимые заголовки и применяет свои политики безопасности.

---

## 2. Что такое Origin

**Origin** — источник веб-документа, определяемый тремя компонентами:

```text
https://example.com:443
  │         │        │
scheme     host     port
```

- **Scheme** — схема URL: `http`, `https`.
- **Host** — хост, например `example.com`.
- **Port** — порт, например `443`.

Для HTTPS порт по умолчанию — 443, для HTTP — 80.

Если хотя бы один из трёх компонентов отличается, Origin различаются.

Исходный Origin: `https://example.com`.

| URL | Same-origin? | Причина |
|---|---|---|
| `https://example.com/users` | Да | Изменился только путь |
| `https://example.com/accounts?id=10` | Да | Путь и параметры не входят в Origin |
| `https://example.com:443` | Да | Порт HTTPS по умолчанию |
| `http://example.com` | Нет | Другая схема |
| `https://api.example.com` | Нет | Другой хост |
| `https://example.com:8080` | Нет | Другой порт |
| `https://api.com` | Нет | Другой хост |

### Origin относится к контексту исполнения, а не к URL JS-файла

Представим HTML-документ, загруженный с `https://frontend.com`:

```html
<script src="https://cdn.com/script.js"></script>
```

Обычный внешний скрипт, успешно загруженный и исполненный внутри этого документа, работает в контексте `https://frontend.com`, а не `https://cdn.com`.

При вызове из него:

```javascript
fetch("https://api.com/users")
```

браузер использует Origin документа:

```http
Origin: https://frontend.com
```

> [!note]
> Под Origin JavaScript в этой заметке понимается Origin контекста, в котором исполняется код, а не адрес сервера, с которого скачан файл. Здесь рассматриваются обычные веб-документы с HTTP(S)-адресами.

### Same-origin запрос

Если страница находится на `https://frontend.com`, а код выполняет:

```javascript
fetch("https://frontend.com/users")
```

CORS-проверка не нужна. Это запрос к тому же Origin.

JavaScript может обработать ответ, обновить DOM (элементы страницы), отправить форму и обратиться к серверу. Аутентификация, авторизация, CSP и другие независимые политики при этом продолжают действовать.

---

## 3. Same-Origin Policy (SOP)

**SOP (Same-Origin Policy)** — политика изоляции источников в браузере. Она ограничивает доступ к данным и документам других Origin.

### Зачем нужна SOP

Представим:

- Пользователь авторизован на `https://bank.com`.
- Браузер хранит сессионную cookie банка.
- Пользователь открывает в другой вкладке `https://evil.com`.
- JavaScript вредоносного сайта пытается получить банковские данные.

```mermaid
flowchart LR
    Evil["JS: evil.com"] -->|"Запрос через браузер"| Bank["bank.com"]
    Bank -->|"HTTP-ответ"| Browser["Браузер"]
    Browser -->|"SOP/CORS: доступ запрещён"| Block["JS не видит данные"]
```

Если запрос содержит действительные учётные данные, а браузер разрешает произвольное межсайтовое чтение ответов, вредоносный сайт получает доступ к конфиденциальным данным пользователя.

SOP защищает эту границу.

### Где появляется CORS

Современные приложения разделяют frontend и backend:

```text
https://frontend.com  →  https://api.com
```

У них разные Origin, но они должны взаимодействовать.

**CORS — контролируемый способ разрешить чтение ответов между Origin, для которых SOP по умолчанию ограничивает такой доступ.**

SOP не означает абсолютный запрет всех межсайтовых запросов. Например, HTML-формы, изображения и некоторые запросы JavaScript могут отправляться к другим Origin. Ограничение чтения ответа не равнозначно ограничению отправки запроса.

---

## 4. Как работает CORS на уровне HTTP

Пусть:

- Frontend: `https://frontend.com`.
- Backend: `https://api.com`.

JavaScript:

```javascript
fetch("https://api.com/users")
    .then(response => response.json())
    .then(data => console.log(data))
    .catch(error => console.error(error))
```

Браузер формирует HTTP-запрос (упрощённое представление HTTP/1.1):

```http
GET /users HTTP/1.1
Host: api.com
Origin: https://frontend.com
```

- `Host` — адрес целевого HTTP-сервера.
- `Origin` — источник контекста, инициировавшего запрос.

### Сценарий A. Сервер разрешает Origin

Ответ:

```http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://frontend.com

{"users": ["Alex", "John"]}
```

Браузер проверяет заголовок:

```http
Access-Control-Allow-Origin: https://frontend.com
```

Если CORS-проверки пройдены, JavaScript получает объект `Response` и может прочитать тело ответа.

### Сценарий B. Сервер не разрешает Origin

Ответ:

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"users": ["Alex", "John"]}
```

Заголовок `Access-Control-Allow-Origin` отсутствует.

- HTTP-запрос был отправлен.
- Backend обработал запрос.
- Backend сформировал успешный HTTP-ответ.
- Браузер получил ответ, но не предоставил его JavaScript.
- Вызов `fetch()` завершается ошибкой, которую JavaScript видит как сетевую ошибку.

Браузеру не требуется полностью загрузить и сохранить тело ответа, чтобы принять решение о блокировке. Он может прекратить его обработку после проверки заголовков.

```mermaid
sequenceDiagram
    participant JS as JavaScript
    participant B as Браузер
    participant API as Backend
    JS->>B: fetch(URL)
    B->>API: GET + Origin
    API-->>B: 200 OK + HTTP-заголовки
    alt CORS-проверка пройдена
        B-->>JS: Response
    else CORS-проверка не пройдена
        B-->>JS: TypeError / network error
    end
```

> [!important] CORS-ошибка и HTTP-ошибка — разные вещи
> Сервер может успешно выполнить запрос и вернуть 200 OK, но JavaScript не получит ответ. Кроме того, если CORS-проверки пройдены, JavaScript может получить даже ответ с HTTP-статусом 401, 403 или 500. Сам по себе HTTP-статус не определяет результат CORS.

---

## 5. Почему curl работает, а браузер — нет

Один и тот же API можно вызвать напрямую:

```bash
curl -i https://api.com/users
```

И получить JSON, даже если сервер не возвращает CORS-заголовки.

| HTTP-клиент | Применяет браузерную CORS-политику |
|---|---|
| Chrome / Firefox | Да |
| JavaScript через браузерный fetch() | Да |
| curl | Нет |
| Python requests / httpx | Нет |
| Postman Desktop | Нет |
| Серверное приложение | Нет, если отдельно не реализует аналогичные ограничения |

### Можно ли подделать Origin?

Да. Произвольный HTTP-клиент может сформировать такой запрос:

```bash
curl -i https://api.com/users \
  -H "Origin: https://frontend.com"
```

Сервер получит заголовок `Origin`, который задал отправитель.

Из этого следует:

- Origin не доказывает личность клиента.
- Origin не является токеном авторизации.
- CORS не запрещает произвольным HTTP-клиентам обращаться к серверу.
- Сервер не должен предоставлять доступ к закрытым данным только потому, что заголовок Origin входит в список разрешённых.

### Почему тогда CORS имеет смысл?

В обычном браузере JavaScript стороннего сайта не может свободно установить поддельный `Origin` через `fetch()`, потому что браузер управляет этим заголовком.

Злоумышленник может изменить заголовки в собственном HTTP-клиенте, но не получает от этого доступ к сессионным cookie, хранящимся в браузере жертвы.

> [!important]
> CORS — не слабая аутентификация, а механизм защиты пользователя браузера от неразрешённого чтения ответов между разными Origin. Он решает другую задачу.

---

## 6. Preflight — предварительный OPTIONS-запрос

В предыдущем примере GET-запрос был отправлен сразу. Но для некоторых cross-origin запросов браузер сначала выполняет **preflight** — предварительную проверку разрешений.

### Запрос без preflight

Чтобы запрос через `fetch()` не требовал preflight по стандартным условиям:

- Метод должен быть GET, HEAD или POST.
- Установленные приложением заголовки должны удовлетворять правилам CORS-safelisted request headers.
- Если задан `Content-Type`, его тип должен быть одним из:
  - `application/x-www-form-urlencoded`;
  - `multipart/form-data`;
  - `text/plain`.
- Не должны срабатывать дополнительные условия, требующие preflight (например, использование потокового тела запроса).

Такие запросы часто называют **simple requests**.

### Запрос с preflight

JavaScript отправляет POST с JSON:

```javascript
fetch("https://api.com/users", {
    method: "POST",
    headers: {
        "Content-Type": "application/json"
    },
    body: JSON.stringify({ name: "Alex" })
})
```

`application/json` не входит в список разрешённых для простого запроса типов содержимого.

Сначала браузер отправляет:

```http
OPTIONS /users HTTP/1.1
Host: api.com
Origin: https://frontend.com
Access-Control-Request-Method: POST
Access-Control-Request-Headers: content-type
```

Сервер отвечает:

```http
HTTP/1.1 204 No Content
Access-Control-Allow-Origin: https://frontend.com
Access-Control-Allow-Methods: POST
Access-Control-Allow-Headers: Content-Type
Access-Control-Max-Age: 600
```

После успешного preflight браузер отправляет основной запрос:

```http
POST /users HTTP/1.1
Host: api.com
Origin: https://frontend.com
Content-Type: application/json

{"name":"Alex"}
```

И сервер возвращает:

```http
HTTP/1.1 201 Created
Content-Type: application/json
Access-Control-Allow-Origin: https://frontend.com

{"name":"Alex"}
```

Основной ответ также обязан пройти CORS-проверку.

```mermaid
sequenceDiagram
    participant B as Браузер
    participant API as Backend
    B->>API: OPTIONS /users + Origin + Method + Headers
    API-->>B: Allow-Origin + Allow-Methods + Allow-Headers
    alt Preflight успешен
        B->>API: POST /users + JSON
        API-->>B: 201 Created + CORS headers
        Note over B: Проверка основного ответа
    else Preflight не пройден
        Note over B: POST не отправляется
    end
```

### Когда ещё возникает preflight

Примеры:

- Cross-origin PUT, PATCH, DELETE.
- Заголовок `Authorization`, установленный JavaScript.
- Пользовательский заголовок `X-Request-ID`.
- POST с `Content-Type: application/json`.

Результат успешного preflight может быть сохранён в специальном браузерном кэше. `Access-Control-Max-Age` задаёт срок разрешения в секундах, а браузер может ограничивать максимальный срок.

### Главное отличие двух сценариев

| Без preflight | С preflight |
|---|---|
| Сразу отправляется основной запрос | Сначала отправляется OPTIONS |
| При провале CORS JavaScript не получает ответ | При провале preflight основной запрос не отправляется |
| Возможен побочный эффект на сервере | Основной запрос не выполняется, пока разрешение не получено |

---

## 7. Основные HTTP-заголовки CORS

### Заголовки запроса

| Заголовок | Назначение |
|---|---|
| `Origin` | Origin источника запроса |
| `Access-Control-Request-Method` | Метод, который браузер планирует использовать после preflight |
| `Access-Control-Request-Headers` | Заголовки, которые браузер планирует использовать после preflight |

### Заголовки ответа

| Заголовок | Назначение |
|---|---|
| `Access-Control-Allow-Origin` | Разрешённый Origin или звёздочка для подходящего запроса без credentials |
| `Access-Control-Allow-Methods` | Разрешённые методы |
| `Access-Control-Allow-Headers` | Разрешённые заголовки запроса |
| `Access-Control-Allow-Credentials` | Разрешение доступа к ответу при использовании credentials; значение `true` |
| `Access-Control-Expose-Headers` | Дополнительные заголовки ответа, доступные JavaScript |
| `Access-Control-Max-Age` | Время кэширования результата preflight в секундах |

### Wildcard

```http
Access-Control-Allow-Origin: *
```

Для подходящего CORS-запроса, credentials mode которого не равен `include`, это разрешает чтение ответа из любого Origin.

При `credentials: "include"` необходимо указать конкретный Origin, а не `*`, и вернуть:

```http
Access-Control-Allow-Origin: https://frontend.com
Access-Control-Allow-Credentials: true
```

Заголовок Allow-Origin не принимает список Origin через запятую. Сервер с несколькими разрешёнными Origin проверяет входящий Origin и возвращает одно подходящее значение. Если ответ зависит от этого заголовка, следует учитывать HTTP-кэширование с помощью `Vary: Origin`.

---

## 9. Cookie, credentials и связь с CORS

### 9.1. Как браузер получает cookie

Пользователь авторизовался на сайте `https://bank.com`.

В ответе сервер устанавливает cookie:

```http
HTTP/1.1 200 OK
Set-Cookie: session_id=abc123; HttpOnly; Secure; SameSite=None; Path=/
```

Браузер сохраняет имя cookie, её значение и атрибуты.

При подходящем последующем HTTP-запросе браузер формирует:

```http
GET /accounts HTTP/1.1
Host: bank.com
Cookie: session_id=abc123
```

Backend по идентификатору сессии находит пользователя.

Атрибуты вроде `HttpOnly`, `Secure`, `SameSite` не передаются обратно внутри заголовка Cookie. Они используются браузером при принятии решения о хранении и отправке.

### 9.2. Может ли evil.com получить cookie другого сайта?

Напрямую — нет. Cookie банка не становится доступной в `document.cookie` у страницы с независимого домена `evil.com`.

Но есть разница между:

1. **Чтением cookie самим JavaScript.**
2. **Автоматическим включением cookie браузером в HTTP-запрос.**

JavaScript вредоносного сайта может инициировать запрос к банку:

```javascript
fetch("https://bank.com/accounts", {
    credentials: "include"
})
```

Параметр `credentials: "include"` позволяет браузеру использовать подходящие учётные данные в cross-origin запросе.

Если конкретная cookie подходит по домену, пути, Secure, SameSite и другим политикам браузера, браузер сам добавит её:

```http
GET /accounts HTTP/1.1
Host: bank.com
Origin: https://evil.com
Cookie: session_id=abc123
```

```mermaid
sequenceDiagram
    participant JS as JS на evil.com
    participant B as Браузер
    participant Bank as bank.com
    JS->>B: fetch(accounts, credentials: include)
    Note over B: Проверка применимости cookie
    B->>Bank: GET + подходящая session cookie
    Note over Bank: Проверка сессии
    Bank-->>B: HTTP-ответ
    Note over B: Проверка CORS
    B-->>JS: Ошибка при отсутствии разрешения
```

Это условный пример для случая, в котором политики cookie позволяют отправку. Блокировка third-party cookies и другие браузерные правила способны запретить её независимо от CORS.

Злоумышленник не прочитал cookie. Браузер использовал её в запросе самостоятельно.

### 9.3. Что означает credentials в fetch()

| Значение | Поведение |
|---|---|
| `omit` | Не использовать автоматически добавляемые учётные данные; игнорировать Set-Cookie в ответе |
| `same-origin` | Использовать учётные данные для same-origin запросов; значение по умолчанию |
| `include` | Разрешить использование учётных данных в том числе для cross-origin запросов, если остальные политики это допускают |

### 9.4. Почему CORS остаётся важным

Если банк возвращает ответ с данными, но не предоставляет CORS-разрешение для `evil.com`, JavaScript вредоносной страницы не может прочитать его.

Для чтения cross-origin ответа при `credentials: "include"` требуются:

```http
Access-Control-Allow-Origin: https://frontend.com
Access-Control-Allow-Credentials: true
```

Эти заголовки не заставляют браузер отправлять cookie: за отправку отвечают независимые правила, включая credentials mode и атрибуты cookie.

**CORS контролирует доступ JavaScript к ответу. Cookie-политики контролируют использование cookie.**
