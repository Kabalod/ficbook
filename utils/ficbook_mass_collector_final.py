#!/usr/bin/env python3
"""
ФИНАЛЬНЫЙ СБОРЩИК ФАНФИКОВ FICBOOK.SPACE
Учитывает все ограничения и использует лучшие методы обхода защиты
Запуск: python ficbook_mass_collector_final.py
"""
import sys
import os
import time
import random
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import sqlite3
from datetime import datetime

class FinalFicbookCollector:
    """Финальный сборщик с учетом всех ограничений ficbook.space"""

    def __init__(self, db_path: str = "ficbook_final_collection.db"):
        self.db_path = db_path
        self.session = self._setup_session()
        self.request_count = 0
        self.last_request_time = 0
        self._init_database()
        self.max_pages_available = 500  # Ограничение ficbook.space

    def _setup_session(self):
        """Настраивает сессию для ficbook.space"""
        session = requests.Session()
        session.verify = False

        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

        # Оптимальные заголовки для ficbook.space
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
            "DNT": "1",
            "Sec-GPC": "1",
            "Referer": "https://ficbook.space/"
        })

        # Cookies для ficbook.space
        session.cookies.update({
            "ficbook_essential": "1",
            "ficbook_analytics": "1",
            "ficbook_performance": "1"
        })

        print("🌐 Сессия настроена для ficbook.space")
        print("🔓 SSL верификация отключена")
        return session

    def _init_database(self):
        """Инициализирует базу данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fic_urls (
                id INTEGER PRIMARY KEY,
                url TEXT UNIQUE,
                status TEXT DEFAULT 'pending',
                title TEXT,
                page_number INTEGER,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fic_data (
                id INTEGER PRIMARY KEY,
                url TEXT UNIQUE,
                title TEXT,
                author TEXT,
                author_url TEXT,
                summary TEXT,
                rating TEXT,
                status TEXT,
                word_count INTEGER,
                chapters_count INTEGER,
                fandoms TEXT,
                tags TEXT,
                parsed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()
        print("🗄️ База данных инициализирована")

    def _add_realistic_delay(self):
        """Реалистичная задержка для ficbook.space"""
        base_delay = random.uniform(2.0, 4.0)

        # Дополнительные паузы
        if random.random() < 0.15:  # 15% шанс
            base_delay += random.uniform(2.0, 6.0)

        if random.random() < 0.08:  # 8% шанс
            base_delay += random.uniform(8.0, 20.0)

        if random.random() < 0.03:  # 3% шанс
            base_delay += random.uniform(30.0, 60.0)

        # Минимальная задержка между запросами
        time_since_last = time.time() - self.last_request_time
        if time_since_last < 1.0:
            base_delay += 1.0 - time_since_last

        time.sleep(base_delay)
        self.last_request_time = time.time()
        self.request_count += 1

    def check_availability(self):
        """Проверяет доступность и определяет количество страниц"""
        print("🔍 Определяем доступные страницы...")

        try:
            # Проверяем страницу 500
            url_500 = "https://ficbook.space/fanfiction?page=500"
            response = self.session.get(url_500, timeout=15)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                fic_links = soup.select("a[href*='/readfic/']")

                if len(fic_links) > 0:
                    print("✅ Доступны все 500 страниц!")
                    self.max_pages_available = 500
                    return 500
                else:
                    print("⚠️ Страница 500 существует, но фанфиков нет")
                    self.max_pages_available = 500
                    return 500

            # Если 500 недоступна, проверяем меньшие номера
            for page in [200, 100, 50, 10]:
                url = f"https://ficbook.space/fanfiction?page={page}"
                response = self.session.get(url, timeout=10)

                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    fic_links = soup.select("a[href*='/readfic/']")

                    if len(fic_links) > 0:
                        print(f"✅ Доступно минимум {page} страниц")
                        self.max_pages_available = page
                        return page

            # Если ничего не доступно, проверяем главную страницу
            response = self.session.get("https://ficbook.space/fanfiction", timeout=10)
            if response.status_code == 200:
                print("✅ Доступна минимум 1 страница")
                self.max_pages_available = 1
                return 1

        except Exception as e:
            print(f"❌ Ошибка при проверке: {e}")

        print("❌ Не удалось определить доступные страницы")
        return 0

    def collect_urls_from_page(self, page_num: int):
        """Собирает URL с одной страницы"""
        try:
            if page_num == 1:
                url = "https://ficbook.space/fanfiction"
            else:
                url = f"https://ficbook.space/fanfiction?page={page_num}"

            print(f"📖 Страница {page_num}: {url}")

            # Задержка
            self._add_realistic_delay()

            # Запрос
            response = self.session.get(url, timeout=30)

            if response.status_code != 200:
                print(f"⚠️ Статус {response.status_code}")
                return 0

            # Проверяем на блокировку
            if any(blocked in response.text.lower() for blocked in [
                "доступ ограничен", "blocked", "forbidden", "403",
                "проверка на робота", "captcha"
            ]):
                print("🚫 Страница заблокирована!")
                return -1  # Сигнал остановки

            soup = BeautifulSoup(response.text, 'html.parser')
            fic_links = soup.select("a[href*='/readfic/']")

            collected = 0
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            for link in fic_links:
                href = link.get('href')
                if href:
                    full_url = urljoin("https://ficbook.space", href)
                    if '/readfic/' in full_url:
                        try:
                            cursor.execute('''
                                INSERT OR IGNORE INTO fic_urls (url, page_number)
                                VALUES (?, ?)
                            ''', (full_url, page_num))
                            collected += 1
                        except sqlite3.IntegrityError:
                            pass  # URL уже существует

            conn.commit()
            conn.close()

            print(f"📚 Собрано: {collected} URL")
            return collected

        except Exception as e:
            print(f"❌ Ошибка на странице {page_num}: {e}")
            return 0

    def collect_all_pages(self):
        """Собирает URL со всех доступных страниц"""
        print("🚀 СБОР URL СО ВСЕХ ДОСТУПНЫХ СТРАНИЦ")
        print("=" * 60)

        # Определяем доступные страницы
        available_pages = self.check_availability()
        if available_pages == 0:
            print("❌ Нет доступных страниц")
            return 0

        print(f"📊 Будем собирать: {available_pages} страниц")
        print("⏰ Это займет примерно 1-2 часа...")

        total_collected = 0
        pages_with_content = 0

        for page_num in range(1, available_pages + 1):
            result = self.collect_urls_from_page(page_num)

            if result == -1:  # Блокировка
                print("🚫 Обнаружена блокировка, останавливаемся")
                break
            elif result > 0:
                total_collected += result
                pages_with_content += 1

            # Показываем прогресс каждые 50 страниц
            if page_num % 50 == 0:
                print(f"📊 Прогресс: {page_num}/{available_pages} страниц, {total_collected} URL")

        print("
🎉 СБОР URL ЗАВЕРШЕН!"        print(f"📚 Всего собрано: {total_collected} URL")
        print(f"📄 Страниц обработано: {pages_with_content}")
        print(".1f"
        return total_collected

    def parse_fic_from_url(self, url: str):
        """Парсит один фанфик"""
        try:
            self._add_realistic_delay()

            print(f"🎬 Парсинг: {url.split('/')[-1]}")

            response = self.session.get(url, timeout=30)

            if response.status_code != 200:
                print(f"⚠️ Статус {response.status_code}")
                return None

            # Проверяем на блокировку
            if any(blocked in response.text.lower() for blocked in [
                "доступ ограничен", "blocked", "forbidden", "403",
                "проверка на робота", "captcha"
            ]):
                print("🚫 Фанфик заблокирован")
                return None

            soup = BeautifulSoup(response.text, 'html.parser')

            # Извлекаем данные
            work_data = {'url': url}

            # Заголовок
            title_elem = soup.select_one("h1, h2.title")
            work_data['title'] = title_elem.get_text(" ", strip=True) if title_elem else "Без названия"

            # Автор
            author_elem = soup.select_one("a[rel='author'], a[href*='/authors/']")
            if author_elem:
                work_data['author'] = author_elem.get_text(" ", strip=True)
                work_data['author_url'] = urljoin("https://ficbook.space", author_elem['href'])
            else:
                work_data['author'] = "Неизвестен"

            # Описание
            summary_elem = soup.select_one(".summary, .annotation, .work-description, .description")
            work_data['summary'] = summary_elem.get_text(" ", strip=True) if summary_elem else ""

            # Рейтинг
            rating_elem = None
            for dt in soup.select("dt"):
                if "рейтинг" in dt.get_text().lower():
                    rating_elem = dt.find_next_sibling("dd")
                    break
            work_data['rating'] = rating_elem.get_text(" ", strip=True) if rating_elem else "Не указан"

            # Статус
            status_elem = None
            for dt in soup.select("dt"):
                if "статус" in dt.get_text().lower():
                    status_elem = dt.find_next_sibling("dd")
                    break
            work_data['status'] = status_elem.get_text(" ", strip=True) if status_elem else "In Progress"

            # Размер (слов)
            size_elem = None
            for dt in soup.select("dt"):
                if "размер" in dt.get_text().lower():
                    size_elem = dt.find_next_sibling("dd")
                    break

            word_count = 0
            if size_elem:
                import re
                match = re.search(r"(\d[\d\s]*)\s*слов", size_elem.get_text(), re.I)
                if match:
                    word_count = int(match.group(1).replace(" ", ""))

            work_data['word_count'] = word_count

            # Фандомы
            fandoms = []
            for link in soup.select(".tags a[data-entity='fandom'], a[href*='/fanfiction']"):
                fandom = link.get_text(" ", strip=True)
                if fandom and fandom not in fandoms:
                    fandoms.append(fandom)
            work_data['fandoms'] = fandoms

            # Теги
            tags = []
            for link in soup.select(".tags a[data-entity='tag'], a[href*='/tags']"):
                tag = link.get_text(" ", strip=True)
                if tag and tag not in tags:
                    tags.append(tag)
            work_data['tags'] = tags

            # Главы
            chapters = soup.select("div.part")
            work_data['chapters_count'] = len(chapters)

            # Сохраняем в базу данных
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT OR REPLACE INTO fic_data (
                    url, title, author, author_url, summary, rating, status,
                    word_count, chapters_count, fandoms, tags
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                work_data['url'],
                work_data['title'],
                work_data['author'],
                work_data.get('author_url', ''),
                work_data['summary'],
                work_data['rating'],
                work_data['status'],
                work_data['word_count'],
                work_data['chapters_count'],
                ','.join(work_data['fandoms']),
                ','.join(work_data['tags'])
            ))

            # Обновляем статус URL
            cursor.execute("UPDATE fic_urls SET status = 'parsed' WHERE url = ?", (url,))

            conn.commit()
            conn.close()

            print(f"✅ Спарсено: {work_data['title'][:50]}...")
            return work_data

        except Exception as e:
            print(f"❌ Ошибка парсинга: {e}")

            # Обновляем статус как ошибку
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("UPDATE fic_urls SET status = 'error' WHERE url = ?", (url,))
                conn.commit()
                conn.close()
            except:
                pass

            return None

    def parse_batch(self, limit: int = 100):
        """Парсит пачку фанфиков"""
        print(f"🎬 ПАРСИНГ ПАЧКИ: {limit} фанфиков")
        print("=" * 50)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Получаем URL для парсинга
        cursor.execute('''
            SELECT url FROM fic_urls
            WHERE status = 'pending'
            ORDER BY page_number ASC, added_at ASC
            LIMIT ?
        ''', (limit,))

        urls = [row[0] for row in cursor.fetchall()]
        conn.close()

        if not urls:
            print("❌ Нет URL для парсинга")
            return 0

        print(f"📋 Найдено URL: {len(urls)}")

        parsed = 0
        for i, url in enumerate(urls, 1):
            print(f"\n[{i}/{len(urls)}] Обработка...")
            result = self.parse_fic_from_url(url)
            if result:
                parsed += 1

            # Показываем прогресс
            if i % 20 == 0:
                print(f"📊 Прогресс: {parsed}/{i} спарсено")

        print("
🎉 ПАРСИНГ ЗАВЕРШЕН!"        print(f"✅ Спарсено: {parsed}/{len(urls)}")
        print(".1f"
        return parsed

    def get_stats(self):
        """Получает статистику сбора"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stats = {}

        # Статистика URL
        cursor.execute("SELECT COUNT(*) FROM fic_urls")
        stats['total_urls'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'parsed'")
        stats['parsed_urls'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'pending'")
        stats['pending_urls'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'error'")
        stats['error_urls'] = cursor.fetchone()[0]

        # Статистика данных
        cursor.execute("SELECT COUNT(*) FROM fic_data")
        stats['fic_count'] = cursor.fetchone()[0]

        if stats['fic_count'] > 0:
            cursor.execute("SELECT AVG(word_count) FROM fic_data WHERE word_count > 0")
            avg_words = cursor.fetchone()[0]
            stats['avg_words'] = int(avg_words) if avg_words else 0

            cursor.execute("SELECT AVG(chapters_count) FROM fic_data")
            avg_chapters = cursor.fetchone()[0]
            stats['avg_chapters'] = round(avg_chapters, 1) if avg_chapters else 0

        conn.close()
        return stats

    def print_stats(self):
        """Выводит статистику"""
        stats = self.get_stats()

        print("\n📊 СТАТИСТИКА СБОРА FICBOOK.SPACE")
        print("=" * 50)
        print(f"📚 Всего URL собрано: {stats['total_urls']:,}")
        print(f"✅ Спарсено фанфиков: {stats['parsed_urls']:,}")
        print(f"⏳ Ожидают парсинга: {stats['pending_urls']:,}")
        print(f"❌ Ошибок: {stats['error_urls']:,}")
        print(f"💾 Сохранено данных: {stats['fic_count']:,}")

        if stats['fic_count'] > 0:
            print(f"📖 Среднее слов: {stats['avg_words']:,}")
            print(f"📚 Среднее глав: {stats['avg_chapters']}")

        progress = (stats['parsed_urls'] / max(stats['total_urls'], 1)) * 100
        print(".1f"
    def run_full_collection(self):
        """Запускает полный цикл сбора"""
        print("🚀 ЗАПУСК ПОЛНОГО СБОРА FICBOOK.SPACE")
        print("=" * 60)

        # Этап 1: Сбор URL
        print("\n🎯 ЭТАП 1: СБОР URL")
        urls_collected = self.collect_all_pages()

        if urls_collected == 0:
            print("❌ Не удалось собрать URL")
            return

        # Этап 2: Парсинг
        print("\n🎯 ЭТАП 2: ПАРСИНГ ФАНФИКОВ")
        print("💡 Можно прерывать и продолжать позже")

        batch_size = 50  # Размер пачки
        total_parsed = 0

        while True:
            parsed = self.parse_batch(batch_size)
            total_parsed += parsed

            if parsed == 0:
                print("🎉 Все доступные фанфики спарсены!")
                break

            print(f"\n📊 Всего спарсено: {total_parsed}")

            # Предложение продолжить или остановиться
            try:
                choice = input("Продолжить парсинг? (y/n): ").lower().strip()
                if choice != 'y':
                    print("👋 Парсинг остановлен пользователем")
                    break
            except KeyboardInterrupt:
                print("
👋 Парсинг прерван пользователем"                break
            except:
                print("⚠️ Продолжаем парсинг...")

        # Финальная статистика
        print("
🎉 ПОЛНЫЙ СБОР ЗАВЕРШЕН!"        self.print_stats()

def main():
    """Главная функция"""
    print("🎬 FICBOOK.SPACE МАССОВЫЙ СБОРЩИК")
    print("=" * 50)
    print("Учитывает ограничения: максимум 500 страниц без фильтров")

    collector = FinalFicbookCollector()

    # Показываем меню
    while True:
        print("
📋 ВЫБЕРИТЕ ДЕЙСТВИЕ:"        print("1. 🚀 Полный сбор (сбор URL + парсинг)")
        print("2. 📥 Только сбор URL")
        print("3. 🎬 Только парсинг")
        print("4. 📊 Показать статистику")
        print("5. 🔍 Проверить доступность")
        print("6. ❌ Выход")

        try:
            choice = input("\nВыберите (1-6): ").strip()

            if choice == '1':
                collector.run_full_collection()
            elif choice == '2':
                collector.collect_all_pages()
            elif choice == '3':
                limit = input("Сколько фанфиков парсить? (default: 50): ").strip()
                limit = int(limit) if limit.isdigit() else 50
                collector.parse_batch(limit)
            elif choice == '4':
                collector.print_stats()
            elif choice == '5':
                available = collector.check_availability()
                print(f"Доступно страниц: {available}")
            elif choice == '6':
                print("👋 До свидания!")
                break
            else:
                print("❌ Неверный выбор")

        except KeyboardInterrupt:
            print("
👋 Прервано пользователем"            break
        except Exception as e:
            print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    main()
