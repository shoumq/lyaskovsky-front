# LYASKOVSKY - приём заявок на российском сервере

Серверный компонент для размещения вместе со статическим сайтом `dist/` на российском VPS. Автоматическая отправка через форму доступна после настройки API и публикации документов.

## Как работает

- `GET /api/health` возвращает `ready: true`, только когда оператор явно разрешил обработку и опубликована заполненная политика.
- `POST /api/contact` принимает имя, email, сообщение и обязательное согласие, проверяет Origin, ограничивает частоту запросов до 5 за 15 минут на IP, использует honeypot, передаёт заявку по защищённому SMTP. Файлы с заявками и БД не создаются.
- В браузере форма активируется при ответе `ready: true` и отправляет заявку через API при нажатии «Отправить письмо».
- Заявки отправляются через Timeweb на `info@lyaskovsky.ru`. Этот же ящик указан как отправитель. Ответ на письмо направляется посетителю через заголовок `Reply-To`.

**Важно:** SMTP-письма и почтовые серверы сами обрабатывают персональные данные. Их размещение и маршрут нужно проверить отдельно - одного российского VPS недостаточно, чтобы гарантировать соблюдение локализации.

## Подготовка к запуску

1. Установите поддерживаемый Go (не ниже 1.22) на российском VPS. В каталоге `backend/` проверьте `go test ./...` и соберите бинарник `go build -o lyaskovsky-contact .`.
2. Заполните данные оператора, сроки и условия обработки в `legal/privacy-policy.template.md` и `legal/consent.template.md`, согласуйте их с юристом. Разместите утверждённые документы как **`dist/privacy.html`** и **`dist/consent.html`** в том же домене и проверьте обе ссылки из формы. Сами шаблоны публиковать нельзя.
3. Используйте параметры Timeweb из `.env.example`. `smtp.timeweb.ru:465` принимает SMTP через TLS. Логин и адрес отправителя должны совпадать. [Документация Timeweb](https://timeweb.com/ru/docs/virtualnyj-hosting/cms/otpravka-pochty-s-sajta-cherez-smtp/)
4. Передайте переменные среды из `.env.example` системному менеджеру (systemd EnvironmentFile, права `600`, вне `dist/`). Задайте действующий пароль только в серверной переменной `SMTP_PASSWORD`.
5. До полного завершения предыдущих шагов оставьте `CONTACT_ENABLED=false` и `PRIVACY_PUBLISHED=false`. После публикации обоих утверждённых документов и проверки инфраструктуры - включите оба и перезапустите сервис. `PRIVACY_PUBLISHED` - ваше подтверждение, сервер не может автоматически проверить корректность юридических документов.

## Пример Nginx для того же домена

Конфигурация приводится как фрагмент внутри HTTPS `server` блока; сертификат, редиректы HTTP → HTTPS и ограничения HTTP настраиваются отдельно:

```nginx
root /srv/lyaskovsky/dist;
index index.html;

rewrite ^(/services/(?:corporate-systems|web-portals|integrations|ai-assistants))\.html$ https://lyaskovsky.ru$1 permanent;

location /services/ {
    try_files $uri/index.html =404;
}

location / {
    try_files $uri $uri/ =404;
}

location /api/ {
    proxy_pass http://127.0.0.1:8080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_connect_timeout 3s;
    proxy_read_timeout 20s;
}
```

`TRUST_PROXY_HEADERS=true` допустим только если API слушает `127.0.0.1`, Nginx сам задаёт `X-Real-IP` и его нельзя подделать прямым обращением к API. Для общедоступного API поставьте `false` и отдельно настройте ограничения доступа.

## Проверки после развёртывания

```bash
curl -sS https://example.ru/api/health
# До активации: {"service":"lyaskovsky-contact","ready":false}

curl -sS -X POST https://example.ru/api/contact \
  -H 'Origin: https://example.ru' \
  -H 'Content-Type: application/json' \
  --data '{"name":"Тест","email":"test@example.ru","message":"Проверка отправки со страницы","consent":true}'
```

После активации проверьте доставку тестового письма, недоступность API с чужим `Origin`, защиту от спама, открываемость `https://example.ru/privacy.html` и `https://example.ru/consent.html`, валидацию и доступность формы с мобильного устройства. Для продакшена дополнительно необходимы мониторинг процесса, резервная SMTP-конфигурация/план на случай недоставки, защита DNS и TLS.

Программа не собирает IP в базу, но веб-сервер, reverse proxy, почтовый провайдер и инфраструктура могут вести журналы. Условия их хранения должны отражаться в утверждённой политике.
