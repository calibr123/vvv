# payout-front

Перед панелью, ради вида ссылки.

Ссылка на чек раньше выглядела так:

```
https://bot-1796996610-5195-franciscogotbenz.bothost.tech/c/ab12cd34
```

С этим Worker'ом:

```
https://payout-front.твой-аккаунт.workers.dev/payout/ab12cd34
```

или, со своим доменом:

```
https://payout.example.com/payout/ab12cd34
```

## Что делает

Проксирует `/payout/...` и `/c/...` на панель, путь и query не меняет, тело не
трогает: страница самодостаточна и постит обратно на тот же хост, который её
открыл.

`/` и всё остальное отдаёт 404 — имя не должно стать открытым релеем.

## Деплой

```bash
npm i -g wrangler
wrangler login
cd tools/payout
wrangler deploy
wrangler secret put PANEL_ORIGIN
#   вставь https://<адрес панели>   (без слэша в конце)
```

Выведет адрес вида `https://payout-front.<аккаунт>.workers.dev`. Его и ставь:

```
PAYOUT_PUBLIC_URL=https://payout-front.<аккаунт>.workers.dev
```

Перезапуск бота — и все новые чеки печатаются на этом домене. Старые ссылки на
`/c/...` продолжают работать: маршрут остался.

## Свой домен

1. Домен добавлен в Cloudflare (NS или CNAME — как обычно).
2. В `wrangler.toml` раскомментируй:

```toml
routes = [
  { pattern = "payout.example.com/*", zone_name = "example.com" }
]
```

3. `wrangler deploy` ещё раз.
4. `PAYOUT_PUBLIC_URL=https://payout.example.com`.

Имя лучше брать нейтрально-платёжное: `pay`, `payout`, `claim`, `p2p`. Домен —
любой свой, главное чтобы он не выглядел как бесплатный хостинг.

## Проверка

```bash
curl -sI https://payout-front.<аккаунт>.workers.dev/payout/test | head -5
#   HTTP/2 404  ← потому что чека test нет, но маршрут живой
curl -s  https://payout-front.<аккаунт>.workers.dev/ | head -3
#   302 → /payout/
```

Если 503 — не задан `PANEL_ORIGIN`.
