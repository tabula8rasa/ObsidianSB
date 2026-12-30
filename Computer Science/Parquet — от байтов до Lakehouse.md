---
title: "Apache Parquet — от байтов до Lakehouse"
aliases:
  - Parquet
  - Apache Parquet internals
tags:
  - data-engineering
  - storage
  - parquet
  - spark
  - lakehouse
  - file-formats
---

# Apache Parquet — от байтов до Lakehouse

> [!abstract] Главная идея
> Parquet — бинарный колоночный формат хранения табличных и вложенных данных. Он хранит значения по физическим листовым колонкам внутри групп строк, кодирует и сжимает их по страницам, а в конце файла размещает метаданные, позволяющие найти и исключить ненужные части файла ещё до декодирования значений. Это формат хранения, а не база данных, не вычислительный движок и не формат таблицы Lakehouse.

Заметка выстроена снизу вверх: логические данные → бинарные структуры → schema и уровни вложенности → encoding → compression → запись → чтение → оптимизация → распределённое выполнение → Lakehouse. Включены практические лабораторные работы на Python/PyArrow, воспроизводимые примеры и источник спецификации для каждого уровня.

## Оглавление

- [[#1. Зачем нужен Parquet]]
- [[#2. От логической таблицы к физическому файлу]]
- [[#3. Бинарная структура файла]]
- [[#4. Footer и Thrift]]
- [[#5. Схема и типы данных]]
- [[#6. Вложенные данные — Dremel encoding]]
- [[#7. Column chunk и страницы]]
- [[#8. Encoding — представление значений]]
- [[#9. Compression — сжатие байтов]]
- [[#10. Полный путь записи CSV → Parquet]]
- [[#11. Полный путь чтения SELECT]]
- [[#12. Статистика, индексы и data skipping]]
- [[#13. Практикум — разбор реального файла]]
- [[#14. Практикум — сравнение кодировок и сжатия]]
- [[#15. Размеры файлов, row group и page]]
- [[#16. S3, HDFS, Spark и Greenplum]]
- [[#17. Iceberg, Delta Lake и другие форматы таблиц]]
- [[#18. Schema evolution, корректность и ограничения]]
- [[#19. Сравнение форматов]]
- [[#20. Чек-лист диагностики и вопросы на интервью]]
- [[#21. Первичные источники]]

---

# 1. Зачем нужен Parquet

## 1.1. Row-oriented и column-oriented storage

Представим таблицу:

| id | region | amount |
|---:|---|---:|
| 1 | EU | 10 |
| 2 | EU | 20 |
| 3 | US | 100 |
| 4 | US | 130 |

Логическая таблица одна и та же. Различие — в физическом порядке хранения.

**Построчное представление** (упрощённая модель):

```text
[1, EU, 10] [2, EU, 20] [3, US, 100] [4, US, 130]
```

**Колоночное представление:**

```text
id:     [1, 2, 3, 4]
region: [EU, EU, US, US]
amount: [10, 20, 100, 130]
```

Запрос:

```sql
SELECT SUM(amount)
FROM orders;
```

В строковом представлении значения `amount` перемежаются с остальными полями. В Parquet движок может прочитать только column chunks колонки `amount`. Не требуется десериализовать `id` и `region`.

Запрос:

```sql
SELECT region, SUM(amount)
FROM orders
WHERE id > 2
GROUP BY region;
```

Здесь нужны три колонки: `id` для фильтра, `region` для группировки, `amount` для агрегации. Даже если `id` отсутствует в SELECT, это не означает, что он не нужен читателю.

## 1.2. Почему колоночность помогает сжимать данные

- В одной колонке значения принадлежат одному физическому типу.
- Категориальные строки повторяются.
- Даты и идентификаторы могут быть отсортированы или иметь малые дельты.
- NULL можно хранить посредством уровней, не записывая payload отсутствующих значений.
- Однородные последовательности создают условия для словарей, RLE, delta encoding и byte stream split.
- После decoding движок получает колонки или batches, пригодные для векторизованного выполнения.

> [!important]
> Сама колоночность не обещает ни заданного коэффициента сжатия, ни заданного ускорения. Результат зависит от распределения данных, структуры файлов, кодеков, фильтров, I/O и reader implementation.

## 1.3. Чем Parquet не является

| Сущность | Задача |
|---|---|
| Parquet | Persisted file format: схема, значения, метаданные, кодирование |
| CSV | Текстовое представление записей |
| Arrow | Колоночное представление данных в памяти и формат обмена |
| Spark / Trino / DuckDB | Выполнение запросов и преобразований |
| S3 / HDFS | Размещение и получение байтов |
| Iceberg / Delta Lake | Управление наборами файлов, версиями таблиц и транзакциями |
| Glue Data Catalog | Каталог схем и расположений объектов |

В отличие от таблицы PostgreSQL файл Parquet не содержит MVCC heap tuples, WAL, buffer manager, secondary B-tree indexes и механизма конкурентных транзакций.

---

# 2. От логической таблицы к физическому файлу

## 2.1. Иерархия

```text
Parquet file
├── Row group 0 — rows 0..3
│   ├── Column chunk: id
│   │   ├── Data page 0
│   │   └── Data page 1
│   ├── Column chunk: region
│   │   ├── Dictionary page (optional)
│   │   ├── Data page 0
│   │   └── Data page 1
│   └── Column chunk: amount
│       └── Data page 0
├── Row group 1 — rows 4..7
│   ├── Column chunk: id
│   ├── Column chunk: region
│   └── Column chunk: amount
└── File metadata + footer trailer
```

| Уровень | Что представляет | Роль |
|---|---|---|
| File | Самостоятельный объект хранения | Схема, метаданные, группы строк |
| Row group | Горизонтальный диапазон логических строк | Гранулярность статистики, параллелизма и исключения групп |
| Column chunk | Значения одного физического leaf field в одной группе | Чтение выбранной колонки, собственный codec и encodings |
| Page | Последовательность уровней и/или значений одного chunk | Кодирование, сжатие, декодирование |
| Value | Физическое значение или запись уровней | Элемент логического столбца |

Для вложенных структур выражение «один chunk на колонку» означает **один chunk на физическую листовую колонку**, а не на произвольный top-level STRUCT.

## 2.2. Как совмещаются строки и колонки

Пусть 8 строк разбиты на две группы:

```text
                    ROW GROUP 0          ROW GROUP 1
Row ordinal:        0  1  2  3           4   5   6   7

id chunk:           1  2  3  4           5   6   7   8
region chunk:       EU EU EU EU          US  US  US  US
amount chunk:       10 20 ∅  40          100 110 ∅  130
```

В плоской схеме строка восстанавливается по позициям внутри row group. Для вложенных колонок используются definition и repetition levels; простой zip массивов физических значений уже не работает.

- Каждый row group представляет независимый диапазон строк.
- У соседних колонок нет требования иметь одинаковое число страниц или одинаковые границы страниц.
- У нескольких файлов одной таблицы нет общего встроенного идентификатора строки.
- Row group — не партиция таблицы, не Spark partition и не HDFS block.

[Спецификация понятий](https://parquet.apache.org/docs/concepts/)

---

# 3. Бинарная структура файла

## 3.1. Layout обычного незашифрованного файла

```text
Offset 0
+--------------------------------------+
| PAR1                                 | 4 bytes
+--------------------------------------+
| Row group 0, column chunks           |
|   PageHeader | page body             |
|   PageHeader | page body             |
|   ...                                |
+--------------------------------------+
| Row group 1, column chunks           |
|   ...                                |
+--------------------------------------+
| Optional indexes / bloom filters     |
| (actual permitted placement varies) |
+--------------------------------------+
| FileMetaData (Thrift Compact)         | M bytes
+--------------------------------------+
| M (uint32 little endian)              | 4 bytes
+--------------------------------------+
| PAR1                                 | 4 bytes
+--------------------------------------+ EOF
```

- `PAR1` = ASCII bytes `50 41 52 31`.
- Последние 8 байтов содержат длину сериализованного file metadata и конечную magic sequence.
- Footer length не включает собственные 4 байта и финальный magic.
- Column chunk состоит из последовательности физических страниц. Смещения для нужных структур находятся в metadata.
- Опциональные структуры не обязаны находиться именно в порядке, показанном на схеме. Reader пользуется смещениями из metadata.
- Для Parquet modular encryption с зашифрованным footer существует специальный layout с magic `PARE`. Приведённый алгоритм предназначен для обычного `PAR1`.

## 3.2. Как найти начало метаданных

Если S — размер файла в байтах, M — длина metadata:

```text
footer_start = S - 8 - M
footer_end   = S - 8   # exclusive
```

Пример из реального файла лабораторной работы:

```text
S = 1511
M = 994
footer_start = 1511 - 8 - 994 = 509

[0, 4)       PAR1
[4, 509)     column chunks (данные и headers)
[509, 1503)  FileMetaData
[1503, 1507) footer length
[1507, 1511) PAR1
```

У этого конкретного файла нет отдельно записанных page indexes и bloom filters.

## 3.3. Почему footer расположен в конце

Writer формирует страницы и группы последовательно. Точные offsets, compressed sizes, статистика и число строк становятся известны после обработки данных. В конце можно сериализовать окончательные метаданные без перезаписи начала файла.

Reader начинает навигацию с конца файла. Он не обязан читать payload всех chunks, чтобы узнать схему и расположение данных.

> [!note]
> На объектном хранилище это превращается в запрос размера объекта/metadata, затем range read хвоста. Реализация может запросить один большой диапазон хвоста, найти длину footer и дочитать недостающие байты. Логическая последовательность чтения не равна фиксированному числу сетевых запросов.

[File Format](https://parquet.apache.org/docs/file-format/)

---

# 4. Footer и Thrift

## 4.1. Footer — не JSON и не protobuf

Метаданные Parquet задаются Apache Thrift IDL — файлом `parquet.thrift`. На диске структуры сериализуются через `TCompactProtocol`.

```text
FileMetaData
├── version
├── schema: list<SchemaElement>
├── num_rows
├── row_groups: list<RowGroup>
│   ├── num_rows
│   ├── total_byte_size
│   ├── total_compressed_size (optional)
│   ├── sorting_columns (optional)
│   └── columns: list<ColumnChunk>
│       ├── file_path (optional)
│       ├── file_offset
│       ├── offset_index_offset / length (optional)
│       ├── column_index_offset / length (optional)
│       └── meta_data: ColumnMetaData
│           ├── type
│           ├── path_in_schema
│           ├── encodings
│           ├── codec
│           ├── num_values
│           ├── data_page_offset
│           ├── dictionary_page_offset (optional)
│           ├── total_compressed_size
│           ├── total_uncompressed_size
│           ├── statistics (optional)
│           └── bloom_filter_offset / length (optional)
├── key_value_metadata (optional)
├── created_by (optional)
└── column_orders (optional)
```

Схема выше — навигационная карта, а не исчерпывающая копия Thrift IDL.

## 4.2. Что означают ключевые поля

| Поле | Интерпретация |
|---|---|
| `schema` | Плоский depth-first список узлов дерева схемы |
| `num_rows` | Число логических строк всего файла |
| `RowGroup.num_rows` | Число логических строк в группе |
| `path_in_schema` | Путь от схемы к физическому leaf field |
| `num_values` | Число записей values/levels колонки, включая NULL-маркеры; у repeated поля не обязано совпадать с числом строк |
| `data_page_offset` | Абсолютное байтовое смещение первой data page в файле данных |
| `dictionary_page_offset` | Смещение dictionary page при наличии |
| `total_compressed_size` | Размер сжатых страниц chunk с их headers |
| `total_uncompressed_size` | Размер страниц chunk до compression, с headers; данные уже encoded |
| `codec` | Кодек column chunk |
| `encodings` | Набор кодировок, применённых к страницам chunk |
| `statistics` | Метаданные для safe pruning, включая bounds и null count при наличии |

Поле `ColumnChunk.file_offset` исторически имело неоднозначную семантику и не служит надёжной заменой `data_page_offset`/`dictionary_page_offset`. Для обычного chunk с dictionary начало данных берут по dictionary offset, иначе по data page offset.

`total_uncompressed_size` — не размер CSV, не размер Arrow Table в RAM и не сумма размеров Python-объектов.

## 4.3. TCompactProtocol на уровне байтов

Compact Protocol экономит место:

- Заголовок поля содержит compact type и, когда это возможно, разницу field ID с предыдущим полем.
- Signed integers кодируются ZigZag, после чего применяются varints.
- Varint хранит 7 бит payload на байт; старший бит показывает продолжение.
- Binary/string имеет длину и payload.
- List/struct имеют собственные компактные заголовки.
- Нулевой type STOP завершает структуру.

Пример первых шести байтов PageHeader первого data page из лабораторной работы:

```text
15 00 15 4c 15 42
```

Разбор:

| Bytes | Поле | Значение |
|---|---|---|
| `15 00` | Field 1: type, compact i32 | 0 = DATA_PAGE |
| `15 4c` | Field 2: uncompressed_page_size | ZigZag decode(0x4c) = 38 |
| `15 42` | Field 3: compressed_page_size | ZigZag decode(0x42) = 33 |

`0x15`: разница ID = 1, compact type = 5 (i32).

Для положительного числа ZigZag кодирует n как 2n. Обратное преобразование:

```python
def zigzag_decode(x: int) -> int:
    return (x >> 1) ^ -(x & 1)
```

Далее идут вложенные структуры PageHeader, включая соответствующий page-type header. Поля нельзя читать как фиксированный C struct с заранее заданными позициями.

## 4.4. Два уровня metadata

- **FileMetaData**: навигация по всему файлу, хранится в конце.
- **PageHeader**: описывает конкретную страницу и находится непосредственно перед её телом.

[Metadata](https://parquet.apache.org/docs/file-format/metadata/) · [parquet.thrift](https://github.com/apache/parquet-format/blob/master/src/main/thrift/parquet.thrift)

---

# 5. Схема и типы данных

## 5.1. Physical types

В Parquet ограниченный набор базовых представлений:

| Physical type | PLAIN-представление |
|---|---|
| BOOLEAN | Биты |
| INT32 | 4 bytes, little endian |
| INT64 | 8 bytes, little endian |
| INT96 | 12 bytes, legacy type; распространён для старых timestamps |
| FLOAT | 4 bytes, IEEE 754 |
| DOUBLE | 8 bytes, IEEE 754 |
| BYTE_ARRAY | 4-byte little-endian длина + байты |
| FIXED_LEN_BYTE_ARRAY | Фиксированное число байтов из type_length |

Это описание PLAIN encoding. Значение, записанное через dictionary или delta, физически выглядит иначе, но после decoding восстанавливается соответствующий physical type.

## 5.2. Logical types

Physical type отвечает: **какое базовое значение хранится**. Logical annotation отвечает: **как его интерпретировать**.

| Логический тип | Физическое представление |
|---|---|
| STRING (UTF-8) | BYTE_ARRAY |
| DATE | INT32 — дни с 1970-01-01 |
| TIME | INT32 для millis; INT64 для micros/nanos |
| TIMESTAMP | INT64 — millis/micros/nanos с параметром isAdjustedToUTC |
| DECIMAL(p,s) | INT32 / INT64 / BYTE_ARRAY / FIXED_LEN_BYTE_ARRAY при допустимой precision |
| INTEGER(bitWidth,isSigned) | INT32 или INT64 |
| UUID | FIXED_LEN_BYTE_ARRAY длины 16 |
| JSON | BYTE_ARRAY |
| LIST / MAP | Аннотированные group structures, физические листья имеют свои типы |

Примеры:

```text
DATE(2024-01-01) -> INT32(19723)
STRING("EU") -> BYTE_ARRAY(45 55)
DECIMAL(12,2), 123.45 -> unscaled integer 12345, scale 2
```

Для DECIMAL с byte-array представлением unscaled integer записывается в big-endian two's complement. Для INT32/INT64 PLAIN по-прежнему little endian. Precision ограничивает допустимые физические типы: INT32 — до 9 цифр, INT64 — до 18; FIXED_LEN_BYTE_ARRAY зависит от длины.

TIMESTAMP с `isAdjustedToUTC=true` описывает instant на временной шкале; при `false` — локальное время без привязки к timezone. Исходное название зоны (например, Europe/Berlin) сам logical type не хранит. Arrow может сохранить дополнительную информацию о собственной схеме в key-value metadata. Другие readers не обязаны её использовать.

В спецификации есть legacy `ConvertedType` и более выразительный `LogicalType`; совместимость зависит от поддержки конкретных типов движком.

## 5.3. Required, optional, repeated

```text
message order {
  required int64 id;
  optional binary region (STRING);
  optional int64 amount;
}
```

- REQUIRED — поле должно присутствовать, если его родитель существует.
- OPTIONAL — поле может отсутствовать.
- REPEATED — может повторяться.
- Логические LIST и MAP имеют стандартные вложенные схемы, а не произвольный физический массив.
- Группы не являются самостоятельными chunks: данные записываются в их листовые поля.

Arrow `pa.table(...)` может создать nullable schema даже тогда, когда конкретные массивы не содержат NULL. Для проверки требуется посмотреть реальную Parquet schema.

[Logical Types](https://parquet.apache.org/docs/file-format/types/logicaltypes/)

---

# 6. Вложенные данные — Dremel encoding

Рассмотрим не только NULL, но и STRUCT/LIST. Parquet хранит физические листовые значения вместе с уровнями, позволяющими восстановить дерево.

## 6.1. Definition level (DL)

DL определяет, какая часть пути до листа существует.

Плоское optional поле:

```text
optional int64 amount;
```

| Логическая строка | DL | Физический payload |
|---|---:|---|
| 10 | 1 | 10 |
| NULL | 0 | — |
| 40 | 1 | 40 |

```text
definition levels: [1, 0, 1]
values:            [10, 40]
```

Уровни — не отдельный SQL столбец. Они часть data page. Reader вставляет NULL на позиции с DL ниже максимального уровня, не потребляя очередное физическое значение.

Для `required int64 amount` на плоском пути max DL = 0; поток definition levels не нужен.

## 6.2. Вложенный optional STRUCT

```text
optional group address {
  optional binary city (STRING);
}
```

| Строка | DL для address.city | Значение |
|---|---:|---|
| address = NULL | 0 | — |
| address = {city: NULL} | 1 | — |
| address = {city: "Tbilisi"} | 2 | Tbilisi |

Физическая листовая колонка содержит только строку Tbilisi. Уровни различают отсутствующий объект и существующий объект с NULL внутри.

## 6.3. Repetition level (RL) и LIST

Стандартная трёхуровневая LIST-схема с nullable list и nullable elements:

```text
optional group items (LIST) {
  repeated group list {
    optional int32 element;
  }
}
```

max DL = 3: optional items + repeated list + optional element.

max RL = 1: один repeated узел на пути.

| Row | items | RL | DL | Physical value |
|---:|---|---:|---:|---|
| 0 | NULL | 0 | 0 | — |
| 1 | [] | 0 | 1 | — |
| 2 | [NULL] | 0 | 2 | — |
| 3 | [10, 20] | 0 | 3 | 10 |
| 3 | continued | 1 | 3 | 20 |
| 4 | [30] | 0 | 3 | 30 |

```text
RL:     [0, 0, 0, 0, 1, 0]
DL:     [0, 1, 2, 3, 3, 3]
values: [10, 20, 30]
```

- RL = 0 начинает новую корневую строку.
- RL = 1 в данной схеме продолжает повторение списка текущей строки.
- DL показывает, существует ли list, существует ли его элемент и не равен ли он NULL.
- При более глубокой вложенности RL указывает уровень повторения, а не индекс элемента в массиве.
- Без repeated пути max RL = 0; repetition stream отсутствует.

Главное следствие: 5 логических строк → 6 записей уровней → 3 физических ненулевых значения. Нельзя интерпретировать `num_values` вложенного chunk как число строк.

## 6.4. Как reader восстанавливает вложенность

1. Читает schema path и вычисляет maximum definition/repetition levels.
2. Декодирует уровни.
3. При максимальном DL потребляет следующее физическое значение.
4. По RL восстанавливает границы повторения.
5. Собирает листовые колонки в STRUCT, LIST и MAP.

Для нескольких leaves одной структуры процесс согласует уровни разных колонок. В Arrow результат может выглядеть как offsets buffer, validity bitmap и child arrays, а не как Python-список объектов.

[Nested Encoding](https://parquet.apache.org/docs/file-format/nestedencoding/)

---

# 7. Column chunk и страницы

## 7.1. Что лежит внутри chunk

```text
Column chunk
  ├─ PageHeader: DICTIONARY_PAGE
  │  └─ encoded dictionary values (possibly compressed)
  ├─ PageHeader: DATA_PAGE / DATA_PAGE_V2
  │  └─ levels + encoded values
  ├─ PageHeader: DATA_PAGE / DATA_PAGE_V2
  │  └─ levels + encoded values
  └─ ...
```

- Dictionary page при наличии находится перед data pages этого column chunk; на chunk не более одной.
- Часть data pages может использовать dictionary encoding, другая часть — иной encoding при fallback.
- Граница page не обязана совпадать с границей row в repeated data для V1 без соответствующего ограничения индекса.
- Codec записан в метаданных chunk, а encoding конкретных значений — в header страницы.
- Page header сам не сжимается этим page codec.

## 7.2. PageHeader

Общие поля:

- page type;
- uncompressed_page_size;
- compressed_page_size;
- optional CRC checksum;
- вложенный header для типа страницы.

Page sizes измеряют тело страницы, исключая сериализованный PageHeader. В отличие от них total sizes chunk включают headers.

## 7.3. Data Page V1 и V2

| Характеристика | V1 | V2 |
|---|---|---|
| Тип | DATA_PAGE | DATA_PAGE_V2 |
| Тело | RL, DL, encoded values | RL, DL, encoded values |
| Levels | Кодировки указываются в header, RLE hybrid используется широко | RLE hybrid; отдельные byte lengths levels в header |
| Compression | Применяется к телу страницы целиком | RL и DL не сжимаются page codec; values сжимаются, если указан соответствующий флаг |
| Header | num_values, value/level encodings, optional statistics | num_values, num_nulls, num_rows, encoding, level byte lengths, is_compressed |
| Row boundaries | Может начать страницу внутри repeated row без ограничений OffsetIndex | Страница начинается на границе row |

Важно: V1/V2 — версии **data page layout**, а не прямые синонимы версий логических типов или значения FileMetaData.version.

## 7.4. Проверка целостности

- CRC при наличии проверяет сериализованные байты тела страницы до decoding согласно спецификации.
- CRC не заменяет криптографическую аутентификацию.
- Наличие `PAR1` не гарантирует целостность файла: размер, metadata, offsets и encoded bodies тоже должны быть валидны.
- Optional page index и bloom filter — структуры для навигации/отсечения, а не замена data pages.

[Data Pages](https://parquet.apache.org/docs/file-format/data-pages/) · [Column Chunks](https://parquet.apache.org/docs/file-format/data-pages/columnchunks/)

---

# 8. Encoding — представление значений

**Encoding и compression — два разных этапа.** Кодирование выражает типизированную последовательность более удобным бинарным способом. Compression уменьшает число байтов уже кодированного представления.

## 8.1. PLAIN

```text
INT32 [1, 256, -1]
01 00 00 00 | 00 01 00 00 | ff ff ff ff
```

BYTE_ARRAY:

```text
"EU"
02 00 00 00 | 45 55
length = 2  | bytes
```

Для BOOLEAN значения в PLAIN упаковываются по одному биту. PLAIN — не текстовый CSV и не обязательное отсутствие compression.

## 8.2. Dictionary encoding

```text
input:
[EU, EU, US, EU, APAC, US]

dictionary page:
index 0 -> EU
index 1 -> US
index 2 -> APAC

data page logical IDs:
[0, 0, 1, 0, 2, 1]
```

- Dictionary values записываются с PLAIN encoding в dictionary page.
- Data page хранит целые индексы словаря через RLE_DICTIONARY.
- Сначала идёт байт bit width для ID, затем гибрид RLE/bit-packing.
- Три значения требуют 2 бит для ID, а не хранения строки для каждой позиции.
- Словарь локален для chunk, поэтому index 0 во второй row group может означать другой текст.
- Высокая cardinality увеличивает затраты на dictionary. Writer может отказаться от dictionary для последующих страниц.
- PLAIN_DICTIONARY — устаревшее значение enum; для новых данных применяются RLE_DICTIONARY и PLAIN в соответствующих страницах.

Словарь одного chunk нельзя считать полным перечнем всех значений файла. Если произошло смешивание dictionary и plain pages, проверка отсутствия в dictionary не доказывает отсутствие значения во всём chunk.

## 8.3. Run-Length Encoding (RLE)

Идея:

```text
[7,7,7,7,7,7,7,7,3,3,3,3]
-> (count=8,value=7), (count=4,value=3)
```

RLE/bit-packing hybrid в Parquet описывает два типа run.

- RLE run: varint header = count << 1; затем повторяемое значение в числе байтов, заданном bit width.
- Bit-packed run: header = (number_of_groups_of_8 << 1) | 1; затем packed values.
- Bit-packed groups содержат восемь значений с одинаковой bit width; заключительный run может содержать padding, reader учитывает число реальных значений.
- Фрейминг зависит от контекста использования. Не следует приписывать один и тот же length prefix всем видам streams и версиям страниц.

Пример RLE для восьми dictionary IDs со значением 3, bit width 2:

```text
run header = 8 << 1 = 16 = 0x10
value      = 3 = 0x03
run bytes  = 10 03
```

Это демонстрация конкретного RLE run, не полной data page. Реальный writer выбирает run layout сам.

RLE hybrid применяется в том числе для dictionary IDs, definition levels, repetition levels и поддерживаемого BOOLEAN encoding. Устаревший отдельный BIT_PACKED encoding не равен hybrid bit-packed run.

## 8.4. Bit packing

Если значения только 0–3, хватает 2 бит на значение:

```text
values:  [0, 1, 2, 3, 0, 1, 2, 3]
bits:       00 01 10 11 00 01 10 11  (логическое представление)
packed:  e4 e4  (LSB-first в данном Parquet bit-packed run)
```

8 значений → 16 бит payload вместо 8 × 32 = 256 бит для несжатых INT32. В данном сравнении не учитываются headers и другие служебные байты.

## 8.5. DELTA_BINARY_PACKED

Подходит для INT32 и INT64.

```text
values:    [1000, 1001, 1002, 1004, 1005]
first:     1000
deltas:    [1, 1, 2, 1]
min_delta: 1
offsets:   [0, 0, 1, 0]
```

Фактический формат содержит header с параметрами блока и miniblocks, общее число значений и first value; в блоке хранится min delta и bit widths miniblocks, затем упакованные относительные дельты.

Далее decoder добавляет min delta к offsets, восстанавливает дельты и последовательно суммирует их от first value.

Особенно полезно для последовательных IDs, монотонных timestamps и числовых рядов с малыми изменениями. Для случайных значений эффективность проверяется измерением.

## 8.6. DELTA_LENGTH_BYTE_ARRAY

Для BYTE_ARRAY кодируются отдельно длины и конкатенированные bytes:

```text
["abc", "def", "hello"]
lengths: [3, 3, 5]  -> DELTA_BINARY_PACKED
payload: abcdefhello
```

Декодер восстанавливает длины, затем режет payload по этим длинам.

## 8.7. DELTA_BYTE_ARRAY

Использует общие префиксы соседних byte-array значений.

```text
/data/orders/2026-01
/data/orders/2026-02
/data/orders/2026-03
```

Хранятся длины общих префиксов предыдущего и текущего значений, затем suffixes с delta-length представлением. Первый prefix length равен 0. Выигрыш зависит от порядка данных и повторяющихся префиксов.

## 8.8. BYTE_STREAM_SPLIT

Пусть каждое число имеет четыре байта:

```text
input:
[a0 a1 a2 a3] [b0 b1 b2 b3] [c0 c1 c2 c3]

split:
[a0 b0 c0] [a1 b1 c1] [a2 b2 c2] [a3 b3 c3]
```

Перегруппировка байтов по позициям может создать более однородные потоки для последующего compression. Например, старшие байты близких FLOAT/DOUBLE могут быть похожими.

Само преобразование не уменьшает количество байтов payload. Поддерживается для FLOAT, DOUBLE, INT32, INT64, FIXED_LEN_BYTE_ARRAY согласно спецификации; поддержку проверяют по реализации reader/writer.

## 8.9. Карта кодировок

| Encoding | Типичные данные | Основная идея |
|---|---|---|
| PLAIN | Любой physical type | Прямое представление |
| RLE_DICTIONARY | Строки или другие повторяющиеся значения | Словарь + IDs |
| RLE hybrid | Уровни, IDs, BOOLEAN | Runs + packed integers |
| DELTA_BINARY_PACKED | INT32, INT64 | Дельты, blocks/miniblocks |
| DELTA_LENGTH_BYTE_ARRAY | BYTE_ARRAY | Длины отдельно от bytes |
| DELTA_BYTE_ARRAY | Строки с общим префиксом | Prefix/suffix |
| BYTE_STREAM_SPLIT | Числа и fixed-width bytes | Перестановка байтов перед compression |
| ALP | FLOAT, DOUBLE | Адаптивное кодирование floating-point; проверять поддержку reader/writer |

ALP — расширение актуальной спецификации, а не обязательная кодировка всех библиотек.

Можно выбирать encoding по колонке при поддержке writer. Нельзя гарантировать, что любой заданный encoding применим ко всем physical types.

[Encodings](https://parquet.apache.org/docs/file-format/data-pages/encodings/)

---

# 9. Compression — сжатие байтов

## 9.1. Полная цепочка

```mermaid
flowchart LR
    A["Typed values"] --> B["Levels + value encoding"]
    B --> C["Encoded page body"]
    C --> D["Page compression"]
    D --> E["Page header + stored body"]
```

Для чтения операции идут в обратном порядке.

## 9.2. Кодеки

| Codec | Практический компромисс |
|---|---|
| UNCOMPRESSED | Без page compression; encoding сохраняется |
| SNAPPY | Приоритет низкой стоимости CPU и быстрого decoding |
| GZIP | DEFLATE; сравнивать ratio и CPU с альтернативами |
| ZSTD | Управляемый compression level; распространённый вариант для аналитики |
| BROTLI | Сжатие с настраиваемым балансом CPU и ratio |
| LZ4_RAW | Быстрое декомпрессирование; не путать с deprecated LZ4 framing |
| LZO | Определён форматом; доступность зависит от библиотеки |

Codec хранится в ColumnMetaData, следовательно разные chunks могут иметь разные кодеки. У V2 page body имеет отдельный флаг компрессии values.

## 9.3. Почему compression не мешает параллельному чтению

- Сжимается тело отдельно взятой страницы (или часть V2 body).
- Для доступа к data page не требуется декомпрессировать весь файл.
- Reader по метаданным находит chunk и читает нужные страницы; offsets page index позволяют более точный доступ.
- Внутри страницы для чтения одиночного значения зачастую требуется декодировать её содержимое от начала.

Сравнение: единый обычный поток CSV.gz не предоставляет Parquet-подобных row group offsets и независимых compressed pages; наличие физического разбиения в HDFS не создаёт независимых gzip streams.

> [!important]
> Не оборачивай Parquet в внешний .gz для обычной аналитики. Это скрывает footer и offsets за внешним сжатием и ломает нормальный random access к исходному Parquet.

## 9.4. Что измерять

```text
page compression ratio = sum(total_uncompressed_size)
                         / sum(total_compressed_size)
```

Величины берутся по column chunks. Это ratio относительно **encoded** pages до codec, включая headers. Для сравнения итоговых форматов используй размер всего файла, одинаковый набор строк и одинаковую семантику типов. Отдельно измеряй CPU, throughput записи/чтения, memory и I/O.

[Compression](https://parquet.apache.org/docs/file-format/data-pages/compression/)

---

# 10. Полный путь записи CSV → Parquet

Представим CSV:

```csv
id,region,amount
1,EU,10
2,EU,20
3,EU,
4,EU,40
5,US,100
6,US,110
7,US,
8,US,130
```

## 10.1. Что реально выполняет writer

```mermaid
flowchart TD
    A["CSV bytes"] --> B["Parse records / cast types"]
    B --> C["Typed arrays or row batches"]
    C --> D["Build row group"]
    D --> E["Build leaf columns and levels"]
    E --> F["Build dictionary / encode pages"]
    F --> G["Compress page bodies"]
    G --> H["Write page headers and bodies"]
    H --> I["Record sizes, offsets, statistics"]
    I --> J{"More rows?"}
    J -->|yes| D
    J -->|no| K["Optional indexes and filters"]
    K --> L["Serialize FileMetaData"]
    L --> M["Write footer length + PAR1"]
```

1. Движок/библиотека парсит CSV (escaping, delimiter, строковый NULL, даты).
2. Приводит значения к заданной структуре типов.
3. Формирует batches и row groups исходя из параметров writer.
4. Для каждого физического листа строит values и levels.
5. Считает статистику исходных значений (при включении).
6. Выбирает или применяет encoding; при необходимости создаёт dictionary.
7. Формирует страницы, выполняет compression и сериализацию PageHeader.
8. Записывает pages, сохраняя offsets, sizes, count, codecs и encodings.
9. Повторяет для следующих row groups.
10. Записывает опциональные структуры и footer.
11. Закрывает файл. До этого момента стандартный reader не имеет окончательного footer.

Конкретный writer может буферизовать, совмещать или распараллеливать этапы. Это логическая последовательность преобразований, а не обязательный порядок всех внутренних вызовов каждого writer.

## 10.2. Память

Writer не обязан загружать весь CSV в RAM. Он может обрабатывать batches.

Однако большой row group требует удерживать buffers разных колонок, состояние dictionary, статистику и compression buffers. Поэтому `row_group_size` — компромисс между I/O и памятью.

Пример потоковой записи (PyArrow):

```python
import pyarrow as pa
import pyarrow.csv as csv
import pyarrow.parquet as pq

csv_path = "orders.csv"
schema = pa.schema([
    ("id", pa.int64()),
    ("region", pa.string()),
    ("amount", pa.int64()),
])

reader = csv.open_csv(
    csv_path,
    convert_options=csv.ConvertOptions(column_types=schema)
)

with pq.ParquetWriter("stream.parquet", schema,
                      compression="snappy",
                      write_statistics=True) as writer:
    for batch in reader:
        writer.write_batch(batch, row_group_size=100_000)
```

Несколько вызовов write_batch/write_table не означают автоматическое склеивание коротких batches в один большой row group. Для управляемых групп writer inputs следует буферизовать до целевого числа строк или объёма, учитывая ширину таблицы.

## 10.3. Обновление уже существующего Parquet

Parquet не предоставляет безопасный UPDATE отдельной записи на месте. Изменение values влияет на encoding, compression, статистику, offsets и footer.

- Пока writer открыт, он может дописывать новые row groups.
- Добавление нового файла к dataset — стандартный приём ingestion.
- Добавление row groups к закрытому файлу потребовало бы обновить layout/metadata, а объектное хранилище не предоставляет универсальный random overwrite.
- Изменения в таблице Lakehouse реализуются через создание новых файлов и публикацию нового состояния таблицы.

---

# 11. Полный путь чтения SELECT

Запрос:

```sql
SELECT region, SUM(amount)
FROM orders
WHERE id > 4
GROUP BY region;
```

## 11.1. Что происходит от SQL до данных

```mermaid
flowchart TD
    A["SQL / DataFrame query"] --> B["Logical and physical plan"]
    B --> C["Select dataset files / partitions"]
    C --> D["Read Parquet footer"]
    D --> E["Prune row groups"]
    E --> F["Select required column chunks"]
    F --> G["Optional page / dictionary / bloom skipping"]
    G --> H["Read required byte ranges"]
    H --> I["Decompress pages"]
    I --> J["Decode levels and encoded values"]
    J --> K["Columnar batches"]
    K --> L["Evaluate remaining filters"]
    L --> M["Aggregate / shuffle / output"]
```

- File discovery: список объектов, каталог или table metadata.
- Footer: определить схему, row groups, statistics и расположение chunks.
- Column pruning: запросить только поля, необходимые output и операторам (предикаты, joins, groups).
- Predicate pushdown: передать подходящее условие низкоуровневому reader/scan.
- Data skipping: доказать, что часть данных не может удовлетворить предикату, и не читать её payload.
- Range I/O: получить chunks/pages по offsets, с учётом prefetch и coalescing.
- Decompression: восстановить encoded byte stream.
- Decoding: восстановить values и levels.
- Materialization: сформировать колонки/batches, иногда без преобразования в row objects.
- Residual filter: проверить условие для строк, если scan не выполнил его полностью.
- Вычисление SUM, GROUP BY, JOIN выполняется движком, не файлом.

## 11.2. Projection pushdown и predicate pushdown

Запрос:

```sql
SELECT amount FROM orders WHERE id > 4;
```

- Для `region` нет необходимости читать payload.
- `id` нужен для проверки фильтра, если reader не может доказать истинность на уровне целой группы.
- `amount` нужен для результата.
- Одни движки сначала читают filter columns и получают selection vector, затем materialize output columns; другие читают все нужные chunks и фильтруют batches после decoding.

**Late materialization** — стратегия reader/execution engine, а не обязательное поведение Parquet.

## 11.3. Vectorized read

```text
Encoded pages
    ↓ decode into typed buffers
Columnar batch
    id:     [5, 6, 7, 8]
    amount: [100,110,∅,130]
    validity: bitmap
    ↓ vectorized operators
Result
```

Колонка в оперативной памяти и колонка на диске — не одна физическая структура. Parquet optimized for storage; Arrow optimized for memory and compute. Даже Arrow reader должен распаковать и декодировать Parquet, если байты не находятся уже в подходящем представлении.

Векторизация сокращает overhead вызовов на строку и позволяет движку применять операции над массивами или использовать SIMD там, где это реализовано.

---

# 12. Статистика, индексы и data skipping

## 12.1. Row group pruning через min/max

Для примера:

| Row group | id min | id max | region bounds | amount min/max | null_count(amount) |
|---|---:|---:|---|---|---:|
| 0 | 1 | 4 | EU / EU | 10 / 40 | 1 |
| 1 | 5 | 8 | US / US | 100 / 130 | 1 |

Запрос `WHERE id > 4`:

- RG0: max(id)=4, ни одна строка не удовлетворяет условию → исключаем.
- RG1: min(id)=5, значения внутри bounds удовлетворяют условию; для гарантии истинности всех строк дополнительно требуется отсутствие NULL и корректная интерпретация статистики.

Запрос `WHERE amount = 120`:

- RG0: 120 вне [10,40] → исключаем.
- RG1: 120 внутри [100,130] → читаем и проверяем.
- В реальных данных RG1: [100,110,NULL,130]. Совпадений нет.

> [!warning]
> Нахождение значения внутри min/max не доказывает его присутствие. Это только основание не исключать chunk/группу.

| Predicate | Достаточное условие для safe skip по bounds |
|---|---|
| x = k | k < min или k > max |
| x > k | max <= k |
| x >= k | max < k |
| x < k | min >= k |
| x <= k | min > k |
| x BETWEEN a AND b | max < a или min > b |
| x IN (a,b,...) | Все значения списка гарантированно отсутствуют |
| x IS NULL | null_count = 0, если статистика надёжна |
| x IS NOT NULL | Все значения NULL, если это доказано метаданными и семантикой поля |

Это правила для плоских полей с корректной семантикой SQL, типами и валидными statistics. Вложенные поля, NaN, signed/unsigned ordering, collation, CAST и функции требуют отдельного анализа.

Для AND исключить группу достаточно, если одна часть предиката гарантированно false. Для OR исключение допустимо, если обе части гарантированно false.

## 12.2. Какие статистики существуют

- `min_value`, `max_value` (или legacy min/max).
- `null_count` при наличии.
- `distinct_count` опционален и не обязан присутствовать.
- Могут быть признаки точности min/max; bounds могут быть ограничены/усечены безопасным образом.
- Для сравнения важно logical type и column order.

Статистика отсутствует, когда writer не записал её, тип не поддержан или данные не дают применимых bounds. Reader обязан оставаться корректным и не исключать данные на основании отсутствующих/ненадёжных статистик.

## 12.3. ColumnIndex и OffsetIndex (Page Index)

Row group stats работают на уровне chunk. Для более тонкой навигации используются optional структуры:

```text
ColumnIndex:
  page 0: min/max, null information
  page 1: min/max, null information
  page 2: min/max, null information
  boundary_order: ASCENDING / DESCENDING / UNORDERED

OffsetIndex:
  page 0: offset, compressed_page_size, first_row_index
  page 1: offset, compressed_page_size, first_row_index
  page 2: offset, compressed_page_size, first_row_index
```

Совместная работа:

1. По ColumnIndex фильтр определяет потенциально подходящие страницы filter column.
2. OffsetIndex показывает расположение страниц и границы строк.
3. Reader сопоставляет диапазоны строк с OffsetIndex других колонок.
4. Пропускает страницы, не пересекающие потенциально подходящие диапазоны, если это реализовано.

Пример: `id` отсортирован в RG. Page 0: 1–100; page 1: 101–200; page 2: 201–300. Для `id=157` page 0 и 2 исключаются. Страница 1 содержит диапазон, но точное значение ещё нужно найти.

Страницы соседних колонок могут охватывать разные диапазоны строк, поэтому нельзя просто прочитать page №1 в каждой колонке и считать, что это нужные строки.

PageHeader statistics без отдельного индекса разбросаны по chunk: их чтение само требует I/O к страницам.

[Page Index](https://github.com/apache/parquet-format/blob/master/PageIndex.md)

## 12.4. Dictionary filtering

Если фильтр ищет конкретное значение, dictionary может доказать его отсутствие для dictionary-encoded страниц.

- Применимо, когда reader поддерживает проверку.
- Skip всего chunk допустим, только если известно, что все relevant data pages используют dictionary (или другие страницы тоже исключены).
- Dictionary — не индекс вида value → row offsets; он кодирует значения компактно.

## 12.5. Bloom filter

Bloom filter отвечает на membership test:

- **definitely not present** — значение отсутствует в представленном наборе.
- **may be present** — значение присутствует либо это false positive.

Parquet определяет split-block Bloom filter. Он использует блоки битов и хеширование значений (XXH64 в стандартном алгоритме), чтобы проверять принадлежность без хранения всех исходных значений.

Использование:

```sql
SELECT * FROM events WHERE user_id = 761204;
```

Если min/max огромны, они плохо исключают случайные IDs. Bloom filter может доказать отсутствие user_id в конкретном chunk. При положительном результате reader всё равно проверяет данные.

- Нет false negatives при корректном построении, соответствующем хешировании и отсутствии повреждений.
- Возможны false positives.
- Размер и false-positive rate связаны с количеством внесённых distinct values.
- Эффективнее для equality/IN, не заменяет range statistics.
- Наличие в файле не гарантирует использование конкретным engine.
- Bloom filter раскрывает информацию о membership; для чувствительных колонок учитывается security.

[Bloom Filter](https://parquet.apache.org/docs/file-format/bloomfilter/)

## 12.6. Вся лестница отсечения

| Уровень | Где находится metadata | Что исключается |
|---|---|---|
| Partition pruning | Catalog, directory partition values, table metadata | Партиции/наборы файлов |
| File pruning | Iceberg manifests, Delta log или прочие indexes/metadata | Файлы |
| Row group pruning | Parquet footer | Группы строк |
| Column pruning | Schema + query plan + chunk offsets | Неиспользуемые колонки |
| Page pruning | Page indexes, при поддержке | Страницы |
| Dictionary/Bloom filtering | Page dictionary / chunk Bloom filter | Chunk или страницы при доказанном отсутствии |
| Row filtering | Execution batches | Строки, не удовлетворяющие фактическому условию |

Уровни могут комбинироваться и выполняться в ином порядке. Это не B-tree, не heap index и не возможность гарантированного lookup за O(log N) для произвольной колонки.

---

# 13. Практикум — разбор реального файла

> [!example] Цель
> Создать собственный Parquet, посмотреть physical bytes, metadata, offsets и проверить, что PyArrow действительно может отобрать row group по статистике.

Команды выполняются в Bash и Python. Этот пример проверен на PyArrow 25.0.1. Размеры и offsets ниже относятся к этому конкретному запуску; другая версия writer или параметры могут изменить bytes.

## 13.1. Подготовка

```bash
mkdir -p parquet-lab
cd parquet-lab
python -m venv .venv
source .venv/bin/activate
python -m pip install pyarrow
python -c 'import pyarrow; print(pyarrow.__version__)'
```

Создай файл `lab.py`:

```python
from pathlib import Path
import struct

import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.dataset as ds

p = Path("orders.parquet")
t = pa.table({
    "id": pa.array(range(1, 9), type=pa.int64()),
    "region": pa.array(["EU"] * 4 + ["US"] * 4),
    "amount": pa.array(
        [10, 20, None, 40, 100, 110, None, 130],
        type=pa.int64()
    )
})

pq.write_table(
    t, p,
    row_group_size=4,
    compression="snappy",
    use_dictionary=["region"],
    write_statistics=True,
    data_page_version="1.0",
    version="2.6"
)

raw = p.read_bytes()
assert raw[:4] == b"PAR1" == raw[-4:]

n = struct.unpack("<I", raw[-8:-4])[0]
start = len(raw) - 8 - n
assert start >= 4

print("file size:", len(raw))
print("metadata size:", n)
print("metadata start:", start)
print("trailer:", raw[-8:].hex(" "))
print("metadata starts:", raw[start:start+16].hex(" "))

pf = pq.ParquetFile(p)
print(pf.schema)
print("rows:", pf.metadata.num_rows,
      "row groups:", pf.num_row_groups)

for i in range(pf.num_row_groups):
    rg = pf.metadata.row_group(i)
    for j in range(rg.num_columns):
        c = rg.column(j)
        s = c.statistics
        print(
            i, c.path_in_schema, c.compression,
            c.encodings, c.dictionary_page_offset,
            c.data_page_offset, c.total_compressed_size,
            s.min if s else None,
            s.max if s else None,
            s.null_count if s else None,
        )

d = ds.dataset(p, format="parquet")
fragment = next(d.get_fragments())
selected = fragment.split_by_row_group(
    filter=ds.field("id") > 4
)
print("selected row groups:",
      [f.row_groups[0].id for f in selected])
print(d.to_table(
    columns=["region", "amount"],
    filter=ds.field("id") > 4
).to_pydict())
```

```bash
python lab.py
ls -l orders.parquet
file orders.parquet
xxd -l 100 orders.parquet
tail -c 8 orders.parquet | xxd
```

## 13.2. Результат фактического запуска

```text
file size: 1511
metadata size: 994
metadata start: 509
trailer: e2 03 00 00 50 41 52 31

rows: 8 row groups: 2
```

`e2 03 00 00` = 0x03e2 = 994. `50 41 52 31` = PAR1.

Физическая схема:

```text
required group field_id=-1 schema {
  optional int64 field_id=-1 id;
  optional binary field_id=-1 region (String);
  optional int64 field_id=-1 amount;
}
```

Реальные offsets:

| RG | Chunk | Dictionary offset | First data page offset | Compressed chunk bytes | min | max | nulls |
|---:|---|---:|---:|---:|---|---|---:|
| 0 | id | — | 4 | 96 | 1 | 4 | 0 |
| 0 | region | 100 | 122 | 64 | EU | EU | 0 |
| 0 | amount | — | 164 | 92 | 10 | 40 | 1 |
| 1 | id | — | 256 | 97 | 5 | 8 | 0 |
| 1 | region | 353 | 375 | 64 | US | US | 0 |
| 1 | amount | — | 417 | 92 | 100 | 130 | 1 |

Фактическая карта файла:

```text
[0,4)        PAR1
[4,100)      RG0 id
[100,164)    RG0 region
[164,256)    RG0 amount
[256,353)    RG1 id
[353,417)    RG1 region
[417,509)    RG1 amount
[509,1503)   Thrift FileMetaData
[1503,1507)  footer length
[1507,1511)  PAR1
```

Encodings:

```text
id:     ('RLE', 'PLAIN')
region: ('PLAIN', 'RLE', 'RLE_DICTIONARY')
amount: ('RLE', 'PLAIN')

all column chunks: SNAPPY
```

RLE у id и amount здесь не означает, что INT64 values обязательно хранятся как RLE runs: `encodings` перечисляет и использованные level encodings.

## 13.3. Читать только footer без загрузки всего файла

```python
from pathlib import Path
import struct

p = Path("orders.parquet")
size = p.stat().st_size

with p.open("rb") as f:
    if size < 12 or f.read(4) != b"PAR1":
        raise ValueError("not a plain Parquet file")
    f.seek(-8, 2)
    trailer = f.read(8)
    if trailer[4:] != b"PAR1":
        raise ValueError("bad trailer")
    metadata_len = struct.unpack("<I", trailer[:4])[0]
    start = size - 8 - metadata_len
    if start < 4:
        raise ValueError("invalid metadata length")
    f.seek(start)
    footer = f.read(metadata_len)
    if len(footer) != metadata_len:
        raise ValueError("truncated metadata")
    print(start, len(footer))
    print(footer[:40].hex(" "))
```

Результат:

```text
509 994
15 04 19 4c 35 00 18 06 73 63 68 65 6d 61 15 06 00 15 04 25 02 18 02 69 64 00 15 0c 25 02 18 06 72 65 67 69 6f 6e 25 00
```

Это raw Thrift Compact bytes, а не JSON. Сериализованная схема включает имена `schema`, `id`, `region` и остальные поля.

Помимо PyArrow, для полного независимого парсинга можно взять оригинальный `parquet.thrift`, сгенерировать классы через Apache Thrift compiler и прочитать FileMetaData с помощью TCompactProtocol.

## 13.4. Чтение реальных колонок и групп

```python
import pyarrow.parquet as pq

pf = pq.ParquetFile("orders.parquet")

print(pf.read_row_group(0, columns=["amount"]).to_pydict())
print(pf.read_row_group(1, columns=["amount"]).to_pydict())

for batch in pf.iter_batches(batch_size=3, columns=["id", "amount"]):
    print(batch.to_pydict())
```

Первые два результата:

```text
{'amount': [10, 20, None, 40]}
{'amount': [100, 110, None, 130]}
```

`batch_size` управляет результатом чтения в memory batches, а не меняет физические pages/row groups файла.

## 13.5. Статистика и row group pruning

Фактический результат фильтра из `lab.py`:

```text
selected row groups: [1]
{'region': ['US', 'US', 'US', 'US'],
 'amount': [100, 110, None, 130]}
```

`split_by_row_group` демонстрирует selection по метаданным. Это доказательство того, что RG0 исключается из плана этого reader, но не измерение точного сетевого I/O: reader может объединять или предварительно загружать диапазоны.

Дополнительные проверки:

```python
import pyarrow.dataset as ds
d = ds.dataset("orders.parquet", format="parquet")

for value in [20, 120, 999]:
    expr = ds.field("amount") == value
    frag = next(d.get_fragments())
    groups = [x.row_groups[0].id
              for x in frag.split_by_row_group(filter=expr)]
    actual = d.to_table(filter=expr).num_rows
    print(value, groups, actual)
```

Фактический результат на PyArrow 25.0.1:

```text
20 [0, 1] 1
120 [0, 1] 0
999 [0, 1] 0
```

**Важное различие между спецификацией и реализацией.** Bounds позволяют математически исключить группы, но в этом запуске reader сохранил обе RG для equality-предикатов по nullable amount, хотя статистика min/max присутствует. Точная внутренняя причина такого поведения не установлена. Проверим контрольный файл без NULL в данных.

```python
import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.dataset as ds

t = pa.table({
    "amount": pa.array([10, 20, 30, 40, 100, 110, 125, 130],
                       type=pa.int64())
})
pq.write_table(t, "no_null.parquet", row_group_size=4)
d = ds.dataset("no_null.parquet", format="parquet")
f = next(d.get_fragments())

for value in [20, 120, 999]:
    expr = ds.field("amount") == value
    groups = [x.row_groups[0].id
              for x in f.split_by_row_group(filter=expr)]
    print(value, groups, d.to_table(filter=expr).num_rows)
```

Фактический результат:

```text
20 [0] 1
120 [1] 0
999 [] 0
```

Второй пример принципиален: statistics не исключают RG1, хотя 120 там нет. Третий демонстрирует отсечение обеих групп. Наличие metadata не гарантирует, что любой движок использует её для всех предикатов.

## 13.6. Вложенные данные на практике

```python
import pyarrow as pa
import pyarrow.parquet as pq

t = pa.table({
    "items": pa.array(
        [None, [], [None], [10, 20], [30]],
        type=pa.list_(pa.int32())
    )
})

pq.write_table(t, "nested.parquet", compression="snappy")
pf = pq.ParquetFile("nested.parquet")
print(pf.schema)
print(pf.schema.column(0).max_definition_level)
print(pf.schema.column(0).max_repetition_level)
print(pf.metadata.row_group(0).column(0).num_values)
print(pf.read().to_pydict())
```

Ожидаются max DL=3, max RL=1, num_values=6 и исходная вложенная структура. PyArrow high-level API не раскрывает сами RL/DL как готовые массивы для каждой страницы; для этого нужен page-level reader или собственный parser.

[PyArrow Parquet write_table](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.write_table.html) · [read_table](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.read_table.html) · [ParquetFileFragment](https://arrow.apache.org/docs/python/generated/pyarrow.dataset.ParquetFileFragment.html)

---

# 14. Практикум — сравнение кодировок и сжатия

Не сравнивай кодеки на файле из восьми строк: footer и headers доминируют над значениями.

Создай `benchmark.py`:

```python
import random
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

n = 200_000
rng = random.Random(42)
t = pa.table({
    "id": pa.array(range(n), type=pa.int64()),
    "region": pa.array(["EU", "US", "APAC", "ME"] * (n // 4)),
    "amount": pa.array([rng.random() for _ in range(n)], type=pa.float64()),
})

configs = [
    ("plain", "NONE", False, None),
    ("dictionary", "NONE", ["region"], None),
    ("snappy", "snappy", ["region"], None),
    ("zstd", "zstd", ["region"], None),
    ("delta_zstd", "zstd", False, {"id": "DELTA_BINARY_PACKED"}),
    ("bss_zstd", "zstd", False, {"amount": "BYTE_STREAM_SPLIT"}),
]

for name, codec, dictionary, enc in configs:
    out = Path(f"{name}.parquet")
    kwargs = {} if enc is None else {"column_encoding": enc}
    begin = time.perf_counter()
    pq.write_table(
        t, out, compression=codec,
        use_dictionary=dictionary,
        row_group_size=50_000,
        write_statistics=True,
        **kwargs
    )
    write_s = time.perf_counter() - begin
    begin = time.perf_counter()
    restored = pq.read_table(out)
    read_s = time.perf_counter() - begin
    assert restored.equals(t)

    print(f"{name:14} {out.stat().st_size:>10} bytes "
          f"write={write_s:.3f}s read={read_s:.3f}s")
```

```bash
python benchmark.py
```

Фактические размеры из одного запуска на PyArrow 25.0.1 (200 000 строк):

| Configuration | File bytes |
|---|---:|
| plain | 4 504 074 |
| dictionary | 3 254 663 |
| snappy | 2 408 150 |
| zstd | 1 712 004 |
| delta_zstd | 1 507 000 |
| bss_zstd | 1 593 283 |

Все шесть файлов прочитаны обратно; `restored.equals(t)` успешно выполнен. Это размеры конкретного тестового распределения данных, а не универсальные коэффициенты сжатия.

- plain vs dictionary: меняется только dictionary для region; изучи эффект encoding без codec.
- dictionary vs snappy/zstd: сохраняется выбор dictionary; меняется compression.
- delta_zstd vs bss_zstd: демонстрация разных типов encoding; это не строгое A/B с dictionary-enabled ZSTD, поскольку dictionary здесь выключен для применения явного column_encoding.
- Для чистого A/B каждому альтернативному encoding нужна контрольная конфигурация с идентичными codec, dictionary, rows, types, page settings.
- Время единичного запуска зависит от page cache, CPU и нагрузок. Для настоящего benchmark повторяй тесты, разделяй cold/warm reads, фиксируй hardware и версии библиотек.
- Сравнивай full read, projection, filter и file listing separately.

---

# 15. Размеры файлов, row group и page

## 15.1. Три независимых параметра

| Параметр | Что определяет | Слишком мало | Слишком много |
|---|---|---|---|
| File size | Число файлов, открытий, footer reads, commits | Small files, overhead listings и задач | Меньше объектов для параллелизма, сложнее отдельные операции |
| Row group size | Chunk sizes, pruning granularity, read/write parallelism | Много metadata, короткие chunks, overhead | Грубое pruning, большие writer buffers |
| Page size | Гранулярность encoding/compression и page skipping | Больше headers/index entries | Больше decode на точечный доступ, memory |

File size зависит от compressed output. Row group и page settings конкретного writer не обязаны использовать те же единицы.

Например, `pyarrow.parquet.write_table(row_group_size=...)` принимает **число строк**, а `data_page_size` задаёт целевой объём data pages в байтах. В parquet-java параметр `parquet.block.size` — target row group size по байтам. Нельзя переносить одно и то же число между этими параметрами.

## 15.2. Выбор размеров

- Для начала эксперимента бери файлы размером 128–512 MiB как инженерный диапазон, а не обязательный стандарт.
- Для row groups сравни, например, targets 64, 128, 256 MiB по фактическому uncompressed/encoded объёму с учётом реализации.
- Выбирай размеры page через фактическую селективность, page index support и CPU/RAM.
- Официальная спецификация в рекомендациях для последовательного HDFS I/O рассматривает row groups 512 MiB–1 GiB; это не универсальная установка для S3, Spark и любой нагрузки.
- Для широких таблиц число строк на RG будет меньше, чем для узких при том же целевом размере.
- Слишком мало row groups в большом файле ограничивает reader parallelism, если reader распределяет задачи по RG.

Точные целевые размеры для конкретного production workload: нет данных без измерения на его schema, движке, фильтрах и хранилище.

## 15.3. Sorting и clustering

```text
Unsorted IDs:
  RG0: [2, 900, 8, 700]   min=2, max=900
  RG1: [3, 800, 9, 600]   min=3, max=800

Sorted IDs:
  RG0: [2, 3, 8, 9]       min=2, max=9
  RG1: [600,700,800,900]  min=600, max=900
```

`WHERE id BETWEEN 5 AND 10`:

- unsorted: оба RG потенциально подходят;
- sorted: RG1 исключается.

Clustering повышает качество bounds для используемых фильтров. Sorting_columns metadata сама не сортирует данные. Writer должен действительно получить отсортированные записи.

У partitioning и sorting разные роли: directory partition pruning исключает файлы/партиции; сортировка улучшает внутригрупповые bounds и compression.

## 15.4. Small files

1 000 000 файлов по 10 KiB и 100 файлов по 100 000 KiB — одинаковый суммарный объём 10 000 000 KiB, но разные количество объектов, footer reads, commits и scheduling overhead.

Решения:

- Compaction — объединить мелкие файлы.
- Управлять числом выходных задач.
- Контролировать partition cardinality.
- Repartition/coalesce/sort с пониманием shuffle и skew.
- Не смешивать размер compressed file с размером исходных записей в RAM.

[Configurations](https://parquet.apache.org/docs/file-format/configurations/)

---

# 16. S3, HDFS, Spark и Greenplum

## 16.1. S3 и object storage

```text
S3 object: bucket/orders/part-0000.parquet

size lookup
      ↓
byte range near EOF
      ↓
metadata
      ↓
range GETs for column chunks/pages
```

Object storage хранит байты объекта. Он не обязан понимать schema, row groups, SQL predicates и Parquet encodings.

Range GET позволяет читать интервалы объекта; движки используют prefetch, объединение соседних диапазонов, параллельные запросы и caches. Большое число мелких range requests ухудшает latency и может увеличить request cost.

Один запрос SQL не соответствует одному GET. Даже когда отсекаются все payload данные, reader может прочитать footer, если статистика не доступна на уровне таблицы.

## 16.2. HDFS — физический блок не равен row group

```text
Parquet file bytes
------------------- file offsets ------------------->
| RG0 | RG1 | RG2 | footer |

HDFS file block layout (independent):
|------ B0 ------|------ B1 ------|------ B2 ------|
      DataNodes           DataNodes          DataNodes
```

- NameNode хранит информацию о namespace и расположении HDFS blocks.
- DataNodes хранят физические блоки и их реплики.
- Hadoop FileSystem предоставляет reader логический поток байтов файла.
- Parquet reader интерпретирует footer и column chunks.
- Один RG может пересекать несколько HDFS blocks.
- Один HDFS block может содержать несколько RG или часть RG.
- Hadoop InputSplit — логическое описание работы чтения, а не обязательно один HDFS block.

Границы row group служат корректной гранулярностью для независимого декодирования. Реализация scan назначает группы задачам с учётом диапазонов split и правил reader, избегая двойной обработки.

## 16.3. Spark CSV → Parquet

```python
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("parquet-lab").getOrCreate()
schema = "id LONG, region STRING, amount LONG"

df = spark.read.schema(schema).option("header", "true").csv("orders.csv")

out = (
    df.filter(F.col("id") > 0)
      .repartition(4, "region")
)

out.write.mode("overwrite").option("compression", "snappy").parquet("orders_ds")

q = (spark.read.parquet("orders_ds")
     .filter(F.col("id") > 4)
     .select("region", "amount")
     .groupBy("region")
     .sum("amount"))

q.explain("formatted")
q.show()
```

- CSV reader определяет входные Spark partitions.
- Logical plan строится лениво; action запускает execution.
- `repartition(4, ...)` создаёт shuffle boundary.
- Output tasks пишут Parquet files со своими row groups.
- Число выходных файлов зависит от задач, пустых partitions, динамического partitioning, ограничений writer и commit protocol.
- `repartition(4, "region")` не создаёт directory partitioning по region.
- Для partition directories нужен `partitionBy("region")` при записи.

Проверка плана в Spark:

```text
FileScan parquet ...
ReadSchema: ...
PartitionFilters: ...
PushedFilters: ...
DataFilters: ...
Batched: ...
```

Ищи сокращённую ReadSchema, переданные фильтры и partition filters. Наличие PushedFilters не гарантирует отбрасывание каждой ненужной строки reader-ом. Проверяй runtime metrics и execution plan.

Важные настройки (сверять с версией Spark):

- `spark.sql.parquet.filterPushdown`
- `spark.sql.parquet.enableVectorizedReader`
- `spark.sql.parquet.mergeSchema`
- `spark.sql.files.maxPartitionBytes`
- `spark.sql.files.openCostInBytes`
- `parquet.block.size` (parquet-java writer, target row group)
- `parquet.page.size` (parquet-java writer)

[Parquet Files — Spark](https://spark.apache.org/docs/latest/sql-data-sources-parquet.html)

## 16.4. Четыре разных partition

| Термин | Что это |
|---|---|
| Dataset partition | Например, `date=2026-12-30/` |
| Spark input partition | Работа одного scan task; может читать часть файла или набор файлов |
| Spark shuffle partition | Логический bucket данных после exchange |
| Parquet row group | Горизонтальная группа строк внутри конкретного файла |

Partition key в каталоге может быть виртуальным полем, восстановленным из path, а не физической колонкой каждого файла.

## 16.5. Greenplum + PXF + HDFS Parquet

Связь с нашим предыдущим практикумом.

```mermaid
flowchart TD
    A["HDFS Parquet files"] --> B["PXF Fragmenter / Hadoop input splits"]
    B --> C["Fragments assigned to segment processes"]
    C --> D["Accessor reads Parquet via Hadoop FS"]
    D --> E["Resolver converts records"]
    E --> F["Greenplum segment scan"]
    F --> G["Redistribute Motion if target distribution requires it"]
    G --> H["Insert into distributed target table"]
```

Пример внешней таблицы (имена сервера, профиль и поддержку синтаксиса проверять в конкретной версии установленного PXF):

```sql
CREATE EXTERNAL TABLE ext_orders (
    id BIGINT,
    customer_id INTEGER,
    amount NUMERIC(12,2)
)
LOCATION ('pxf://path/orders?PROFILE=hdfs:parquet&SERVER=hdfs_lab')
FORMAT 'CUSTOM' (FORMATTER='pxfwritable_import');

INSERT INTO orders
SELECT * FROM ext_orders;
```

- Fragmenter определяет fragments чтения с использованием механизмов коннектора/Hadoop InputSplits.
- Accessor читает исходные данные; Resolver преобразует их в записи для Greenplum.
- Greenplum распределяет чтение между segment processes.
- Исходная фрагментация не совпадает автоматически с `DISTRIBUTED BY` целевой таблицы.
- Redistribute Motion может понадобиться, чтобы строка попала на владеющий ключом primary segment.
- Репликация primary → mirror является частью механизма Greenplum, а не формата Parquet.

## 16.6. AWS Glue и Trino

```text
S3 CSV
  → Spark ETL in AWS Glue
  → S3 Parquet data files
  → Catalog/table metadata
  → Trino / Spark / Athena queries
```

Glue Catalog хранит схемы, metadata и locations, а не payload строк из Parquet. Trino читает и декодирует data files через нужный connector. dbt формирует SQL transformations, которые выполняет движок.

---

# 17. Iceberg, Delta Lake и другие форматы таблиц

## 17.1. Почему одного Parquet мало

Набор `*.parquet` файлов не отвечает на вопросы:

- Какие файлы образуют таблицу прямо сейчас?
- Как атомарно опубликовать новый набор файлов?
- Как читать старый snapshot?
- Что делать с параллельными writes?
- Как управлять удалениями, schema evolution и compaction?

Для этого существуют table formats. Их metadata не является Parquet footer.

## 17.2. Apache Iceberg

Классическая структура Iceberg format versions v1–v3:

```text
Catalog → table metadata JSON
                    ↓
                snapshot
                    ↓
              manifest list
                    ↓
                manifests
                    ↓
            data/delete files
                    ↓
        Parquet footer / RG / pages
```

Iceberg использует metadata для описания snapshots, schema/field IDs, partition specs и файлов. В актуальной спецификации отдельно описана v4 с root manifest и leaf manifests; приведённая схема manifest list относится к v1–v3. Поддержку новых версий проверяй у конкретного engine.

При чтении (v1–v3):

1. Движок получает состояние таблицы и нужный snapshot.
2. Manifest list помогает отбирать manifests.
3. Manifest entries с partition values и column metrics помогают исключать data files.
4. Для оставшихся Parquet-файлов reader использует footer и column/chunk/page statistics.
5. Если формат версии и операция используют delete files, engine применяет соответствующую семантику удаления.

Parquet — один из поддерживаемых Iceberg data file formats, наряду с поддерживаемыми спецификацией альтернативами. Транзакционное состояние Iceberg задаётся metadata layers, не содержимым отдельного Parquet.

Связка из нашего обсуждения:

- dbt — SQL transformations.
- Trino — execution/compute и Iceberg connector.
- Iceberg — управление состоянием data files.
- Apache Ozone / S3-compatible storage — хранение объектов.

[Iceberg specification](https://iceberg.apache.org/spec/)

## 17.3. Delta Lake

```text
table/
  _delta_log/
    ... transaction log / checkpoints ...
  part-0000.parquet
  part-0001.parquet
  part-0002.parquet
```

- Delta log описывает действия добавления и исключения data files и metadata таблицы.
- SELECT читает файлы актуального snapshot, не все Parquet объекты каталога подряд.
- При copy-on-write DELETE/UPDATE/MERGE создаются новые data files и публикуются remove/add actions.
- Deletion vectors при поддерживаемой конфигурации позволяют логически исключить строки без немедленного переписывания исходного файла.
- VACUUM удаляет подходящие файлы, более не необходимые с учётом retention и политик операции. Tombstone не означает мгновенное физическое удаление bytes.
- Самостоятельное чтение всех `*.parquet` из Delta directory игнорирует log и может вернуть старые либо логически удалённые строки.

OPTIMIZE/compaction переписывает физический набор файлов, а не меняет сам принцип формата Parquet. Z-order и liquid clustering отвечают за размещение значений на уровне таблицы/файлов и улучшают skipping в поддерживающих это реализациях.

[Delta Lake protocol](https://github.com/delta-io/delta/blob/master/PROTOCOL.md) · [Delta Lake documentation](https://docs.delta.io/)

---

# 18. Schema evolution, корректность и ограничения

## 18.1. Schema evolution

Каждый файл содержит собственную schema. Несколько файлов dataset не обязаны иметь идентичную schema.

Пример:

```text
file1: id INT64, name STRING
file2: id INT64, name STRING, region STRING
```

Reader/table format может восстановить missing `region` как NULL для file1 при совместимой объединённой схеме.

- Add nullable column: стандартный сценарий совместимой эволюции при наличии reader/table semantics.
- Rename: по имени может выглядеть как drop + add; stable field IDs table format помогают отличить переименование от новой колонки.
- Reorder: сопоставление по имени/ID зависит от engine, а не от простой позиции.
- Change type: необходимо проверить безопасное приведение, precision, scale, time units и поддержку reader.
- Remove: metadata таблицы может скрыть поле, но старые file bytes останутся до переписывания/удаления.
- Никакого автоматического глобального schema registry внутри самого Parquet нет.

В Spark `mergeSchema` может потребовать чтения metadata многих файлов. Не включай его без понимания затрат; при контролируемой таблице используйте authoritative schema каталога/table format.

## 18.2. Версии: не складывать в одно понятие

1. Версия библиотеки (например PyArrow 25.0.1).
2. Версия формата/метаданных в FileMetaData.version.
3. Writer parameter `version="1.0"/"2.4"/"2.6"` в PyArrow — доступность соответствующих logical types.
4. `data_page_version="1.0"/"2.0"` — page layout.
5. Возможности конкретного engine: codecs, encodings, page indexes, logical types, encryption.

Открытие файла старым движком определяется всей совокупностью features. `PAR1` само по себе не обещает совместимость.

## 18.3. Ошибки, о которых нужно помнить

| Ситуация | Причина / действие |
|---|---|
| Missing footer | Файл не закрыт writer-ом, оборвана запись или файл повреждён |
| Invalid magic | Не тот формат, повреждение, encryption variant |
| Unsupported codec | Reader не поддерживает выбранный codec |
| Unsupported physical/logical type | Проверить reader version и writer schema |
| Parquet file schema mismatch | Несовместимые файлы в dataset, неверная merge/cast |
| Timestamp shift | Ошибка семантики UTC/local time, timezone, legacy INT96 |
| DECIMAL mismatch | Несовпадающие precision/scale или conversion |
| High I/O despite pushed filter | Bounds пересекаются, отсутствуют stats, reader не использует index, overhead prefetch/listing |
| OOM | Wide batches, row group buffering, dictionary growth, parallelism |
| Repeated rows / missing deletes | Прямое чтение data files table format мимо её metadata/log |

## 18.4. Encryption и security

Parquet Modular Encryption поддерживает шифрование metadata и column data с предусмотренными спецификацией режимами. Поддержка зависит от writer/reader и key management.

- S3 server-side encryption и Parquet column/footer encryption — разные уровни.
- При plaintext metadata статистика и dictionary могут раскрывать чувствительные сведения.
- Page checksum проверяет случайные повреждения, не заменяет encryption/authentication.
- Минимизируй доступ к data objects, metadata и ключам независимо от формата.

[Parquet encryption specification](https://github.com/apache/parquet-format/blob/master/Encryption.md)

---

# 19. Сравнение форматов

| Формат | Хранение | Схема/типы | Гранулярность чтения | Основной сценарий |
|---|---|---|---|---|
| CSV | Row-oriented текст | Внешняя или inference | Строки/byte splits с учётом синтаксиса | Простой обмен и ingestion |
| JSON / JSONL | Текстовые объекты | Самоописываемые значения, схема внешняя | Объекты/строки для JSONL | API, события |
| Avro object container | Бинарные records в blocks | Schema writer + resolution | Blocks | Row-oriented ingestion, обмен |
| Parquet | Бинарные колонки в RG | Schema + physical/logical types | RG, column chunks, page | OLAP, lakehouse data files |
| ORC | Бинарные колонки в stripes | Schema + statistics/stream structures | Stripes, streams, row indexes | OLAP |
| Arrow IPC | Колоночные buffers/record batches | Arrow schema | Messages и batches | In-memory-oriented interchange |

**Parquet vs ORC:** оба представляют данные колоночно, используют разбиение, статистику, encodings и compression. У ORC собственная организационная единица stripe и собственные indexes/streams, у Parquet row groups и column chunks. Нельзя механически переносить их internal structures друг на друга.

**Parquet vs Avro:** чтение нескольких полей многих строк и сканирование по статистике выгодно организовать в Parquet. Avro удобен для потоков логических records и schema resolution. Выбор зависит от workload.

**Parquet vs Arrow:** на диске целесообразно компактное кодированное представление; в оперативной памяти требуется быстрое обращение к типизированным массивам. Одно не является взаимозаменяемой копией другого.

---

# 20. Чек-лист диагностики и вопросы на интервью

## 20.1. Диагностика медленного запроса

1. **Проверить двигатель:** какой connector/reader используется, включена ли vectorization?
2. **Посмотреть план:** ReadSchema, partition filters, pushed filters, residual filters, exchanges.
3. **File layout:** количество файлов, размер, distribution по partitions; small files?
4. **Row groups:** сколько RG на файл, rows, total bytes, размеры chunks?
5. **Stats:** present? bounds достаточно узкие? есть NULL / NaN / schema issues?
6. **Predicate:** возможно ли безопасное pushing для функции, cast, UDF, сравнения?
7. **Sorting/clustering:** совпадает ли с реальными WHERE conditions?
8. **Page index/Bloom:** записаны ли и поддерживает ли их reader?
9. **I/O:** фактические bytes read, remote request count, latency, prefetch.
10. **CPU/RAM:** decompression, decode, memory pressure, GC.
11. **SQL execution:** shuffle, join, aggregation и skew могут доминировать над scan.
12. **Table format:** manifest/log overhead, delete files, deletion vectors, compaction state.

Не делай вывод по размеру файла или коэффициенту сжатия в отрыве от engine metrics.

Пример краткой инвентаризации:

```python
from pathlib import Path
import pyarrow.parquet as pq

for p in Path("orders_ds").rglob("*.parquet"):
    pf = pq.ParquetFile(p)
    print(p.name, p.stat().st_size,
          pf.metadata.num_rows, pf.num_row_groups)
    for i in range(pf.num_row_groups):
        rg = pf.metadata.row_group(i)
        print("  rg", i, "rows", rg.num_rows, "bytes", rg.total_byte_size)
        for j in range(rg.num_columns):
            col = rg.column(j)
            print(" ", col.path_in_schema, col.compression,
                  col.encodings, col.is_stats_set,
                  col.has_column_index, col.has_offset_index)
```

Примечание о PyArrow: запись page index поддерживается параметром `write_page_index`; согласно документации Arrow, сам факт его наличия не означает, что PyArrow использует его на read path. Для конкретной версии проверяй документацию и actual execution. Row group pruning в нашем практикуме продемонстрирован отдельно.

## 20.2. Вопросы на интервью Senior Data Engineer

**1. Почему Parquet footer читается сначала?**

Он содержит metadata, offsets, sizes, schema и статистику. Reader находит его посредством последних 8 bytes, затем планирует доступ к chunks.

**2. Отличие row group от column chunk?**

Row group — диапазон строк. Chunk — физические leaf column data для одной группы.

**3. Могут ли разные колонки одного RG иметь разное число pages?**

Да. Их значения, размеры, encodings и page boundaries независимы.

**4. Чем отличается encoding от compression?**

Encoding преобразует типизированные значения в представление, а compression сжимает encoded bytes. Dictionary и Snappy — разные этапы.

**5. Почему dictionary не является B-tree index?**

Он отображает compact IDs на values и экономит storage; он не обязан хранить адреса всех строк.

**6. Чем различаются column pruning и predicate pushdown?**

Projection сокращает список колонок. Predicate pushdown передаёт условия scan/reader. Data skipping исключает диапазоны, которые доказано не содержат подходящих строк.

**7. Что означает min/max в RG?**

Bounds по значениям leaf column в группе. Отсутствие за пределами bounds доказуемо; присутствие внутри bounds не гарантируется.

**8. Почему Parquet splittable, хотя используется compression?**

Независимые страницы и metadata chunks позволяют выбирать части файла. Reader не обязан распаковывать один глобальный поток от начала.

**9. Что хранит NULL?**

При nullable path — definition levels; physical value отсутствующего значения не записывается.

**10. Чем RL отличается от DL?**

DL определяет существование узлов пути и leaf; RL определяет, на каком уровне повторение продолжает корневую запись.

**11. Почему nested column num_values может превышать num_rows?**

Repeated field порождает несколько записей levels для одной корневой строки.

**12. Что даёт Page Index?**

ColumnIndex позволяет оценить predicates на уровне pages, OffsetIndex связывает страницы с offsets и row ranges.

**13. Bloom filter гарантирует наличие?**

Нет. Он гарантирует отсутствие при отрицательном результате и корректном построении; положительный результат требует проверки.

**14. Что лучше: огромный RG или маленький?**

Ни один размер не универсален. Большой RG улучшает последовательный I/O, но повышает buffering и ухудшает гранулярность skipping. Малый RG увеличивает metadata overhead.

**15. Что делает Iceberg/Delta поверх Parquet?**

Управляет составом файлов, schema, транзакциями, snapshots и удалениями; отдельный Parquet этих гарантий не даёт.

**16. Почему файл .parquet не является Spark partition?**

Файл — объект хранения, partition — единица планирования вычислений. Один task может читать несколько файлов, а один большой файл — распределяться по задачам.

**17. Можно ли COUNT(*) получить из footer?**

Metadata хранит num_rows; в отдельном валидном Parquet логическое число строк известно без payload. Использует ли движок metadata-only optimization для запроса — отдельный вопрос. В Lakehouse необходимо учесть deletes и snapshot semantics.

**18. Как найти причину отсутствия pruning?**

Проверить actual pushed predicates, типы/casts, stats, распределение значений, reader features и метрики чтения.

## 20.3. Ментальная модель в одном блоке

```text
WRITE
records / CSV bytes
  -> typed columns
  -> row groups
  -> leaf column chunks
  -> pages with levels and encoded values
  -> page compression
  -> write data bytes
  -> metadata + footer length + PAR1

READ
SQL plan
  -> dataset/table metadata
  -> choose file
  -> read footer from EOF
  -> row group skipping
  -> column selection
  -> optional page/index/bloom skipping
  -> range I/O
  -> decompress
  -> decode
  -> columnar batches
  -> evaluate remaining filters
  -> execution engine operators
```

---

# 21. Первичные источники

Технические определения сверены с официальной спецификацией Apache Parquet и документацией движков. Для проверки конкретного feature сверяйся с версией reader/writer, release notes и таблицей implementation status.

- [Apache Parquet — Concepts](https://parquet.apache.org/docs/concepts/)
- [Apache Parquet — File Format](https://parquet.apache.org/docs/file-format/)
- [Apache Parquet — Metadata](https://parquet.apache.org/docs/file-format/metadata/)
- [Apache Parquet — Thrift IDL](https://github.com/apache/parquet-format/blob/master/src/main/thrift/parquet.thrift)
- [Apache Parquet — Logical Types](https://parquet.apache.org/docs/file-format/types/logicaltypes/)
- [Apache Parquet — Nested Encoding](https://parquet.apache.org/docs/file-format/nestedencoding/)
- [Apache Parquet — Data Pages](https://parquet.apache.org/docs/file-format/data-pages/)
- [Apache Parquet — Column Chunks](https://parquet.apache.org/docs/file-format/data-pages/columnchunks/)
- [Apache Parquet — Encodings](https://parquet.apache.org/docs/file-format/data-pages/encodings/)
- [Apache Parquet — Compression](https://parquet.apache.org/docs/file-format/data-pages/compression/)
- [Apache Parquet — Page Index specification](https://github.com/apache/parquet-format/blob/master/PageIndex.md)
- [Apache Parquet — Bloom Filter](https://parquet.apache.org/docs/file-format/bloomfilter/)
- [Apache Parquet — Configurations](https://parquet.apache.org/docs/file-format/configurations/)
- [Apache Parquet — Encryption](https://github.com/apache/parquet-format/blob/master/Encryption.md)
- [PyArrow — write_table](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.write_table.html)
- [PyArrow — read_table](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.read_table.html)
- [Apache Spark — Parquet Files](https://spark.apache.org/docs/latest/sql-data-sources-parquet.html)
- [Apache Iceberg — Table Spec](https://iceberg.apache.org/spec/)
- [Delta Lake — Protocol](https://github.com/delta-io/delta/blob/master/PROTOCOL.md)

> [!summary]
> Если понимаешь путь `footer → row group → column chunk → page → encoded values → typed buffers`, то понимаешь ядро Parquet. Predicate pushdown, compression, lakehouse manifests и distributed scans строятся вокруг этой модели. Изучай их как разные уровни, не смешивая storage format с execution engine и table format.
