# Changelog

The newest version is on top. A section becomes the description of its GitHub release.
Versions before 2.3.0 are described on the [releases page](https://github.com/storm98320/marginel/releases).

## 2.4.2 — 2027-01-02

- The installer and the installed app are about 7% smaller: unused parts of Qt, NumPy and lxml are left out.
- Releases are built and published by GitHub Actions, with a `SHA256SUMS.txt` file next to the installer.

**На русском**

- Установщик и сама программа стали примерно на 7% меньше: убраны неиспользуемые части Qt, NumPy и lxml.
- Релизы собирает и публикует GitHub Actions, рядом с установщиком лежит файл `SHA256SUMS.txt`.

## 2.4.1 — 2027-01-02

- **The shadow of menus, lists and tooltips** no longer appears in screen recordings. The windows themselves were already hidden.
- **A link in a model's answer** can no longer start the code check: only the app's own buttons can.
- An answer with a broken emoji no longer prevents saving history and Anki cards.
- Auto screenshot no longer clears a heard question that is waiting for Enter.
- The teleprompter panel no longer opens by itself when the mouse is elsewhere. Holding Esc closes only the panel.
- Double-clicking **Fix** sends one question.
- **New conversation** stops running code.
- Long sessions with auto screenshots use less memory.

**На русском**

- **Тень меню, списков и подсказок** больше не попадает в запись экрана. Сами окна были скрыты и раньше.
- **Ссылка в ответе модели** больше не может запустить проверку кода: это делают только кнопки программы.
- Ответ с повреждённым эмодзи не мешает сохранить историю и карточки Anki.
- Авто-снимок не стирает услышанный вопрос, который ждёт Enter.
- Панель суфлёра не раскрывается сама, если мыши над ней нет. Удержание Esc закрывает только панель.
- Двойной щелчок по «Починить» отправляет один вопрос.
- «Новый разговор» останавливает запущенный код.
- Длинные сессии с авто-снимками занимают меньше памяти.

## 2.4.0 — 2027-01-02

- **Code check** for Python and JavaScript in an answer: the output or the error appears under the code, **Fix** sends the error to the model. The limit is 5 seconds.
- **Auto screenshot**: a new slide or question on the screen goes to the model by itself. Off by default.
- **Pinned answers**: up to two answers stay at the top of the window.
- **Cards for Anki**: export a session to a .csv file.

**На русском**

- **Проверка кода** на Python и JavaScript: вывод или ошибка видны под кодом, «Починить» отправляет ошибку модели. Предел 5 секунд.
- **Авто-снимок**: новый слайд или вопрос на экране сам уходит модели. По умолчанию выключен.
- **Закреп ответа**: до двух ответов остаются вверху окна.
- **Карточки для Anki**: экспорт сессии в файл .csv.

## 2.3.0 — 2027-01-02

- **Questions without leaving the teleprompter**: a panel with a question field slides out of the strip (Ctrl+Alt+A).
- **Buttons in the teleprompter** for audio, voice control, a screenshot, pause, following your voice and the normal window.

**На русском**

- **Вопросы прямо из суфлёра**: из полоски выезжает панель с полем вопроса (Ctrl+Alt+A).
- **Кнопки в суфлёре**: звук, голосовое управление, снимок экрана, пауза, прокрутка за голосом и обычное окно.
