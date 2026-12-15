# Учебный DevOps-проект: REST-сервис на Python

Небольшой HTTP-сервис с тестами, CI, Docker Compose, Prometheus и Grafana. Репозиторий демонстрирует обязательные этапы итогового проекта; результаты и доказательства собраны в [REPORT.md](REPORT.md).

## Архитектура

`клиент → приложение /health и /api/hello`; `Prometheus → приложение /metrics`; `Grafana → Prometheus`. Всё работает локально без базы данных и платных облачных ресурсов. Контейнеры доступны только на localhost; анонимный доступ Grafana разрешён исключительно для локальной учебной демонстрации.

## Требования

Docker с работающим Docker Engine и Docker Compose. Для запуска без контейнеров — Python 3.13 и доступ к установке зависимостей. По умолчанию используются свободные порты 8000, 9090 и 3000.

## Запуск

```sh
docker compose up -d --build
docker compose ps
curl -s http://localhost:8000/health
curl -s http://localhost:8000/api/hello
curl -s http://localhost:8000/metrics
```

Ожидаемые ответы: `/health` — `{"status": "ok"}`, `/api/hello` — `{"message": "Hello, DevOps!"}`; неизвестный путь возвращает 404. Параметры `APP_PORT`, `PROMETHEUS_PORT`, `GRAFANA_PORT` и `IMAGE_TAG` задаются переменными окружения перед запуском. Например, `APP_PORT=8001 docker compose up -d --build`. Порт сервиса внутри сети Compose остаётся 8000.

Остановить контейнеры: `docker compose down`. Для повторного запуска используйте первую команду выше.

## Мониторинг

Откройте Prometheus: <http://localhost:9090/targets>, убедитесь, что цель `app` доступна; Grafana: <http://localhost:3000/d/devops-rest>. Источник данных и дашборд создаются автоматически. Дашборд показывает число запросов, среднее время ответа, HTTP-ошибки 4xx/5xx и доступность цели. Данные для метрик скорости появляются после как минимум двух опросов (интервал 5 секунд) и запросов к сервису. Неизвестный путь создаёт 404 для проверки графика ошибок.

## Тесты и проверка качества

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
pip check
ruff check .
python -m unittest discover -s tests -v
```

GitHub Actions выполняет эти проверки и сборку Docker при push и PR в `main`.

## Версионирование и локальный образ

Тег `v1.0.0` по умолчанию задан в Compose. При сборке запишите рядом с ним идентификатор версии кода: `git rev-parse HEAD`. Выполните локально:

```sh
docker compose build app
docker image inspect devops-rest:v1.0.0 --format '{{.Id}}'
docker save -o devops-rest-v1.0.0.tar devops-rest:v1.0.0
docker load -i devops-rest-v1.0.0.tar
docker run --rm -d --name devops-image-check -p 127.0.0.1:8001:8000 devops-rest:v1.0.0
curl -s http://localhost:8001/health
docker stop devops-image-check
```

## Нагрузочное тестирование

При запущенном сервисе:

```sh
python3 load/load_test.py --duration 20 --rate 10 --output load/results.json
```

Сценарий попеременно вызывает два API и принимает только адреса localhost. Он записывает число запросов, коды ответов, ошибки, среднее время, 95-й процентиль и максимум. По умолчанию это 200 запросов за 20 секунд; фактическое время включает завершение запросов. Замените `--url`, если изменили порт. Сопоставьте время теста с дашбордом Grafana. Результаты локального запуска и запуска в Docker на CI приведены в отчёте.