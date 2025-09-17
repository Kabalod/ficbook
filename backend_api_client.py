#!/usr/bin/env python3
"""
API Client для передачи данных с парсера ficbook на бэкенд
Часть системы агрегации данных из 6 парсеров
"""
import requests
import json
import time
import sqlite3
from typing import List, Dict, Optional
from dataclasses import dataclass
from pathlib import Path
import logging
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class BackendConfig:
    """Конфигурация подключения к бэкенду"""
    base_url: str = "http://localhost:8000/api"
    api_key: str = "your-api-key-here"
    timeout: int = 30
    retry_attempts: int = 3
    batch_size: int = 10

@dataclass
class FicbookData:
    """Структура данных фанфика для передачи на бэкенд"""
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

class BackendAPIClient:
    """Клиент для взаимодействия с бэкенд API"""

    def __init__(self, config: BackendConfig = None):
        self.config = config or BackendConfig()
        self.session = requests.Session()

        # Настройка retry стратегии
        retry_strategy = Retry(
            total=self.config.retry_attempts,
            status_forcelist=[429, 500, 502, 503, 504],
            backoff_factor=1
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        # Устанавливаем заголовки
        self.session.headers.update({
            'Authorization': f'Bearer {self.config.api_key}',
            'Content-Type': 'application/json',
            'User-Agent': 'FicbookParser/2.0'
        })

    def test_connection(self) -> bool:
        """Тестирование подключения к бэкенду"""
        try:
            response = self.session.get(
                f"{self.config.base_url}/health",
                timeout=self.config.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ошибка подключения к бэкенду: {e}")
            return False

    def send_ficbook_data(self, data: FicbookData) -> Dict:
        """Отправка данных одного фанфика"""
        endpoint = f"{self.config.base_url}/content/fanfiction"

        payload = {
            "title": data.title,
            "author": data.author,
            "author_url": data.author_url,
            "summary": data.summary,
            "rating": data.rating,
            "status": data.status,
            "word_count": data.word_count,
            "chapters_count": data.chapters_count,
            "fandoms": data.fandoms,
            "tags": data.tags,
            "chapters": data.chapters,
            "source_url": data.source_url,
            "external_id": data.external_id,
            "content_type": data.content_type,
            "source": "ficbook_parser_v2",
            "timestamp": int(time.time())
        }

        try:
            response = self.session.post(
                endpoint,
                json=payload,
                timeout=self.config.timeout
            )

            if response.status_code == 201:
                logger.info(f"✅ Фанфик '{data.title}' успешно отправлен")
                return {"success": True, "id": response.json().get("id")}
            elif response.status_code == 409:
                logger.warning(f"⚠️ Фанфик '{data.title}' уже существует")
                return {"success": True, "duplicate": True}
            else:
                logger.error(f"❌ Ошибка отправки: {response.status_code} - {response.text}")
                return {"success": False, "error": response.text}

        except Exception as e:
            logger.error(f"❌ Ошибка сети: {e}")
            return {"success": False, "error": str(e)}

    def send_batch_data(self, data_list: List[FicbookData]) -> Dict:
        """Отправка данных пачкой"""
        endpoint = f"{self.config.base_url}/content/fanfiction/batch"

        payload = {
            "items": [{
                "title": data.title,
                "author": data.author,
                "author_url": data.author_url,
                "summary": data.summary,
                "rating": data.rating,
                "status": data.status,
                "word_count": data.word_count,
                "chapters_count": data.chapters_count,
                "fandoms": data.fandoms,
                "tags": data.tags,
                "chapters": data.chapters,
                "source_url": data.source_url,
                "external_id": data.external_id,
                "content_type": data.content_type,
                "source": "ficbook_parser_v2",
                "timestamp": int(time.time())
            } for data in data_list]
        }

        try:
            response = self.session.post(
                endpoint,
                json=payload,
                timeout=self.config.timeout * 2  # Удвоенное время для пачки
            )

            if response.status_code == 201:
                result = response.json()
                logger.info(f"✅ Пачка из {len(data_list)} фанфиков отправлена")
                return {
                    "success": True,
                    "processed": result.get("processed", 0),
                    "duplicates": result.get("duplicates", 0),
                    "errors": result.get("errors", 0)
                }
            else:
                logger.error(f"❌ Ошибка отправки пачки: {response.status_code} - {response.text}")
                return {"success": False, "error": response.text}

        except Exception as e:
            logger.error(f"❌ Ошибка сети при отправке пачки: {e}")
            return {"success": False, "error": str(e)}

    def get_sync_status(self) -> Dict:
        """Получение статуса синхронизации"""
        try:
            response = self.session.get(
                f"{self.config.base_url}/sync/status/ficbook",
                timeout=self.config.timeout
            )

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"❌ Ошибка получения статуса: {response.status_code}")
                return {"error": "Не удалось получить статус"}

        except Exception as e:
            logger.error(f"❌ Ошибка сети: {e}")
            return {"error": str(e)}

class FicbookDataExporter:
    """Экспортер данных из локальной БД в бэкенд"""

    def __init__(self, db_path: str = "ficbook_v2.db", config: BackendConfig = None):
        self.db_path = db_path
        self.api_client = BackendAPIClient(config)
        self.config = config or BackendConfig()

    def get_unsent_data(self, limit: int = None) -> List[FicbookData]:
        """Получение данных, которые ещё не отправлены в бэкенд"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Получаем фанфики, которые ещё не синхронизированы
        query = """
            SELECT
                url, title, author, author_url, summary, rating, status,
                word_count, chapters_count, fandoms, tags, chapters
            FROM fic_data
            WHERE synced = 0 OR synced IS NULL
            ORDER BY created_at DESC
        """

        if limit:
            query += f" LIMIT {limit}"

        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()

        ficbooks = []
        for row in rows:
            url, title, author, author_url, summary, rating, status, \
            word_count, chapters_count, fandoms, tags, chapters = row

            # Парсим JSON поля
            try:
                fandoms_list = json.loads(fandoms) if fandoms else []
                tags_list = json.loads(tags) if tags else []
                chapters_list = json.loads(chapters) if chapters else []
            except json.JSONDecodeError:
                fandoms_list = []
                tags_list = []
                chapters_list = []

            # Извлекаем external_id из URL
            external_id = url.split('/readfic/')[-1].split('?')[0] if '/readfic/' in url else ""

            ficbook = FicbookData(
                title=title or "Без названия",
                author=author or "Неизвестен",
                author_url=author_url or "",
                summary=summary or "",
                rating=rating or "Не указан",
                status=status or "В процессе",
                word_count=word_count or 0,
                chapters_count=chapters_count or 1,
                fandoms=fandoms_list,
                tags=tags_list,
                chapters=chapters_list,
                source_url=url,
                external_id=external_id
            )
            ficbooks.append(ficbook)

        return ficbooks

    def mark_as_sent(self, ficbook_data: FicbookData):
        """Отмечаем данные как отправленные"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE fic_data
            SET synced = 1, synced_at = ?
            WHERE url = ?
        """, (int(time.time()), ficbook_data.source_url))

        conn.commit()
        conn.close()

    def export_to_backend(self, batch_size: int = None) -> Dict:
        """Экспорт данных в бэкенд"""
        batch_size = batch_size or self.config.batch_size

        # Проверяем подключение
        if not self.api_client.test_connection():
            return {"error": "Нет подключения к бэкенду"}

        # Получаем данные для отправки
        unsent_data = self.get_unsent_data()
        if not unsent_data:
            return {"message": "Нет данных для отправки", "count": 0}

        logger.info(f"📤 Найдено {len(unsent_data)} фанфиков для отправки")

        total_processed = 0
        total_duplicates = 0
        total_errors = 0

        # Отправляем пачками
        for i in range(0, len(unsent_data), batch_size):
            batch = unsent_data[i:i + batch_size]
            logger.info(f"📦 Отправка пачки {i//batch_size + 1}/{(len(unsent_data) + batch_size - 1)//batch_size}")

            result = self.api_client.send_batch_data(batch)

            if result.get("success"):
                # Отмечаем отправленные данные
                for ficbook in batch:
                    self.mark_as_sent(ficbook)

                total_processed += result.get("processed", 0)
                total_duplicates += result.get("duplicates", 0)
                total_errors += result.get("errors", 0)
            else:
                logger.error(f"❌ Ошибка отправки пачки: {result.get('error')}")
                total_errors += len(batch)

            # Небольшая пауза между пачками
            time.sleep(1)

        return {
            "total_found": len(unsent_data),
            "processed": total_processed,
            "duplicates": total_duplicates,
            "errors": total_errors,
            "success_rate": (total_processed + total_duplicates) / len(unsent_data) * 100 if unsent_data else 0
        }

def main():
    """Основная функция для тестирования"""
    # Создаем конфигурацию (замените на реальные данные)
    config = BackendConfig(
        base_url="http://localhost:8000/api",
        api_key="your-api-key-here"
    )

    # Создаем экспортер
    exporter = FicbookDataExporter(config=config)

    # Тестируем подключение
    if not exporter.api_client.test_connection():
        print("❌ Нет подключения к бэкенду")
        return

    print("✅ Подключение к бэкенду установлено")

    # Экспортируем данные
    result = exporter.export_to_backend()

    print("📊 РЕЗУЛЬТАТЫ ЭКСПОРТА:")
    print(f"   Найдено данных: {result.get('total_found', 0)}")
    print(f"   Обработано: {result.get('processed', 0)}")
    print(f"   Дубликатов: {result.get('duplicates', 0)}")
    print(f"   Ошибок: {result.get('errors', 0)}")
    success_rate = result.get('success_rate', 0)
    print(f"   Процент успеха: {success_rate:.1f}%")
if __name__ == "__main__":
    main()

