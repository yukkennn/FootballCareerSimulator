**English** · [Русский](#симулятор-футбольной-карьеры)

# Football Career Simulator

[Карта проекта](docs/PROJECT_MAP.md) · [Аудит интерфейса](docs/WEB_AUDIT.md)

**Play in your browser (desktop or phone):** https://yukkennn.github.io/FootballCareerSimulator/

© 2026 yukkennn · License [CC BY-NC 4.0](LICENSE): you may copy and modify it only with attribution and only for non-commercial purposes
(see [License](#license) for details).

A desktop application (Python + PySide6 + SQLite) and the same game in the browser. On the start screen you choose the mode:
- **Player career**: choose a nationality, position, preferred foot and height, go through an academy from age 15, play senior football
  from 18 and keep playing until 40 (or retire earlier yourself). After every season you can pick a new club. When the playing career is over,
  you can carry on as a coach.
- **Coach career**: start as a coach straight away, without a playing past. Enter a name, nationality and the age at which the coaching
  career begins (25-65). The coach starts with a modest skill and reputation, so the first offers come from the most modest clubs of their own
  country (or a neighbouring country if their own has no league in the game).

As a coach you choose a club, meet the board's target and keep the board's anger below 100 (otherwise you get sacked).

## Phone version (web app)
The same game in the browser: the Python code runs through Pyodide, and the interface was rewritten for small screens (`game/web/`, `web/`).
On a wide screen (computer) the site shows a desktop layout similar to the .exe; on a phone it shows a compact one.
Both the playing career and the coaching career are available (transfer window, squad, starting XI, scouts, loans).
1. Build: `python tools/build_web.py` (requires Pillow); the result goes to the `site/` folder.
2. Test on a computer: `python -m http.server 8765 -d site`, then open http://localhost:8765.
3. On a phone: open https://yukkennn.github.io/FootballCareerSimulator/ and choose "Add to Home Screen" (Android: the browser menu; iPhone: "Share").
   The site is rebuilt and deployed automatically on every push to `main` (`.github/workflows/pages.yml`).
Saves are stored in the browser. Download **Career save (.json)** from the load screen or the career summary and select **Import save (.json)** on the load screen to restore it.
Headless test: `python tests/test_web_flow.py`.

**Playing offline.** Open the site once with an internet connection and wait 10-20 seconds on the start screen: the game and Python (about 10 MB)
are saved in the browser. After that the game starts from the home-screen icon without internet. Club crests are saved as you see them:
offline, a crest you have never seen is drawn as a circle with initials. Updates arrive by themselves the next time you open the site online.

## Running the .exe (Windows)
Double-click the **Football Career Sim** shortcut in the project folder (or `dist\FootballCareerSim\FootballCareerSim.exe`).
Python is not required: the whole `dist\FootballCareerSim` folder can be copied to another computer or into an archive.

If the game has been changed or there is no `dist` folder, rebuild the exe: double-click **build_exe.bat** (1-3 minutes; the first build
needs Python and an internet connection). Saves and settings are stored separately in `%USERPROFILE%\.football_career_sim\`, so
rebuilding does not touch them. If the game crashes, the error text is written to `error.log` in the same folder.

## Running from source
1. Install Python 3.10 or newer from https://www.python.org/downloads/ (tick **Add Python to PATH**).
2. Double-click **run.bat**. On the first run it installs PySide6 by itself (needs internet, about 1-2 minutes).

macOS / Linux: `./run.sh`.

## How to play
1. Choose **Player career** in the main menu. Enter your name and search for a country. Each national team has a rating of 1 to 5 stars. Open **Position** to pick one of 13 roles on the pitch, then choose your height and preferred foot.
2. Look at your starting attributes (you can "Reroll" them) and pick an academy from 3-5 options. The academy is usually from your country,
   with a 1-in-10 chance of a foreign one; if your country has no league in the database, this is stated plainly: "a team from another league".
3. Press "Play". After each period you get a report for every competition separately: league, cup, super cup, Champions League, Europa League,
   Conference League, Libertadores and so on (games, goals, assists, outcome, and the opponent and score when you were knocked out), the national team
   (qualifying, play-offs, final tournament, Nations League), trophies and individual awards. Then 1-5 club offers with transfer fees.
4. In the academy (ages 15-17) you play in the U-18 youth league; first-team results are shown only if you were called up for a cup or given a debut.
5. The career ends by itself at 40. The "Retire" button is on the career screen and on the offers screen, and you can press it at any time.
6. The game saves automatically after each period. Choose **Continue** to resume the latest career or **My careers** to open another one. Desktop saves are in `~/.football_career_sim/saves`.
   Saves from the previous version still open: club strengths are taken from the new database.

The language (Russian / English) can be switched on the start screen.

**Season diary (web and desktop).** An AI writes the hero's diary for every season, as a player and as a coach: matches, trophies,
everyday life, family, friends and romance. Every sporting fact (scores, places, goals, trophies, board decisions) comes from the game, and
the AI only turns it into prose; personal life carries over from season to season. With "Write the diary automatically" on, the diary is written
in the background right after each season; otherwise use the "Season diary" button (desktop: "Diaries", or double-click a season).
The career summary's text report includes all diaries as one book after the statistics. Choose the service (Google Gemini or Anthropic Claude), the model
and the API key in Settings (the gear button on the start screen). The key is stored only in your browser (desktop: in the settings file in the
`.football_career_sim` folder) and sent only to the chosen service. A free Gemini key: aistudio.google.com -> Get API key.
Code: `game/story.py` (facts and the prompt), `web/llm.js` and `game/llm.py` (API calls), `game/ui/diary.py` (desktop windows).

**Leagues live their own life.** Every club has good and bad seasons, and now and then one of the strongest clubs in a league starts an era
of dominance for 5-10 seasons (money and squad), then gradually returns to its usual level. Historical giants stay giants: in Spain the title
almost always goes to Real Madrid, Barcelona or Atlético, but which of them wins changes. Settings are at the top of `game/world.py` (REVERT, HEG_*, FORM_SD, LEAD_*).

**Coach career: squad, formation, scouts.**
- **Formation map.** The squad screen shows the starting XI on a pitch in the chosen formation (17 formations). Change the formation and the players
  move to their new places. Each marker shows the player's rating in that position: a player out of position plays worse and is marked in orange.
- **Scouts.** Only scouts bring players to the transfer market: without scouts there is nobody to buy. Each scout has two scales of 1 to 5 stars.
  Judgement: how good the players he finds are and how precise the potential range is. Reach: how many players he brings per window
  (2 to 8 in summer, half as many in winter). A newly hired scout brings his finds at once. Scouts work for the club, not for the coach:
  when the coach moves to another club, they stay behind. Every window the scout market is different: 3-6 scouts in summer, 2-4 in winter,
  with random stars on both scales (4-5 star scouts are rare).
- **Market.** Every find has a kind: a starter, a squad player for rotation, a prospect (18-21), a cheap veteran (30-33), a well-known player,
  a gem (an undervalued youngster), a loan. The market also shows which scout found the player and what role he would have in your squad.
  Well-known players change from window to window: a star the scouts brought recently is shown again only after two windows.
- **Injuries and loans.** A player out for more than half a season cannot be sold or loaned out; one with a shorter injury sells only for 40%
  of his value, and offers from other clubs are withdrawn. You can recall your own player from a loan at any window (15% of his value goes to
  the club as compensation) or send a loaned-in player back early (10% penalty).
- **Academy.** A graduate's potential is a lottery: most are a little below the starting XI, about 10% are talents and about 2% are stars.
  Investing in the academy doubles the chance of a talent or a star for 3 seasons, but does not lift every graduate; a new investment is possible
  only when the previous one has run out. About one young talent in four never develops: usually that only shows by age 21, but a scout with
  4-5 star judgement sees it at once.
- **Ballon d'Or.** The coach's season report shows the Ballon d'Or vote of that season too, with your club's players among the 30 nominees.
- **Flags.** Players, coaches and scouts are shown with their country's flag (`assets/flags/`, downloaded by `tools/fetch_flags.py`).
- **Names.** Generated people get names from 36 regions of the world (`game/names.py`).

**European qualifying.** As in real life, not everyone goes straight into the league phase. The top clubs of the strongest leagues qualify directly,
champions of smaller leagues go through the Champions League qualifying "champions path" (Q1, Q2, Q3, play-off round), runners-up of mid-ranked
leagues through the "league path". A club knocked out of Champions League qualifying continues in the Europa League or Conference League qualifying,
one knocked out of Europa League qualifying drops to the Conference League, and a club that loses in Conference League qualifying is out of Europe
for the season. Access list: `EURO_ACCESS` in `game/world.py`.

The five-season association ranking determines each country's basic European places. The two associations with the best results in a single season each earn one extra Champions League place for the following season. Season points are averaged over the country's participating clubs, including those eliminated in qualifying. Club coefficients are used to seed the league-phase draw, which also takes opponents' associations into account. The season report shows how your club qualified and where it enters.

**League tables.** The club section explains how your team qualified. Each row in the final standings shows the club's continental competition and entry round, including places earned through cups or an extra UEFA spot. The coach's mid-season table projects places from current standings. Final results are saved with the season.

England, Spain, Italy, Germany and France have multiple playable divisions. Their tables show automatic promotion, relegation and play-off outcomes. In Germany and France, the club third from bottom plays a two-legged tie to stay up. Leagues with no playable tier below them have no relegation zone.

## Season reports and competitions

The **Overview** tab shows club results and the top five Ballon d’Or nominees for players. Coaches see the board's verdict and the league leaders, with their own team always included. **Tables** opens the full standings and cup ties. On the web, select a competition to see its table or match results. **Awards** shows the Ballon d’Or top ten and voting details. **World** shows major tournament winners and league champions. Expand **All winners** for the remaining competitions.

In a player career, **Stats** compares six attributes at the start and end of each season, with a separate set for goalkeepers. Earlier saves have no attribute history for seasons already played. **National team** separates your appearances from the team's results. The two match counts show your appearances and the total number of games the team played.

Club crests, competition logos and national flags appear next to the corresponding names. Domestic cups without a logo use their country's flag. Cyrillic names in the reports are displayed in Latin letters in both languages. Saves preserve the original spelling.

League fixtures are split across the two halves of the season. A club's match history stays with the season it played, including after promotion or relegation. Super cups use the previous season's results and the format of the country. For example, Spain, Italy and Türkiye have four entrants, Colombia plays over two legs, and the UEFA Super Cup pairs the Champions League and Europa League holders.

In a coaching career you can change tactics and rotation in either transfer window. Rotation affects fatigue, transfers change club strength, and scout salaries depend on the club budget. The winter checkpoint preserves the first half of the season when you reload. Expiring loans return players to their parent clubs before the next club choice.

Each season, all 211 national teams select 26 players (3 goalkeepers, 8 defenders, 8 midfielders and 7 forwards). Missing players join clubs and remain in the career. In tournament finals, goals match the actual score, excluding shootouts. Team strength has a greater influence on major championship group and knockout games. Open a national tournament bracket to see its individual awards and team of the tournament.

## Awards

World Cup winners earn up to 32 points before the vote. The title contributes up to 8, playing time up to 5 and individual performance up to 19. Mirrored positions share the same comparison group. Forwards are evaluated against both their own role and a common striker benchmark.

International awards add up to 8 points per season before the Ballon d'Or vote. The World Cup gives 6 for best player, 4 for top scorer, 3 for best goalkeeper, 1 for best young player (21 or younger) and 2 for each member of the team of the tournament. Other tournaments give smaller bonuses. There are no guaranteed shortlist places.

**Ballon d'Or.** The top 30 season scores qualify for the ballot. Goals, assists and clean sheets are combined with position-specific actions, club rating, workload, league strength, decisive matches and team results. Extra statistics such as saves, tackles and chances created are simulated for the season. The player report shows these stats even outside the shortlist.

One journalist from each of the top 100 nations in the game's FIFA ranking picks ten nominees. Each ballot awards 15, 12, 10, 8, 7, 5, 4, 3, 2 and 1 points. Only the jury points decide the winner. Ties go to the player with more first-place votes, then more second-place votes and so on. A complete tie uses nomination order. The seven voting profiles emphasise different parts of the season. Members retain their preferences while on the panel. Expand the results to see all 30 nominees and the country list to inspect individual ballots. Completed seasons retain their original results.

**World Coach of the Year.** In a coaching career, club managers earn points for competition results, league finish relative to expectations, and coaching skill. Coaches of continental club champions enter the ballot, as do the national coaches who win the World Cup or a continental championship. The top five have individual score breakdowns. National coaches take part in the award while the playable coaching career follows a club.

Other player awards include the World Team of the Year and best young player.
The league Team of the Season, Player of the Season and the Golden Boot depend on the average season rating and league goals.

## What's inside
- `main.py`, `game/`: the application (`world.py` leagues, cups, continental competitions, national teams; `career.py` the career; `stats.py` goals and ratings;
  `stars.py` world stars; `player.py` development and decline; `coach.py`, `squad.py`, `transfers.py` the coaching career, squad and transfers;
  `names.py` names for generated people; `ui/` desktop screens; `web/` web screens).
- `data/football.db`, `assets/logos/`, `assets/flags/`: club database, crests and country flags (1214 clubs, 83 leagues, 211 countries; team ratings from EA FC 27, smaller UEFA leagues rated by hand from the UEFA coefficient).
- `database/`, `tools/`, `data/`, `docs/DATA_SOURCES.md`: building the database, importing FC 27, Elo and EA FC ratings, downloading missing crests.
- `tests/`: `test_season_rules.py` (awards, competition rules, loans and saves), `balance.py` (mass career runs), `test_ui_flow.py` (headless desktop interface), `test_web_flow.py` (headless web interface),
  `test_diary_desktop.py` (desktop season diary with a stub instead of the AI), importer tests.

## Known limitations
- **Clubs exist for 78 countries**: all 55 UEFA members, 10 CONMEBOL countries (Argentina, Brazil, Colombia, Chile, Peru, Ecuador, Uruguay, Paraguay, Bolivia,
  Venezuela), Mexico, MLS (USA plus 3 Canadian clubs), Japan, Saudi Arabia, South Korea, China, the UAE, Qatar, Thailand, India and Australia (plus 2 New Zealand clubs).
  75 countries have their own league; clubs from Canada, New Zealand and Liechtenstein play in their neighbours' leagues, and a few Welsh and Andorran
  clubs (Cardiff, Swansea, Wrexham, Newport, FC Andorra) play in the English and Spanish leagues. For the other 133 countries the academy is taken
  from a fallback country (`data/academy_fallback.csv`).
- **Many clubs are rated by hand**: EA FC 27 has only some of them. Colombia, Chile, Peru, Ecuador, Uruguay, Paraguay, Bolivia and Venezuela have
  only 4-7 FC 27 clubs each, so well-known clubs with hand-made ratings were added; those leagues are shorter than the real ones (8-12 clubs), but extra rounds
  give a realistic number of games (32-44). 6 of the 20 Brazilian clubs were added by hand. 24 small UEFA leagues (Albania, Armenia, the Baltics, Ireland,
  Wales and others) are rated entirely by hand from the UEFA coefficient, and Hungary, Cyprus, Azerbaijan and Finland have only 1-2 FC 27 clubs each.
  The actual 2027 line-up of these leagues may differ.
- **Mexico, Japan, the UAE, Qatar and Thailand** (added in October 2026): line-ups for 2026/27 from the English Wikipedia (for Qatar there is no
  2026/27 page yet, so the line-up was derived from 2025/26 with promotion and relegation). EA FC 27 has only Al Ain (71) and Buriram (68);
  the other clubs are rated by hand against the leagues already in the game (`tools/asia_mexico_leagues.py`). Mexico's cup is called Copa MX in the game,
  although the real Copa MX has not been held since 2020.
- **No clubs from Africa** and from many other countries (Central America, Iran, Egypt and others). The CONCACAF Champions Cup is played only by
  Mexican and MLS clubs. The AFC Champions League Two, the African and Oceanian club competitions and the Club World Cup are listed in the database
  but are not played in the game.
- **8 clubs have no crest**: reserve and youth teams (Real Sociedad B, VfB Stuttgart II and others), United Tigers, Juvenes/Dogana and Khor Fakkan. A circle with initials is drawn instead.
  To download missing crests: `python tools/fetch_logos.py data/football.db`.
- **Real squads exist for the top five leagues** (England, Spain, Italy, Germany, France) and for the star players of other clubs:
  1911 real players at 130 clubs (`data/real_players.csv`; squads of the top five leagues are listed in `tools/real_squads.py`). The data runs up to
  summer 2026, so transfers of that summer may be missing. Clubs promoted in 2026 that played in the second division before have fewer real players.
  The rest of each squad is generated when a coach takes over the club; over the years real players age, move and retire, and new ones appear.
- **Testing**: the web version is checked automatically by `tests/test_web_flow.py` before every deployment (a full playing and coaching career, Russian and English)
  and was checked by hand in the browser at phone and desktop widths. Before deployment the JavaScript syntax is checked too.
  Offline mode was checked in Microsoft Edge (first visit online, then the network cut off and the game reopened) and confirmed on a real phone: without internet the game opens.
  The desktop app (.exe) has only an automated headless test (`tests/test_ui_flow.py`): if something looks wrong or crashes, send a screenshot or the error text.
- Matches are not simulated minute by minute: season results come from a probabilistic model.

## License
© 2026 yukkennn. The code, interface and game logic are distributed under the
**Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)** license; full text in [LICENSE](LICENSE),
summary: https://creativecommons.org/licenses/by-nc/4.0/

- **You may** copy, share and modify the project, including making your own version.
- **You must** credit the author (yukkennn), link to this repository and the license, and indicate what you changed.
- **You may not** use the project for commercial purposes: selling it, charging for access, or earning money from ads.

**Third-party data is not covered by this license.** Club and player ratings (EA SPORTS FC), club crests, competition logos, the names of
clubs and competitions and the names of real footballers belong to their respective owners and are used in a non-commercial fan game.
Country flags come from flag-icons (MIT License, https://github.com/lipis/flag-icons).
More about the sources: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).

---

[English](#football-career-simulator) · **Русский**

# Симулятор футбольной карьеры

**Играть в браузере (и на телефоне):** https://yukkennn.github.io/FootballCareerSimulator/

© 2026 yukkennn · Лицензия [CC BY-NC 4.0](LICENSE): можно копировать и изменять только с указанием автора и только не для заработка
(подробнее в разделе [Лицензия](#лицензия)).

Десктопное приложение (Python + PySide6 + SQLite) и та же игра в браузере. На стартовом экране выбирается режим:
- **Карьера игрока**: вы выбираете страну, позицию, ведущую ногу и рост, проходите академию с 15 лет, взрослый футбол с 18 и играете
  до 40 лет (или завершаете карьеру раньше сами). После каждого сезона можно выбрать новый клуб. Завершив карьеру игрока, можно стать тренером.
- **Карьера тренера**: сразу тренер, без игрового прошлого. Указываются имя, национальность и возраст, с которого начинается тренерская
  карьера (25-65 лет). Навык и репутация на старте скромные, поэтому первые предложения - от самых скромных клубов своей страны
  (или соседней, если лиги вашей страны в игре нет).

Тренером вы выбираете клуб, выполняете задачу руководства и не доводите его раздражение до 100 (иначе уволят).

## Версия для телефона (веб-приложение)
Та же игра в браузере: код Python работает через Pyodide, интерфейс написан заново под узкий экран (`game/web/`, `web/`).
На широком экране (компьютер) сайт показывает раскладку как в exe, на телефоне - компактную.
Есть и карьера игрока, и тренерская карьера (трансферное окно, состав, основа, скауты, аренды).
1. Сборка: `python tools/build_web.py` (нужен Pillow), результат в папке `site/`.
2. Проверка на компьютере: `python -m http.server 8765 -d site`, затем открыть http://localhost:8765.
3. На телефоне: открыть https://yukkennn.github.io/FootballCareerSimulator/ и выбрать «Добавить на главный экран» (Android: меню браузера; iPhone: «Поделиться»).
   Сайт пересобирается и выкладывается сам при каждом push в `main` (`.github/workflows/pages.yml`).
Сохранения хранятся в браузере. Нажмите **«Сохранение (.json)»** в списке карьер или на экране итогов. Чтобы восстановить карьеру, выберите **«Импорт сохранения (.json)»** на экране загрузки.
Тест без браузера: `python tests/test_web_flow.py`.

**Игра без интернета.** Один раз откройте сайт с интернетом и подождите 10-20 секунд на стартовом экране: игра и Python (около 10 МБ)
сохранятся в браузере. После этого игра запускается с иконки на главном экране без интернета. Эмблемы клубов сохраняются по мере просмотра:
без интернета ещё не виденная эмблема рисуется кругом с инициалами. Обновления приходят сами при следующем открытии сайта с интернетом.

## Запуск через .exe (Windows)
Дважды щёлкните ярлык **Football Career Sim** в папке проекта (или `dist\FootballCareerSim\FootballCareerSim.exe`).
Python для этого не нужен: папку `dist\FootballCareerSim` целиком можно скопировать на другой компьютер или в архив.

Если игру изменили или папки `dist` нет, пересоберите exe: дважды щёлкните **build_exe.bat** (1-3 минуты; при первой сборке
нужен Python и интернет). Сохранения и настройки лежат отдельно, в `%USERPROFILE%\.football_career_sim\`, поэтому
пересборка их не трогает. Если игра упадёт, текст ошибки будет в `error.log` в той же папке.

## Запуск из исходников
1. Установите Python 3.10 или новее с https://www.python.org/downloads/ (поставьте галочку **Add Python to PATH**).
2. Дважды щёлкните **run.bat**. При первом запуске он сам установит PySide6 (нужен интернет, ~1-2 минуты).

macOS / Linux: `./run.sh`.

## Как играть
1. В главном меню выберите **«Карьера игрока»**. Введите имя и фамилию, найдите страну в поле **«Гражданство»**. Рядом со страной указана сила сборной от 1 до 5 звёзд. Откройте **«Позицию»** и выберите одно из 13 амплуа на схеме поля. Укажите рост и рабочую ногу.
2. Посмотрите стартовые характеристики (можно «Перегенерировать»), выберите академию из 3-5 вариантов. Академия обычно из вашей страны,
   с шансом 1/10 зарубежная; если в вашей стране нет лиги в базе, это честно подписано: «команда из другого чемпионата».
3. Нажимайте «Сыграть». После каждого периода отчёт по каждому турниру отдельно: лига, кубок, суперкубок, Лига чемпионов, Лига Европы,
   Лига конференций, Либертадорес и т.д. (матчи, голы, передачи, итог, а при вылете соперник и счёт), сборная (отбор, стыки, финальный турнир,
   Лига наций), трофеи и индивидуальные награды. Затем 1-5 предложений клубов с ценой.
4. В академии (15-17 лет) вы играете в молодёжной лиге U-18; результаты основной команды показываются, только если вас вызвали на кубок или дали дебютировать.
5. Карьера заканчивается сама в 40 лет. Кнопка «Завершить карьеру» есть на экране карьеры и на экране предложений, нажать её можно в любой момент.
6. Игра сохраняется после каждого периода. Нажмите **«Продолжить»** для возврата к последней карьере или откройте **«Мои карьеры»**, чтобы выбрать другую. В настольной версии сохранения лежат в папке `~/.football_career_sim/saves`.
   Сохранения прошлой версии открываются: силы клубов в них берутся из новой базы.

Язык (русский / английский) переключается на стартовом экране.

**Дневник сезона (сайт и версия для компьютера).** Нейросеть пишет дневник героя за каждый сезон - и игрока, и тренера: матчи, трофеи,
повседневная жизнь, семья, друзья, романтика. Все спортивные факты (счёт, места, голы, трофеи, решения руководства) берутся из игры, нейросеть
только превращает их в текст; личная жизнь продолжается из сезона в сезон. С галочкой «Писать дневник сам после каждого сезона» дневник пишется
в фоне сразу после сезона, иначе - кнопкой «Дневник сезона» (в версии для компьютера - «Дневники» или двойной щелчок по сезону).
В текстовом отчёте об итогах карьеры после статистики идут все дневники одной книгой. Сервис (Google Gemini или Anthropic Claude), модель и API-ключ
выбираются в Настройках (кнопка с шестерёнкой на стартовом экране). Ключ хранится только в вашем браузере (в версии для компьютера - в файле настроек в папке
`.football_career_sim`) и отправляется только выбранному сервису. Бесплатный ключ Gemini: aistudio.google.com -> Get API key.
Код: `game/story.py` (факты и задание), `web/llm.js` и `game/llm.py` (запросы к нейросетям), `game/ui/diary.py` (окна версии для компьютера).

**Лиги живут своей жизнью.** У каждого клуба бывают удачные и провальные сезоны, а время от времени один из сильнейших клубов лиги начинает
эпоху гегемонии на 5-10 сезонов (деньги и состав), после чего постепенно возвращается к своему обычному уровню. Гранды остаются грандами: в Испании
титул почти всегда берут Реал, Барселона или Атлетико, но кто из них - меняется. Настройки - в начале `game/world.py` (REVERT, HEG_*, FORM_SD, LEAD_*).

**Тренерская карьера: состав, схема, скауты.**
- **Карта поля.** На экране состава основа стоит на поле в выбранной схеме (17 схем). Сменили схему - игроки встают на новые места.
  У каждого игрока его рейтинг на этом месте: игрок не на своей позиции играет слабее и отмечен оранжевым.
- **Скауты.** Игроков на трансферный рынок приносят только скауты: без них покупать некого. У скаута две шкалы по 1-5 звёзд.
  Чутьё - насколько сильных игроков он находит и насколько точно видна вилка потенциала. Охват - сколько игроков он приносит за окно
  (летом от 2 до 8, зимой вдвое меньше). Нанятый скаут сразу приносит своих игроков. Скауты работают на клуб, а не на тренера:
  при переходе тренера в другой клуб они остаются в старом. В каждое окно на рынке свои скауты: летом 3-6, зимой 2-4, звёзды по обеим шкалам
  случайные (скауты на 4-5 звёзд попадаются редко).
- **Рынок.** У каждой находки есть вид: в основу, замена для ротации, перспективный (18-21 год), недорогой опытный (30-33), известный игрок,
  находка (недооценённый молодой), аренда. Видно, какой скаут нашёл игрока и кем тот будет в вашей команде.
  Известные игроки меняются от окна к окну: звезду, которую скауты уже приносили, снова покажут только через два окна.
- **Травмы и аренды.** Игрока, который выбыл больше чем на полсезона, нельзя продать или отдать в аренду, а с травмой покороче его покупают
  только за 40% стоимости, и предложения клубов отзываются. Своего игрока можно вернуть из аренды в любое окно (клубу - компенсация 15% его
  стоимости), а чужого арендованного - отправить обратно досрочно (неустойка 10%).
- **Академия.** Потенциал воспитанника - лотерея: большинство чуть слабее основы, около 10% - таланты, около 2% - звёзды. Вложение в академию
  на 3 сезона вдвое повышает шанс на таланта или звезду, но не усиливает всех подряд; новое вложение можно сделать, только когда закончится
  прошлое. Примерно каждый четвёртый молодой талант не раскрывается: обычно это видно лишь к 21 году, а скаут с чутьём 4-5 звёзд видит сразу.
- **Золотой мяч.** В отчёте тренера о сезоне есть и голосование за Золотой мяч этого сезона, с вашими игроками среди 30 номинантов.
- **Флаги.** У игроков, тренеров и скаутов показан флаг их страны (`assets/flags/`, скачивает `tools/fetch_flags.py`).
- **Имена.** Сгенерированные люди получают имена 36 регионов мира (`game/names.py`).

**Отбор в еврокубки.** Как в жизни, на общий этап сразу попадают не все. Лучшие клубы сильнейших лиг проходят напрямую, чемпионы небольших лиг
играют квалификацию Лиги чемпионов по «пути чемпионов» (1-й, 2-й, 3-й раунды и плей-офф), серебряные призёры лиг среднего уровня - по «пути
представителей лиг». Вылетевший из отбора Лиги чемпионов продолжает в квалификации Лиги Европы или Лиги конференций, вылетевший из отбора
Лиги Европы - в Лиге конференций, а проигравший в отборе Лиги конференций выбывает из еврокубков до следующего сезона. Распределение путёвок -
`EURO_ACCESS` в `game/world.py`.

Базовые квоты стран в еврокубках зависят от рейтинга ассоциаций за пять сезонов. Две страны с лучшим результатом за отдельный сезон получают ещё по одному месту в Лиге чемпионов на следующий сезон. Для этого очки страны делятся на число её клубов-участников, включая выбывших в квалификации. Клубные коэффициенты определяют посев при жеребьёвке общего этапа. При подборе соперников учитываются их ассоциации. В итогах сезона видно, за что клуб получил путёвку и с какого этапа начнёт турнир.

**Таблицы лиг.** В клубном блоке отчёта указано, за что команда получила путёвку. В итоговой таблице у каждого клуба видны турнир и стартовый раунд, в том числе при выходе через кубок или по дополнительной квоте УЕФА. В середине сезона тренер видит прогноз по текущим местам. Окончательные результаты сохраняются вместе с сезоном.

В Англии, Испании, Италии, Германии и Франции доступны несколько дивизионов. В таблицах отмечены прямое повышение, вылет и результаты плей-офф. В Германии и Франции третья команда с конца играет два стыковых матча за сохранение места. Если в игре нет дивизиона ниже, зона вылета не показывается.

## Итоги сезона и турниры

На вкладке **«Обзор»** игрок видит результаты клуба и пятёрку лидеров «Золотого мяча». Тренер видит решение руководства и верхнюю часть таблицы лиги. Строка его команды видна при любом месте. В **«Таблицах»** доступны все места в лиге и матчи кубков. На сайте турниры переключаются кнопками над таблицей. В **«Наградах»** видны первая десятка «Золотого мяча» и подробности голосования. В разделе **«Мир»** собраны победители главных турниров и чемпионы лиг. Чтобы посмотреть остальные турниры, разверните **«Все победители»**.

В карьере игрока **«Статистика»** показывает шесть характеристик в начале и конце сезона. Для вратарей набор характеристик отдельный. За сезоны, сыгранные до обновления, в сохранении нет этих данных. На вкладке **«Сборная»** личная статистика отделена от результатов команды. Например, «4 / 6» означает, что вы вышли на поле в четырёх из шести матчей сборной.

Чтобы посмотреть **плей-офф турниров сборных**, откройте вкладку **«Сборная»** за игрока или **«Мир»** за тренера и разверните нужный турнир. На сайте можно выбрать отдельный раунд или всю сетку. Рядом со счётом указаны дополнительное время и результаты серии пенальти, если они были. Сетки доступны и без участия вашей сборной, начиная с сезонов, сыгранных после обновления.

Рядом с названиями видны эмблемы клубов и соревнований, рядом со странами — флаги. Если эмблемы национального кубка нет, показывается флаг страны. Имена на кириллице в сводках отображаются латиницей на обоих языках. В сохранениях остаётся исходное написание.

Матчи чемпионата распределены между двумя половинами сезона. История матчей сохраняется и после повышения или вылета клуба. Состав участников суперкубков определяется по итогам прошлого сезона, а формат зависит от страны. Например, в Испании, Италии и Турции участвуют четыре клуба, в Колумбии играют два матча, а за Суперкубок УЕФА встречаются победители Лиги чемпионов и Лиги Европы.

В карьере тренера тактику и ротацию можно менять в обоих трансферных окнах. Ротация влияет на усталость игроков, трансферы меняют силу клубов, а зарплаты скаутов зависят от бюджета. При загрузке зимнего сохранения результаты первой половины сезона сохраняются. По окончании аренды футболисты возвращаются в свои клубы до того, как тренер выберет место работы на следующий сезон.

## Сборные

**Сила команды.** Базовый уровень страны сохраняет преемственность между поколениями. Каждый сезон игра сравнивает текущий состав со стартовым по четырём линиям (вратарь, четыре защитника, три полузащитника и три нападающих). На незаполненных позициях используется обычный для страны уровень. Учитываются рост молодых игроков, опыт и возрастной спад. Если после ухода звезды на её место приходит равноценный футболист, сила команды сохраняется.

Вызов вашего футболиста определяется до матчей сборной. Если он усиливает свою линию, сборная получает прибавку до 3,2 OVR на этот сезон. После перехода в тренеры этот эффект исчезает. Максимальный OVR любой сборной равен 88.

**Золотое поколение** длится 5–8 сезонов. Сборная постепенно усиливается, у страны растёт шанс получить новых звёзд, затем прибавка к силе исчезает. Между поколениями проходит как минимум восемь сезонов. Вероятность начала такого периода за сезон зависит от базовой силы страны по внутренней шкале 0–100.

| Базовая сила | Шанс за сезон |
|---|---:|
| Ниже 35 | 0% |
| От 35 до 50, не включая 50 | 0,05% |
| От 50 до 65, не включая 65 | 0,4% |
| От 65 | 1,5% |

**Рейтинг ФИФА** в игре рассчитывается по упрощённой модели. Победа над фаворитом приносит больше очков, чем победа над аутсайдером. Матчи чемпионата мира весомее товарищеских, а победа по пенальти приносит меньше очков, чем победа в основное или дополнительное время. Рейтинг влияет на посев при жеребьёвке. Очки рейтинга не прибавляются к OVR.

В итогах сезона на сайте раскройте **«Рейтинг ФИФА · топ-10 и ваша сборная»**. В настольной версии таблица доступна через **«Все победители»**. В ней видны место, OVR, очки, изменение за сезон и отметка о золотом поколении. В старых карьерах таблица появится после следующего сезона.

**Плей-офф.** После группового этапа путь до финала фиксируется. Первые и вторые команды одной группы разводятся по разным половинам сетки. Лучшие третьи команды на турнирах из 24 и 48 сборных могут повторно встретиться с соперниками по группе только начиная с полуфинала.

**Составы сборных.** Каждый сезон все 211 сборных получают заявки по 26 игроков (3 вратаря, 8 защитников, 8 полузащитников и 7 нападающих). Если в базе не хватает футболистов, игра создаёт их с учётом силы страны и подбирает клубы. Эти игроки остаются в карьере, развиваются и могут переходить в другие клубы.

В финальных турнирах голы и передачи распределяются между участниками каждого матча. Учитываются замены и дополнительное время. Удары в послематчевой серии пенальти в статистику голов не входят. В группах и плей-офф главных чемпионатов разница в силе сборных сильнее влияет на ожидаемый счёт. Когда обе сборные имеют силу выше 75 по внутренней шкале, влияние разрыва плавно снижается. При силе обеих от 85 в расчёт идёт 40% разрыва. Правило не меняет рейтинг ФИФА, отборочные матчи и Лигу наций.

В отчёте разверните турнир в разделе плей-офф сборных. На сайте под сеткой есть пункт **«Награды турнира»**. В настольной версии таблица находится над сеткой. В ней показаны матчи, голы, передачи, сухие матчи и средняя оценка лауреатов.

## Награды

Индивидуальные призы ЧМ дают дополнительные очки к оценке сезона перед голосованием за «Золотой мяч». Лучший игрок получает 6, бомбардир 4, вратарь 3, лучший игрок до 21 года включительно 1, каждый участник символической сборной 2. Максимум за все призы сборных за сезон составляет 8 очков. Для ЧЕ применяется множитель 0,75, для Кубка Америки 0,7, Кубка Африки 0,45, Кубка Азии 0,4, Золотого кубка 0,35, Лиги наций УЕФА 0,25 и Кубка ОФК 0,15. Гарантированных мест в списке номинантов нет.

**Золотой мяч.** В обеих карьерах оценка сезона определяет 30 номинантов. Ваш футболист участвует, если выполнил условия по возрасту и игровому времени. В оценку входят личная игра, вклад в решающих матчах, результаты клуба и сборной, связки трофеев и рейтинг игрока. Для зачёта результата команды нужно сыграть хотя бы в четверти её матчей на турнире. Для победителей чемпионата мира действует отдельная шкала.

Отбор проходят все известные футболисты действующих клубов, включая молодых игроков и футболистов вне списка звёзд. Порог рейтинга для участия в отборе отсутствует. Для каждой позиции сравнение идёт по всей этой группе. Затем 100 журналистов голосуют за 30 лучших кандидатов. Представителям победителей и финалистов места в списке не гарантированы.

Если у финалиста континентального клубного турнира или чемпиона одной из пяти ведущих европейских лиг отсутствуют известные игроки какой-либо линии (вратари, защита, полузащита, атака), игра создаёт по одному футболисту на каждую такую линию. Они остаются в карьере и могут переходить в другие клубы. Состав клуба под управлением пользователя игра таким способом не пополняет.

**Игра на позиции.** Голы, передачи и сухие матчи сравниваются с показателями других игроков того же амплуа. Дополнительные действия моделируются за весь зачётный период по позиции, уровню соперников, характеристикам и форме игрока. Они включают матчи клуба и финальные турниры сборных. Учитывается и средняя оценка за клуб. В отчёте игрока свои показатели доступны даже за пределами топ-30.

| Позиция | Доля дополнительных показателей до пересчёта в баллы | Что особенно важно |
|---|---:|---|
| ST / CF | 20% / 27% | Удары в створ, реализация, создание моментов |
| LW / RW | 28% | Обводки, создание моментов, удары в створ |
| CAM | 40% | Создание моментов, точность передач, обводки |
| LM / RM | 46% | Создание моментов, обводки, отборы |
| CM | 68% | Точность передач, создание моментов, сохранение мяча, отборы и перехваты |
| CDM | 80% | Отборы, перехваты и точность передач |
| LB / RB | 65% | Отборы, создание моментов, перехваты |
| CB | 75% | Верховые дуэли, перехваты, отборы |
| GK | 75% | Процент отражённых ударов, точность передач |

При сравнении результативности пары LW/RW, LM/RM и LB/RB используют общую медиану внутри каждой пары. У ST, CF, LW и RW треть оценки результативности зависит от нормы своей роли, две трети — от общей нормы ST. Технические показатели по-прежнему зависят от амплуа.

После объединения показателей игра учитывает число клубных матчей и силу лиги. Сохраняются множители для позиции. Вратари получают 60% рассчитанных очков за личную игру, центральные защитники — 65%, крайние защитники и опорники — 70%, центральные полузащитники — 80%, крайние и атакующие полузащитники — 95%, нападающие и вингеры — 100%.

**Голосование.** В жюри входит по одному представителю 100 лучших стран по игровому рейтингу ФИФА на конец сезона. Каждый выбирает десятку из 30 кандидатов. За места с первого по десятое начисляется 15, 12, 10, 8, 7, 5, 4, 3, 2 и 1 очко. Побеждает игрок с наибольшей суммой очков жюри. При равенстве сравниваются первые места, вторые и так далее до десятого. При полном совпадении сохраняется порядок номинации.

Из 100 журналистов 35 одинаково взвешивают основные критерии, 20 особенно ценят личные показатели, 15 — трофеи, 10 — сборные, 10 — клубы, 5 — решающие матчи и 5 — тактический вклад. Индивидуальные веса отличаются от базовых в пределах 4%. Часть жюри отдаёт небольшое предпочтение соотечественникам (до 2%) и игрокам своего чемпионата (до 1%). Вклад в финале ЧМ может добавить до 3% к оценке журналиста, в финале ЛЧ — до 2%. Пока страна остаётся в сотне, её представитель сохраняет предпочтения.

В сводке можно раскрыть оценку сезона первой десятки, результаты всех 30 номинантов и бюллетени по странам. Голоса сохраняются вместе с карьерой. Результаты прошлых сезонов из старых сохранений не пересчитываются.

**Победа на чемпионате мира даёт до 32 очков.** Для каждого чемпиона в первой десятке можно раскрыть расчёт. Учитываются только матчи финального турнира от группового этапа до финала, включая дополнительное время.

- **Победа — до 8 очков.** При участии в половине всех минут сборной начисляются все 8 очков. При меньшей доле сумма снижается пропорционально.
- **Игровое время — до 5 очков.** Пороги 10%, 40%, 60%, 75% и 90% минут дают соответственно 1, 2, 3, 4 и 5 очков.
- **Личный вклад — до 19 очков.** Голы и передачи сравниваются с нормой для позиции за весь турнир. Для полузащитников и защитников также учитываются матчи без пропущенных голов и пропущенные мячи при участии от 60 минут. Вратари оцениваются по защитным показателям. Итоговый коэффициент от 0 до 1 возводится в квадрат и умножается на 19. Половина максимального вклада даёт 4,8 очка.

**Вклад в остальные трофеи.** В Лиге чемпионов УЕФА победитель получает до 22 очков, финалист — 6, полуфиналист — 3, четвертьфиналист — 2. Для каждой победы учитывается статистика именно в этом турнире.

- Для зачёта нужно сыграть хотя бы в четверти матчей. При участии в 75% и более доступен весь максимум. Если игрок провёл половину матчей, ему доступно две трети максимума. На чемпионате Европы и Кубке Америки после проверки числа матчей учитывается доля минут.
- 75% доступных очков даёт сама победа. Ещё до 25% приносит результативность относительно нормы позиции. Учитываются голы и передачи с весами 1 и 0,7. У крайних защитников 35% оценки результативности зависят от сухих матчей, у центральных — 60%, у вратарей — 100%.
- Если в турнире есть подробные матчи с четвертьфинала, на статистику всего турнира приходится 15%, на минуты в этих раундах — 5%, на результативность в них — ещё 5%. Пропущенные матчи команды также входят в расчёт.

В расшифровке показаны матчи, статистика и полученные очки из доступного турнирного максимума. Отдельная оценка решающих матчей за сезон может принести до 14 очков. Каждая единица рейтинга выше или ниже 80 добавляет или вычитает 0,15 очка.

Из всех сочетаний клубных и международных трофеев за один сезон засчитывается только самый выгодный бонус с учётом участия игрока.

| Достижение | Максимум очков |
|---|---:|
| Победа в высшей лиге и основном кубке страны | +1 |
| Победа в высшей лиге и Лиге чемпионов УЕФА | +3 |
| Требл (высшая лига, основной кубок страны и Лига чемпионов УЕФА) | +5 |
| Требл и ещё один трофей (Суперкубок УЕФА, суперкубок страны или кубок лиги) | +6 |
| Чемпионат мира и Лига чемпионов | +5 |
| Чемпионат мира, высшая лига и Лига чемпионов | +7 |
| Чемпионат мира и требл | +10 |
| Чемпионат Европы и Лига чемпионов | +3 |
| Чемпионат Европы и требл | +6 |
| Копа Америка и Лига чемпионов | +2 |
| Копа Америка и требл | +5 |

Размер бонуса определяет самый низкий коэффициент вклада среди трофеев связки. Для ЧМ в связке учитывается доля минут с максимумом при 75%. При участии менее чем в 25% любого турнира связка не учитывается. Например, при вкладе 80% в чемпионате и 90% в Лиге чемпионов игрок получит 2,4 дополнительных очка из 3.

**Лучший тренер мира.** В тренерской карьере клубным тренерам начисляются очки за результаты в турнирах, место в лиге относительно ожиданий и тренерское мастерство. В число претендентов попадают тренеры победителей континентальных клубных турниров, а также тренеры сборных, выигравших чемпионат мира или своего континента. Для каждого из первой пятёрки доступна разбивка очков. Сам игрок в тренерской карьере руководит клубом.

Среди других индивидуальных наград есть символическая сборная мира и приз лучшему молодому игроку.
Символическая сборная лиги, игрок сезона и Золотая бутса зависят от средней оценки за сезон и голов в лиге.

## Что внутри
- `main.py`, `game/`: приложение (`world.py` лиги, кубки, континентальные турниры, сборные; `career.py` карьера; `stats.py` голы и оценки;
  `stars.py` звёзды мира; `player.py` рост и спад; `coach.py`, `squad.py`, `transfers.py` тренерская карьера, состав и трансферы;
  `names.py` имена сгенерированных людей; `ui/` экраны для компьютера; `web/` экраны сайта).
- `data/football.db`, `assets/logos/`, `assets/flags/`: база клубов, эмблемы и флаги стран (1214 клубов, 83 лиги, 211 стран; рейтинги команд из EA FC 27, у небольших лиг УЕФА ручная оценка по коэффициенту УЕФА).
- `database/`, `tools/`, `data/`, `docs/DATA_SOURCES.md`: сборка базы, импорт FC 27, Elo, рейтингов EA FC, докачка эмблем.
- `tests/`: `test_season_rules.py` (награды, правила турниров, аренды и сохранения), `balance.py` (массовый прогон карьер), `test_ui_flow.py` (десктопный интерфейс без экрана), `test_web_flow.py` (веб-интерфейс без браузера),
  `test_diary_desktop.py` (дневник сезона в версии для компьютера, нейросеть заменена заглушкой), тесты импортёров.

## Честно об ограничениях
- **Клубы есть у 78 стран**: все 55 стран УЕФА, 10 стран КОНМЕБОЛ (Аргентина, Бразилия, Колумбия, Чили, Перу, Эквадор, Уругвай, Парагвай, Боливия,
  Венесуэла), Мексика, MLS (США и 3 клуба Канады), Япония, Саудовская Аравия, Южная Корея, Китай, ОАЭ, Катар, Таиланд, Индия и Австралия (с 2 клубами Новой Зеландии).
  Своя лига есть у 75 стран: клубы Канады, Новой Зеландии и Лихтенштейна играют в лигах соседей, а несколько клубов Уэльса и Андорры
  (Кардифф, Суонси, Рексем, Ньюпорт, «Андорра») - в английских и испанской лигах. Для остальных 133 стран академия берётся из запасной страны
  (`data/academy_fallback.csv`).
- **Многие клубы оценены вручную**: в EA FC 27 есть только часть из них. Из Колумбии, Чили, Перу, Эквадора, Уругвая, Парагвая, Боливии и Венесуэлы в FC 27
  только по 4-7 клубов, поэтому к ним добавлены известные клубы с ручной оценкой; лиги там короче настоящих (8-12 клубов), но за счёт лишних кругов
  число матчей близко к реальному (32-44). В Бразилии 6 клубов из 20 добавлены вручную. 24 небольшие лиги УЕФА (Албания, Армения, Прибалтика, Ирландия,
  Уэльс и другие) целиком оценены вручную по коэффициенту УЕФА, а в Венгрии, на Кипре, в Азербайджане и Финляндии из FC 27 только по 1-2 клуба.
  Составы этих лиг на сезон 2027 могли отличаться.
- **Мексика, Япония, ОАЭ, Катар и Таиланд** (добавлены в октябре 2026): составы на 2026/27 из английской Википедии (для Катара страницы 2026/27 ещё нет:
  состав выведен из 2025/26 с учётом вылета и повышения). Из EA FC 27 есть только Аль-Айн (71) и Бурирам (68), остальные клубы оценены вручную
  по лигам, которые уже есть в игре (`tools/asia_mexico_leagues.py`). Кубок Мексики в игре называется Copa MX, хотя настоящий Copa MX не проводится с 2020 года.
- **Нет клубов Африки** и многих других стран (Центральная Америка, Иран, Египет и другие). Кубок чемпионов КОНКАКАФ разыгрывают только клубы
  Мексики и MLS. Лига чемпионов АФК 2, клубные турниры Африки и Океании и клубный чемпионат мира есть в справочнике турниров, но в игре не разыгрываются.
- **Эмблем нет у 8 клубов**: резервные и молодёжные команды (Real Sociedad B, VfB Stuttgart II и др.), United Tigers, Juvenes/Dogana и Khor Fakkan. Вместо них рисуется круг с инициалами.
  Докачать: `python tools/fetch_logos.py data/football.db`.
- **Реальные составы есть у клубов пяти ведущих лиг** (Англия, Испания, Италия, Германия, Франция) и звёзды у других клубов:
  1911 реальных игроков в 130 клубах (`data/real_players.csv`; составы пяти лиг перечислены в `tools/real_squads.py`). Данные - до лета 2026 года,
  поэтому переходы этого лета могут не совпадать. У клубов, поднявшихся в 2026 году из второго дивизиона, реальных игроков меньше.
  Остальная часть состава генерируется, когда тренер возглавляет клуб; с годами реальные игроки стареют, переходят и уходят, приходят новые.
- **Проверка**: веб-версию перед каждой публикацией автоматически проверяет `tests/test_web_flow.py` (полная карьера игрока и тренера, русский и английский);
  кроме того, она проверена вручную в браузере на ширине телефона и компьютера. Перед публикацией проверяется и синтаксис JavaScript.
  Работа без интернета проверена в Microsoft Edge (первый заход с интернетом, затем сеть отключена и игра открыта заново) и подтверждена на настоящем телефоне: без интернета игра открывается.
  У десктопного приложения (.exe) есть только автоматический тест без экрана (`tests/test_ui_flow.py`): если что-то выглядит криво или падает, пришлите скриншот или текст ошибки.
- Матчи не симулируются по минутам: результаты сезона считаются вероятностной моделью.

## Лицензия
© 2026 yukkennn. Код, интерфейс и игровая логика распространяются по лицензии
**Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**, полный текст в файле [LICENSE](LICENSE),
кратко: https://creativecommons.org/licenses/by-nc/4.0/deed.ru

- **Можно** копировать, распространять и изменять проект, в том числе делать свою версию.
- **Обязательно** указывать автора (yukkennn), давать ссылку на этот репозиторий и лицензию и отмечать, что вы изменили.
- **Нельзя** использовать проект в коммерческих целях: продавать, брать плату за доступ, зарабатывать на рекламе.

**Чужие данные под эту лицензию не попадают.** Рейтинги клубов и игроков (EA SPORTS FC), эмблемы клубов и соревнований, названия
клубов, турниров и имена реальных футболистов принадлежат их правообладателям и используются в некоммерческой фанатской игре.
Флаги стран взяты из flag-icons (лицензия MIT, https://github.com/lipis/flag-icons).
Подробнее об источниках: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).
