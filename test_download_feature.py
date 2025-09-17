#!/usr/bin/env python3
"""
Тестовый скрипт для проверки функциональности скачивания файлов
"""
import sys
from pathlib import Path

# Добавляем путь к core модулю
sys.path.append(str(Path(__file__).parent / "core"))

from ficbook_parser_v2 import FicbookParserV2

def test_download_feature():
    """Тестирование функциональности скачивания"""

    print("🧪 ТЕСТИРОВАНИЕ ФУНКЦИОНАЛЬНОСТИ СКАЧИВАНИЯ")
    print("=" * 50)

    # Создаем парсер
    parser = FicbookParserV2()

    # Тестируем на одном фанфике
    test_url = "https://ficbook.net/readfic/01993df0-547a-740e-925b-6e30bfc8fa1d?premiumVisit=1"

    print(f"🎯 Тестируем на фанфике: {test_url}")
    print("-" * 50)

    # Парсим фанфик
    result = parser.parse_fic_from_url(test_url)

    if result:
        print("✅ Фанфик успешно спарсен!")
        print(f"📖 Название: {result.get('title', 'Неизвестно')}")
        print(f"👤 Автор: {result.get('author', 'Неизвестен')}")
        print(f"📚 Глав: {result.get('chapters_count', 0)}")

        # Проверяем информацию о скачивании
        download_link = result.get('download_link')
        download_result = result.get('download_result')

        print(f"\n📥 Ссылка для скачивания: {download_link}")

        if download_result:
            if download_result.get('success'):
                print("✅ Файл успешно скачан!")
                print(f"📁 Путь к файлу: {download_result.get('file_path')}")
                print(f"📊 Размер файла: {download_result.get('file_size', 0)} байт")

                # Проверяем, существует ли файл
                file_path = Path(download_result.get('file_path', ''))
                if file_path.exists():
                    actual_size = file_path.stat().st_size
                    print(f"✅ Файл существует на диске: {actual_size} байт")

                    # Показываем первые строки файла
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            lines = f.readlines()[:10]
                        print("📄 Первые строки файла:")
                        for i, line in enumerate(lines, 1):
                            print(f"   {i:2}. {line.strip()[:80]}...")
                            if i >= 5:
                                break
                    except Exception as e:
                        print(f"❌ Ошибка чтения файла: {e}")

                else:
                    print("❌ Файл не найден на диске!")
            else:
                print(f"❌ Ошибка скачивания: {download_result.get('error')}")
        else:
            print("ℹ️ Информация о скачивании отсутствует")

    else:
        print("❌ Ошибка парсинга фанфика")

    print("\n" + "=" * 50)
    print("🏁 ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")

if __name__ == "__main__":
    test_download_feature()
