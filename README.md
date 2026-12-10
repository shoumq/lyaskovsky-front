# LYASKOVSKY

Сайт на Nuxt 4 и Vue 3. Главная и четыре страницы услуг собираются в HTML для статического хостинга. Контактная форма отправляет запросы через общий FastAPI, который также обслуживает виджет LYASKOVSKY AI.

## Локальный запуск

### Docker Compose

Compose собирает статический сайт и запускает Nginx и FastAPI. Откройте `backend/.env.local` и установите `ENVIRONMENT=development` и `SITE_ORIGIN=http://127.0.0.1:4280`. Для проверки интерфейса задайте `AI_ENABLED=true` и `AI_MOCK_ENABLED=true`. Для реальных ответов используйте настройку AITUNNEL из руководства backend и задайте `AI_MOCK_ENABLED=false`. Если файла ещё нет, скопируйте `backend/.env.example` в `backend/.env.local` и задайте эти значения.

Из корня проекта выполните:

```sh
export LYASKOVSKY_ENV_FILE=./backend/.env.local LY_API_PORT=8081
docker compose up -d --build
```

Сайт и API доступны на http://127.0.0.1:4280. Порт 8081 позволяет запустить Compose рядом с прежним локальным FastAPI на 8080. После изменений кода или базы знаний повторите `docker compose up -d --build`. Для просмотра логов используйте `docker compose logs -f web api`, для остановки — `docker compose down`. Счётчик расходов хранится в томе Compose между запусками.

### Nuxt с автообновлением

Для разработки подойдёт Node.js 22.19 или новее в ветке 22.x. Из корня проекта выполните:

```bash
npm ci
npm run dev
```

Сайт откроется по адресу http://127.0.0.1:4173. Nuxt обновляет страницу при изменении исходников.

## Структура

- `app/pages/index.vue` — главная страница.
- `app/pages/services/[slug].vue` и `app/data/services.json` — шаблон и содержимое страниц услуг.
- `app/components/` — общие шапка, подвал, фирменный знак, стрелки и форма.
- `app/composables/useSiteEffects.js` — прокрутка и анимации.
- `app/composables/useContactAvailability.js` — проверка готовности контактного API.
- `app/assets/styles.css` — стили сайта.
- `public/` — изображения, robots.txt и sitemap.xml.

## Сборка

```bash
npm run build
```

Скопируйте содержимое `dist/` в корень сайта. Страницы услуг доступны по адресам вида `/services/ai-assistants`. Для HTTP-перенаправления со старых адресов используйте пример Nginx из `backend/README.md`.

FastAPI из `backend/` запускается отдельно на VPS. [Запуск разработки, Compose, настройка AITUNNEL и откат](backend/README.md). Nginx раздаёт `dist/` и проксирует `/api/`. На статическом хостинге контактная форма открывает почтовый черновик. Для CI предусмотрен workflow сборки без публикации.

## Что является исходниками графики

SVG-логотипы и схемы доступны для редактирования как векторные файлы.
PNG/WebP - растровые оригиналы, с которыми работал сайт; **исходных 3D-сцен
Blender/Cinema 4D или многослойных файлов Figma/PSD в проекте нет**.
Сами изображения можно заменить через `public/assets/`.

## Перед коммерческим запуском

- Политика и согласие из `public/` входят в сборку как `dist/privacy.html` и `dist/consent.html`.
- После публикации этих страниц и настройки SMTP включите отправку формы по инструкции в `backend/README.md`.

## Графика и фирменный стиль

Актуальный знак, иллюстрации редизайна и фотографии команды находятся в `public/assets/`. `MotionArtwork` использует восемь анимированных SVG из `public/assets/motion/`. Иллюстрации запускаются как обычные изображения и повторяются без участия видеоплеера. Токены и принципы оформления описаны в `DESIGN.md`.
