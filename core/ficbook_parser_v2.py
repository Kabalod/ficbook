#!/usr/bin/env python3
"""
Обновленный парсер ficbook.net с поддержкой новой структуры сайта
Использует авторизацию и обход всех защит
"""
import os
import sys
import time
import random
import json
import requests
import subprocess
import re
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Set, Optional
import sqlite3
from datetime import datetime
import urllib3
import argparse
import asyncio

class FicbookParserV2:
    """Обновленный парсер ficbook.net для новой структуры сайта"""

    def __init__(self, db_path: str = "ficbook_v2.db", use_proxy: bool = False, proxy_list: list = None, use_browser: bool = True, speed_multiplier: float = 1.0):
        self.db_path = db_path
        self.use_proxy = use_proxy
        self.proxy_list = proxy_list or []
        self.current_proxy_index = 0
        self.use_browser = use_browser
        self.browser = None
        self.page = None
        self.speed_multiplier = speed_multiplier

        # Пути к Chrome и скриптам
        self.chrome_dir = Path("chrome")
        self.login_script = self.chrome_dir / "ficbook_login_v2.js"

        # Инициализация
        self._init_database()
        self._load_progress()

        if use_browser:
            self._init_browser()
        elif not use_browser:
            raise ValueError("❌ Режим requests запрещен! Используйте --use-browser для обхода Cloudflare")
        else:
            self.session = self._setup_session()
            self.request_count = 0
            self.last_request_time = 0

        # Инициализируем недостающие атрибуты для совместимости
        if not hasattr(self, 'request_count'):
            self.request_count = 0
        if not hasattr(self, 'last_request_time'):
            self.last_request_time = 0
        if not hasattr(self, 'session'):
            self.session = None

    def _init_browser(self):
        """Инициализирует браузер через Node.js и Puppeteer"""
        print("🌐 ИНИЦИАЛИЗАЦИЯ БРАУЗЕРА")
        print("=" * 30)

        try:
            # Проверяем авторизацию
            if not self._check_auth_status():
                print("🔐 Авторизация не найдена")
                print("💡 Используйте уже открытый браузер с ficbook.net")
                print("💡 Или выполните авторизацию вручную")
                print("⏳ Продолжаем с существующей сессией...")

            print("✅ Браузер готов к работе")
            self.browser_mode = True

        except Exception as e:
            print(f"❌ Ошибка инициализации браузера: {e}")
            raise Exception(f"Браузерный режим обязателен для обхода Cloudflare: {e}")

    def _check_auth_status(self):
        """Проверяет статус авторизации"""
        result_file = self.chrome_dir / "ficbook_login_result.json"
        if not result_file.exists():
            return False

        try:
            with open(result_file, 'r', encoding='utf-8') as f:
                result = json.load(f)
            return result.get('success', False)
        except:
            return False

    def browser_get_page(self, url, timeout=30000):
        """Получает страницу через браузер (обязательно)"""
        if not self.use_browser:
            raise Exception("❌ Браузерный режим обязателен! Requests режим запрещен из-за Cloudflare")

        try:
            # Проверяем и создаем папку chrome если нужно
            self.chrome_dir.mkdir(exist_ok=True)

            # Создаем Node.js скрипт для получения страницы
            speed_multiplier_js = self.speed_multiplier
            script_content = f'''
const puppeteer = require('puppeteer-extra');
const StealthPlugin = require('puppeteer-extra-plugin-stealth');
const AnonymizeUAPlugin = require('puppeteer-extra-plugin-anonymize-ua');
const AdblockerPlugin = require('puppeteer-extra-plugin-adblocker');

puppeteer.use(StealthPlugin());
puppeteer.use(AnonymizeUAPlugin());
puppeteer.use(AdblockerPlugin({{ blockTrackers: true }}));

async function getPage() {{
  const browser = await puppeteer.launch({{
    headless: true,
    executablePath: process.platform === 'win32'
      ? 'C:\\\\Program Files\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe'
      : process.platform === 'darwin'
      ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
      : '/usr/bin/google-chrome',
    args: [
      `--user-data-dir=${{__dirname.replace(/\\\\/g, '/')}}/chrome-profile`,
      '--profile-directory=Default',
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--disable-blink-features=AutomationControlled',
      '--ignore-certificate-errors',
      '--ignore-ssl-errors',
      '--window-size=1366,768'
    ],
    ignoreDefaultArgs: ['--enable-automation'],
    ignoreHTTPSErrors: true
  }});

  try {{
    const page = await browser.newPage();

    // Установка cookies из файла
    try {{
      const path = require('path');
      const cookiesPath = path.join(__dirname, 'ficbook_cookies.json');
      const cookies = require(cookiesPath);
      for (const cookie of cookies) {{
        await page.setCookie(cookie);
      }}
      console.log('Cookies загружены успешно');
    }} catch (e) {{
      console.log('Cookies не найдены, продолжаем без них');
    }}

    // console.log('Переход на: {url}');
    await page.goto('{url}', {{
      waitUntil: 'networkidle2',
      timeout: {timeout}
    }});

    // Обработка формы подтверждения возраста (если есть)
    try {{
      const adultForm = await page.$('#adultCoverWarning');
      if (adultForm) {{
        console.log('Обнаружена форма подтверждения возраста, обрабатываем...');

        // Заполняем дату рождения (07.07.1992 - совершеннолетний)
        await page.evaluate(() => {{
          const dayInput = document.querySelector('input[name="day"]');
          const monthInput = document.querySelector('input[name="month"]');
          const yearInput = document.querySelector('input[name="year"]');

          if (dayInput) dayInput.value = '7';
          if (monthInput) monthInput.value = '7';
          if (yearInput) yearInput.value = '1992';
        }});

        // Отмечаем чекбокс "больше не спрашивать"
        const dontShowCheckbox = await page.$('#dontShowAdultWarning');
        if (dontShowCheckbox) {{
          await dontShowCheckbox.click();
        }}

        // Нажимаем кнопку подтверждения
        const submitButton = await page.$('#adultCoverWarningHide');
        if (submitButton) {{
          await submitButton.click();
          console.log('Форма возраста подтверждена');
          // Ждем немного после отправки формы
          await new Promise(resolve => setTimeout(resolve, 1000));
        }}
      }}
    }} catch (e) {{
      console.log('Форма возраста не найдена или уже обработана');
    }}

    // Имитируем чтение страницы пользователем (случайная задержка)
    const baseDelay = 3000 + Math.random() * 5000; // 3-8 секунд базовая задержка
    const speedMultiplier = {speed_multiplier_js}; // Передаем множитель скорости
    const readingDelay = baseDelay * speedMultiplier;
    console.log('Книга открыта, читаем страницу...');
    await new Promise(resolve => setTimeout(resolve, readingDelay));

    const content = await page.content();
    // console.log('Страница получена, длина:', content.length);

    return content;
  }} finally {{
    await browser.close();
  }}
}}

getPage().then(content => {{
  console.log(content);
}}).catch(error => {{
  console.error('Ошибка:', error.message);
  process.exit(1);
}});
'''
            # Сохраняем скрипт
            script_file = self.chrome_dir / "temp_page_getter.js"
            with open(script_file, 'w', encoding='utf-8') as f:
                f.write(script_content)

            # Запускаем скрипт из папки chrome
            result = subprocess.run(
                ['node', 'temp_page_getter.js'],
                cwd=str(self.chrome_dir),
                capture_output=True,
                text=True,
                timeout=60
            )

            # Удаляем временный файл
            script_file.unlink(missing_ok=True)

            if result.returncode == 0:
                # Очищаем отладочные сообщения из начала HTML
                html_content = result.stdout.strip()
                # Убираем строки, которые начинаются с "Cookies" или "Переход" или "Страница"
                lines = html_content.split('\n')
                cleaned_lines = []
                for line in lines:
                    if not (line.startswith('Cookies') or
                           line.startswith('Переход') or
                           line.startswith('Страница') or
                           line.strip() == ''):
                        cleaned_lines.append(line)

                cleaned_html = '\n'.join(cleaned_lines).strip()
                return cleaned_html if cleaned_html else result.stdout
            else:
                print(f"❌ Ошибка браузера: {result.stderr}")
                return None

        except Exception as e:
            print(f"❌ Ошибка браузерного запроса: {e}")
            return None

    def _setup_session(self) -> requests.Session:
        """Настраивает сессию с полным обходом защиты"""
        session = requests.Session()

        # Отключаем SSL верификацию
        session.verify = False
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

        # Расширенная ротация User-Agent для новой структуры
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/122.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        ]

        selected_ua = random.choice(user_agents)

        session.headers.update({
            "User-Agent": selected_ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Cache-Control": "max-age=0",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Sec-Ch-Ua": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "DNT": "1",
            "Sec-GPC": "1",
            "Referer": "https://ficbook.net/"
        })

        # Расширенные cookies для новой структуры
        session.cookies.update({
            "ficbook_essential": "1",
            "ficbook_analytics": "1",
            "ficbook_performance": "1",
            "ficbook_functional": "1",
            "ficbook_targeting": "1",
            "_ym_uid": "1" + str(random.randint(1000000000000000000, 9999999999999999999)),
            "_ym_d": str(int(time.time())),
            "_ga": "GA1.1." + str(random.randint(100000000, 999999999)) + "." + str(int(time.time())),
            "_gid": "GA1.1." + str(random.randint(100000000, 999999999)) + "." + str(int(time.time())),
            "_fbp": "fb.1." + str(int(time.time())) + "." + str(random.randint(100000000, 999999999)),
            "_gcl_au": "1.1." + str(random.randint(1000000000, 9999999999)) + "." + str(int(time.time()))
        })

        return session

    def _get_current_proxy(self):
        """Получает текущий прокси для ротации"""
        if not self.proxy_list:
            return None

        proxy = self.proxy_list[self.current_proxy_index]
        self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)
        return proxy

    def _make_request(self, url, timeout=30, max_retries=3):
        """Выполняет HTTP запрос с поддержкой прокси и повторных попыток"""
        for attempt in range(max_retries):
            try:
                proxies = None
                if self.use_proxy and self.proxy_list:
                    proxy = self._get_current_proxy()
                    if proxy:
                        proxies = {
                            'http': proxy,
                            'https': proxy
                        }
                        print(f"🛡️ Используем прокси: {proxy}")

                response = self.session.get(url, timeout=timeout, proxies=proxies)

                if response.status_code == 200:
                    return response
                elif response.status_code in [403, 429, 503]:
                    print(f"🚫 Блокировка (статус {response.status_code}), ждем и пробуем другой прокси...")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)
                        continue
                else:
                    print(f"⚠️ Неожиданный статус: {response.status_code}")
                    return response

            except requests.exceptions.RequestException as e:
                print(f"❌ Ошибка запроса (попытка {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue

        return None

    def _add_realistic_delay(self):
        """Добавляет реалистичную задержку между запросами"""
        base_delay = random.uniform(2, 5)

        # Увеличиваем задержку в зависимости от количества запросов (если атрибут существует)
        if hasattr(self, 'request_count') and self.request_count > 50:
            base_delay += random.uniform(1, 3)
        if hasattr(self, 'request_count') and self.request_count > 100:
            base_delay += random.uniform(2, 5)

        # Проверяем время с последнего запроса
        current_time = time.time()
        if hasattr(self, 'last_request_time'):
            time_since_last = current_time - self.last_request_time
            if time_since_last < base_delay:
                additional_delay = base_delay - time_since_last
                time.sleep(additional_delay)

        # Обновляем счетчики если они существуют
        if hasattr(self, 'last_request_time'):
            self.last_request_time = time.time()
        if hasattr(self, 'request_count'):
            self.request_count += 1

        # Для браузерного режима добавляем дополнительную задержку
        if hasattr(self, 'use_browser') and self.use_browser:
            delay = random.uniform(3, 8) * self.speed_multiplier
            time.sleep(delay)

    def _init_database(self):
        """Инициализирует базу данных для хранения прогресса"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Таблица для URL фанфиков
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fic_urls (
                id INTEGER PRIMARY KEY,
                url TEXT UNIQUE,
                status TEXT DEFAULT 'pending',
                title TEXT,
                author TEXT,
                error_msg TEXT,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                parsed_at TIMESTAMP
            )
        ''')

        # Таблица для данных фанфиков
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
                chapters TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()

    def _load_progress(self):
        """Загружает прогресс из базы данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'collected'")
        self.collected_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'parsed'")
        self.parsed_count = cursor.fetchone()[0]

        conn.close()

    def _save_url_to_db(self, url: str, status: str = 'collected', title: str = '', author: str = ''):
        """Сохраняет URL в базу данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO fic_urls (url, status, title, author)
            VALUES (?, ?, ?, ?)
        ''', (url, status, title, author))

        conn.commit()
        conn.close()

    def _get_pending_urls(self, limit: int = 100) -> List[str]:
        """Получает URL для парсинга (со статусом 'collected')"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT url FROM fic_urls
            WHERE status = 'collected'
            ORDER BY added_at ASC
            LIMIT ?
        ''', (limit,))

        urls = [row[0] for row in cursor.fetchall()]
        conn.close()
        return urls

    def _update_url_status(self, url: str, status: str, error_msg: str = ''):
        """Обновляет статус URL в базе данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE fic_urls
            SET status = ?, error_msg = ?, parsed_at = CURRENT_TIMESTAMP
            WHERE url = ?
        ''', (status, error_msg, url))

        conn.commit()
        conn.close()

    def _find_all_chapter_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Находит все ссылки на главы фанфика"""
        chapter_links = []

        # Ищем ссылки в оглавлении или навигации
        chapter_selectors = [
            ".chapter-list a[href*='/readfic/']",
            ".fic-chapters a[href*='/readfic/']",
            ".work-chapters a[href*='/readfic/']",
            ".toc a[href*='/readfic/']",
            ".work-parts a[href*='/readfic/']",
            ".fic-parts a[href*='/readfic/']",
            "a[href*='/readfic/'][href*='chapter']",
            "a[href*='/readfic/'][href*='part']",
            ".pagination a[href*='/readfic/']",
            ".chapter-nav a[href*='/readfic/']",
            "a[href*='chapter='][href*='/readfic/']",
            "a[href*='part='][href*='/readfic/']"
        ]

        for selector in chapter_selectors:
            links = soup.select(selector)
            for link in links:
                href = link.get('href')
                if href:
                    full_url = urljoin("https://ficbook.net", href)
                    if full_url not in chapter_links and full_url != base_url:
                        chapter_links.append(full_url)

        # Ищем ссылки по тексту (номера глав)
        text_patterns = [
            r'Глава\s*\d+',
            r'Часть\s*\d+',
            r'Глава\s*\d+',
            r'Part\s*\d+',
            r'Chapter\s*\d+'
        ]

        for pattern in text_patterns:
            import re
            links = soup.find_all('a', href=re.compile(r'/readfic/'))
            for link in links:
                link_text = link.get_text().strip()
                if re.search(pattern, link_text, re.I):
                    href = link.get('href')
                    if href:
                        full_url = urljoin("https://ficbook.net", href)
                        if full_url not in chapter_links and full_url != base_url:
                            chapter_links.append(full_url)

        # Добавляем базовую страницу как первую главу
        if base_url not in chapter_links:
            chapter_links.insert(0, base_url)

        # Убираем дубликаты и сохраняем порядок
        seen = set()
        unique_links = []
        for link in chapter_links:
            if link not in seen:
                seen.add(link)
                unique_links.append(link)

        return unique_links

    def _extract_total_chapters(self, soup: BeautifulSoup) -> int:
        """Извлекает общее количество глав из метаданных фанфика"""
        # Ищем в различных местах страницы
        text_content = soup.get_text()

        # Паттерны для поиска количества глав
        patterns = [
            r'(\d+)\s*част[ейь]',
            r'(\d+)\s*глав[ы]?',
            r'(\d+)\s*part[s]?',
            r'(\d+)\s*chapter[s]?',
            r'написано[^\d]*(\d+)\s*част[ейь]',
            r'планируется[^\d]*(\d+)\s*част[ейь]',
        ]

        for pattern in patterns:
            import re
            match = re.search(pattern, text_content, re.I)
            if match:
                try:
                    count = int(match.group(1))
                    if count > 0:
                        return count
                except (ValueError, IndexError):
                    continue

        return 1  # По умолчанию считаем, что глава одна

    def _collect_all_chapters(self, chapter_links: List[str]) -> List[Dict]:
        """Собирает контент всех глав по их ссылкам"""
        all_chapters = []

        for i, chapter_url in enumerate(chapter_links, 1):
            print(f"  📖 Глава {i}/{len(chapter_links)}: {chapter_url}")

            try:
                # Получаем страницу главы
                chapter_content = self.browser_get_page(chapter_url, timeout=30000)
                if not chapter_content:
                    print(f"    ❌ Не удалось получить главу {i}")
                    continue

                # Парсим главу
                chapter_soup = BeautifulSoup(chapter_content, 'html.parser')

                # Ищем заголовок главы
                chapter_title_elem = chapter_soup.select_one("h2, h3, .chapter-title, .part-title, .fic-chapter-title")
                chapter_title = chapter_title_elem.get_text(" ", strip=True) if chapter_title_elem else f"Глава {i}"

                # Ищем контент главы
                content_elem = chapter_soup.select_one(".chapter-content, .fic-chapter, .work-chapter, .part-text, .fic-text, .work-content")
                if content_elem:
                    # Скачиваем изображения из главы
                    fic_id = chapter_url.split('/')[-1].split('?')[0]  # Извлекаем ID фанфика из URL
                    images_info = self._download_images(content_elem, chapter_title, fic_id)

                    # Очищаем от скриптов и стилей
                    for tag in content_elem.find_all(["script", "style", "iframe", "noscript"]):
                        tag.decompose()
                    chapter_text = content_elem.get_text(" ", strip=True)
                else:
                    # Если не нашли, берем весь текст страницы
                    chapter_text = chapter_soup.get_text(" ", strip=True)
                    images_info = []

                all_chapters.append({
                    'number': i,
                    'title': chapter_title,
                    'content': chapter_text,
                    'content_length': len(chapter_text),
                    'url': chapter_url,
                    'images': images_info,
                    'images_count': len(images_info)
                })

                # Задержка между главами
                if i < len(chapter_links):
                    delay = random.uniform(2, 5) * self.speed_multiplier
                    print(f"    😴 Переходим к следующей главе через {delay:.1f} сек...")
                    time.sleep(delay)

            except Exception as e:
                print(f"    ❌ Ошибка при получении главы {i}: {e}")
                continue

        return all_chapters

    def _save_fic_data(self, fic_data: Dict):
        """Сохраняет данные фанфика в базу данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO fic_data (
                url, title, author, author_url, summary, rating, status,
                word_count, chapters_count, fandoms, tags, chapters
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            fic_data['url'],
            fic_data['title'],
            fic_data['author'],
            fic_data.get('author_url', ''),
            fic_data['summary'],
            fic_data['rating'],
            fic_data['status'],
            fic_data['word_count'],
            fic_data['chapters_count'],
            json.dumps(fic_data['fandoms'], ensure_ascii=False),
            json.dumps(fic_data['tags'], ensure_ascii=False),
            json.dumps(fic_data['chapters'], ensure_ascii=False)
        ))

        conn.commit()
        conn.close()

    def print_stats(self):
        """Выводит статистику по сбору данных"""
        print("\n📊 СТАТИСТИКА СБОРА:")
        print("-" * 25)

        # Загружаем актуальную статистику
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Общее количество URL
        cursor.execute("SELECT COUNT(*) FROM fic_urls")
        total_urls = cursor.fetchone()[0]

        # Собранные URL
        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'collected'")
        collected_urls = cursor.fetchone()[0]

        # Спарсенные URL
        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'parsed'")
        parsed_urls = cursor.fetchone()[0]

        # Ошибки
        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'failed'")
        failed_urls = cursor.fetchone()[0]

        # Фанфики в базе данных
        cursor.execute("SELECT COUNT(*) FROM fic_data")
        fic_count = cursor.fetchone()[0]

        conn.close()

        print(f"📚 Всего URL в базе: {total_urls}")
        print(f"✅ Собранных URL: {collected_urls}")
        print(f"📖 Спарсенных фанфиков: {parsed_urls}")
        print(f"❌ Ошибок: {failed_urls}")
        print(f"💾 Сохраненных фанфиков: {fic_count}")

    def collect_urls_from_category(self, base_url: str, max_pages: int = 50, max_limit: int = 500, speed_multiplier: float = 1.0, start_page: int = 1) -> int:
        """Собирает URL фанфиков из категории с пагинацией"""
        print(f"🔍 Сбор URL из категории: {base_url}")
        print("=" * 60)

        collected_count = 0
        existing_urls = set()

        # Загружаем уже собранные URL
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT url FROM fic_urls")
        existing_urls = {row[0] for row in cursor.fetchall()}
        conn.close()

        print(f"📊 Уже собрано URL: {len(existing_urls)}")
        print(f"📖 Будет обработано страниц: {min(max_pages, max_limit)} (лимит: {max_limit})")
        print(f"📖 Начинаем со страницы: {start_page}")

        # Ограничиваем количество страниц
        actual_max_pages = min(max_pages, max_limit)
        if max_pages > max_limit:
            print(f"⚠️ Ограничено {max_limit} страницами (доступно без фильтров)")

        # Вычисляем конечную страницу
        end_page = start_page + actual_max_pages - 1

        for page_num in range(start_page, end_page + 1):
            try:
                # Формируем URL страницы для ficbook.net
                if page_num == 1:
                    page_url = base_url
                else:
                    # Определяем, содержит ли base_url уже параметры
                    if '?' in base_url:
                        page_url = f"{base_url}&page={page_num}"
                    else:
                        page_url = f"{base_url}?page={page_num}"

                print(f"\n📖 Страница {page_num}/{max_pages}: {page_url}")

                # Имитируем просмотр предыдущих страниц перед переходом к следующей
                if page_num > 1:
                    browse_delay = random.uniform(8, 18) * speed_multiplier  # 8-18 секунд на просмотр страницы
                    print(f"📖 Просматриваем список фанфиков на странице {page_num - 1} ({browse_delay:.1f} сек)...")
                    time.sleep(browse_delay)

                # Задержка перед запросом
                self._add_realistic_delay()

                # Запрос страницы - ТОЛЬКО браузерный режим (запрещен requests из-за Cloudflare)
                print("🌐 Используем браузер для получения страницы...")
                page_content = self.browser_get_page(page_url, timeout=30000)
                if not page_content:
                    print(f"❌ Не удалось получить страницу {page_num}")
                    time.sleep(random.uniform(5, 10))
                    continue

                # Проверяем на блокировку в браузерном режиме (более мягкая проверка)
                blocked_indicators = [
                    "доступ ограничен", "blocked", "forbidden", "403",
                    "проверка на робота", "captcha", "cloudflare",
                    "just a moment", "checking your browser"
                ]

                is_blocked = any(blocked in page_content.lower() for blocked in blocked_indicators)

                # Дополнительная проверка: если страница слишком короткая (< 1000 символов), возможно это редирект или блокировка
                if len(page_content) < 1000:
                    is_blocked = True
                    print(f"⚠️ Страница слишком короткая ({len(page_content)} символов)")

                # ВРЕМЕННО: отключаем блокировку для тестирования
                if is_blocked and len(page_content) > 10000:  # Если страница большая, игнорируем блокировку
                    print(f"⚠️ Обнаружены признаки блокировки, но страница достаточно большая ({len(page_content)} символов)")
                    print("🔄 Продолжаем обработку...")
                    is_blocked = False

                if is_blocked:
                    print("🚫 Страница заблокирована или недоступна!")
                    print(f"📄 Длина страницы: {len(page_content)} символов")
                    # Покажем первые 500 символов для диагностики
                    print(f"📝 Начало страницы: {page_content[:500]}...")

                    # Сохраним содержимое страницы для анализа
                    debug_file = self.chrome_dir / f"debug_page_{page_num}.html"
                    with open(debug_file, 'w', encoding='utf-8') as f:
                        f.write(page_content)
                    print(f"💾 Содержимое страницы сохранено в: {debug_file}")

                    break

                # Всегда сохраняем отладочный файл для анализа (первые 5 страниц)
                if page_num <= 3:
                    debug_file = self.chrome_dir / f"debug_page_{page_num}.html"
                    with open(debug_file, 'w', encoding='utf-8') as f:
                        f.write(page_content)
                    print(f"💾 Отладочный файл сохранен: {debug_file}")

                soup = BeautifulSoup(page_content, 'html.parser')

                # Новая структура ficbook.net - ищем ссылки на фанфики
                # Ищем все ссылки readfic на странице (включая промо-фанфики)
                fic_links = soup.select('a[href*="readfic"]')
                print(f"🔍 Найдено {len(fic_links)} ссылок на фанфики (включая промо)")
                page_urls = []

                for link in fic_links:
                    href = link.get('href')
                    if href:
                        full_url = urljoin("https://ficbook.net", href)
                        if '/readfic/' in full_url:
                            if full_url not in existing_urls:
                                page_urls.append(full_url)
                                existing_urls.add(full_url)
                                if len(page_urls) <= 5:  # Показываем первые 5 найденных ссылок
                                    print(f"   ➕ {full_url}")

                # Сохраняем URL в базу данных
                for url in page_urls:
                    self._save_url_to_db(url, 'collected')
                    collected_count += 1

                print(f"📚 Найдено новых URL: {len(page_urls)}")

                # Имитируем поведение пользователя между страницами
                if page_num < max_pages:
                    delay = random.uniform(12, 25) * speed_multiplier
                    print(f"😴 Переходим к следующей странице ({page_num + 1}) через {delay:.1f} сек...")
                    time.sleep(delay)

                # Проверяем, есть ли еще страницы
                if not page_urls:
                    print("⚠️ На странице нет новых URL, возможно достигнут конец")
                    break

                # Показываем прогресс каждые 10 страниц
                if page_num % 10 == 0:
                    print(f"📊 Прогресс: {collected_count} URL собрано")

            except Exception as e:
                print(f"❌ Ошибка на странице {page_num}: {e}")
                # Имитируем поведение пользователя при ошибке - длинная пауза
                delay = random.uniform(15, 45) * speed_multiplier
                print(f"😴 Делаем паузу после ошибки ({delay:.1f} сек)...")
                time.sleep(delay)

        print(f"\n🎉 Сбор URL завершен! Всего собрано: {collected_count}")
        return collected_count

    def parse_fic_from_url(self, url: str) -> Optional[Dict]:
        """Парсит один фанфик из URL с новой структурой ficbook.net"""
        try:
            # Задержка перед парсингом
            self._add_realistic_delay()

            print(f"🎬 Парсинг: {url}")

            # Запрос страницы фанфика - ТОЛЬКО браузерный режим (запрещен requests из-за Cloudflare)
            print("🌐 Используем браузер для получения фанфика...")
            page_content = self.browser_get_page(url, timeout=30000)
            if not page_content:
                print(f"❌ Не удалось получить фанфик: {url}")
                self._update_url_status(url, 'failed', 'Browser request failed')
                # Имитируем поведение пользователя при ошибке
                delay = random.uniform(10, 25) * self.speed_multiplier
                print(f"😴 Делаем паузу после неудачи ({delay:.1f} сек)...")
                time.sleep(delay)
                return None

            # Проверяем на блокировку в браузерном режиме
            blocked_indicators = [
                "доступ ограничен", "blocked", "forbidden", "403",
                "проверка на робота", "captcha", "cloudflare"
            ]

            is_blocked = any(blocked in page_content.lower() for blocked in blocked_indicators)

            # ВРЕМЕННО: отключаем блокировку для тестирования фанфиков
            if is_blocked and len(page_content) > 10000:  # Если страница большая, игнорируем блокировку
                print(f"⚠️ Обнаружены признаки блокировки, но страница достаточно большая ({len(page_content)} символов)")
                print("🔄 Продолжаем парсинг...")
                is_blocked = False

            if is_blocked:
                print("🚫 Фанфик заблокирован")
                # Сохраним содержимое страницы для анализа
                debug_file = self.chrome_dir / f"debug_fic_{url.split('/')[-1].split('?')[0]}.html"
                with open(debug_file, 'w', encoding='utf-8') as f:
                    f.write(page_content)
                print(f"💾 Содержимое фанфика сохранено в: {debug_file}")
                self._update_url_status(url, 'failed', 'Blocked')
                # Имитируем поведение пользователя при блокировке - очень длинная пауза
                delay = random.uniform(30, 90) * speed_multiplier
                print(f"😴 Делаем длинную паузу после блокировки ({delay:.1f} сек)...")
                time.sleep(delay)
                return None

            soup = BeautifulSoup(page_content, 'html.parser')

            # Извлекаем данные с новой структурой ficbook.net
            work_data = {'url': url}

            # Заголовок - новая структура ficbook.net
            title_elem = soup.select_one("h1, .work-title, .fic-title")
            work_data['title'] = title_elem.get_text(" ", strip=True) if title_elem else "Без названия"

            # Автор - исправленный селектор для ficbook.net
            author_elem = soup.select_one("a[href*='/authors/']")
            if author_elem:
                work_data['author'] = author_elem.get_text(" ", strip=True)
                work_data['author_url'] = urljoin("https://ficbook.net", author_elem['href'])
            else:
                # Если селектор не сработал, попробуем найти автора по паттерну
                content_text = soup.get_text()
                author_match = re.search(r'(\w+)\s+автор', content_text, re.IGNORECASE)
                if author_match:
                    work_data['author'] = author_match.group(1).strip()
                    work_data['author_url'] = ""
                else:
                    work_data['author'] = "Неизвестен"

            # Описание - новая структура ficbook.net
            summary_elem = soup.select_one(".fanfic-description-text, .work-description, .fic-description")
            work_data['summary'] = summary_elem.get_text(" ", strip=True) if summary_elem else ""

            # Рейтинг - новая структура ficbook.net
            rating_elem = soup.select_one(".badge-rating-NC-17, .badge-rating-R, .badge-rating-PG-13")
            work_data['rating'] = rating_elem.get_text(" ", strip=True) if rating_elem else "Не указан"

            # Статус - новая структура ficbook.net
            status_elem = soup.select_one(".badge-status-finished, .badge-status-in-progress")
            work_data['status'] = status_elem.get_text(" ", strip=True) if status_elem else "В процессе"

            # Размер (слов) - исправленный селектор для ficbook.net
            word_count = 0

            # Сначала попробуем найти в тексте страницы
            content_text = soup.get_text()
            # Ищем паттерн "877 слов" или "Размер: ..., 877 слов"
            word_match = re.search(r'(\d[\d\s]*)\s*слов', content_text, re.IGNORECASE)
            if word_match:
                word_str = word_match.group(1)
                # Очищаем от неразрывных пробелов и других символов
                word_str = word_str.replace('\xa0', '').replace('\u00a0', '').replace(' ', '').replace(',', '').replace('.', '')
                try:
                    word_count = int(word_str)
                except ValueError:
                    print(f"⚠️ Не удалось преобразовать количество слов: '{word_str}'")
                    word_count = 0

            # Если не нашли, попробуем старый метод
            if word_count == 0:
                size_elements = soup.select("dl.fanfic-inline-info")
                for elem in size_elements:
                    text = elem.get_text()
                    # Исправляем проблему с неразрывным пробелом
                    text = text.replace('\xa0', ' ').replace('\u00a0', ' ')
                    # Ищем количество слов в тексте
                    match = re.search(r"(\d[\d\s]*)\s*слов", text, re.I)
                    if match:
                        word_str = match.group(1).replace(" ", "").replace(",", "").replace(".", "")
                        try:
                            word_count = int(word_str)
                            break
                        except ValueError:
                            print(f"⚠️ Не удалось преобразовать количество слов (старый метод): '{word_str}'")
                            continue

            work_data['word_count'] = word_count

            # Фандомы - исправленный селектор для ficbook.net
            fandoms = []

            # Сначала попробуем найти в тексте страницы
            content_text = soup.get_text()
            fandom_match = re.search(r'Фэндом:\s*([^<\n]+)', content_text, re.IGNORECASE)
            if fandom_match:
                fandom_text = fandom_match.group(1).strip()
                # Разделяем по запятым и очищаем
                fandom_list = [f.strip() for f in fandom_text.split(',') if f.strip()]
                fandoms.extend(fandom_list)

            # Если не нашли, попробуем старый метод
            if not fandoms:
                fandom_elements = soup.select("dl.fanfic-inline-info")
                for elem in fandom_elements:
                    if "Фэндом:" in elem.get_text():
                        links = elem.select("a")
                        for link in links:
                            fandom = link.get_text(" ", strip=True)
                            if fandom and fandom not in fandoms:
                                fandoms.append(fandom)

            work_data['fandoms'] = fandoms

            # Теги - новая структура ficbook.net
            tags = []
            # Ищем теги в разных местах
            tag_selectors = [
                ".tag, a[href*='/tags/']",
                ".badge-tag, .fic-tag",
                "a[href*='/tags/']",
                ".work-tag, .fanfic-tag"
            ]

            for selector in tag_selectors:
                tag_elements = soup.select(selector)
                for elem in tag_elements:
                    tag = elem.get_text(" ", strip=True)
                    if tag and tag not in tags and len(tag.strip()) > 1:
                        # Исключаем слишком короткие или нерелевантные теги
                        if len(tag.strip()) > 2 and not tag.lower().startswith(('глава', 'часть')):
                            tags.append(tag.strip())
            work_data['tags'] = tags

            # Ищем ссылку для скачивания файла
            download_link = self._find_download_link(soup, url)
            work_data['download_link'] = download_link

            # Скачивание файлов отключено - парсим только содержимое
            if download_link:
                print(f"📥 Найдена ссылка для скачивания: {download_link} (скачивание отключено)")
                download_result = {'success': False, 'error': 'Скачивание отключено'}
            else:
                download_result = {'success': False, 'error': 'Download link not found'}
                print("ℹ️ Ссылка для скачивания не найдена")

            work_data['download_result'] = download_result

            # Главы - новая структура ficbook.net
            # Сначала проверяем информацию о количестве глав из метаданных
            total_chapters = self._extract_total_chapters(soup)

            # Ищем ссылки на главы
            chapter_links = self._find_all_chapter_links(soup, url)

            if chapter_links and (len(chapter_links) > 1 or total_chapters > 1):
                # Многостраничный фанфик - собираем все главы
                print(f"📚 Найдено {len(chapter_links)} ссылок на главы (всего {total_chapters} глав), собираем все...")
                work_data['chapters'] = self._collect_all_chapters(chapter_links)
                work_data['chapters_count'] = len(work_data['chapters'])
            else:
                # Одностраничный фанфик или не найдены ссылки на главы
                chapters = soup.select(".chapter-content, .fic-chapter, .work-chapter, .part-text")
                if not chapters:
                    # Если нет отдельных глав, пробуем найти весь контент
                    chapters = soup.select(".fic-text, .work-text, .fanfic-text")

                work_data['chapters_count'] = max(1, len(chapters))

                # Извлекаем текст глав
                work_data['chapters'] = []
                fic_id = url.split('/')[-1].split('?')[0]  # Извлекаем ID фанфика из URL

                for i, chapter in enumerate(chapters, 1):
                    # Заголовок главы - новая структура ficbook.net
                    chapter_title_elem = chapter.select_one("h2, h3, .chapter-title, .part-title")
                    chapter_title = chapter_title_elem.get_text(" ", strip=True) if chapter_title_elem else f"Глава {i}"

                    # Скачиваем изображения из главы
                    images_info = self._download_images(chapter, chapter_title, fic_id)

                    # Очищаем от скриптов и стилей
                    for tag in chapter.find_all(["script", "style", "iframe", "noscript"]):
                        tag.decompose()

                    # Контент главы - новая структура ficbook.net
                    chapter_content = chapter.get_text(" ", strip=True)

                    work_data['chapters'].append({
                        'number': i,
                        'title': chapter_title,
                        'content': chapter_content,
                        'content_length': len(chapter_content),
                        'images': images_info,
                        'images_count': len(images_info)
                    })

            # Если не нашли главы, создаем одну главу из всего контента
            if not work_data['chapters']:
                # Ищем весь текстовый контент на странице
                content_elem = soup.select_one(".fic-text, .work-content, .fanfic-content")
                if content_elem:
                    # Скачиваем изображения из контента
                    fic_id = url.split('/')[-1].split('?')[0]
                    images_info = self._download_images(content_elem, work_data['title'], fic_id)

                    for tag in content_elem.find_all(["script", "style", "iframe", "noscript"]):
                        tag.decompose()
                    chapter_content = content_elem.get_text(" ", strip=True)
                else:
                    chapter_content = soup.get_text(" ", strip=True)
                    images_info = []

                work_data['chapters'] = [{
                    'number': 1,
                    'title': work_data['title'],
                    'content': chapter_content,
                    'content_length': len(chapter_content),
                    'images': images_info,
                    'images_count': len(images_info)
                }]

            # Сохраняем данные
            self._save_fic_data(work_data)
            self._update_url_status(url, 'parsed')

            print(f"✅ Спарсено: {work_data['title']} ({work_data['chapters_count']} глав)")
            return work_data

        except Exception as e:
            print(f"❌ Ошибка парсинга: {e}")
            self._update_url_status(url, 'failed', str(e))
            return None

    def run_authentication(self):
        """Запускает процесс авторизации через Puppeteer"""
        print("🔐 ЗАПУСК АВТОРИЗАЦИИ")
        print("=" * 40)

        try:
            # Проверяем наличие скрипта авторизации
            if not self.login_script.exists():
                print("❌ Скрипт авторизации не найден")
                return False

            # Запускаем Node.js скрипт
            node_cmd = 'node'
            result = subprocess.run([node_cmd, str(self.login_script)],
                                  cwd=str(self.chrome_dir),
                                  timeout=300,  # 5 минут таймаут
                                  capture_output=True,
                                  text=True)

            if result.returncode == 0:
                print("✅ Авторизация выполнена успешно")
                return True
            else:
                print("❌ Ошибка авторизации:")
                print(result.stderr)
                return False

        except subprocess.TimeoutExpired:
            print("⏰ Таймаут авторизации")
            return False
        except Exception as e:
            print(f"❌ Ошибка запуска авторизации: {e}")
            return False

    def get_collection_stats(self) -> Dict:
        """Получает статистику сбора данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stats = {}

        # Общая статистика URL
        cursor.execute("SELECT COUNT(*) FROM fic_urls")
        stats['total_urls'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'pending'")
        stats['pending_urls'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'collected'")
        stats['collected_urls'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'parsed'")
        stats['parsed_urls'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM fic_urls WHERE status = 'failed'")
        stats['failed_urls'] = cursor.fetchone()[0]

        # Статистика данных
        cursor.execute("SELECT COUNT(*) FROM fic_data")
        stats['fic_data_count'] = cursor.fetchone()[0]

        conn.close()
        return stats

    def print_stats(self):
        """Выводит статистику сбора"""
        stats = self.get_collection_stats()

        print("\n📊 СТАТИСТИКА СБОРА ДАННЫХ")
        print("=" * 40)
        print(f"📚 Всего URL: {stats['total_urls']}")
        print(f"⏳ Ожидают обработки: {stats['pending_urls']}")
        print(f"📥 Собрано URL: {stats['collected_urls']}")
        print(f"✅ Спарсено фанфиков: {stats['parsed_urls']}")
        print(f"❌ Ошибок: {stats['failed_urls']}")
        print(f"💾 Сохранено данных: {stats['fic_data_count']}")
        if stats['total_urls'] > 0:
            print(f"📈 Процент успеха: {(stats['parsed_urls'] / stats['total_urls'] * 100):.1f}%")

    def export_to_json(self, filename: str = None):
        """Экспортирует все данные в JSON"""
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"ficbook_v2_collection_{timestamp}.json"

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM fic_data")
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()

        data = []
        for row in rows:
            fic = {}
            for i, col in enumerate(columns):
                if col in ['fandoms', 'tags', 'chapters']:
                    fic[col] = json.loads(row[i]) if row[i] else []
                else:
                    fic[col] = row[i]
            data.append(fic)

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        conn.close()
        print(f"💾 Данные экспортированы в {filename}")
        return filename

    def _find_download_link(self, soup: BeautifulSoup, fic_url: str) -> Optional[str]:
        """Ищет ссылку для скачивания файла на странице фанфика"""

        # Ищем ссылку с текстом "Скачать" или span с классом description
        download_selectors = [
            'a[href*="download"], a[href*="скачать"]',
            'a:has(span.description)',
            'a span.description',
            '.download-link, .download-btn',
            'a[href*="export"], a[href*="file"]'
        ]

        for selector in download_selectors:
            elements = soup.select(selector)
            for elem in elements:
                # Проверяем текст на наличие слова "скачать"
                text = elem.get_text().strip().lower()
                if 'скачать' in text or 'download' in text:
                    href = elem.get('href')
                    if href:
                        return urljoin("https://ficbook.net", href)
                    # Если href нет, но есть родительский элемент с ссылкой
                    parent = elem.find_parent('a')
                    if parent:
                        href = parent.get('href')
                        if href:
                            return urljoin("https://ficbook.net", href)

        # Ищем по паттерну в тексте страницы
        content_text = soup.get_text()
        if 'скачать' in content_text.lower():
            # Ищем все ссылки и проверяем их текст
            all_links = soup.find_all('a', href=True)
            for link in all_links:
                link_text = link.get_text().strip().lower()
                if 'скачать' in link_text or 'download' in link_text:
                    href = link.get('href')
                    if href and ('download' in href.lower() or 'export' in href.lower() or 'file' in href.lower()):
                        return urljoin("https://ficbook.net", href)

        return None

    def _download_ficbook_file(self, download_url: str, title: str, author: str) -> Dict:
        """Скачивает файл с ficbook.net"""

        try:
            # Создаем папку для скачиваний
            download_dir = Path("downloads")
            download_dir.mkdir(exist_ok=True)

            # Создаем имя файла
            safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
            safe_author = "".join(c for c in author if c.isalnum() or c in (' ', '-', '_')).rstrip()
            filename = f"{safe_author} - {safe_title}.txt"
            file_path = download_dir / filename

            # Проверяем, существует ли уже файл
            if file_path.exists():
                return {
                    'success': True,
                    'file_path': str(file_path),
                    'message': 'File already exists'
                }

            print(f"📥 Скачиваем файл: {filename}")

            # Создаем User-Agent для имитации браузера
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }

            # Сначала получаем страницу скачивания
            req = Request(download_url, headers=headers)
            with urlopen(req, timeout=30) as response:
                download_page_content = response.read().decode('utf-8', errors='ignore')

            # Парсим страницу скачивания
            download_soup = BeautifulSoup(download_page_content, 'html.parser')

            # Ищем кнопку или ссылку для скачивания файла
            download_buttons = download_soup.select('button, input[type="submit"], a[href*="download"]')

            actual_download_url = None

            # Ищем по различным селекторам
            for button in download_buttons:
                button_text = button.get_text().strip().lower()
                if 'скачать' in button_text or 'download' in button_text:
                    # Если это кнопка формы
                    form = button.find_parent('form')
                    if form:
                        form_action = form.get('action')
                        if form_action:
                            actual_download_url = urljoin("https://ficbook.net", form_action)
                            # Получаем данные формы
                            form_data = {}
                            for input_field in form.find_all('input'):
                                name = input_field.get('name')
                                value = input_field.get('value', '')
                                if name:
                                    form_data[name] = value
                            # TODO: Отправить POST запрос с form_data
                            break
                    else:
                        # Если это прямая ссылка
                        href = button.get('href')
                        if href:
                            actual_download_url = urljoin("https://ficbook.net", href)
                            break

            # Если не нашли кнопку, пробуем получить файл напрямую
            if not actual_download_url:
                print("⚠️ Кнопка скачивания не найдена, пробуем получить файл напрямую")
                actual_download_url = download_url

            # Скачиваем файл
            req = Request(actual_download_url, headers=headers)
            with urlopen(req, timeout=60) as response:
                file_content = response.read()

                # Пробуем определить кодировку
                content_type = response.headers.get('content-type', '').lower()
                text_content = None

                # Расширенный порядок попыток декодирования с учетом специфики Ficbook
                encodings_to_try = [
                    'windows-1251',  # Чаще всего используется Ficbook для русского текста
                    'cp1251',       # Альтернативное название windows-1251
                    'utf-8',        # Стандартная кодировка
                    'koi8-r',       # Еще одна распространенная кодировка для русского
                    'iso-8859-5',   # Кириллица ISO
                    'cp866',        # ДОС кодировка
                ]

                # Если сервер указывает UTF-8, попробуем сначала его
                if 'utf-8' in content_type:
                    encodings_to_try.insert(0, 'utf-8')
                    encodings_to_try = list(dict.fromkeys(encodings_to_try))  # Убираем дубликаты

                # Пробуем декодировать с разными кодировками
                used_encoding = 'windows-1251'  # По умолчанию для Ficbook
                best_score = 0

                for encoding in encodings_to_try:
                    try:
                        decoded_text = file_content.decode(encoding, errors='replace')

                        # Считаем оценку качества декодирования
                        score = 0

                        # 1. Проверяем наличие русских букв
                        russian_letters = sum(1 for c in decoded_text if '\u0400' <= c <= '\u04FF')  # Кириллица
                        score += russian_letters * 2

                        # 2. Проверяем наличие типичных русских слов
                        common_russian_words = ['что', 'как', 'это', 'так', 'его', 'все', 'быть', 'время', 'жизнь', 'мир']
                        for word in common_russian_words:
                            if word in decoded_text.lower():
                                score += 10

                        # 3. Штрафуем за слишком много символов замены
                        replacement_count = decoded_text.count('�')
                        if replacement_count > len(decoded_text) * 0.05:  # Более 5%
                            score -= replacement_count * 5

                        # 4. Проверяем на осмысленность текста (не слишком много цифр и символов)
                        text_chars = sum(1 for c in decoded_text if c.isalpha())
                        non_text_chars = len(decoded_text) - text_chars
                        if non_text_chars > text_chars * 0.3:  # Более 30% не-букв
                            score -= 20

                        print(f"🔍 {encoding}: оценка {score}, русских букв {russian_letters}, замен {replacement_count}")

                        if score > best_score:
                            best_score = score
                            text_content = decoded_text
                            used_encoding = encoding

                    except UnicodeDecodeError:
                        print(f"❌ {encoding}: декодирование невозможно")
                        continue

                if text_content and best_score > 0:
                    print(f"✅ Выбрана кодировка: {used_encoding} (оценка: {best_score})")
                else:
                    print("⚠️ Не удалось надежно определить кодировку, используем windows-1251")
                    text_content = file_content.decode('windows-1251', errors='replace')
                    used_encoding = 'windows-1251'

                # Если ни одна кодировка не подошла, используем utf-8 с игнорированием ошибок
                if text_content is None:
                    text_content = file_content.decode('utf-8', errors='replace')
                    print("⚠️ Не удалось определить кодировку, использовано UTF-8 с заменой ошибок")

                # Сохраняем файл в правильной кодировке
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text_content)

                print(f"📝 Файл сохранен в UTF-8 (исходная кодировка была: {used_encoding})")

                file_size = len(file_content)
                print(f"💾 Файл сохранен: {file_path} ({file_size} байт)")

                return {
                    'success': True,
                    'file_path': str(file_path),
                    'file_size': file_size,
                    'encoding': used_encoding
                }

        except HTTPError as e:
            error_msg = f"HTTP Error {e.code}: {e.reason}"
            print(f"❌ Ошибка HTTP: {error_msg}")
            return {'success': False, 'error': error_msg}

        except URLError as e:
            error_msg = f"URL Error: {e.reason}"
            print(f"❌ Ошибка URL: {error_msg}")
            return {'success': False, 'error': error_msg}

        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            print(f"❌ Непредвиденная ошибка: {error_msg}")
            return {'success': False, 'error': error_msg}

    def _download_images(self, soup: BeautifulSoup, fic_title: str, fic_id: str) -> List[Dict]:
        """Скачивает изображения из фанфика и возвращает информацию о них"""
        try:
            # Создаем папку для изображений этого фанфика
            images_dir = Path("downloads") / "images" / fic_id
            images_dir.mkdir(parents=True, exist_ok=True)

            # Ищем все изображения в контенте
            images_info = []

            # Ищем изображения по различным селекторам
            img_selectors = [
                'img[src*="ficbook.net"]',
                '.fic-text img, .work-content img, .chapter-content img',
                '.fanfic-content img',
                'img[src*="/uploads/"], img[src*="/images/"]'
            ]

            downloaded_images = 0
            for selector in img_selectors:
                img_elements = soup.select(selector)
                for img_elem in img_elements:
                    img_src = img_elem.get('src')
                    if not img_src:
                        continue

                    # Преобразуем относительную ссылку в абсолютную
                    img_url = urljoin("https://ficbook.net", img_src)

                    # Пропускаем слишком маленькие изображения или иконки
                    if any(skip in img_src.lower() for skip in ['icon', 'logo', 'avatar', 'button']):
                        continue

                    try:
                        # Скачиваем изображение
                        print(f"    🖼️ Скачиваем изображение: {img_url}")
                        req = Request(img_url, headers={
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                            'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
                            'Referer': 'https://ficbook.net/'
                        })

                        with urlopen(req, timeout=30) as response:
                            img_data = response.read()

                            # Определяем расширение файла
                            content_type = response.headers.get('content-type', '').lower()
                            if 'png' in content_type:
                                ext = '.png'
                            elif 'gif' in content_type:
                                ext = '.gif'
                            elif 'webp' in content_type:
                                ext = '.webp'
                            else:
                                ext = '.jpg'  # По умолчанию

                            # Создаем имя файла
                            img_filename = f"image_{downloaded_images + 1}{ext}"
                            img_path = images_dir / img_filename

                            # Сохраняем изображение
                            with open(img_path, 'wb') as f:
                                f.write(img_data)

                            # Заменяем ссылку на изображение в контенте
                            img_elem['src'] = f"./images/{fic_id}/{img_filename}"

                            images_info.append({
                                'original_url': img_url,
                                'local_path': str(img_path),
                                'filename': img_filename,
                                'size': len(img_data)
                            })

                            downloaded_images += 1

                    except Exception as e:
                        print(f"    ❌ Ошибка скачивания изображения {img_url}: {e}")
                        continue

            if downloaded_images > 0:
                print(f"    ✅ Скачано изображений: {downloaded_images}")

            return images_info

        except Exception as e:
            print(f"❌ Ошибка при скачивании изображений: {e}")
            return []


def main():
    parser = argparse.ArgumentParser(description="Обновленный парсер ficbook.net")
    parser.add_argument("--category", default="all", help="Категория для сбора (all, anime, books, games, movies)")
    parser.add_argument("--max-pages", type=int, default=10, help="Максимальное количество страниц для сбора")
    parser.add_argument("--max-limit", type=int, default=500, help="Ограничение на количество страниц")
    parser.add_argument("--collect-only", action="store_true", help="Только сбор URL, без парсинга")
    parser.add_argument("--parse-only", action="store_true", help="Только парсинг, без сбора URL")
    parser.add_argument("--parse-limit", type=int, default=50, help="Лимит фанфиков для парсинга")
    parser.add_argument("--use-proxy", action="store_true", help="Использовать прокси")
    parser.add_argument("--proxy-file", help="Файл со списком прокси")
    parser.add_argument("--use-browser", action="store_true", default=True, help="Использовать браузер для обхода защит (включено по умолчанию)")
    parser.add_argument("--auth", action="store_true", help="Выполнить авторизацию перед сбором")
    parser.add_argument("--stats", action="store_true", help="Показать статистику")
    parser.add_argument("--export", help="Экспортировать данные в JSON файл")
    parser.add_argument("--speed", choices=['slow', 'normal', 'fast'], default='normal',
                       help="Скорость работы парсера: slow (медленно), normal (нормально), fast (быстро)")
    parser.add_argument("--no-delays", action="store_true", help="Отключить все задержки (для тестирования)")
    parser.add_argument("--start-page", type=int, default=1, help="Начать сбор с указанной страницы")

    args = parser.parse_args()

    # Настраиваем скорость работы
    speed_multipliers = {
        'slow': 2.5,    # В 2.5 раза медленнее
        'normal': 1.0,  # Обычная скорость
        'fast': 0.3     # В 3 раза быстрее
    }

    speed_multiplier = speed_multipliers[args.speed]

    if args.no_delays:
        speed_multiplier = 0.1  # Почти без задержек для тестирования

    print(f"⚡ Скорость работы: {args.speed} (множитель: {speed_multiplier})")

    # Создаем парсер
    proxy_list = []
    if args.use_proxy and args.proxy_file:
        try:
            with open(args.proxy_file, 'r', encoding='utf-8') as f:
                proxy_list = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"❌ Файл с прокси не найден: {args.proxy_file}")

    collector = FicbookParserV2(use_proxy=args.use_proxy, proxy_list=proxy_list,
                               use_browser=True, speed_multiplier=speed_multiplier)

    # Авторизация
    if args.auth:
        print("🔐 Выполняем авторизацию...")
        if not collector.run_authentication():
            print("❌ Авторизация не удалась")
            return

    # Показываем статистику
    if args.stats:
        collector.print_stats()
        return

    # Экспорт данных
    if args.export:
        collector.export_to_json(args.export)
        return

    # Определяем URL категории
    category_urls = {
        "all": "https://ficbook.net/fanfiction",
        "anime": "https://ficbook.net/fanfiction/anime",
        "books": "https://ficbook.net/fanfiction/books",
        "games": "https://ficbook.net/fanfiction/games",
        "movies": "https://ficbook.net/fanfiction/movies"
    }

    base_url = category_urls.get(args.category, category_urls["all"])

    # Этап 1: Сбор URL
    if not args.parse_only:
        print("\n🎯 ЭТАП 1: СБОР URL ФАНФИКОВ")
        print("-" * 30)
        collected = collector.collect_urls_from_category(
            base_url, args.max_pages, args.max_limit, speed_multiplier, args.start_page
        )
        print(f"📚 Собрано URL: {collected}")

    # Этап 2: Парсинг фанфиков
    if not args.collect_only:
        print("\n🎯 ЭТАП 2: ПАРСИНГ ФАНФИКОВ")
        print("-" * 30)

        pending_urls = collector._get_pending_urls(args.parse_limit)
        print(f"📋 Найдено URL для парсинга: {len(pending_urls)}")

        parsed_count = 0
        for i, url in enumerate(pending_urls, 1):
            print(f"\n[{i}/{len(pending_urls)}] Обработка...")
            result = collector.parse_fic_from_url(url)
            if result:
                parsed_count += 1

            # Задержка между парсингом фанфиков для имитации поведения пользователя
            if i < len(pending_urls):
                remaining = len(pending_urls) - i
                delay = random.uniform(15, 35) * speed_multiplier  # 15-35 секунд между фанфиками
                print(f"😴 Переходим к следующему фанфику через {delay:.1f} сек ({remaining} осталось)...")
                time.sleep(delay)

            # Показываем прогресс каждые 10 фанфиков
            if i % 10 == 0:
                print(f"📊 Прогресс: {parsed_count}/{i} успешно спарсено")

    # Финальная статистика
    print("\n🎉 СБОР ЗАВЕРШЕН!")
    collector.print_stats()


if __name__ == "__main__":
    main()
