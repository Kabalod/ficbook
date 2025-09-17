#!/usr/bin/env python3
"""
Тестовый скрипт для проверки исправления кодировки скачиваемых файлов
"""
import sys
from pathlib import Path

# Добавляем путь к core модулю
sys.path.append(str(Path(__file__).parent / "core"))

from ficbook_parser_v2 import FicbookParserV2

def test_encoding_fix():
    """Тестирование исправления кодировки"""

    print("🧪 ТЕСТИРОВАНИЕ ИСПРАВЛЕНИЯ КОДИРОВКИ")
    print("=" * 50)

    # Создаем парсер
    parser = FicbookParserV2()

    # Тестируем на фанфике с русским текстом
    test_url = "https://ficbook.net/readfic/01993df0-547a-740e-925b-6e30bfc8fa1d"

    print(f"🎯 Тестируем на фанфике: {test_url}")
    print("-" * 50)

    # Парсим фанфик
    result = parser.parse_fic_from_url(test_url)

    if result:
        print("✅ Фанфик успешно спарсен!")
        print(f"📖 Название: {result.get('title', 'Неизвестно')}")
        print(f"👤 Автор: {result.get('author', 'Неизвестен')}")

        # Проверяем информацию о скачивании
        download_result = result.get('download_result')

        if download_result and download_result.get('success'):
            file_path = Path(download_result.get('file_path', ''))
            encoding = download_result.get('encoding', 'неизвестна')

            print("\n✅ Файл успешно скачан!")
            print(f"📁 Путь к файлу: {file_path}")
            print(f"🔤 Использованная кодировка: {encoding}")
            print(f"📊 Размер файла: {download_result.get('file_size', 0)} байт")

            # Проверяем содержимое файла
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()

                    # Ищем русские символы
                    russian_chars = sum(1 for c in content if ord(c) > 127)
                    replacement_chars = content.count('�')

                    print("\n📄 АНАЛИЗ СОДЕРЖИМОГО:")
                    print(f"   Всего символов: {len(content)}")
                    print(f"   Русских символов: {russian_chars}")
                    print(f"   Символов замены (�): {replacement_chars}")

                    if russian_chars > 0:
                        print("   ✅ Найдены русские символы - кодировка работает!")
                        # Показываем пример текста
                        lines = content.split('\n')[:5]
                        print("   📖 Пример текста:")
                        for i, line in enumerate(lines, 1):
                            if line.strip():
                                print(f"      {i}. {line.strip()[:100]}...")
                    else:
                        print("   ⚠️ Русские символы не найдены")

                    if replacement_chars > len(content) * 0.05:  # Более 5% символов замены
                        print("   ❌ Слишком много символов замены - проблемы с кодировкой")
                    else:
                        print("   ✅ Кодировка корректна")

                except Exception as e:
                    print(f"❌ Ошибка чтения файла: {e}")
            else:
                print("❌ Файл не найден на диске!")
        else:
            print(f"❌ Ошибка скачивания: {download_result.get('error', 'Неизвестная ошибка') if download_result else 'Результат скачивания отсутствует'}")

    else:
        print("❌ Ошибка парсинга фанфика")

    print("\n" + "=" * 50)
    print("🏁 ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")

if __name__ == "__main__":
    test_encoding_fix()

