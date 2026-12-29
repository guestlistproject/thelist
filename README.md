# Пускане на живо (безплатно)
1. Регистрирай се в github.com и създай Public repository, напр. `thelist`.
2. Разархивирай и качи всичко (Add file → Upload files). Папката `.github` е скрита:
   ако не се качи, създай с Add file → Create new file файл `.github/workflows/scrape.yml` и постави съдържанието му.
3. Settings → Pages → Deploy from a branch → `main` / `(root)` → Save.
4. Actions → scrape → Run workflow. После се пуска сам два пъти дневно.
5. Сайтът е на `https://ТВОЕТО-ИМЕ.github.io/thelist/`.

# Редактиране
- Направи Google таблица с колони: title,date,time,venue,price,category,url,hide (date е ГГГГ-ММ-ДД, форматирай като обикновен текст).
- File → Share → Publish to web → CSV и постави линка в `config.js`.
- Нов ред = ново събитие. За да скриеш автоматично събитие: сложи url-а му и `x` в hide.
- За да поправиш такова: добави ред със същия url и верните данни.

# Източници
`scraper/sources.json`: тип `jsonld` (сайт) или `ics` (календарен фийд).
