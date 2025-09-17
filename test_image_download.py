#!/usr/bin/env python3
"""
Тестовый скрипт для проверки скачивания изображений
"""
import sys
from pathlib import Path

# Добавляем путь к core модулю
sys.path.append(str(Path(__file__).parent / "core"))

from ficbook_parser_v2 import FicbookParserV2

def test_image_download():
    """Тестирование скачивания изображений"""

    print("🖼️ ТЕСТИРОВАНИЕ СКАЧИВАНИЯ ИЗОБРАЖЕНИЙ")
    print("=" * 50)

    # Создаем парсер
    parser = FicbookParserV2()

    # Тестируем на фанфике, который может содержать изображения
    test_urls = [
        "https://ficbook.net/readfic/01993df0-547a-740e-925b-6e30bfc8fa1d",  # Уже тестировали
        "https://ficbook.net/readfic/0199401e-1601-7be9-8c9a-8959ee684acd",  # Другой фанфик
    ]

    total_images_downloaded = 0

    for i, test_url in enumerate(test_urls, 1):
        print(f"\n🎯 ТЕСТ {i}/{len(test_urls)}: {test_url}")
        print("-" * 50)

        try:
            # Парсим фанфик
            result = parser.parse_fic_from_url(test_url)

            if result:
                print("✅ Фанфик успешно спарсен!")
                print(f"📖 Название: {result.get('title', 'Неизвестно')}")
                print(f"📄 Глав: {result.get('chapters_count', 0)}")

                # Проверяем изображения в каждой главе
                chapters = result.get('chapters', [])
                fic_images_total = 0

                for chapter in chapters:
                    chapter_images = chapter.get('images', [])
                    images_count = chapter.get('images_count', 0)

                    if images_count > 0:
                        print(f"  📸 Глава '{chapter.get('title', 'Без названия')}': {images_count} изображений")
                        fic_images_total += images_count

                        # Показываем информацию об изображениях
                        for img_info in chapter_images:
                            print(f"    🖼️ {img_info.get('filename', 'unknown')} ({img_info.get('size', 0)} байт)")

                if fic_images_total > 0:
                    print(f"✅ Всего изображений в фанфике: {fic_images_total}")
                    total_images_downloaded += fic_images_total

                    # Проверяем, создалась ли папка с изображениями
                    fic_id = test_url.split('/')[-1].split('?')[0]
                    images_dir = Path("downloads") / "images" / fic_id
                    if images_dir.exists():
                        files = list(images_dir.glob("*"))
                        print(f"📁 Создана папка: {images_dir} ({len(files)} файлов)")
                    else:
                        print("⚠️ Папка с изображениями не найдена")
                else:
                    print("ℹ️ Изображений в фанфике не найдено")

            else:
                print("❌ Ошибка парсинга фанфика")

        except Exception as e:
            print(f"❌ Ошибка при тестировании: {e}")

    print("\n🎉 ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
    print("=" * 50)
    print(f"🖼️ Всего скачано изображений: {total_images_downloaded}")

    if total_images_downloaded > 0:
        print("✅ Функционал скачивания изображений работает!")
    else:
        print("ℹ️ Изображения не найдены в тестовых фанфиках")

if __name__ == "__main__":
    test_image_download()
