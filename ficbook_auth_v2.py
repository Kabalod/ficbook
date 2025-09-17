#!/usr/bin/env python3
"""
Обновленная система авторизации ficbook.net v2
Использует Puppeteer для обхода всех защит
"""
import json
import os
import sys
import subprocess
from pathlib import Path
import time

class FicbookAuthV2:
    """Обновленная система авторизации ficbook.net"""

    def __init__(self):
        self.credentials_file = Path("ficbook_credentials.json")
        self.chrome_dir = Path("chrome")
        self.login_script = self.chrome_dir / "ficbook_login_v2.js"
        self.cookies_file = self.chrome_dir / "ficbook_cookies.json"
        self.result_file = self.chrome_dir / "ficbook_login_result.json"

    def load_credentials(self):
        """Загружает учетные данные"""
        if not self.credentials_file.exists():
            print("❌ Файл с учетными данными не найден")
            print("💡 Создайте файл ficbook_credentials.json")
            return None

        try:
            with open(self.credentials_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            credentials = data.get('ficbook', {})
            if not credentials.get('username') or not credentials.get('password'):
                print("❌ Логин или пароль не указаны в файле")
                return None

            return credentials

        except Exception as e:
            print(f"❌ Ошибка загрузки учетных данных: {e}")
            return None

    def save_credentials(self, username, password, email=""):
        """Сохраняет учетные данные"""
        data = {
            "ficbook": {
                "username": username,
                "password": password,
                "email": email
            },
            "security": {
                "use_env_vars": False,
                "encrypt_passwords": False,
                "auto_login": True
            },
            "instructions": {
                "step1": "Зарегистрируйтесь на https://ficbook.net (если нет аккаунта)",
                "step2": "Замените данные в этом файле на свои реальные",
                "step3": "Запустите: python ficbook_auth_v2.py"
            }
        }

        try:
            with open(self.credentials_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print("✅ Учетные данные сохранены")
            return True
        except Exception as e:
            print(f"❌ Ошибка сохранения: {e}")
            return False

    def create_login_script(self):
        """Создает скрипт авторизации"""
        print("📝 СОЗДАНИЕ СКРИПТА АВТОРИЗАЦИИ V2")
        print("=" * 50)

        credentials = self.load_credentials()
        if not credentials:
            return False

        # Проверяем наличие скрипта
        if self.login_script.exists():
            print(f"✅ Скрипт уже существует: {self.login_script}")
            return True

        print("❌ Скрипт не найден, он должен быть создан вручную")
        print("💡 Используйте файл chrome/ficbook_login_v2.js")
        return False

    def run_authentication(self):
        """Запускает процесс авторизации через Puppeteer"""
        print("🔐 ЗАПУСК АВТОРИЗАЦИИ FICBOOK.NET V2")
        print("=" * 50)

        # Проверяем наличие учетных данных
        credentials = self.load_credentials()
        if not credentials:
            return False

        print(f"👤 Логин: {credentials['username']}")
        print("🔑 Пароль: [СКРЫТ]")

        # Проверяем наличие скрипта
        if not self.login_script.exists():
            print("❌ Скрипт авторизации не найден")
            return False

        try:
            # Устанавливаем переменные окружения для скрипта
            env = os.environ.copy()
            env['FICBOOK_USERNAME'] = credentials['username']
            env['FICBOOK_PASSWORD'] = credentials['password']

            # Запускаем Node.js скрипт
            node_cmd = 'node'
            print("🚀 Запуск браузера для авторизации...")
            print("📋 Инструкции:")
            print("   1. Браузер откроется автоматически")
            print("   2. Дождитесь завершения авторизации")
            print("   3. При необходимости пройдите дополнительную проверку")
            print("   4. Нажмите Enter в консоли для завершения")
            print()

            # Используем полный путь к файлу
            script_path = self.chrome_dir / "ficbook_login_v2.js"
            print(f"📁 Путь к скрипту: {script_path}")
            print(f"📁 Существует: {script_path.exists()}")

            # Запускаем скрипт из папки chrome
            result = subprocess.run([node_cmd, 'ficbook_login_v2.js'],
                                  cwd=str(self.chrome_dir),
                                  env=env,
                                  timeout=600)  # 10 минут таймаут

            if result.returncode == 0:
                print("✅ Процесс авторизации завершен")
                return self.check_auth_result()
            else:
                print("❌ Ошибка выполнения скрипта авторизации")
                return False

        except subprocess.TimeoutExpired:
            print("⏰ Таймаут авторизации")
            return False
        except Exception as e:
            print(f"❌ Ошибка запуска авторизации: {e}")
            return False

    def check_auth_result(self):
        """Проверяет результат авторизации"""
        if not self.result_file.exists():
            print("❌ Файл с результатом авторизации не найден")
            return False

        try:
            with open(self.result_file, 'r', encoding='utf-8') as f:
                result = json.load(f)

            if result.get('success'):
                profile = result.get('profile', {})
                print("✅ АВТОРИЗАЦИЯ УСПЕШНА!")
                print(f"👤 Пользователь: {profile.get('username', 'Неизвестен')}")
                print("🍪 Cookies сохранены для использования в парсере")
                return True
            else:
                print(f"❌ АВТОРИЗАЦИЯ НЕ УДАЛАСЬ: {result.get('error', 'Неизвестная ошибка')}")
                return False

        except Exception as e:
            print(f"❌ Ошибка чтения результата: {e}")
            return False

    def get_cookies_for_parser(self):
        """Получает cookies для использования в парсере"""
        if not self.cookies_file.exists():
            print("⚠️ Cookies не найдены, выполните авторизацию")
            return None

        try:
            with open(self.cookies_file, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            return cookies
        except Exception as e:
            print(f"❌ Ошибка загрузки cookies: {e}")
            return None

    def setup_credentials(self):
        """Настраивает учетные данные"""
        print("⚙️ НАСТРОЙКА УЧЕТНЫХ ДАННЫХ")
        print("=" * 40)

        print("Введите данные для авторизации на ficbook.net:")
        username = input("Логин/Email: ").strip()
        password = input("Пароль: ").strip()
        email = input("Email (опционально): ").strip()

        if not username or not password:
            print("❌ Логин и пароль обязательны!")
            return False

        return self.save_credentials(username, password, email)

    def show_menu(self):
        """Показывает меню действий"""
        print("\n🔐 FICBOOK АВТОРИЗАЦИЯ V2")
        print("=" * 40)
        print("1. ⚙️ Настроить учетные данные")
        print("2. 🔐 Выполнить авторизацию")
        print("3. 📊 Проверить статус авторизации")
        print("4. 🍪 Показать cookies")
        print("5. ❌ Выход")
        print()

    def run(self):
        """Основной цикл программы"""
        while True:
            self.show_menu()
            choice = input("Выберите действие (1-5): ").strip()

            if choice == "1":
                if self.setup_credentials():
                    print("✅ Учетные данные настроены")
                else:
                    print("❌ Ошибка настройки")

            elif choice == "2":
                if self.run_authentication():
                    print("✅ Авторизация выполнена успешно")
                else:
                    print("❌ Авторизация не удалась")

            elif choice == "3":
                if self.check_auth_result():
                    print("✅ Авторизация активна")
                else:
                    print("❌ Авторизация не активна")

            elif choice == "4":
                cookies = self.get_cookies_for_parser()
                if cookies:
                    print(f"🍪 Найдено cookies: {len(cookies)}")
                    for cookie in cookies[:5]:  # Показываем первые 5
                        print(f"  - {cookie['name']}: {cookie['value'][:20]}...")
                    if len(cookies) > 5:
                        print(f"  ... и еще {len(cookies) - 5} cookies")
                else:
                    print("❌ Cookies не найдены")

            elif choice == "5":
                print("👋 До свидания!")
                break

            else:
                print("❌ Неверный выбор")

            input("\nНажмите Enter для продолжения...")


def main():
    auth = FicbookAuthV2()
    auth.run()


if __name__ == "__main__":
    main()
