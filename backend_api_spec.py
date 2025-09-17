#!/usr/bin/env python3
"""
Спецификация API для бэкенда агрегации данных
Поддержка 6 парсеров: ficbook, fanfiction.net, ao3, wattpad, royalroad, webnovel
"""
import json

API_SPECIFICATION = {
    "title": "Content Aggregator API",
    "version": "1.0.0",
    "description": "API для агрегации контента из различных источников",

    "servers": [
        {
            "url": "http://localhost:8000/api",
            "description": "Development server"
        },
        {
            "url": "https://api.content-aggregator.com",
            "description": "Production server"
        }
    ],

    "security": {
        "bearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    },

    "endpoints": {

        # Health check
        "GET /health": {
            "description": "Проверка работоспособности сервиса",
            "responses": {
                "200": {"description": "Сервис работает"},
                "500": {"description": "Ошибка сервера"}
            }
        },

        # Content management
        "POST /content/{content_type}": {
            "description": "Добавление одного элемента контента",
            "parameters": [
                {
                    "name": "content_type",
                    "in": "path",
                    "required": True,
                    "schema": {"type": "string", "enum": ["fanfiction", "book", "movie", "music", "game", "article"]}
                }
            ],
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {
                            "$ref": "#/components/schemas/ContentItem"
                        }
                    }
                }
            },
            "responses": {
                "201": {"description": "Контент добавлен", "schema": {"$ref": "#/components/schemas/ContentResponse"}},
                "409": {"description": "Контент уже существует"},
                "400": {"description": "Неверные данные"}
            }
        },

        "POST /content/{content_type}/batch": {
            "description": "Добавление нескольких элементов контента",
            "parameters": [
                {
                    "name": "content_type",
                    "in": "path",
                    "required": True,
                    "schema": {"type": "string", "enum": ["fanfiction", "book", "movie", "music", "game", "article"]}
                }
            ],
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "properties": {
                                "items": {
                                    "type": "array",
                                    "items": {"$ref": "#/components/schemas/ContentItem"}
                                }
                            }
                        }
                    }
                }
            },
            "responses": {
                "201": {"description": "Пачка обработана", "schema": {"$ref": "#/components/schemas/BatchResponse"}},
                "400": {"description": "Неверные данные"}
            }
        },

        # Sync status
        "GET /sync/status/{parser_name}": {
            "description": "Получение статуса синхронизации для парсера",
            "parameters": [
                {
                    "name": "parser_name",
                    "in": "path",
                    "required": True,
                    "schema": {"type": "string", "enum": ["ficbook", "fanfiction_net", "ao3", "wattpad", "royalroad", "webnovel"]}
                }
            ],
            "responses": {
                "200": {"description": "Статус синхронизации", "schema": {"$ref": "#/components/schemas/SyncStatus"}}
            }
        },

        # Content search and retrieval
        "GET /content": {
            "description": "Поиск контента",
            "parameters": [
                {"name": "q", "in": "query", "schema": {"type": "string"}, "description": "Поисковый запрос"},
                {"name": "content_type", "in": "query", "schema": {"type": "string"}, "description": "Тип контента"},
                {"name": "source", "in": "query", "schema": {"type": "string"}, "description": "Источник"},
                {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 20}, "description": "Лимит результатов"},
                {"name": "offset", "in": "query", "schema": {"type": "integer", "default": 0}, "description": "Смещение"}
            ],
            "responses": {
                "200": {"description": "Результаты поиска", "schema": {"$ref": "#/components/schemas/SearchResponse"}}
            }
        },

        # Analytics
        "GET /analytics/parsers": {
            "description": "Статистика по парсерам",
            "responses": {
                "200": {"description": "Статистика парсеров", "schema": {"$ref": "#/components/schemas/ParsersStats"}}
            }
        },

        "GET /analytics/content": {
            "description": "Статистика по контенту",
            "responses": {
                "200": {"description": "Статистика контента", "schema": {"$ref": "#/components/schemas/ContentStats"}}
            }
        }
    },

    "components": {
        "schemas": {

            "ContentItem": {
                "type": "object",
                "required": ["title", "content_type", "source", "external_id"],
                "properties": {
                    "title": {"type": "string", "description": "Название"},
                    "author": {"type": "string", "description": "Автор"},
                    "author_url": {"type": "string", "description": "URL автора"},
                    "summary": {"type": "string", "description": "Описание/аннотация"},
                    "rating": {"type": "string", "description": "Рейтинг"},
                    "status": {"type": "string", "description": "Статус"},
                    "word_count": {"type": "integer", "description": "Количество слов"},
                    "chapters_count": {"type": "integer", "description": "Количество глав"},
                    "fandoms": {"type": "array", "items": {"type": "string"}, "description": "Фандомы"},
                    "tags": {"type": "array", "items": {"type": "string"}, "description": "Теги"},
                    "chapters": {"type": "array", "items": {"$ref": "#/components/schemas/Chapter"}, "description": "Главы"},
                    "source_url": {"type": "string", "description": "URL источника"},
                    "external_id": {"type": "string", "description": "Внешний ID"},
                    "content_type": {"type": "string", "enum": ["fanfiction", "book", "movie", "music", "game", "article"]},
                    "source": {"type": "string", "description": "Название парсера"},
                    "timestamp": {"type": "integer", "description": "Время создания"},
                    "metadata": {"type": "object", "description": "Дополнительные метаданные"}
                }
            },

            "Chapter": {
                "type": "object",
                "properties": {
                    "number": {"type": "integer", "description": "Номер главы"},
                    "title": {"type": "string", "description": "Название главы"},
                    "content": {"type": "string", "description": "Содержимое главы"},
                    "content_length": {"type": "integer", "description": "Длина контента"}
                }
            },

            "ContentResponse": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "ID созданного контента"},
                    "status": {"type": "string", "description": "Статус операции"}
                }
            },

            "BatchResponse": {
                "type": "object",
                "properties": {
                    "processed": {"type": "integer", "description": "Обработано элементов"},
                    "duplicates": {"type": "integer", "description": "Найдено дубликатов"},
                    "errors": {"type": "integer", "description": "Количество ошибок"}
                }
            },

            "SyncStatus": {
                "type": "object",
                "properties": {
                    "parser_name": {"type": "string", "description": "Название парсера"},
                    "last_sync": {"type": "integer", "description": "Время последней синхронизации"},
                    "total_synced": {"type": "integer", "description": "Всего синхронизировано"},
                    "pending": {"type": "integer", "description": "Ожидает синхронизации"},
                    "errors": {"type": "integer", "description": "Количество ошибок"}
                }
            },

            "SearchResponse": {
                "type": "object",
                "properties": {
                    "total": {"type": "integer", "description": "Общее количество"},
                    "items": {"type": "array", "items": {"$ref": "#/components/schemas/ContentItem"}},
                    "page": {"type": "integer", "description": "Текущая страница"},
                    "pages": {"type": "integer", "description": "Всего страниц"}
                }
            },

            "ParsersStats": {
                "type": "object",
                "properties": {
                    "parsers": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "total_processed": {"type": "integer"},
                                "last_activity": {"type": "integer"},
                                "status": {"type": "string"}
                            }
                        }
                    }
                }
            },

            "ContentStats": {
                "type": "object",
                "properties": {
                    "total_content": {"type": "integer"},
                    "by_type": {"type": "object"},
                    "by_source": {"type": "object"},
                    "recent_activity": {"type": "array"}
                }
            }
        }
    },

    "parser_mappings": {
        "ficbook": {
            "content_type": "fanfiction",
            "endpoint": "/content/fanfiction",
            "schema": "FicbookData"
        },
        "fanfiction_net": {
            "content_type": "fanfiction",
            "endpoint": "/content/fanfiction",
            "schema": "FanFictionNetData"
        },
        "ao3": {
            "content_type": "fanfiction",
            "endpoint": "/content/fanfiction",
            "schema": "AO3Data"
        },
        "wattpad": {
            "content_type": "fanfiction",
            "endpoint": "/content/fanfiction",
            "schema": "WattpadData"
        },
        "royalroad": {
            "content_type": "fanfiction",
            "endpoint": "/content/fanfiction",
            "schema": "RoyalRoadData"
        },
        "webnovel": {
            "content_type": "fanfiction",
            "endpoint": "/content/fanfiction",
            "schema": "WebnovelData"
        }
    }
}

