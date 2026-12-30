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
8. [[#8. Настройка CORS в FastAPI]]
9. [[#9. Cookie, credentials и связь с CORS]]
10. [[#10. SameSite — политика отправки cookie]]
11. [[#11. HttpOnly, Secure и остальные атрибуты cookie]]
12. [[#12. CORS, аутентификация, авторизация и CSRF]]
13. [[#13. Итоговая модель]]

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

## 8. Настройка CORS в FastAPI

Пример backend на Python:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://frontend.com"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
    allow_credentials=True,
)


@app.get("/users")
def get_users():
    return {"users": ["Alex", "John"]}
```

`CORSMiddleware`:

- Проверяет входящий заголовок `Origin`.
- Обрабатывает preflight-запросы.
- Добавляет необходимые CORS-заголовки в HTTP-ответы.

Здесь `allow_credentials=True` включён для сценария с cookie, рассматриваемого в следующем разделе. Если такой доступ не нужен, включать его не требуется.

> [!warning]
> Эта конфигурация не реализует аутентификацию и авторизацию. Эндпоинт из примера публичный. CORS не делает его закрытым.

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

---

## 10. SameSite — политика отправки cookie

`SameSite` — атрибут cookie, который сервер задаёт в `Set-Cookie`, а браузер сохраняет и применяет.

```http
Set-Cookie: session_id=abc123; Secure; HttpOnly; SameSite=Lax
```

### 10.1. Site и Origin — разные сущности

Для обычных HTTP(S)-сайтов:

- **Origin** = схема + хост + порт.
- **Site** = схема + регистрируемый домен (например, `example.com`).

Регистрируемый домен учитывает публичный суффикс: для `a.example.co.uk` это `example.co.uk`. Порт не входит в Site.

| Сравниваемые адреса | Same-site | Same-origin |
|---|---|---|
| `https://example.com` и `https://api.example.com` | Да | Нет |
| `https://example.com:3000` и `https://example.com:8000` | Да | Нет |
| `https://example.com` и `http://example.com` | Нет | Нет |
| `https://example.com` и `https://evil.com` | Нет | Нет |

Следовательно, запрос может одновременно быть **cross-origin** и **same-site**.

### 10.2. Режимы SameSite

| Режим | Поведение браузера |
|---|---|
| `Strict` | Cookie используется только в same-site контексте |
| `Lax` | Same-site контексты + межсайтовая навигация верхнего уровня с безопасным методом, например GET |
| `None` | Разрешены cross-site контексты при соблюдении остальных политик; требуется Secure |

Примеры, если cookie подходит по домену, пути, Secure и другим условиям:

| Сценарий | Strict | Lax | None |
|---|---|---|---|
| Same-site запрос | Да | Да | Да |
| Cross-site fetch() с credentials: include | Нет | Нет | Да* |
| Переход по внешней ссылке на сайт (GET) | Нет | Да | Да* |
| Cross-site POST через форму | Нет | Нет | Да* |

\* Отправка зависит от остальных политик браузера, в том числе ограничений third-party cookies.

Явный атрибут `SameSite=Lax` следует отличать от браузерного режима по умолчанию при отсутствии SameSite: для него существуют дополнительные условия и исключения.

### 10.3. Пример: общая доменная зона, но разные Origin

- `https://frontend.example.com`
- `https://api.example.com`

Оба адреса принадлежат одному Site: `https://example.com`.

Но Origin отличаются, поэтому:

- Для чтения ответа API требуется CORS.
- SameSite=Strict сам по себе не запрещает отправку подходящей cookie.
- Для cross-origin fetch с cookie необходимо указать `credentials: "include"`.
- Cookie должна подходить к целевому хосту `api.example.com`.

---

## 11. HttpOnly, Secure и остальные атрибуты cookie

### 11.1. HttpOnly

```http
Set-Cookie: session_id=abc123; HttpOnly
```

Запрещает JavaScript доступ к cookie через браузерные API, например:

```javascript
console.log(document.cookie)
```

Session cookie с атрибутом HttpOnly не будет присутствовать в результате.

Но браузер по-прежнему может отправить её на подходящий сервер:

```http
Cookie: session_id=abc123
```

**Назначение:** ограничить кражу значения сессионной cookie при XSS (внедрении вредоносного JavaScript в доверенную страницу).

HttpOnly сам по себе не предотвращает XSS. Вредоносный код внутри доверенного Origin всё ещё может инициировать авторизованные HTTP-запросы и работать с доступными этому Origin ответами.

### 11.2. Secure

```http
Set-Cookie: session_id=abc123; Secure
```

Ограничивает передачу cookie защищённым соединением HTTPS. Для обычных незащищённых HTTP-соединений такая cookie не отправляется. Браузеры предусматривают особую обработку localhost.

| Целевой URL | Может ли быть отправлена Secure cookie |
|---|---|
| `https://bank.com` | Да, при выполнении остальных условий |
| `http://bank.com` | Нет |

Secure сам по себе не запрещает JavaScript читать cookie и не заменяет HttpOnly.

### 11.3. Остальные атрибуты

| Атрибут | Что определяет |
|---|---|
| `Domain` | Хосты, на которые распространяется cookie; без Domain cookie привязана к установившему её хосту |
| `Path` | URL-пути, для которых cookie применяется |
| `HttpOnly` | Запрет доступа к cookie через JavaScript |
| `Secure` | Передача cookie по защищённому соединению |
| `SameSite` | Допустимый межсайтовый контекст отправки |
| `Max-Age` | Срок хранения cookie в секундах |
| `Expires` | Абсолютный срок окончания действия cookie |

Пример:

```http
Set-Cookie: session_id=abc123; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=3600
```

Сервер отправляет браузеру правила, а браузер сохраняет и соблюдает их. При этом действительность самой сессии проверяется сервером независимо от срока хранения cookie.

---

## 12. CORS, аутентификация, авторизация и CSRF

### 12.1. CORS не заменяет серверную безопасность

Настройка:

```python
allow_origins=["https://frontend.com"]
```

не означает, что к API может обращаться только `frontend.com`.

Любой HTTP-клиент способен отправить запрос на этот API и установить собственный заголовок Origin.

Поэтому backend должен независимо проверять:

- **Аутентификацию:** кто выполняет запрос?
- **Авторизацию:** разрешено ли этому пользователю указанное действие?
- Действительность и срок жизни сессии или токена.
- Корректность входных данных.
- Ограничения частоты запросов, если они требуются приложению.

### 12.2. Почему CORS не является полной защитой от CSRF

**CSRF (Cross-Site Request Forgery)** — инициирование нежелательного запроса от имени пользователя, чьи учётные данные автоматически используются браузером.

Вредоносному сайту не обязательно читать ответ. Достаточно вызвать изменение состояния на сервере.

Представим, что:

- Пользователь авторизован в целевом сервисе.
- Вредоносная страница инициирует запрос, который не требует preflight.
- Браузер добавляет действительную cookie, если политики это допускают.
- Backend принимает запрос без проверки его легитимности.

Backend может выполнить операцию, даже если CORS запретит JavaScript прочитать ответ.

```mermaid
sequenceDiagram
    participant E as Чужой сайт
    participant B as Браузер
    participant API as Backend
    E->>B: Инициировать действие
    B->>API: Запрос с подходящей cookie
    Note over API: Изменение состояния
    API-->>B: Ответ без CORS-разрешения
    B-->>E: Доступ к ответу запрещён
    Note over API: Изменение уже выполнено
```

Следовательно:

- CORS ограничивает чтение ответа и блокирует основной запрос при неуспешном preflight.
- CORS не гарантирует, что любой нежелательный запрос не будет отправлен и обработан.
- SameSite ограничивает автоматическую отправку cookie в cross-site контекстах.
- CSRF-защита предназначена для предотвращения нежелательных действий от имени пользователя.

Для cookie-аутентификации применяются CSRF-токены, проверка происхождения запроса на backend и корректная настройка SameSite. GET и HEAD не должны выполнять изменения состояния приложения.

### 12.3. Независимые механизмы безопасности

| Механизм | Основная задача |
|---|---|
| HTTPS (TLS) | Защита данных при передаче |
| Аутентификация | Установление личности |
| Авторизация | Проверка права на действие и доступ к данным |
| SOP | Изоляция веб-источников |
| CORS | Контролируемое разрешение чтения HTTP-ответов между разными Origin |
| SameSite | Ограничение использования cookie в cross-site контекстах |
| HttpOnly | Ограничение чтения cookie через JavaScript |
| Secure | Ограничение передачи cookie незащищённым соединением |
| CSRF-защита | Предотвращение нежелательных действий от имени пользователя |
| XSS-защита | Предотвращение исполнения внедрённого вредоносного кода |

---

## 13. Итоговая модель

```mermaid
flowchart TD
    JS["JavaScript внутри веб-документа"] --> R["Вызов fetch()"]
    R --> O{"Cross-origin?"}
    O -->|"Нет"| C["Проверка правил отправки cookie"]
    O -->|"Да"| P{"Нужен preflight?"}
    P -->|"Да"| OPT["OPTIONS"]
    OPT --> AL{"Разрешение получено?"}
    AL -->|"Нет"| F["Ошибка / основной запрос не отправлен"]
    AL -->|"Да"| C
    P -->|"Нет"| C
    C --> HTTP["Основной HTTP-запрос"]
    HTTP --> API["Backend: аутентификация, авторизация и обработка"]
    API --> RES["HTTP-ответ"]
    RES --> CHECK{"Нужна CORS-проверка?"}
    CHECK -->|"Нет"| OK["Ответ доступен JS"]
    CHECK -->|"Да"| AL2{"Проверка пройдена?"}
    AL2 -->|"Да"| OK
    AL2 -->|"Нет"| ERR["Ответ недоступен JS"]
```

> [!summary] Что необходимо запомнить
> - Origin — схема, хост и порт.
> - Один и тот же хост на разных портах означает разные Origin.
> - Origin внешнего JS-файла не определяет Origin его исполнения внутри документа.
> - SOP ограничивает доступ к данным других Origin.
> - CORS позволяет серверу явно разрешить такой доступ.
> - CORS проверяет браузер, а не сам TCP/IP или HTTP-протокол.
> - Без preflight запрос может быть выполнен, даже если JavaScript не получит ответ.
> - При неуспешном preflight основной запрос не отправляется.
> - Origin можно подделать в произвольном HTTP-клиенте.
> - JavaScript не обязан знать cookie, чтобы браузер включил её в запрос.
> - SameSite, HttpOnly и Secure — самостоятельные атрибуты cookie, а не части CORS.
> - CORS не заменяет аутентификацию, авторизацию и CSRF-защиту.

**Итог: SOP устанавливает ограничения, сервер через CORS сообщает разрешения, браузер обеспечивает их соблюдение. Backend самостоятельно проверяет право пользователя на каждое защищённое действие.**

