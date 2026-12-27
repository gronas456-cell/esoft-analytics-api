# E-Soft Analytics API

Аналитический REST API-сервис для загрузки табличных файлов (CSV, Excel), их очистки, расчета статистических метрик и генерации графиков.

**Стек:** Python 3.7+, Flask, Pandas, SQLAlchemy, PostgreSQL, Matplotlib, Seaborn.

---

## Инструкция по запуску

### 1. Подготовка базы данных
Убедитесь, что у вас установлен и запущен PostgreSQL, и создайте пустую базу данных:
```sql
CREATE DATABASE esoft_analytics;
```

### 2. Установка зависимостей
Клонируйте репозиторий, создайте виртуальное окружение и установите библиотеки:
```bash
git clone https://github.com
cd esoft-analytics-api

python -m venv venv
source venv/bin/activate      # для Linux/macOS
# venv\Scripts\activate       # для Windows

pip install -r requirements.txt
```

### 3. Конфигурация подключения
По умолчанию приложение подключается к БД по строке `postgresql://postgres:password@localhost:5432/esoft_analytics`. 
При необходимости задайте свои параметры через переменную окружения (или напрямую в `config.py`):
```bash
export DATABASE_URL="postgresql://user:password@localhost:5432/esoft_analytics"
```

### 4. Запуск приложения
```bash
python app.py
```
Таблицы в базе данных создадутся автоматически при старте. API будет доступно по адресу `http://127.0.0.1:5000`.

---

## Примеры запросов (API Endpoints)

### 1. Загрузка файла — `POST /upload`
Загружает `.csv`, `.xls` или `.xlsx` файл в PostgreSQL и сразу возвращает базовую статистику.

**Запрос:**
```bash
curl -X POST -F "file=@sales.csv" http://127.0.0
```

**Пример ответа (`201 Created`):**
```json
{
  "dataset_id": 1,
  "filename": "sales.csv",
  "message": "Файл успешно загружен и проанализирован",
  "statistics": {
    "columns": ["price", "quantity", "revenue"],
    "rows_count": 100,
    "mean": { "price": 150.5, "quantity": 4.2, "revenue": 632.1 },
    "median": { "price": 140.0, "quantity": 4.0, "revenue": 560.0 },
    "correlation": {
      "price": { "price": 1.0, "quantity": -0.15, "revenue": 0.78 },
      "quantity": { "price": -0.15, "quantity": 1.0, "revenue": 0.45 },
      "revenue": { "price": 0.78, "quantity": 0.45, "revenue": 1.0 }
    }
  }
}
```
*При попытке загрузить файл другого формата вернется ошибка `415 Unsupported Media Type`, при отсутствии файла — `400 Bad Request`.*

---

### 2. Получение статистики — `GET /data/stats`
Возвращает среднее значение, медиану и матрицу корреляций. Если параметр `id` не указан, берется последний загруженный файл.

**Запрос:**
```bash
# Статистика по исходным данным датасета с id=1
curl "http://127.0.0"

# Статистика после очистки данных (cleaned=true)
curl "http://127.0.0"
```

---

### 3. Очистка данных — `GET /data/clean`
Удаляет полные дубликаты строк и заполняет пропуски (`NaN`). Доступные стратегии заполнения числовых колонок (`strategy`): `mean` (по умолчанию), `median`, `zero`.

**Запрос:**
```bash
curl "http://127.0.0"
```

**Пример ответа (`200 OK`):**
```json
{
  "dataset_id": 1,
  "message": "Данные успешно очищены",
  "cleaning_report": {
    "initial_rows": 105,
    "final_rows": 100,
    "duplicates_removed": 5,
    "missing_values_filled": 8,
    "fill_strategy": "median"
  },
  "preview": [
    { "price": 150.0, "quantity": 3, "revenue": 450.0 }
  ]
}
```

---

### 4. Генерация графиков — `GET /data/plot`
Возвращает изображение графика в формате `PNG`.

**Запрос:**
```bash
# Сохранить тепловую карту корреляций в файл
curl "http://127.0.0" --output corr_heatmap.png

# Сохранить гистограмму распределения для конкретной колонки
curl "http://127.0.0" --output price_hist.png
```
*(Ссылки также можно открывать напрямую в браузере).*

---

### 5. Удаление набора данных — `DELETE /datasets/<id>`
Удаляет загруженный файл и результаты его анализа из PostgreSQL.

**Запрос:**
```bash
curl -X DELETE http://127.0.0
```