def generate_openapi_spec():
    """Генерация OpenAPI спецификации в формате JSON"""
    return json.dumps(API_SPECIFICATION, indent=2, ensure_ascii=False)

def print_api_endpoints():
    """Вывод всех доступных API endpoints"""
    print("🎯 ДОСТУПНЫЕ API ENDPOINTS:")
    print("=" * 50)

    for endpoint, config in API_SPECIFICATION["endpoints"].items():
        method, path = endpoint.split()
        print(f"\n{method} {path}")
        print(f"   {config['description']}")

def print_parser_mappings():
    """Вывод маппинга парсеров"""
    print("\n🔧 МАППИНГ ПАРСЕРОВ:")
    print("=" * 50)

    for parser, config in API_SPECIFICATION["parser_mappings"].items():
        print(f"\n📦 {parser}")
        print(f"   Тип контента: {config['content_type']}")
        print(f"   Endpoint: {config['endpoint']}")
        print(f"   Схема данных: {config['schema']}")

if __name__ == "__main__":
    print("📋 СПЕЦИФИКАЦИЯ API ДЛЯ АГРЕГАТОРА КОНТЕНТА")
    print("=" * 60)
    print(f"Версия: {API_SPECIFICATION['version']}")
    print(f"Описание: {API_SPECIFICATION['description']}")

    print_api_endpoints()
    print_parser_mappings()

    print("\n💾 СОХРАНЕНИЕ СПЕЦИФИКАЦИИ...")
    with open("api_specification.json", "w", encoding="utf-8") as f:
        f.write(generate_openapi_spec())
    print("✅ Спецификация сохранена в api_specification.json")
