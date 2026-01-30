# 🤖 Telegram Docker Management Bot

Telegram бот для управления несколькими Docker серверами через удобный inline-интерфейс с push-уведомлениями.

## 🌟 Особенности

### Многосерверная архитектура
- 📡 **Управление несколькими серверами** - добавляйте и управляйте любым количеством Docker хостов
- 🔄 **Динамическое добавление** - добавляйте новые серверы без перезапуска бота
- 🎯 **Интуитивная навигация** - трехуровневая навигация: Сервер → Контейнер → Действие
- ✅ **Мониторинг статуса** - статус онлайн/оффлайн для каждого сервера

### Управление контейнерами
- ▶️ **Запуск/Остановка** - управляйте состоянием контейнеров
- 🔄 **Перезапуск** - быстрый перезапуск контейнеров
- 📋 **Логи** - просмотр последних логов контейнера
- 📊 **Статистика** - мониторинг CPU, RAM, Network
- 🗑️ **Удаление** - безопасное удаление контейнеров с подтверждением

### Push-уведомления (от всех серверов)
- 🔔 **Изменение статуса** - уведомления о запуске/остановке контейнеров
- ⚠️ **Алерты ресурсов** - предупреждения о высокой нагрузке CPU/RAM
- 🚨 **Ошибки в логах** - автоматическое обнаружение ошибок в логах
- 📡 **Имя сервера** - каждое уведомление показывает, с какого сервера пришло

### Безопасность
- 🔒 **API ключи** - защищенное подключение к агентам
- 👥 **Whitelist пользователей** - доступ только для разрешенных Telegram ID
- 🔐 **Изоляция** - каждый агент работает независимо

## 🏗️ Архитектура

```mermaid
flowchart TB
    User[👤 Пользователь Telegram]
    Bot[🤖 Telegram Bot]
    Storage[(💾 Server Storage)]
    Agent1[🐳 Docker Agent 1]
    Agent2[🐳 Docker Agent 2]
    AgentN[🐳 Docker Agent N]
    Docker1[🐋 Docker Daemon 1]
    Docker2[🐋 Docker Daemon 2]
    DockerN[🐋 Docker Daemon N]
    
    User -->|Команды| Bot
    Bot <-->|REST API| Agent1
    Bot <-->|REST API| Agent2
    Bot <-->|REST API| AgentN
    Bot <-.->|WebSocket Push| Agent1
    Bot <-.->|WebSocket Push| Agent2
    Bot <-.->|WebSocket Push| AgentN
    Bot -->|Читает/Пишет| Storage
    Agent1 <-->|Docker SDK| Docker1
    Agent2 <-->|Docker SDK| Docker2
    AgentN <-->|Docker SDK| DockerN
```

## 📱 Навигация в боте

```
/start
└─> 📡 Список серверов (с статусом)
    ├─> ➕ Добавить сервер
    └─> 📡 Выбор сервера
        └─> 📦 Список контейнеров
            └─> 📦 Выбор контейнера
                └─> 🎛️ Меню действий
                    ├─> ▶️ Запустить
                    ├─> ⏸️ Остановить
                    ├─> 🔄 Перезапустить
                    ├─> 📋 Логи
                    ├─> 📊 Статистика
                    └─> 🗑️ Удалить
```

## 🚀 Быстрый старт

### 1. Клонировать репозиторий

```bash
git clone <repository-url>
cd telegram-docker-bot
```

### 2. Настроить окружение

Создайте `.env` файл:

```bash
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token_here
ALLOWED_USER_IDS=123456789,987654321

# Default Agent (автоматически добавляется при первом запуске)
AGENT_URL=http://agent:8080
AGENT_WS_URL=ws://agent:8081
AGENT_API_KEY=your_secret_key_here

# Agent Settings (для локального агента)
WS_PORT=8081
MONITOR_INTERVAL=60
CPU_THRESHOLD=80.0
MEMORY_THRESHOLD=80.0
LOG_ERROR_PATTERNS=error,exception,fatal,critical
```

### 3. Запустить с Docker Compose

```bash
docker compose up -d
```

### 4. Проверить логи

```bash
docker compose logs -f
```

## 📝 Команды бота

- `/start` - Главное меню со списком серверов
- `/containers` - Список серверов и контейнеров
- `/addserver` - Добавить новый сервер
- `/help` - Справка по командам

## 🔧 Добавление нового сервера

1. Отправьте команду `/addserver` в бот
2. Введите имя сервера (например: "Production Server")
3. Введите URL агента (например: `http://192.168.1.100:8080`)
4. Введите WebSocket URL (например: `ws://192.168.1.100:8081`)
5. Введите API ключ агента
6. Бот проверит подключение и добавит сервер

### Развертывание агента на удаленном сервере

На удаленном сервере:

