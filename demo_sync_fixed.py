#!/usr/bin/env python3
"""
Демонстрация синхронизации данных с бэкенд API
Показывает полный процесс от получения данных до отправки
"""
import json
import time
from pathlib import Path
from backend_api_client import FicbookDataExporter, BackendConfig, FicbookDataExporter

def demo_sync_process():
    """Демонстрация процесса синхронизации"""

    print("🚀 ДЕМОНСТРАЦИЯ СИНХРОНИЗАЦИИ С БЭКЕНД API")
    print("=" * 60)

    # 1. Загружаем конфигурацию
    print("\n📋 ШАГ 1: Загрузка конфигурации")
    config_path = Path("backend_config.json")
    if config_path.exists():
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)

        config = BackendConfig(
            base_url=config_data['backend']['base_url'],
            api_key=config_data['backend']['api_key'],
            timeout=config_data['backend']['timeout'],
            batch_size=config_data['backend']['batch_size']
        )
        print("✅ Конфигурация загружена")
        print(f"   URL: {config.base_url}")
        print(f"   Batch size: {config.batch_size}")
    else:
        print("⚠️ Конфигурационный файл не найден, используем настройки по умолчанию")
        config = BackendConfig()

    # 2. Создаем экспортер
    print("\n📦 ШАГ 2: Создание экспортера данных")
    exporter = FicbookDataExporter(config=config)
    print("✅ Экспортер создан")

    # 3. Тестируем подключение
    print("\n🔗 ШАГ 3: Тестирование подключения к бэкенду")
    if exporter.api_client.test_connection():
        print("✅ Подключение к бэкенду установлено")
    else:
        print("❌ Не удалось подключиться к бэкенду")
        print("   Проверьте:")
        print("   - URL бэкенда в backend_config.json")
        print("   - API ключ")
        print("   - Доступность сервера")
        return

    # 4. Получаем несинхронизированные данные
    print("\n📊 ШАГ 4: Получение несинхронизированных данных")
    unsent_data = exporter.get_unsent_data(limit=5)  # Ограничим для демонстрации
    print(f"📋 Найдено {len(unsent_data)} несинхронизированных записей")

    if not unsent_data:
        print("ℹ️ Нет данных для синхронизации")
        print("   Попробуйте:")
        print("   1. Запустить парсер для сбора новых данных")
        print("   2. Проверить статус синхронизации в БД")
        return

    # 5. Показываем пример данных
    print("\n📖 ШАГ 5: Пример данных для отправки")
    for i, fic in enumerate(unsent_data[:2], 1):  # Покажем первые 2
        print(f"\n   📚 Фанфик {i}:")
        print(f"      Название: {fic.title}")
        print(f"      Автор: {fic.author}")
        print(f"      Глав: {fic.chapters_count}")
        print(f"      Слов: {fic.word_count}")
        print(f"      Статус: {fic.status}")
        print(f"      Фандомы: {', '.join(fic.fandoms[:3])}")  # Первые 3 фандома

    # 6. Демонстрация отправки (без реальной отправки)
    print("\n🚀 ШАГ 6: Демонстрация отправки данных")
    print("📤 Режим демонстрации - данные не будут отправлены")

    # Имитация процесса отправки
    total_to_send = len(unsent_data)
    batch_size = config.batch_size
    batches_count = (total_to_send + batch_size - 1) // batch_size

    print(f"   Всего данных: {total_to_send}")
    print(f"   Размер пачки: {batch_size}")
    print(f"   Количество пачек: {batches_count}")

    for batch_num in range(min(3, batches_count)):  # Покажем первые 3 пачки
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, total_to_send)
        batch_items = unsent_data[start_idx:end_idx]

        print(f"\n   📦 Пачка {batch_num + 1}/{batches_count}:")
        print(f"      Элементов: {len(batch_items)}")
        print("      Имитация отправки...")
        time.sleep(0.5)  # Имитация задержки
        print("      ✅ Пачка обработана (имитация)")

    # 7. Статистика синхронизации
    print("\n📊 ШАГ 7: Статистика синхронизации")
    print("   Для реальной отправки используйте:")
    print('   python -c "from backend_api_client import FicbookDataExporter; exporter = FicbookDataExporter(); result = exporter.export_to_backend(); print(\'Результат:\', result)"')

    print("\n🎯 ПРОЦЕСС СИНХРОНИЗАЦИИ:")
    print("   1. ✅ Парсер собирает данные и сохраняет в ficbook_v2.db")
    print("   2. ✅ Экспортер находит несинхронизированные записи")
    print("   3. ✅ Данные группируются в пачки")
    print("   4. ✅ Каждая пачка отправляется в бэкенд API")
    print("   5. ✅ Успешно отправленные записи отмечаются как synced")
    print("   6. ✅ При ошибках данные остаются для повторной отправки")

    print("\n🔄 АВТОМАТИЧЕСКАЯ СИНХРОНИЗАЦИЯ:")
    print("   • Настраивается через cron job или Task Scheduler")
    print("   • Запускается каждые 2-6 часов")
    print("   • Отправляет только новые данные")
    print("   • Логирует все операции")

    print("\n" + "=" * 60)
    print("🏁 ДЕМОНСТРАЦИЯ ЗАВЕРШЕНА")

if __name__ == "__main__":
    demo_sync_process()
