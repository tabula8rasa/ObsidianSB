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

---

# 2. От логической таблицы к физическому файлу

## 2.1. Иерархия

![[Pasted image 20261230183305.png|1000]]

| Уровень | Что представляет | Роль |
|---|---|---|
| File | Самостоятельный объект хранения | Схема, метаданные, группы строк |
| Row group | Горизонтальный диапазон логических строк | Гранулярность статистики, параллелизма и исключения групп |
| Column chunk | Значения одного физического leaf field в одной группе | Чтение выбранной колонки, собственный codec и encodings |
| Page | Последовательность уровней и/или значений одного chunk | Кодирование, сжатие, декодирование |
| Value | Физическое значение или запись уровней | Элемент логического столбца |

## 2.2. Как совмещаются строки и колонки

Пусть 8 строк разбиты на две группы:

```text
                    ROW GROUP 0          ROW GROUP 1
Row ordinal:        0  1  2  3           4   5   6   7

id chunk:           1  2  3  4           5   6   7   8
region chunk:       EU EU EU EU          US  US  US  US
amount chunk:       10 20 ∅  40          100 110 ∅  130
```

- Каждый row group представляет независимый диапазон строк.
- У соседних колонок нет требования иметь одинаковое число страниц или одинаковые границы страниц.
- У нескольких файлов одной таблицы нет общего встроенного идентификатора строки.
- Row group — не партиция таблицы, не Spark partition и не HDFS block.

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

## 5.3. Required, optional, repeated

```text
message order {
  required int64 id;
  optional binary region (STRING);
  repeated int64 amount;
}
```

- REQUIRED — поле должно присутствовать, если его родитель существует.
- OPTIONAL — поле может отсутствовать.
- REPEATED — может повторяться.
- Логические LIST и MAP имеют стандартные вложенные схемы, а не произвольный физический массив.
- Группы не являются самостоятельными chunks: данные записываются в их листовые поля.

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
# 12. Статистика, индексы и data skipping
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


[Apache Parquet](https://parquet.apache.org)