```bash
# Клонируйте только папку agent
git clone <repository-url>
cd telegram-docker-bot/agent

# Создайте .env
cat > .env << EOF
AGENT_API_KEY=your_secret_key_here
AGENT_HOST=0.0.0.0
AGENT_PORT=8080
WS_PORT=8081
MONITOR_INTERVAL=60
CPU_THRESHOLD=80.0
MEMORY_THRESHOLD=80.0
LOG_ERROR_PATTERNS=error,exception,fatal,critical
EOF

# Запустите агента
docker compose up -d agent
```

## 🔔 Push-уведомления

Бот отправляет уведомления от всех подключенных серверов:

### Изменение статуса контейнера
```
✅ Контейнер запущен

📡 Сервер: Production Server
Имя: nginx
ID: abc123def456
```

### Алерт ресурсов
```
⚠️ Высокая нагрузка на ресурсы

📡 Сервер: Production Server
Контейнер: postgres
ID: def456abc123
Тип: CPU
Значение: 85.5%
Порог: 80%
```

### Ошибка в логах
```
🚨 Ошибка в логах

📡 Сервер: Staging Server
Контейнер: app
ID: 123abc456def
Паттерн: error

Лог:
[ERROR] Connection timeout
```

## 🏗️ Структура проекта

```
telegram-docker-bot/
├── agent/                      # Docker Agent
│   ├── app/
│   │   ├── config.py          # Конфигурация агента
│   │   ├── docker_service.py  # Docker SDK взаимодействие
│   │   ├── routes.py          # REST API endpoints
│   │   ├── websocket.py       # WebSocket сервер
│   │   ├── event_watcher.py   # Мониторинг Docker событий
│   │   ├── resource_monitor.py # Мониторинг ресурсов
│   │   └── log_watcher.py     # Мониторинг логов
│   ├── Dockerfile
│   └── requirements.txt
├── bot/                       # Telegram Bot
│   ├── app/
│   │   ├── config.py          # Конфигурация бота
│   │   ├── storage.py         # Хранилище серверов
│   │   ├── multi_agent_client.py # Менеджер агентов
│   │   ├── ws_client.py       # WebSocket клиент (мульти)
│   │   ├── notifications.py   # Форматирование уведомлений
│   │   ├── keyboards.py       # Inline клавиатуры
│   │   ├── states.py          # FSM состояния
│   │   ├── middlewares.py     # Whitelist middleware
│   │   └── handlers/          # Обработчики команд
│   │       ├── common.py      # /start, /help
│   │       ├── servers.py     # Управление серверами
│   │       ├── navigation.py  # Навигация
│   │       └── containers.py  # /containers
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🔒 Безопасность

1. **API ключи**: Каждый агент защищен уникальным API ключом
2. **Whitelist**: Только указанные Telegram пользователи могут использовать бота
3. **Docker socket**: Агент требует доступ к Docker socket (используйте с осторожностью)
4. **Сетевая изоляция**: Рекомендуется использовать VPN или SSH туннели для удаленных агентов

## ⚙️ Конфигурация

### Настройки мониторинга

- `MONITOR_INTERVAL` - интервал проверки ресурсов (секунды, по умолчанию: 60)
- `CPU_THRESHOLD` - порог CPU для алертов (%, по умолчанию: 80)
- `MEMORY_THRESHOLD` - порог RAM для алертов (%, по умолчанию: 80)
- `LOG_ERROR_PATTERNS` - паттерны для поиска ошибок в логах (через запятую)

### Хранилище серверов

Список серверов сохраняется в файл `servers.json` в корне проекта. При первом запуске автоматически создается сервер "Local Agent" на основе переменных окружения.

## 🛠️ Разработка

### Требования

- Python 3.11+
- Docker & Docker Compose
- Telegram Bot Token (получить у [@BotFather](https://t.me/BotFather))

### Локальная разработка

```bash
# Agent
cd agent
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m app.main

# Bot
cd bot
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m app.main
```

## 📊 Мониторинг

### Здоровье агента

```bash
curl http://localhost:8080/health
```

Ответ:
```json
{
  "status": "healthy",
  "websocket_clients": 2,
  "monitoring_active": true
}
```

## 🐛 Troubleshooting

### Бот не подключается к агенту

1. Проверьте, что агент запущен: `docker compose ps`
2. Проверьте логи агента: `docker compose logs agent`
3. Проверьте API ключ в `.env`
4. Убедитесь, что порты 8080 и 8081 доступны

### WebSocket не подключается

1. Проверьте `AGENT_WS_URL` в `.env`
2. Убедитесь, что порт 8081 открыт
3. Проверьте логи: `docker compose logs bot | grep -i websocket`

### Уведомления не приходят

1. Проверьте подключение WebSocket
2. Убедитесь, что ваш Telegram ID в `ALLOWED_USER_IDS`
3. Проверьте настройки мониторинга

## 📝 Лицензия

MIT

## 🤝 Вклад

Pull requests приветствуются! Для серьезных изменений, пожалуйста, сначала откройте issue для обсуждения.

## 📮 Контакты

- Issues: [GitHub Issues](your-repo-url/issues)
- Telegram: [@yourusername](https://t.me/yourusername)
