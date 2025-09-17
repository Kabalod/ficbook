# 🔗 Интеграция с Бэкенд API

## Обзор

Этот модуль обеспечивает интеграцию парсера ficbook с централизованным бэкенд-сервисом агрегации контента. Поддерживает унифицированный интерфейс для всех 6 парсеров системы.

## 🏗️ Архитектура

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Ficbook       │    │   Backend API    │    │   Database      │
│   Parser        │───▶│   Service        │───▶│   (MongoDB/     │
│                 │    │                  │    │    PostgreSQL)  │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   Frontend      │
                       │   Dashboard     │
                       └─────────────────┘
```

## 📋 Файлы интеграции

- `backend_api_client.py` - API клиент для отправки данных
- `backend_api_spec.py` - Спецификация API endpoints
- `backend_config.json` - Конфигурация подключения
- `test_backend_api.py` - Тестовый скрипт

## ⚙️ Настройка

### 1. Конфигурация подключения

Отредактируйте `backend_config.json`:

```json
{
  "backend": {
    "base_url": "http://your-backend-url.com/api",
    "api_key": "your-secure-api-key-here",
    "timeout": 30,
    "retry_attempts": 3,
    "batch_size": 10
  }
}
```

### 2. Получение API ключа

1. Зарегистрируйтесь в системе агрегации
2. Получите API ключ в личном кабинете
3. Добавьте ключ в конфигурацию

### 3. Настройка базы данных

Убедитесь, что в таблице `fic_data` есть колонка `synced`:

```sql
ALTER TABLE fic_data ADD COLUMN synced INTEGER DEFAULT 0;
ALTER TABLE fic_data ADD COLUMN synced_at INTEGER;
```

## 🚀 Использование

### Ручная отправка данных

```python
from backend_api_client import FicbookDataExporter

# Создаем экспортер
exporter = FicbookDataExporter()

# Отправляем несинхронизированные данные
result = exporter.export_to_backend()
print(f"Отправлено: {result['processed']} записей")
```

### Интеграция в парсер

Добавьте в основной цикл парсера:

```python
# После успешного парсинга фанфика
if parsing_successful:
    # Сохраняем в локальную БД
    self._save_fic_to_db(work_data)

    # Отправляем в бэкенд
    try:
        exporter = FicbookDataExporter()
        result = exporter.export_to_backend(batch_size=1)
        if result.get('success'):
            logger.info("✅ Данные отправлены в бэкенд")
    except Exception as e:
        logger.warning(f"⚠️ Не удалось отправить в бэкенд: {e}")
```

## 📡 API Endpoints

### Health Check
```http
GET /api/health
```

### Отправка одного фанфика
```http
POST /api/content/fanfiction
Authorization: Bearer <api_key>
Content-Type: application/json

{
  "title": "Название фанфика",
  "author": "Автор",
  "word_count": 15000,
  "chapters_count": 25,
  "fandoms": ["Гарри Поттер"],
  "source": "ficbook_parser_v2",
  "external_id": "ficbook_id_123"
}
```

### Пакетная отправка
```http
POST /api/content/fanfiction/batch
Authorization: Bearer <api_key>
Content-Type: application/json

{
  "items": [
    { /* данные фанфика 1 */ },
    { /* данные фанфика 2 */ }
  ]
}
```

### Статус синхронизации
```http
GET /api/sync/status/ficbook
Authorization: Bearer <api_key>
```

## 🔧 Структура данных

### FicbookData
```python
@dataclass
class FicbookData:
    title: str
    author: str
    author_url: str
    summary: str
    rating: str
    status: str
    word_count: int
    chapters_count: int
    fandoms: List[str]
    tags: List[str]
    chapters: List[Dict]
    source_url: str
    external_id: str
    content_type: str = "fanfiction"
```

### Глава фанфика
```python
{
  "number": 1,
  "title": "Название главы",
  "content": "Текст главы...",
  "content_length": 5000
}
```

## 🧪 Тестирование

### Тест подключения
```bash
python test_backend_api.py
```

### Проверка отправки данных
```bash
python -c "
from backend_api_client import FicbookDataExporter
exporter = FicbookDataExporter()
result = exporter.export_to_backend()
print('Результат:', result)
"
```

## 🔄 Автоматическая синхронизация

### Настройка cron job (Linux/Mac)
```bash
# Каждый час
0 * * * * cd /path/to/parser && python backend_api_client.py --sync
```

### Настройка Task Scheduler (Windows)
```powershell
# Создать задачу на каждые 2 часа
schtasks /create /tn "FicbookSync" /tr "python D:\par\backend_api_client.py --sync" /sc hourly /mo 2
```

## 📊 Мониторинг

### Проверка статуса
```python
from backend_api_client import BackendAPIClient

client = BackendAPIClient()
status = client.get_sync_status()
print("Статус синхронизации:", status)
```

### Метрики
- Количество отправленных записей
- Процент успешных отправок
- Время ответа API
- Количество ошибок

## 🛠️ Устранение неисправностей

### Ошибка авторизации
```
❌ Ошибка: 401 Unauthorized
```
**Решение:** Проверьте API ключ в `backend_config.json`

### Таймаут подключения
```
❌ Ошибка: Connection timeout
```
**Решение:** Увеличьте `timeout` в конфигурации или проверьте сеть

### Дубликаты данных
```
⚠️ Дубликат найден
```
**Решение:** Нормальное поведение, дубликаты игнорируются

## 🔒 Безопасность

### Рекомендации
1. Используйте HTTPS для всех подключений
2. Храните API ключи в защищенном месте
3. Регулярно обновляйте ключи
4. Мониторьте логи на предмет подозрительной активности

### Шифрование данных
```python
# Данные автоматически шифруются при отправке
# Используется TLS 1.3 для защиты в транзите
```

## 📈 Масштабирование

### Для большого количества данных
1. Увеличьте `batch_size` в конфигурации
2. Настройте асинхронную отправку
3. Используйте очередь сообщений (RabbitMQ/Kafka)
4. Добавьте нагрузочное тестирование

### Мониторинг производительности
```python
# Время отправки пачки
start_time = time.time()
result = client.send_batch_data(data)
end_time = time.time()
print(f"Время отправки: {end_time - start_time:.2f} сек")
```

## 🔧 Расширение для других парсеров

### Добавление нового парсера
1. Добавьте конфигурацию в `backend_config.json`
2. Создайте класс данных (наследник от базового)
3. Реализуйте экспортер для конкретного парсера
4. Настройте маппинг в `backend_api_spec.py`

### Пример для другого парсера
```python
class AO3DataExporter(FicbookDataExporter):
    def get_parser_name(self):
        return "ao3"

    def transform_data(self, raw_data):
        # Специфическая трансформация для AO3
        return transformed_data
```

## 📞 Поддержка

При возникновении проблем:
1. Проверьте логи в `ficbook_parser.log`
2. Запустите тестовый скрипт
3. Проверьте статус API: `GET /api/health`
4. Свяжитесь с администратором системы

---

## 🎯 Ключевые преимущества

✅ **Унифицированный интерфейс** для всех парсеров
✅ **Автоматическая дедупликация** данных
✅ **Надежная обработка ошибок** с повторами
✅ **Пакетная отправка** для оптимизации
✅ **Мониторинг и метрики** для контроля
✅ **Безопасная авторизация** с JWT токенами
✅ **Масштабируемая архитектура** для роста

