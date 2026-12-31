# Карта Football Career Simulator

[Баланс](#баланс-и-механики) · [Сайт](#сайт) · [Приложение](#приложение-для-компьютера) · [Данные](#данные) · [Проверки](#проверки-и-публикация) · [Аудит сайта](WEB_AUDIT.md)

```mermaid
flowchart TD
    A["web/index.html → app.js → Pyodide"] --> B["game/web/app.py · WebApp"]
    C["main.py → ui/main_window.py"] --> D["game/ui · страницы Qt"]
    B --> E["career.py · игрок"]
    D --> E
    E --> F["coach.py · тренер"]
    F --> G["squad.py + transfers.py"]
    E --> H["world.py · сезон"]
    F --> H
    I["data.py · SQLite и CSV"] --> H
    H --> J["national.py · сборные и сетки"]
    H --> K["euro_draw.py · еврокубки"]
    E --> L["international.py · заявки и статистика"]
    F --> L
    L --> M["stars.py + stats.py + performance.py"]
    H --> M
    M --> N["ballon.py · 30 номинантов и 100 бюллетеней"]
    N --> O["Запись сезона · winners, ballon"]
    O --> P["season_view.py + text.py → отчёты"]
    O --> Q["saves.py · сохранения"]
```

Стрелки показывают ход данных. Игрок и тренер используют один мир. Для проверки правки проходите путь от расчёта через запись сезона до обоих интерфейсов.

## Баланс и механики

| Файл | Что здесь менять |
|---|---|
| [career.py](../game/career.py) | Академия, сезон игрока, аренды и предложения, вызов в сборную, награды, переход к тренерству, сериализация карьеры |
| [player.py](../game/player.py) | Создание, рост, возраст и характеристики героя |
| [positions.py](../game/positions.py) | Позиции, нормы голов и передач, веса характеристик, номера |
| [coach.py](../game/coach.py) | Цикл тренера, работа, тактика, половины сезона и увольнения |
| [coaches.py](../game/coaches.py) | Тренеры-соперники и голосование за лучшего тренера |
| [squad.py](../game/squad.py) | Состав, схема, минуты, состояние и развитие игроков клуба |
| [transfers.py](../game/transfers.py) | Бюджет, рынок, стоимость, скауты, сделки и аренды тренера |
| [world.py](../game/world.py) | Матчи, таблицы, турниры, коэффициенты и путёвки. Сборные — `_prepare_nations`, `_nat_lam`, `_nat_tournament`. Снимок победителей — `season_winners` |
| [euro_draw.py](../game/euro_draw.py) | Формирование пар общего этапа еврокубков |
| [national.py](../game/national.py) | Качество состава, поколения, очки ФИФА и пары плей-офф |
| [international.py](../game/international.py) | `callups` набирает заявки, `play_finals` распределяет минуты и голы, `_awards` выбирает лауреатов |
| [stars.py](../game/stars.py) | Пул реальных и созданных игроков, трансферы фона, старение, добор кандидатов |
| [performance.py](../game/performance.py) | Действия по амплуа и техническая оценка за сезон |
| [stats.py](../game/stats.py) | Голы, передачи, оценки, веса титулов и связок, `world_cup_points` и предварительный рейтинг `rank_ballon` |
| [ballon.py](../game/ballon.py) | `season_vote` отбирает 30 кандидатов, `vote` проводит голосование, `tally_ballots` считает места |
| [names.py](../game/names.py) | Имена футболистов и региональные наборы |
| [saves.py](../game/saves.py) | Чтение, запись и список сохранений |
| [paths.py](../game/paths.py) | Пути к ресурсам, настройкам и сохранениям |
| [data.py](../game/data.py) | Загрузка справочников в GameData |
| [story.py](../game/story.py) | Подготовка контекста и записей дневника |
| [love.py](../game/love.py) | Личная история героя для дневника |
| [llm.py](../game/llm.py) | Клиенты моделей, настройки и повтор запросов на компьютере |
| [text.py](../game/text.py) | Общие подписи, форматирование результатов, расшифровки баллов |
| [i18n.py](../game/i18n.py) | Русские и английские строки |
| [icons.py](../game/icons.py) | SVG-пиктограммы |
| [start_view.py](../game/start_view.py) | Общие данные и проверки начальных экранов |
| [season_view.py](../game/season_view.py) | Данные сводки, сборной, наград турниров и сеток для обоих интерфейсов |

## Сайт

Обработчики `v_*` возвращают HTML, `a_*` выполняют действия, `p_*` обновляют часть страницы. Стили подключены в порядке style → report → start. Редактируйте исходники, сборка перезаписывает каталог `site/`.

| Файл | Назначение |
|---|---|
| [web/index.html](../web/index.html) | Загрузка, контейнер игры, подключение Pyodide и стилей |
| [web/app.js](../web/app.js) | Запуск Python, события, формы, обновление DOM и работа браузера с файлами |
| [web/llm.js](../web/llm.js) | Генерация дневника в браузере |
| [web/style.css](../web/style.css) | Общие цвета, панели, таблицы, кнопки, адаптивность |
| [web/staff.css](../web/staff.css) | Предложения тренеру, штаб, рынок, расстановка и середина сезона |
| [web/start.css](../web/start.css) | Стадион, раздевалка, профиль, академия, кабинет игрока и предложения клубов |
| [web/report.css](../web/report.css) | Сводки, вкладки, сетки и награды |
| [web/sw.js](../web/sw.js) | Кеширование и обновление приложения |
| [web/manifest.webmanifest](../web/manifest.webmanifest) | Установка приложения, иконки и режим запуска |
| [game/web/app.py](../game/web/app.py) | Маршруты WebApp, карьера игрока, сохранения, дневник и завершение |
| [game/web/start.py](../game/web/start.py) | Меню и создание героя |
| [game/web/coach.py](../game/web/coach.py) | Работа, состав, рынок, зимняя пауза и сводка тренера |
| [game/web/report.py](../game/web/report.py) | Итоги сезона игрока и общие таблицы отчётов |
| [game/web/parts.py](../game/web/parts.py) | Повторяемые элементы HTML |

## Приложение для компьютера

| Файл | Назначение |
|---|---|
| [main.py](../main.py) | Запуск Qt |
| [main_window.py](../game/ui/main_window.py) | Навигация между страницами и действия |
| [start.py](../game/ui/start.py) | Начальные экраны |
| [pages.py](../game/ui/pages.py) | Страницы игрока и общие отчёты |
| [season.py](../game/ui/season.py) | Представление сезона |
| [coach_pages.py](../game/ui/coach_pages.py) | Экраны тренера |
| [diary.py](../game/ui/diary.py) | Дневник и настройки генерации |
| [theme.py](../game/ui/theme.py) | Цвета и оформление Qt |
| [widgets.py](../game/ui/widgets.py) | Общие виджеты |

Файлы [game](../game/__init__.py), [ui](../game/ui/__init__.py), [web](../game/web/__init__.py) и [importers](../database/importers/__init__.py) с именем `__init__.py` обозначают пакеты Python.

## Данные


| Файл | Назначение |
|---|---|
| [football.db](../data/football.db) | Рабочая база SQLite |
| [national_strength.csv](../data/national_strength.csv) | Базовый OVR сборных и сила в симуляции |
| [fifa_members.csv](../data/fifa_members.csv) | Коды стран и конфедерации |
| [real_players.csv](../data/real_players.csv) | Игроки, клубы, амплуа, рейтинги и потенциалы |
| [academy_fallback.csv](../data/academy_fallback.csv) | Запасные варианты старта в академиях |
| [competitions.csv](../data/competitions.csv) | Справочник турниров и циклы проведения |
| [domestic_cups.csv](../data/domestic_cups.csv) | Названия национальных кубков |
| [league_format.csv](../data/league_format.csv) | Форматы чемпионатов |
| [world_leagues.csv](../data/world_leagues.csv) | Основные лиги |
| [world_league_strength.csv](../data/world_league_strength.csv) | Уровни лиг |
| [world_clubs.csv](../data/world_clubs.csv) | Основные клубы |
| [extra_leagues.csv](../data/extra_leagues.csv) | Дополнительные лиги |
| [extra_clubs.csv](../data/extra_clubs.csv) | Дополнительные клубы |
| [fc27_teams.csv](../data/fc27_teams.csv) | Исходные рейтинги команд |
| [fc27_club_map.csv](../data/fc27_club_map.csv) | Соответствия клубов при импорте |
| [club_ovr_estimates.csv](../data/club_ovr_estimates.csv) | Оценочные рейтинги |
| [manual_star_seed.csv](../data/manual_star_seed.csv) | Ручные исходные оценки звёздности |
| [uefa_association_coefficients.csv](../data/uefa_association_coefficients.csv) | Стартовые коэффициенты ассоциаций |
| [uefa_club_coefficients.csv](../data/uefa_club_coefficients.csv) | Стартовые коэффициенты клубов |
| [competition_badges.csv](../data/competition_badges.csv) | Соответствие турниров и эмблем |
| [logo_sources.csv](../data/logo_sources.csv) | Источники эмблем клубов |

### Сборка базы и графика

- [schema.sql](../database/schema.sql) задаёт структуру. [build_db.py](../database/build_db.py) собирает базу, [recompute_stars.py](../database/recompute_stars.py) пересчитывает звёзды, [validate_db.py](../database/validate_db.py) проверяет результат.
- Импорт — [общие функции](../database/importers/common.py), [EA FC](../database/importers/import_ea_fc.py), [FC 27](../database/importers/import_fc27.py), [Elo](../database/importers/import_elo_csv.py).
- Подготовка данных — [составы](../tools/real_squads.py), [малые лиги УЕФА](../tools/uefa_small_leagues.py), [Азия и Мексика](../tools/asia_mexico_leagues.py). [Источники](DATA_SOURCES.md).
- [fetch_flags.py](../tools/fetch_flags.py) → [флаги](../assets/flags/), [fetch_logos.py](../tools/fetch_logos.py) → [эмблемы клубов](../assets/logos/). [Турниры](../assets/competitions/) хранятся отдельно. Однотипные файлы сгруппированы по каталогам.
- [Футболка](../assets/report/kit.svg), [костюм](../assets/report/suit.svg), [стадион](../assets/report/stadium.svg), [Золотой мяч](../assets/report/ballon.png). [make_icon.py](../tools/make_icon.py) и иконки [PNG](../assets/icon.png), [ICO](../assets/icon.ico).

## Проверки и публикация

| Файл | Что проверяет или запускает |
|---|---|
| [test_season_rules.py](../tests/test_season_rules.py) | Правила сезонов, сетки, очки и награды |
| [test_web_flow.py](../tests/test_web_flow.py) | Оба режима WebApp, HTML и сохранения |
| [test_ui_flow.py](../tests/test_ui_flow.py) | Переходы и карьера Qt |
| [test_diary_desktop.py](../tests/test_diary_desktop.py) | Настольный дневник |
| [test_fetch_logos.py](../tests/test_fetch_logos.py) | Получение эмблем |
| [test_importers.py](../tests/test_importers.py) | Импорт исходных данных |
| [balance.py](../tests/balance.py) | Массовый прогон карьер |
| [build_web.py](../tools/build_web.py) | Собирает сайт, иконки и game.zip |
| [pages.yml](../.github/workflows/pages.yml) | Проверки GitHub Actions и публикация Pages |
| [run.bat](../run.bat) и [run.sh](../run.sh) | Локальный запуск Windows и Unix |
| [build_exe.bat](../build_exe.bat) | Сборка приложения Windows |
| [requirements.txt](../requirements.txt) | Зависимости Python |

[README](../README.md) · [Справочник файлов](FILES.md) · [Лицензия](../LICENSE) · [Исключения Git](../.gitignore)
