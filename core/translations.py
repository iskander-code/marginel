"""Переводы интерфейса. Ключ — русский текст из кода. Полноту проверяет tests/test_core.py."""

ENGLISH: dict[str, str] = {
    "Кратко":
        "Short",
    "Обычно":
        "Normal",
    "Подробно":
        "Detailed",
    "Минимум: быстрее всего":
        "Minimal: fastest",
    "Средне: точнее, но дольше":
        "Medium: more accurate but slower",
    "Как задано у модели":
        "Model default",
    "Показать или скрыть":
        "Show or hide",
    "Вопрос по экрану":
        "Ask about the screen",
    "Добавить снимок":
        "Add a screenshot",
    "Разобрать буфер":
        "Explain copied text",
    "Напечатать вопрос":
        "Type a question",
    "Слушать звук":
        "Listen to audio",
    "Клики сквозь окно":
        "Click-through",
    "Предыдущий ответ":
        "Previous answer",
    "Следующий ответ":
        "Next answer",
    "Листать вверх":
        "Scroll up",
    "Листать вниз":
        "Scroll down",
    "Скопировать код":
        "Copy code",
    "Менее прозрачно":
        "Less transparent",
    "Более прозрачно":
        "More transparent",
    "Окно влево":
        "Move window left",
    "Окно вправо":
        "Move window right",
    "Окно вверх":
        "Move window up",
    "Окно вниз":
        "Move window down",
    "Стереть и скрыть":
        "Clear and hide",
    "Определять автоматически":
        "Detect automatically",
    "Услышано":
        "Heard",
    "Экран":
        "Screen",
    "Буфер":
        "Clipboard",
    "Вопрос":
        "Question",
    "Собеседник":
        "Speaker",
    "Я":
        "Me",
    "Windows не дала сделать снимок экрана":
        "Windows did not allow a screenshot",
    "Открыть {0}":
        "Open {0}",
    "Показать / Скрыть":
        "Show / Hide",
    "Выход":
        "Quit",
    "Windows не скрыла окно от записи экрана: его могут видеть другие. Нужна Windows 10 версии 2004 или новее.":
        "Windows did not hide the window from screen recording, so others may see it. Windows 10 version 2004 or newer is required.",
    "Запись сессии: {0}. ":
        "Session file: {0}. ",
    "{0}Готовлю итог…":
        "{0}Preparing the summary…",
    "Проверяю подключение…":
        "Checking the connection…",
    "Не выбрана модель речи":
        "No speech model selected",
    "Не добавлен ключ":
        "No API key",
    "снимок":
        "screenshot",
    "снимка":
        "screenshots",
    "снимков":
        "screenshots",
    "{0} уже запущен. Ищите значок в трее, рядом с часами.":
        "{0} is already running. Look for its icon in the tray, next to the clock.",
    "Маскировка":
        "Low-profile mode",
    "Завершить сессию":
        "End session",
    "Язык сменится после перезапуска программы.":
        "The language will change after you restart the app.",
    "Готов":
        "Ready",
    "ключ не добавлен":
        "no API key",
    "не указан Base URL":
        "no Base URL",
    "Не установлен faster-whisper":
        "faster-whisper is not installed",
    "Прозрачность {0}%":
        "Transparency {0}%",
    "Клики проходят сквозь окно. Вернуть: {0}":
        "Clicks pass through the window. To undo: {0}",
    "{0} с":
        "{0} s",
    " {0} из {1}":
        " {0} of {1}",
    "Код{0} скопирован":
        "Code{0} copied",
    "буфер":
        "clipboard",
    "файл":
        "file",
    "файла":
        "files",
    "файлов":
        "files",
    "В буфере обмена нет текста":
        "There is no text on the clipboard",
    "Снимок экрана":
        "Screenshot",
    "Снимков: {0}. Добавьте ещё или задайте вопрос":
        "Screenshots: {0}. Add another or ask a question",
    "{0}. Откройте «Настройка» → «Модель».":
        "{0}. Open Settings → Model.",
    "Новый ответ: {0}":
        "New answer: {0}",
    "{0}  ·  Enter — ответить":
        "{0}  ·  Enter to answer",
    "Внутренняя ошибка: {0}. Подробности в app.log.":
        "Internal error: {0}. See app.log for details.",
    "Не удалось сохранить файл сессии: {0}":
        "Could not save the session file: {0}",
    "Запись сессии: {0}":
        "Session file: {0}",
    "Не удалось дописать итог: {0}":
        "Could not add the summary: {0}",
    "{0}Итог добавлен.":
        "{0}Summary added.",
    "{0}Итог не получен: {1}":
        "{0}No summary: {1}",
    "{0} подключён, выберите модель":
        "{0} is connected, choose a model",
    "Ответ скопирован":
        "Answer copied",
    "Скриншот не получен: {0}":
        "Screenshot failed: {0}",
    "{0}: нет в списке провайдера":
        "{0}: not in the provider's list",
    "есть резерв":
        "fallback ready",
    "подключено":
        "connected",
    "Выбранное устройство не найдено, слушаю основное":
        "The selected device was not found, listening to the default one",
    "Распознавание на компьютере недоступно: нет faster-whisper. Выберите облачное распознавание.":
        "On-device recognition is unavailable: faster-whisper is missing. Choose cloud recognition.",
    "Захват звука остановлен: {0}":
        "Audio capture stopped: {0}",
    "микрофон":
        "microphone",
    "устройство вывода WASAPI":
        "WASAPI output device",
    "не найдено {0}.":
        "{0} not found.",
    " Проверьте доступ к микрофону в параметрах Windows.":
        " Check microphone access in Windows settings.",
    "Загружаю локальную модель…":
        "Loading the local model…",
    "Распознаю…":
        "Transcribing…",
    "Звук пропал, жду устройство…":
        "Audio is gone, waiting for a device…",
    "Устройство звука сменилось, переключаюсь…":
        "The audio device changed, switching…",
    "Распознавание речи: {0}":
        "Speech recognition: {0}",
    "config.json сейчас занят другой программой ({0}). Взяты настройки по умолчанию, и сохраняться они не будут, чтобы не стереть ваши ключи. Перезапустите приложение.":
        "config.json is in use by another program ({0}). Default settings are loaded and will not be saved, so your keys stay safe. Restart the app.",
    "config.json не прочитан ({0}). Взяты настройки по умолчанию, {1}.":
        "config.json could not be read ({0}). Default settings are loaded, {1}.",
    "старый файл сохранён как {0}":
        "the old file is kept as {0}",
    "{0}: не указан Base URL":
        "{0}: no Base URL",
    "{0}: ключ не добавлен":
        "{0}: no API key",
    "{0}: не выбрана модель":
        "{0}: no model selected",
    "новые настройки сохраняться не будут, чтобы не стереть старый файл":
        "new settings will not be saved, so the old file stays intact",
    "Не удалось сохранить config.json: {0}":
        "Could not save config.json: {0}",
    "ожидался объект JSON":
        "a JSON object was expected",
    "Только расшифровка":
        "Transcript only",
    "# Сессия {0}":
        "# Session {0}",
    "Модель: {0}":
        "Model: {0}",
    "Не удалось сохранить историю: {0}":
        "Could not save the history: {0}",
    "Итог":
        "Summary",
    "Расшифровка":
        "Transcript",
    "нужны модификатор и клавиша":
        "a modifier and a key are needed",
    "{0}: занята другой программой":
        "{0}: used by another program",
    "неизвестная клавиша «{0}»":
        "unknown key “{0}”",
    "Не работают горячие клавиши:\n\n- ":
        "These hotkeys do not work:\n\n- ",
    "PDF защищён паролем":
        "the PDF is password-protected",
    "скан":
        "scan",
    "файл не найден":
        "file not found",
    "файл занят или к нему нет доступа":
        "the file is in use or access is denied",
    "файл повреждён или не читается":
        "the file is damaged or unreadable",
    "для PDF установите pypdf":
        "install pypdf to read PDF files",
    "скан, первые {0} страниц":
        "scan, first {0} pages",
    "часть страниц не прочитана":
        "some pages could not be read",
    "файл повреждён или защищён паролем":
        "the file is damaged or password-protected",
    "подходят только PDF, DOCX, TXT и MD":
        "only PDF, DOCX, TXT and MD are supported",
    "файл больше {0} МБ":
        "the file is larger than {0} MB",
    "в файле нет текста":
        "the file has no text",
    "документ слишком большой":
        "the document is too large",
    "Непредвиденная ошибка: {0}: {1}":
        "Unexpected error: {0}: {1}",
    "Сервер не ответил вовремя (таймаут). Повторите запрос.":
        "The server did not respond in time. Try again.",
    "Нет соединения. Проверьте интернет и Base URL. Для Ollama: запущен ли сервер?":
        "No connection. Check the internet and the Base URL. For Ollama: is the server running?",
    "Ошибка сети: {0}.":
        "Network error: {0}.",
    "Неверный Base URL. Он должен начинаться с http:// или https://.":
        "Invalid Base URL. It must start with http:// or https://.",
    "В API-ключе есть недопустимые символы. Скопируйте его заново.":
        "The API key contains invalid characters. Copy it again.",
    " Повторите через {0:.0f} с.":
        " Try again in {0:.0f} s.",
    " Подождите и повторите.":
        " Wait a moment and try again.",
    "Слишком много запросов или исчерпана квота (429).":
        "Too many requests or the quota is used up (429).",
    "Ключ не принят ({0}). Проверьте API Key в настройках.":
        "The key was not accepted ({0}). Check the API Key in Settings.",
    "Неожиданный формат списка моделей.":
        "Unexpected model list format.",
    "Не выбрана модель распознавания (Настройки → Звук).":
        "No speech recognition model selected (Settings → Audio).",
    "Недостаточно средств на счёте провайдера (402).":
        "Not enough credit on the provider account (402).",
    "Сервер вернул не JSON. Проверьте Base URL.":
        "The server returned something other than JSON. Check the Base URL.",
    "Неожиданный ответ сервиса распознавания.":
        "Unexpected response from the recognition service.",
    "Не выбрана модель. Откройте настройки и укажите Model ID.":
        "No model selected. Open Settings and enter a Model ID.",
    "Модель или адрес не найдены (404). Возможно, модель сняли с поддержки: нажмите «Загрузить модели» в настройках и выберите другую.":
        "Model or address not found (404). The model may have been retired: click “Load models” in Settings and choose another.",
    "у основной модели пауза после сбоя":
        "the main model is paused after a failure",
    "Запрос слишком большой для этой модели (413).":
        "The request is too large for this model (413).",
    "Не ответила ни одна модель.\n\n":
        "None of the models answered.\n\n",
    "Ошибка провайдера: {0}":
        "Provider error: {0}",
    "нет начала ответа":
        "no answer started",
    "Сбой на стороне провайдера ({0}). Повторите позже.":
        "Failure on the provider's side ({0}). Try again later.",
    "Запрос отклонён ({0}). Возможно, модель не поддерживает такой ввод.":
        "Request rejected ({0}). The model may not support this input.",
    "Модель вернула пустой ответ. Попробуйте ещё раз.":
        "The model returned an empty answer. Try again.",
    "модель не выбрана":
        "no model selected",
    "в Windows не установлено распознавание текста":
        "text recognition is not installed in Windows",
    "скан распознаётся слишком долго":
        "the scan takes too long to read",
    "не удалось распознать скан":
        "the scan could not be read",
    "для сканов выполните pip install -r requirements.txt":
        "to read scans, run pip install -r requirements.txt",
    "Главная":
        "Home",
    "Настройка":
        "Settings",
    "История":
        "History",
    "Помощь":
        "Help",
    "Скрыть. Программа останется в трее":
        "Hide. The app stays in the tray",
    "Клики сквозь окно. Вернуть можно только горячей клавишей":
        "Click through the window. Only a hotkey turns this off",
    "Прозрачность. Ещё можно Ctrl + колесо мыши":
        "Transparency. Ctrl + mouse wheel works too",
    "Скрыть":
        "Hide",
    "Начать разговор заново":
        "Start the conversation over",
    "Думаю…":
        "Thinking…",
    "Прозрачность":
        "Transparency",
    "Спросить…":
        "Ask…",
    "Слушаю системный звук":
        "Listening to system audio",
    "Слушать системный звук":
        "Listen to system audio",
    "Убрать {0}":
        "Remove {0}",
    "Нажмите сочетание… Esc — отмена":
        "Press a shortcut… Esc to cancel",
    "Убрать":
        "Remove",
    "Изменения сохраняются сразу.":
        "Changes are saved right away.",
    "Модель":
        "Model",
    "Подходит любой сервис с OpenAI-совместимым API.":
        "Any service with an OpenAI-compatible API works.",
    "Загрузить модели":
        "Load models",
    "Провайдер":
        "Provider",
    "Размышление":
        "Reasoning",
    "Резервные модели":
        "Fallback models",
    "Если основная модель упёрлась в лимит или молчит, вопрос уйдёт резервной. Надёжнее взять её у другого провайдера: тогда сбой одного сервиса не страшен.":
        "If the main model hits a limit or does not answer, the question goes to a fallback. A different provider is safer: then one service going down does not stop you.",
    "Ждать ответа":
        "Wait for an answer",
    "Сессия":
        "Session",
    "Сохранять историю на этом компьютере":
        "Keep history on this computer",
    "После сессии сохранять запись в файл .md":
        "Save an .md file after each session",
    "Добавлять итог (ещё один запрос к модели)":
        "Add a summary (one more request to the model)",
    "Выбрать":
        "Choose",
    "Замечать скопированный текст во время сессии":
        "Notice copied text during a session",
    "Тот, на котором курсор":
        "The one with the cursor",
    "Папка для файлов":
        "Folder for files",
    "Буфер обмена":
        "Clipboard",
    "Снимать монитор":
        "Monitor to capture",
    "Чёткость снимка":
        "Screenshot quality",
    "Окно":
        "Window",
    "Маскировка: мелкий приглушённый текст без рамок":
        "Low-profile mode: small dim text without borders",
    "Скрывать окна {0} от записи экрана":
        "Hide {0} windows from screen recording",
    "Размер шрифта":
        "Font size",
    "Звук":
        "Audio",
    "Автоответ приходит только на звук компьютера. Ваши фразы с микрофона дают контекст. С микрофоном используйте наушники, иначе он услышит и собеседника.":
        "Automatic answers react only to computer audio. What you say into the microphone gives context. Use headphones with the microphone, or it will hear the other person too.",
    "Основное устройство Windows":
        "Default Windows device",
    "Облачное":
        "Cloud",
    "Пусто — ключ провайдера с тем же адресом":
        "Empty: use the key of the provider with the same address",
    "Начинать слушать вместе с сессией":
        "Start listening with the session",
    "Отвечать автоматически после каждой фразы":
        "Answer automatically after each phrase",
    "Источник":
        "Source",
    "Устройство":
        "Device",
    "Распознавание":
        "Recognition",
    "Модель речи":
        "Speech model",
    "Локальная модель":
        "Local model",
    "Порог громкости":
        "Volume threshold",
    "Фраз в контексте":
        "Phrases in context",
    "Горячие клавиши":
        "Hotkeys",
    "Нажмите на сочетание, чтобы заменить его.":
        "Click a shortcut to change it.",
    "Загружаю список…":
        "Loading the list…",
    "Моделей: {0}. Выберите из списка или впишите ID.":
        "Models: {0}. Choose from the list or type an ID.",
    "Не использовать":
        "Do not use",
    "Получить ключ":
        "Get a key",
    "Резерв {0}":
        "Fallback {0}",
    "Монитор {0} ({1}×{2})":
        "Monitor {0} ({1}×{2})",
    "Прежний монитор (не подключён)":
        "Previous monitor (not connected)",
    "Экономно":
        "Economy",
    "Мелкий текст":
        "Small text",
    "{0}, до {1} точек":
        "{0}, up to {1} px",
    "Своё, до {0} точек":
        "Custom, up to {0} px",
    "Звук компьютера":
        "Computer audio",
    "Компьютер и микрофон":
        "Computer and microphone",
    "Микрофон":
        "Microphone",
    "На этом компьютере":
        "On this computer",
    "Не нужен":
        "Not needed",
    "Вставьте ключ":
        "Paste the key",
    "{0} (не подключено)":
        "{0} (not connected)",
    " с":
        " s",
    " (faster-whisper не установлен)":
        " (faster-whisper is not installed)",
    "Это сочетание уже занято: «{0}».":
        "This shortcut is already used: “{0}”.",
    "Работают в любой программе. Меняются в настройке.":
        "They work in any program. You can change them in Settings.",
    "Приёмы":
        "Tips",
    "Проверка невидимости":
        "Invisibility check",
    "Снимок ниже делается так же, как запись экрана. Этого окна на нём быть не должно. Снимок остаётся в памяти и никуда не отправляется.":
        "The picture below is taken the same way as a screen recording. This window should not be in it. The picture stays in memory and is not sent anywhere.",
    "Проверить":
        "Check",
    "{0} включает и выключает режим. Мышь работает с программой под окном, поле ввода прячется, а указатель вверху окна загорается. Выключить режим можно и в меню значка в трее.":
        "{0} turns the mode on and off. The mouse works with the program under the window, the input field hides, and the pointer at the top of the window lights up. You can also turn the mode off in the tray icon menu.",
    "Условие не помещается на экран: {0} добавляет снимок (до трёх), затем {1} снимает последний и отправляет все вместе.\n\nСкопированный текст: {2} отправит его на разбор. До нажатия он никуда не уходит.\n\nБез мыши: {3} — напечатать вопрос, {4} и {5} — прошлые ответы, {6} — скопировать код; повторное нажатие берёт следующий блок.":
        "The task does not fit on the screen: {0} adds a screenshot (up to three), then {1} takes the last one and sends them all together.\n\nCopied text: {2} sends it to be explained. Until you press it, the text goes nowhere.\n\nWithout a mouse: {3} to type a question, {4} and {5} for earlier answers, {6} to copy code; press again for the next block.",
    "Значок в трее и процесс в диспетчере задач остаются видимыми. Перед важным звонком проверьте показ экрана в самой программе: защиту учитывают не все.":
        "The tray icon and the process in Task Manager stay visible. Before an important call, check screen sharing in the program itself: not all of them respect the protection.",
    "Снимок сделать не удалось.":
        "The picture could not be taken.",
    "Windows скрывает окна {0}. На снимке видно то, что под ними.":
        "Windows hides the {0} windows. The picture shows what is under them.",
    "Защита выключена или не сработала: окно видно в записи. Проверьте переключатель в настройке, раздел «Окно».":
        "The protection is off or did not work: the window is visible in recordings. Check the switch in Settings, section “Window”.",
    "Удалить всю историю":
        "Delete all history",
    "Удалить без возврата?":
        "Delete for good?",
    "Экспорт в Markdown":
        "Export to Markdown",
    "Удалить":
        "Delete",
    "Точно удалить?":
        "Really delete?",
    "Экспорт сессии":
        "Export session",
    "Найти в вопросах и ответах":
        "Search questions and answers",
    "Загружаю…":
        "Loading…",
    "Сохранено: {0}":
        "Saved: {0}",
    "Ничего не найдено. Попробуйте другие слова.":
        "Nothing found. Try other words.",
    "Здесь появятся ответы ваших сессий.":
        "Answers from your sessions will appear here.",
    "Не удалось сохранить файл: {0}":
        "Could not save the file: {0}",
    "Не удалось удалить: {0}":
        "Could not delete: {0}",
    "Новая сессия":
        "New session",
    "Свои указания (необязательно). Например: я Python-разработчик, отвечай с примерами кода":
        "Your own instructions (optional). For example: I am a Python developer, answer with code examples",
    "Свои указания":
        "Your own instructions",
    "Язык":
        "Language",
    "Системный промпт":
        "System prompt",
    "Ответ":
        "Answer",
    "Добавить файлы":
        "Add files",
    "Начать сессию":
        "Start session",
    "Завершить":
        "End",
    "Материалы":
        "Materials",
    "Документы ({0})":
        "Documents ({0})",
    "PDF, DOCX, TXT или MD, в том числе сканы. Подходящие фрагменты уйдут модели с вопросом.":
        "PDF, DOCX, TXT or MD, including scans. Matching parts are sent to the model with your question.",
    "Вернуться к сессии":
        "Return to session",
    "Сессия идёт":
        "Session in progress",
    "{0} скрывает и показывает окно.":
        "{0} hides and shows the window.",
    "Окно откроется поверх всех. {0} скроет его в любой момент.":
        "The window opens on top of everything. {0} hides it at any moment.",
    "читаю…":
        "reading…",
    "{0:.1f} тыс. знаков":
        "{0:.1f}k characters",
    "{0} обновляется и сейчас откроется.":
        "{0} is being updated and will open in a moment.",
    "Завершите сессию, чтобы обновить программу.":
        "End the session to update the app.",
    "Проверяю обновления…":
        "Checking for updates…",
    "Версия {0} готова к установке.":
        "Version {0} is ready to install.",
    "У вас последняя версия.":
        "You have the latest version.",
    "Нет связи с GitHub. Проверю позже.":
        "No connection to GitHub. Will check again later.",
    "Не удалось скачать обновление. Проверю позже.":
        "Could not download the update. Will check again later.",
    "Скачиваю версию {0}…":
        "Downloading version {0}…",
    "Обновить":
        "Update",
    "Готова версия {0}. Программа закроется и через несколько секунд откроется снова.":
        "Version {0} is ready. The app will close and open again in a few seconds.",
    "Обновления":
        "Updates",
    "Установлена версия {0}.":
        "Installed version: {0}.",
    "Скачивать новые версии и ставить при запуске":
        "Download new versions and install them at startup",
    "Проверить сейчас":
        "Check now",
    "Скопировать ответ":
        "Copy answer",
    "Ответить ещё раз":
        "Answer again",
    "В конец":
        "To the end",
    "Чем помочь?":
        "How can I help?",
    "Маленькое окно":
        "Small window",
    "Большое окно":
        "Large window",
    "Остановить ответ":
        "Stop answering",
    "Отправить":
        "Send",
    "Копировать":
        "Copy",
    "Размер окна":
        "Window size",
    "Ответ остановлен.":
        "The answer was stopped.",
    "Суфлёр":
        "Teleprompter",
    "Пауза суфлёра":
        "Pause teleprompter",
    "резерв":
        "fallback",
    "Суфлёр: полоска вверху экрана":
        "Teleprompter: a strip at the top of the screen",
    "Отвечать умной моделью":
        "Answer with the smart model",
    "Здесь появится ответ":
        "The answer will appear here",
    "Дальше отвечает {0}":
        "Next answer: {0}",
    "Выйти из суфлёра":
        "Leave the teleprompter",
    "{0} слов/мин":
        "{0} wpm",
    "Продолжить (пробел)":
        "Resume (Space)",
    "Пауза (пробел)":
        "Pause (Space)",
    " точек":
        " px",
    " слов/мин":
        " wpm",
    "Автовыбор модели":
        "Model routing",
    "Быстрая отвечает на текст и услышанное, умная — на снимки экрана. Умную можно включить и вручную, кнопкой со звездой в окне сессии. Если модель упёрлась в лимит или молчит, отвечает резервная из раздела ниже.":
        "The fast model answers text and heard speech, the smart one answers screenshots. You can also turn the smart one on by hand with the star button in the session window. If a model hits its limit or stays silent, a fallback from the section below answers.",
    "Smart Routing: подбирать модель под задачу":
        "Smart Routing: pick the model for the task",
    "Обычная скорость":
        "Default speed",
    "Ширина полоски":
        "Strip width",
    "Высота полоски":
        "Strip height",
    "Быстрая":
        "Fast",
    "Умная":
        "Smart",
    "Основная модель":
        "Main model",
    "Управлять голосом":
        "Voice control",
    "Скажите: «{0}, {1}»":
        "Say: “{0}, {1}”",
    "Управление голосом выключено":
        "Voice control is off",
    "Голос: {0}. Откройте «Настройка» → «Звук».":
        "Voice: {0}. Open Settings → Sound.",
    "Команда: {0}":
        "Command: {0}",
    "Пока не на что отвечать":
        "Nothing to answer yet",
    "Автовыбор модели выключен в настройке":
        "Model routing is off in Settings",
    "Выключить управление голосом":
        "Turn off voice control",
    "Управление голосом":
        "Voice control",
    "Включать вместе с сессией":
        "Turn on with the session",
    "Обращение":
        "Call word",
    "Голосовые команды":
        "Voice commands",
    "Я договорил":
        "Done speaking",
    "Говорите…":
        "Go on…",
    "Сначала скажите команду или вопрос":
        "Say a command or a question first",
    "Поиск в сети":
        "Web search",
    "Ищу в сети…":
        "Searching the web…",
    "Читаю страницу…":
        "Reading the page…",
    "Поиск включён: {0}":
        "Search is on: {0}",
    "Поиск в сети включён":
        "Web search is on",
    "Поиск в сети выключен":
        "Web search is off",
    "слишком много переадресаций":
        "too many redirects",
    "не указан ключ Tavily":
        "no Tavily key",
    "ключ Tavily не принят":
        "the Tavily key was rejected",
    "лимит Tavily исчерпан":
        "the Tavily limit is used up",
    "неверный адрес":
        "invalid address",
    "сайт ответил ошибкой ({0})":
        "the site returned an error ({0})",
    "это не текстовая страница":
        "this is not a text page",
    "на странице нет текста":
        "the page has no text",
    "поисковик не ответил вовремя":
        "the search engine did not answer in time",
    "поисковик недоступен":
        "the search engine is unavailable",
    "нет соединения":
        "no connection",
    "поисковик ответил ошибкой ({0})":
        "the search engine returned an error ({0})",
    "сайт не найден":
        "site not found",
    "это адрес внутри вашей сети":
        "this address is inside your network",
    "сайт не ответил вовремя":
        "the site did not answer in time",
    "нет соединения с сайтом":
        "cannot connect to the site",
    "нет ответа вовремя":
        "no answer in time",
    "внутренняя ошибка":
        "internal error",
    "Страница не прочитана: {0}":
        "Page not read: {0}",
    "Ответ без поиска: {0}":
        "Answered without search: {0}",
    "Начните фразу с обращения и сразу, без паузы, скажите команду или вопрос. Если слово часто звучит в разговоре и мешает, впишите своё. Список команд — в «Помощи». Пока режим включён, фразы с микрофона уходят на распознавание, выбранное в разделе «Звук».":
        "Start with the call word and say a command or a question right after it, without a pause. If the word comes up often in your conversations and gets in the way, enter your own. The commands are listed in Help. While this mode is on, microphone phrases go to the speech recognition chosen in the Audio section.",
    "Перед ответом программа ищет по вашему вопросу и показывает источники. Включается глобусом в окне сессии. Текст вопроса, а при включённом звуке и услышанная фраза, уходит выбранному поисковику.":
        "Before answering, the app searches for your question and shows the sources. Turn it on with the globe in the session window. The text of the question, and the phrase heard if audio is on, goes to the chosen search engine.",
    "Включать в начале сессии":
        "Turn on when a session starts",
    "Читать страницы по ссылкам из вопроса":
        "Read pages linked in the question",
    "Поисковик":
        "Search engine",
    "Результатов":
        "Results",
    "Включите режим клавишами {0} и говорите одной фразой: «{1}, {4}». Любые другие слова станут вопросом. Обращение работает только в начале фразы, одно оно ничего не делает. В суфлёре можно назвать скорость числом. Чтобы не ждать паузы, нажмите {2}: сказанное выполнится сразу, даже без обращения.\n\n{3}.":
        "Turn the mode on with {0} and speak in one phrase: “{1}, {4}”. Any other words become a question. The call word works only at the start of a phrase and does nothing on its own. In the teleprompter you can also say “speed” and a number. To skip the pause, press {2}: your words are carried out at once, even without the call word.\n\n{3}.",
    "Показывать прокруткой":
        "Show as scrolling text",
    "Показывать фразами":
        "Show phrase by phrase",
    "Полоска вверху экрана, под камерой. Чтобы глаза не бегали по строке, выберите узкую колонку или короткие фразы. Скорость меняет колесо мыши над полоской, размер букв зависит от её высоты.":
        "A strip at the top of the screen, under the camera. To keep your eyes still, choose a narrow column or short phrases. The mouse wheel over the strip changes the speed; the letter size depends on the strip height.",
    "Прокрутка":
        "Scrolling",
    "Короткие фразы по 2–4 слова":
        "Short phrases, 2–4 words",
    "Во всю полоску":
        "Full strip",
    "{0}, около 3 слов в строке":
        "{0}, about 3 words per line",
    "Крупные буквы: видно с вытянутой руки":
        "Large letters: readable at arm's length",
    "Показ":
        "Display",
    "Ширина текста":
        "Text width",
    "Отступ сверху":
        "Gap from the top",
    "Экономия ресурсов: для слабого ноутбука и работы от батареи":
        "Save resources: for a slow laptop or battery power",
    "Без анимаций и бликов, суфлёр обновляется реже, снимки экрана легче. Мелкий текст на снимках модель может разобрать хуже.":
        "No animations or highlights, the teleprompter refreshes less often, screenshots are smaller. The model may read small text in screenshots less accurately.",
    "В Google Scholar":
        "In Google Scholar",
    "Все":
        "All",
    "Выбрать автоматически":
        "Choose automatically",
    "Годы":
        "Years",
    "Готовлю материалы: {0} из {1}…":
        "Preparing materials: {0} of {1}…",
    "Готово, фрагментов: {0}. Модель: {1}.":
        "Ready, fragments: {0}. Model: {1}.",
    "Если камера не по центру экрана: минус сдвигает влево, плюс вправо. Полоску можно двигать и клавишами, которыми двигают окно.":
        "If the camera is not in the middle of the screen: minus moves left, plus moves right. The window-moving keys move the strip too.",
    "Искать и по смыслу":
        "Also search by meaning",
    "Ищу статьи…":
        "Looking for papers…",
    "К вопросу добавляются подходящие фрагменты прошлых записей, они уходят модели. При поиске по смыслу все записи из папки уходят и провайдеру эмбеддингов.":
        "Matching fragments of past records are added to the question and go to the model. With search by meaning, all records in the folder also go to the embeddings provider.",
    "Как у основной модели":
        "Same as the main model",
    "Каталог":
        "Catalogue",
    "Материалы небольшие и уходят целиком: искать в них не нужно.":
        "The materials are small and are sent whole: no search is needed.",
    "Место и ширина хранятся отдельно для каждого профиля: сделайте по одному на каждую камеру.":
        "Position and width are kept separately for each profile: set up one per camera.",
    "Монитор":
        "Monitor",
    "Название":
        "Name",
    "Научный поиск включён":
        "Scholar search is on",
    "Научный поиск выключен":
        "Scholar search is off",
    "Научный поиск":
        "Scholar search",
    "Научный поиск: {0}":
        "Scholar search: {0}",
    "Не следить за голосом":
        "Stop following the voice",
    "Обычно фрагменты ищутся по словам и на этом компьютере. Поиск по смыслу находит и то, что сказано другими словами, но для него все фрагменты больших файлов уходят выбранному провайдеру, а потом и каждый вопрос.":
        "Normally fragments are found by words, on this computer. Search by meaning also finds what is said in other words, but it sends every fragment of large files, and then each question, to the chosen provider.",
    "Ответ без научного поиска: {0}":
        "Answered without scholar search: {0}",
    "Перед ответом программа ищет статьи по вашему вопросу и просит модель ссылаться только на найденное. Включается шапочкой в окне сессии. Текст вопроса, а при включённом звуке и услышанная фраза, уходит выбранному каталогу. На английском находится больше.":
        "Before answering, the app looks for papers on your question and asks the model to cite only what was found. Turn it on with the cap icon in the session window. The text of the question and, with sound on, the heard phrase go to the chosen catalogue. English finds more.",
    "Поиск по смыслу не ответил, ищу по словам":
        "Search by meaning did not respond, searching by words",
    "Поиск по смыслу: {0}. Остальное ищется по словам.":
        "Search by meaning: {0}. The rest is searched by words.",
    "Пока искать негде: добавьте файлы на главной странице.":
        "Nothing to search yet: add files on the home page.",
    "Пока открыт суфлёр, микрофон слушает чтение, и фразы уходят на распознавание из раздела «Звук». Замолчите — текст остановится. Если распознавания нет, текст едет с обычной скоростью.":
        "While the teleprompter is open, the microphone listens to you reading, and phrases go to the recognition chosen in “Sound”. Stop talking and the text stops. Without recognition the text moves at its normal speed.",
    "Последние {0} лет":
        "Last {0} years",
    "Прокручивать за голосом":
        "Follow my voice",
    "Профиль":
        "Profile",
    "Сдвиг вбок":
        "Side offset",
    "Скопировать цитату":
        "Copy citation",
    "Профиль суфлёра":
        "Teleprompter profile",
    "Статей":
        "Papers",
    "Статьи не найдены. Попробуйте спросить на английском":
        "No papers found. Try asking in English",
    "Суфлёр за голосом":
        "Follow my voice",
    "Суфлёр не следит за голосом":
        "The teleprompter no longer follows your voice",
    "Суфлёр следит за голосом":
        "The teleprompter follows your voice",
    "Тот, где окно сессии":
        "Where the session window is",
    "У этого провайдера не указан адрес или ключ.":
        "This provider has no address or key set.",
    "Учитывать прошлые сессии (файлы .md из папки записей)":
        "Use past sessions (.md files from the records folder)",
    "Цитата скопирована":
        "Citation copied",
    "каталог не ответил вовремя":
        "the catalogue did not respond in time",
    "каталог ответил ошибкой ({0})":
        "the catalogue returned an error ({0})",
    "каталог отказал в доступе":
        "the catalogue refused access",
    "лимит запросов исчерпан":
        "the request limit is used up",
    "материалов слишком много, часть ищется только по словам":
        "too many materials, some are searched by words only",
    "неожиданный ответ сервиса эмбеддингов":
        "unexpected reply from the embeddings service",
    "непонятный ответ каталога":
        "unclear reply from the catalogue",
    "прошлые сессии":
        "past sessions",
    "у провайдера нет моделей для поиска по смыслу":
        "the provider has no models for search by meaning",
    "фрагмент":
        "fragment",
    "фрагмента":
        "fragments",
    "фрагментов":
        "fragments",
    "цитирований: {0}":
        "cited: {0}",
    "Ноутбук":
        "Laptop",
    "Внешний монитор":
        "External monitor",
    "Запасной":
        "Spare",
}

KAZAKH: dict[str, str] = {
    "Кратко":
        "Қысқа",
    "Обычно":
        "Қалыпты",
    "Подробно":
        "Толық",
    "Минимум: быстрее всего":
        "Ең аз: ең жылдам",
    "Средне: точнее, но дольше":
        "Орташа: дәлірек, бірақ баяуырақ",
    "Как задано у модели":
        "Модельдің өз баптауы",
    "Показать или скрыть":
        "Көрсету / жасыру",
    "Вопрос по экрану":
        "Экранды сұрау",
    "Добавить снимок":
        "Скриншот қосу",
    "Разобрать буфер":
        "Мәтінді талдау",
    "Напечатать вопрос":
        "Сұрақ жазу",
    "Слушать звук":
        "Дыбысты тыңдау",
    "Клики сквозь окно":
        "Терезе арқылы басу",
    "Предыдущий ответ":
        "Алдыңғы жауап",
    "Следующий ответ":
        "Келесі жауап",
    "Листать вверх":
        "Жоғары айналдыру",
    "Листать вниз":
        "Төмен айналдыру",
    "Скопировать код":
        "Кодты көшіру",
    "Менее прозрачно":
        "Мөлдірлігін азайту",
    "Более прозрачно":
        "Мөлдірлігін арттыру",
    "Окно влево":
        "Терезе солға",
    "Окно вправо":
        "Терезе оңға",
    "Окно вверх":
        "Терезе жоғары",
    "Окно вниз":
        "Терезе төмен",
    "Стереть и скрыть":
        "Өшіріп, жасыру",
    "Определять автоматически":
        "Автоматты түрде анықтау",
    "Услышано":
        "Естілді",
    "Экран":
        "Экран",
    "Буфер":
        "Алмасу буфері",
    "Вопрос":
        "Сұрақ",
    "Собеседник":
        "Әңгімелесуші",
    "Я":
        "Мен",
    "Windows не дала сделать снимок экрана":
        "Windows экранды түсіруге рұқсат бермеді",
    "Открыть {0}":
        "{0} ашу",
    "Показать / Скрыть":
        "Көрсету / Жасыру",
    "Выход":
        "Шығу",
    "Windows не скрыла окно от записи экрана: его могут видеть другие. Нужна Windows 10 версии 2004 или новее.":
        "Windows терезені экран жазбасынан жасырмады: оны басқалар көруі мүмкін. Windows 10 жүйесінің 2004 немесе одан жаңа нұсқасы керек.",
    "Запись сессии: {0}. ":
        "Сессия жазбасы: {0}. ",
    "{0}Готовлю итог…":
        "{0}Қорытынды дайындалуда…",
    "Проверяю подключение…":
        "Қосылым тексерілуде…",
    "Не выбрана модель речи":
        "Сөйлеуді тану моделі таңдалмаған",
    "Не добавлен ключ":
        "Кілт қосылмаған",
    "снимок":
        "скриншот",
    "снимка":
        "скриншот",
    "снимков":
        "скриншот",
    "{0} уже запущен. Ищите значок в трее, рядом с часами.":
        "{0} іске қосылып тұр. Белгішесін трейден, сағаттың жанынан іздеңіз.",
    "Маскировка":
        "Бүркемелеу",
    "Завершить сессию":
        "Сессияны аяқтау",
    "Язык сменится после перезапуска программы.":
        "Тіл бағдарлама қайта іске қосылғаннан кейін өзгереді.",
    "Готов":
        "Дайын",
    "ключ не добавлен":
        "кілт қосылмаған",
    "не указан Base URL":
        "Base URL көрсетілмеген",
    "Не установлен faster-whisper":
        "faster-whisper орнатылмаған",
    "Прозрачность {0}%":
        "Мөлдірлік {0}%",
    "Клики проходят сквозь окно. Вернуть: {0}":
        "Басу терезе арқылы өтеді. Қайтару: {0}",
    "{0} с":
        "{0} с",
    " {0} из {1}":
        " {0}/{1}",
    "Код{0} скопирован":
        "Код{0} көшірілді",
    "буфер":
        "буфер",
    "файл":
        "файл",
    "файла":
        "файл",
    "файлов":
        "файл",
    "В буфере обмена нет текста":
        "Алмасу буферінде мәтін жоқ",
    "Снимок экрана":
        "Скриншот",
    "Снимков: {0}. Добавьте ещё или задайте вопрос":
        "Скриншоттар: {0}. Тағы қосыңыз немесе сұрақ қойыңыз",
    "{0}. Откройте «Настройка» → «Модель».":
        "{0}. «Баптау» → «Модель» бөлімін ашыңыз.",
    "Новый ответ: {0}":
        "Жаңа жауап: {0}",
    "{0}  ·  Enter — ответить":
        "{0}  ·  Enter — жауап алу",
    "Внутренняя ошибка: {0}. Подробности в app.log.":
        "Ішкі қате: {0}. Толығырақ app.log файлында.",
    "Не удалось сохранить файл сессии: {0}":
        "Сессия файлын сақтау мүмкін болмады: {0}",
    "Запись сессии: {0}":
        "Сессия жазбасы: {0}",
    "Не удалось дописать итог: {0}":
        "Қорытындыны қосу мүмкін болмады: {0}",
    "{0}Итог добавлен.":
        "{0}Қорытынды қосылды.",
    "{0}Итог не получен: {1}":
        "{0}Қорытынды алынбады: {1}",
    "{0} подключён, выберите модель":
        "{0} қосылды, модельді таңдаңыз",
    "Ответ скопирован":
        "Жауап көшірілді",
    "Скриншот не получен: {0}":
        "Скриншот алынбады: {0}",
    "{0}: нет в списке провайдера":
        "{0}: провайдер тізімінде жоқ",
    "есть резерв":
        "қосалқы модель бар",
    "подключено":
        "қосылған",
    "Выбранное устройство не найдено, слушаю основное":
        "Таңдалған құрылғы табылмады, негізгісі тыңдалуда",
    "Распознавание на компьютере недоступно: нет faster-whisper. Выберите облачное распознавание.":
        "Компьютерде тану қолжетімсіз: faster-whisper жоқ. Бұлттық тануды таңдаңыз.",
    "Захват звука остановлен: {0}":
        "Дыбысты жазу тоқтады: {0}",
    "микрофон":
        "микрофон",
    "устройство вывода WASAPI":
        "WASAPI шығыс құрылғысы",
    "не найдено {0}.":
        "{0} табылмады.",
    " Проверьте доступ к микрофону в параметрах Windows.":
        " Windows параметрлерінен микрофонға рұқсатты тексеріңіз.",
    "Загружаю локальную модель…":
        "Жергілікті модель жүктелуде…",
    "Распознаю…":
        "Сөз танылуда…",
    "Звук пропал, жду устройство…":
        "Дыбыс жоғалды, құрылғы күтілуде…",
    "Устройство звука сменилось, переключаюсь…":
        "Дыбыс құрылғысы өзгерді, ауысуда…",
    "Распознавание речи: {0}":
        "Сөйлеуді тану: {0}",
    "config.json сейчас занят другой программой ({0}). Взяты настройки по умолчанию, и сохраняться они не будут, чтобы не стереть ваши ключи. Перезапустите приложение.":
        "config.json файлын қазір басқа бағдарлама пайдалануда ({0}). Әдепкі баптаулар алынды, кілттеріңіз өшіп қалмауы үшін олар сақталмайды. Бағдарламаны қайта іске қосыңыз.",
    "config.json не прочитан ({0}). Взяты настройки по умолчанию, {1}.":
        "config.json оқылмады ({0}). Әдепкі баптаулар алынды, {1}.",
    "старый файл сохранён как {0}":
        "ескі файл {0} атауымен сақталды",
    "{0}: не указан Base URL":
        "{0}: Base URL көрсетілмеген",
    "{0}: ключ не добавлен":
        "{0}: кілт қосылмаған",
    "{0}: не выбрана модель":
        "{0}: модель таңдалмаған",
    "новые настройки сохраняться не будут, чтобы не стереть старый файл":
        "ескі файл өшпеуі үшін жаңа баптаулар сақталмайды",
    "Не удалось сохранить config.json: {0}":
        "config.json файлын сақтау мүмкін болмады: {0}",
    "ожидался объект JSON":
        "JSON нысаны күтілген еді",
    "Только расшифровка":
        "Тек сөз жазбасы",
    "# Сессия {0}":
        "# Сессия {0}",
    "Модель: {0}":
        "Модель: {0}",
    "Не удалось сохранить историю: {0}":
        "Тарихты сақтау мүмкін болмады: {0}",
    "Итог":
        "Қорытынды",
    "Расшифровка":
        "Сөз жазбасы",
    "нужны модификатор и клавиша":
        "модификатор мен перне керек",
    "{0}: занята другой программой":
        "{0}: басқа бағдарлама пайдалануда",
    "неизвестная клавиша «{0}»":
        "белгісіз перне «{0}»",
    "Не работают горячие клавиши:\n\n- ":
        "Мына жедел пернелер жұмыс істемейді:\n\n- ",
    "PDF защищён паролем":
        "PDF құпиясөзбен қорғалған",
    "скан":
        "скан",
    "файл не найден":
        "файл табылмады",
    "файл занят или к нему нет доступа":
        "файл бос емес немесе оған рұқсат жоқ",
    "файл повреждён или не читается":
        "файл бүлінген немесе оқылмайды",
    "для PDF установите pypdf":
        "PDF үшін pypdf орнатыңыз",
    "скан, первые {0} страниц":
        "скан, алғашқы {0} бет",
    "часть страниц не прочитана":
        "беттердің бір бөлігі оқылмады",
    "файл повреждён или защищён паролем":
        "файл бүлінген немесе құпиясөзбен қорғалған",
    "подходят только PDF, DOCX, TXT и MD":
        "тек PDF, DOCX, TXT және MD жарайды",
    "файл больше {0} МБ":
        "файл {0} МБ-тан үлкен",
    "в файле нет текста":
        "файлда мәтін жоқ",
    "документ слишком большой":
        "құжат тым үлкен",
    "Непредвиденная ошибка: {0}: {1}":
        "Күтпеген қате: {0}: {1}",
    "Сервер не ответил вовремя (таймаут). Повторите запрос.":
        "Сервер уақытында жауап бермеді. Сұрауды қайталаңыз.",
    "Нет соединения. Проверьте интернет и Base URL. Для Ollama: запущен ли сервер?":
        "Байланыс жоқ. Интернет пен Base URL мекенжайын тексеріңіз. Ollama үшін: сервер іске қосылған ба?",
    "Ошибка сети: {0}.":
        "Желі қатесі: {0}.",
    "Неверный Base URL. Он должен начинаться с http:// или https://.":
        "Base URL қате. Ол http:// немесе https:// деп басталуы керек.",
    "В API-ключе есть недопустимые символы. Скопируйте его заново.":
        "API кілтінде жарамсыз таңбалар бар. Оны қайта көшіріңіз.",
    " Повторите через {0:.0f} с.":
        " {0:.0f} с кейін қайталаңыз.",
    " Подождите и повторите.":
        " Біраз күтіп, қайталаңыз.",
    "Слишком много запросов или исчерпана квота (429).":
        "Сұраулар тым көп немесе квота таусылды (429).",
    "Ключ не принят ({0}). Проверьте API Key в настройках.":
        "Кілт қабылданбады ({0}). Баптаудағы API Key өрісін тексеріңіз.",
    "Неожиданный формат списка моделей.":
        "Модельдер тізімінің пішімі күтпеген түрде.",
    "Не выбрана модель распознавания (Настройки → Звук).":
        "Сөйлеуді тану моделі таңдалмаған («Баптау» → «Дыбыс»).",
    "Недостаточно средств на счёте провайдера (402).":
        "Провайдер шотындағы қаражат жеткіліксіз (402).",
    "Сервер вернул не JSON. Проверьте Base URL.":
        "Сервер JSON қайтармады. Base URL мекенжайын тексеріңіз.",
    "Неожиданный ответ сервиса распознавания.":
        "Тану қызметінен күтпеген жауап келді.",
    "Не выбрана модель. Откройте настройки и укажите Model ID.":
        "Модель таңдалмаған. Баптауды ашып, Model ID көрсетіңіз.",
    "Модель или адрес не найдены (404). Возможно, модель сняли с поддержки: нажмите «Загрузить модели» в настройках и выберите другую.":
        "Модель немесе мекенжай табылмады (404). Модель қолдаудан шығарылған болуы мүмкін: баптауда «Модельдерді жүктеу» түймесін басып, басқасын таңдаңыз.",
    "у основной модели пауза после сбоя":
        "негізгі модель қатеден кейін кідіртілді",
    "Запрос слишком большой для этой модели (413).":
        "Сұрау бұл модель үшін тым үлкен (413).",
    "Не ответила ни одна модель.\n\n":
        "Бірде-бір модель жауап бермеді.\n\n",
    "Ошибка провайдера: {0}":
        "Провайдер қатесі: {0}",
    "нет начала ответа":
        "жауап басталмады",
    "Сбой на стороне провайдера ({0}). Повторите позже.":
        "Провайдер жағындағы ақау ({0}). Кейінірек қайталаңыз.",
    "Запрос отклонён ({0}). Возможно, модель не поддерживает такой ввод.":
        "Сұрау қабылданбады ({0}). Модель мұндай деректі қолдамауы мүмкін.",
    "Модель вернула пустой ответ. Попробуйте ещё раз.":
        "Модель бос жауап қайтарды. Қайталап көріңіз.",
    "модель не выбрана":
        "модель таңдалмаған",
    "в Windows не установлено распознавание текста":
        "Windows жүйесінде мәтінді тану орнатылмаған",
    "скан распознаётся слишком долго":
        "сканды тану тым ұзаққа созылды",
    "не удалось распознать скан":
        "сканды тану мүмкін болмады",
    "для сканов выполните pip install -r requirements.txt":
        "скандар үшін pip install -r requirements.txt орындаңыз",
    "Главная":
        "Басты бет",
    "Настройка":
        "Баптау",
    "История":
        "Тарих",
    "Помощь":
        "Көмек",
    "Скрыть. Программа останется в трее":
        "Жасыру. Бағдарлама трейде қалады",
    "Клики сквозь окно. Вернуть можно только горячей клавишей":
        "Терезе арқылы басу. Тек жедел пернемен қайтаруға болады",
    "Прозрачность. Ещё можно Ctrl + колесо мыши":
        "Мөлдірлік. Ctrl + тінтуір дөңгелегі де жарайды",
    "Скрыть":
        "Жасыру",
    "Начать разговор заново":
        "Әңгімені басынан бастау",
    "Думаю…":
        "Ойланудамын…",
    "Прозрачность":
        "Мөлдірлік",
    "Спросить…":
        "Сұрау…",
    "Слушаю системный звук":
        "Жүйе дыбысы тыңдалуда",
    "Слушать системный звук":
        "Жүйе дыбысын тыңдау",
    "Убрать {0}":
        "{0} алып тастау",
    "Нажмите сочетание… Esc — отмена":
        "Пернелерді басыңыз… Esc — бас тарту",
    "Убрать":
        "Алып тастау",
    "Изменения сохраняются сразу.":
        "Өзгерістер бірден сақталады.",
    "Модель":
        "Модель",
    "Подходит любой сервис с OpenAI-совместимым API.":
        "OpenAI-үйлесімді API бар кез келген қызмет жарайды.",
    "Загрузить модели":
        "Модельдерді жүктеу",
    "Провайдер":
        "Провайдер",
    "Размышление":
        "Ойлану деңгейі",
    "Резервные модели":
        "Қосалқы модельдер",
    "Если основная модель упёрлась в лимит или молчит, вопрос уйдёт резервной. Надёжнее взять её у другого провайдера: тогда сбой одного сервиса не страшен.":
        "Негізгі модель шекке жетсе немесе жауап бермесе, сұрақ қосалқы модельге жіберіледі. Оны басқа провайдерден алған сенімдірек: сонда бір қызметтің ақауы кедергі болмайды.",
    "Ждать ответа":
        "Жауап күту",
    "Сессия":
        "Сессия",
    "Сохранять историю на этом компьютере":
        "Тарихты осы компьютерде сақтау",
    "После сессии сохранять запись в файл .md":
        "Сессиядан кейін жазбаны .md файлына сақтау",
    "Добавлять итог (ещё один запрос к модели)":
        "Қорытынды қосу (модельге тағы бір сұрау)",
    "Выбрать":
        "Таңдау",
    "Замечать скопированный текст во время сессии":
        "Сессия кезінде көшірілген мәтінді байқау",
    "Тот, на котором курсор":
        "Меңзер тұрған монитор",
    "Папка для файлов":
        "Файлдар қалтасы",
    "Буфер обмена":
        "Алмасу буфері",
    "Снимать монитор":
        "Түсірілетін монитор",
    "Чёткость снимка":
        "Скриншот анықтығы",
    "Окно":
        "Терезе",
    "Маскировка: мелкий приглушённый текст без рамок":
        "Бүркемелеу: жиексіз ұсақ, күңгірт мәтін",
    "Скрывать окна {0} от записи экрана":
        "{0} терезелерін экран жазбасынан жасыру",
    "Размер шрифта":
        "Қаріп өлшемі",
    "Звук":
        "Дыбыс",
    "Автоответ приходит только на звук компьютера. Ваши фразы с микрофона дают контекст. С микрофоном используйте наушники, иначе он услышит и собеседника.":
        "Автоматты жауап тек компьютер дыбысына беріледі. Микрофонға айтқан сөздеріңіз контекст береді. Микрофонмен бірге құлаққап қолданыңыз, әйтпесе ол әңгімелесушіні де естиді.",
    "Основное устройство Windows":
        "Windows жүйесінің негізгі құрылғысы",
    "Облачное":
        "Бұлттық",
    "Пусто — ключ провайдера с тем же адресом":
        "Бос болса — мекенжайы бірдей провайдердің кілті",
    "Начинать слушать вместе с сессией":
        "Сессиямен бірге тыңдауды бастау",
    "Отвечать автоматически после каждой фразы":
        "Әр сөйлемнен кейін автоматты жауап беру",
    "Источник":
        "Дереккөз",
    "Устройство":
        "Құрылғы",
    "Распознавание":
        "Тану",
    "Модель речи":
        "Тану моделі",
    "Локальная модель":
        "Жергілікті модель",
    "Порог громкости":
        "Дыбыс шегі",
    "Фраз в контексте":
        "Контекстегі сөйлемдер",
    "Горячие клавиши":
        "Жедел пернелер",
    "Нажмите на сочетание, чтобы заменить его.":
        "Өзгерту үшін пернелер тіркесімін басыңыз.",
    "Загружаю список…":
        "Тізім жүктелуде…",
    "Моделей: {0}. Выберите из списка или впишите ID.":
        "Модельдер: {0}. Тізімнен таңдаңыз немесе ID жазыңыз.",
    "Не использовать":
        "Қолданбау",
    "Получить ключ":
        "Кілт алу",
    "Резерв {0}":
        "Қосалқы {0}",
    "Монитор {0} ({1}×{2})":
        "{0}-монитор ({1}×{2})",
    "Прежний монитор (не подключён)":
        "Бұрынғы монитор (қосылмаған)",
    "Экономно":
        "Үнемді",
    "Мелкий текст":
        "Ұсақ мәтін",
    "{0}, до {1} точек":
        "{0}, {1} нүктеге дейін",
    "Своё, до {0} точек":
        "Өз мәні, {0} нүктеге дейін",
    "Звук компьютера":
        "Компьютер дыбысы",
    "Компьютер и микрофон":
        "Компьютер мен микрофон",
    "Микрофон":
        "Микрофон",
    "На этом компьютере":
        "Осы компьютерде",
    "Не нужен":
        "Қажет емес",
    "Вставьте ключ":
        "Кілтті қойыңыз",
    "{0} (не подключено)":
        "{0} (қосылмаған)",
    " с":
        " с",
    " (faster-whisper не установлен)":
        " (faster-whisper орнатылмаған)",
    "Это сочетание уже занято: «{0}».":
        "Бұл тіркесім бос емес: «{0}».",
    "Работают в любой программе. Меняются в настройке.":
        "Кез келген бағдарламада жұмыс істейді. Баптауда өзгертуге болады.",
    "Приёмы":
        "Кеңестер",
    "Проверка невидимости":
        "Көрінбеуін тексеру",
    "Снимок ниже делается так же, как запись экрана. Этого окна на нём быть не должно. Снимок остаётся в памяти и никуда не отправляется.":
        "Төмендегі сурет экран жазбасы сияқты түсіріледі. Онда бұл терезе болмауы керек. Сурет жадта ғана қалады, ешқайда жіберілмейді.",
    "Проверить":
        "Тексеру",
    "{0} включает и выключает режим. Мышь работает с программой под окном, поле ввода прячется, а указатель вверху окна загорается. Выключить режим можно и в меню значка в трее.":
        "{0} режимді қосады және өшіреді. Тінтуір терезе астындағы бағдарламамен жұмыс істейді, енгізу өрісі жасырылады, терезенің жоғарғы жағындағы көрсеткіш жанады. Режимді трейдегі белгіше мәзірінен де өшіруге болады.",
    "Условие не помещается на экран: {0} добавляет снимок (до трёх), затем {1} снимает последний и отправляет все вместе.\n\nСкопированный текст: {2} отправит его на разбор. До нажатия он никуда не уходит.\n\nБез мыши: {3} — напечатать вопрос, {4} и {5} — прошлые ответы, {6} — скопировать код; повторное нажатие берёт следующий блок.":
        "Тапсырма экранға сыймаса: {0} скриншот қосады (үшке дейін), содан кейін {1} соңғысын түсіріп, бәрін бірге жібереді.\n\nКөшірілген мәтін: {2} оны талдауға жібереді. Пернені баспайынша, ол ешқайда кетпейді.\n\nТінтуірсіз: {3} — сұрақ жазу, {4} және {5} — алдыңғы және келесі жауаптар, {6} — кодты көшіру; қайта бассаңыз, келесі бөлік алынады.",
    "Значок в трее и процесс в диспетчере задач остаются видимыми. Перед важным звонком проверьте показ экрана в самой программе: защиту учитывают не все.":
        "Трейдегі белгіше мен тапсырмалар диспетчеріндегі процесс көрініп тұрады. Маңызды қоңырау алдында экран көрсетуді сол бағдарламаның өзінде тексеріңіз: қорғауды бәрі бірдей ескермейді.",
    "Снимок сделать не удалось.":
        "Сурет түсіру мүмкін болмады.",
    "Windows скрывает окна {0}. На снимке видно то, что под ними.":
        "Windows {0} терезелерін жасырып тұр. Суретте олардың астындағы нәрсе көрінеді.",
    "Защита выключена или не сработала: окно видно в записи. Проверьте переключатель в настройке, раздел «Окно».":
        "Қорғау өшірулі немесе іске қосылмады: терезе жазбада көрінеді. Баптаудағы «Терезе» бөлімінен ауыстырғышты тексеріңіз.",
    "Удалить всю историю":
        "Бүкіл тарихты жою",
    "Удалить без возврата?":
        "Біржола жою керек пе?",
    "Экспорт в Markdown":
        "Markdown-ға экспорттау",
    "Удалить":
        "Жою",
    "Точно удалить?":
        "Шынымен жою керек пе?",
    "Экспорт сессии":
        "Сессияны экспорттау",
    "Найти в вопросах и ответах":
        "Сұрақтар мен жауаптардан іздеу",
    "Загружаю…":
        "Жүктелуде…",
    "Сохранено: {0}":
        "Сақталды: {0}",
    "Ничего не найдено. Попробуйте другие слова.":
        "Ештеңе табылмады. Басқа сөздермен іздеп көріңіз.",
    "Здесь появятся ответы ваших сессий.":
        "Сессияларыңыздың жауаптары осында шығады.",
    "Не удалось сохранить файл: {0}":
        "Файлды сақтау мүмкін болмады: {0}",
    "Не удалось удалить: {0}":
        "Жою мүмкін болмады: {0}",
    "Новая сессия":
        "Жаңа сессия",
    "Свои указания (необязательно). Например: я Python-разработчик, отвечай с примерами кода":
        "Өз нұсқауларыңыз (міндетті емес). Мысалы: мен Python әзірлеушісімін, код мысалдарымен жауап бер",
    "Свои указания":
        "Өз нұсқауларыңыз",
    "Язык":
        "Тіл",
    "Системный промпт":
        "Жүйелік промпт",
    "Ответ":
        "Жауап",
    "Добавить файлы":
        "Файл қосу",
    "Начать сессию":
        "Сессияны бастау",
    "Завершить":
        "Аяқтау",
    "Материалы":
        "Материалдар",
    "Документы ({0})":
        "Құжаттар ({0})",
    "PDF, DOCX, TXT или MD, в том числе сканы. Подходящие фрагменты уйдут модели с вопросом.":
        "PDF, DOCX, TXT немесе MD, соның ішінде скандар. Сәйкес үзінділер сұрақпен бірге модельге жіберіледі.",
    "Вернуться к сессии":
        "Сессияға оралу",
    "Сессия идёт":
        "Сессия жүріп жатыр",
    "{0} скрывает и показывает окно.":
        "{0} терезені жасырады және көрсетеді.",
    "Окно откроется поверх всех. {0} скроет его в любой момент.":
        "Терезе бәрінің үстінен ашылады. {0} оны кез келген сәтте жасырады.",
    "читаю…":
        "оқылуда…",
    "{0:.1f} тыс. знаков":
        "{0:.1f} мың таңба",
    "{0} обновляется и сейчас откроется.":
        "{0} жаңартылуда, қазір ашылады.",
    "Завершите сессию, чтобы обновить программу.":
        "Бағдарламаны жаңарту үшін сессияны аяқтаңыз.",
    "Проверяю обновления…":
        "Жаңартулар тексерілуде…",
    "Версия {0} готова к установке.":
        "{0} нұсқасы орнатуға дайын.",
    "У вас последняя версия.":
        "Сізде соңғы нұсқа.",
    "Нет связи с GitHub. Проверю позже.":
        "GitHub-пен байланыс жоқ. Кейінірек тексеріледі.",
    "Не удалось скачать обновление. Проверю позже.":
        "Жаңартуды жүктеу мүмкін болмады. Кейінірек тексеріледі.",
    "Скачиваю версию {0}…":
        "{0} нұсқасы жүктелуде…",
    "Обновить":
        "Жаңарту",
    "Готова версия {0}. Программа закроется и через несколько секунд откроется снова.":
        "{0} нұсқасы дайын. Бағдарлама жабылып, бірнеше секундтан кейін қайта ашылады.",
    "Обновления":
        "Жаңартулар",
    "Установлена версия {0}.":
        "Орнатылған нұсқа: {0}.",
    "Скачивать новые версии и ставить при запуске":
        "Жаңа нұсқаларды жүктеп, іске қосылғанда орнату",
    "Проверить сейчас":
        "Қазір тексеру",
    "Скопировать ответ":
        "Жауапты көшіру",
    "Ответить ещё раз":
        "Қайта жауап беру",
    "В конец":
        "Соңына",
    "Чем помочь?":
        "Қалай көмектесейін?",
    "Маленькое окно":
        "Кіші терезе",
    "Большое окно":
        "Үлкен терезе",
    "Остановить ответ":
        "Жауапты тоқтату",
    "Отправить":
        "Жіберу",
    "Копировать":
        "Көшіру",
    "Размер окна":
        "Терезе өлшемі",
    "Ответ остановлен.":
        "Жауап тоқтатылды.",
    "Суфлёр":
        "Суфлер",
    "Пауза суфлёра":
        "Суфлер кідірісі",
    "резерв":
        "қосалқы",
    "Суфлёр: полоска вверху экрана":
        "Суфлер: экранның жоғарғы жағындағы жолақ",
    "Отвечать умной моделью":
        "Ақылды модельмен жауап беру",
    "Здесь появится ответ":
        "Жауап осы жерде шығады",
    "Дальше отвечает {0}":
        "Келесі жауап: {0}",
    "Выйти из суфлёра":
        "Суфлерден шығу",
    "{0} слов/мин":
        "{0} сөз/мин",
    "Продолжить (пробел)":
        "Жалғастыру (бос орын)",
    "Пауза (пробел)":
        "Кідірту (бос орын)",
    " точек":
        " нүкте",
    " слов/мин":
        " сөз/мин",
    "Автовыбор модели":
        "Модельді автотаңдау",
    "Быстрая отвечает на текст и услышанное, умная — на снимки экрана. Умную можно включить и вручную, кнопкой со звездой в окне сессии. Если модель упёрлась в лимит или молчит, отвечает резервная из раздела ниже.":
        "Жылдам модель мәтін мен естілген сөзге, ақылды модель экран суреттеріне жауап береді. Ақылдысын сессия терезесіндегі жұлдызша батырмасымен қолмен де қосуға болады. Модель лимитке жетсе немесе үндемесе, төмендегі бөлімдегі қосалқы модель жауап береді.",
    "Smart Routing: подбирать модель под задачу":
        "Smart Routing: модельді тапсырмаға қарай таңдау",
    "Обычная скорость":
        "Әдепкі жылдамдық",
    "Ширина полоски":
        "Жолақ ені",
    "Высота полоски":
        "Жолақ биіктігі",
    "Быстрая":
        "Жылдам",
    "Умная":
        "Ақылды",
    "Основная модель":
        "Негізгі модель",
    "Управлять голосом":
        "Дауыспен басқару",
    "Скажите: «{0}, {1}»":
        "Айтыңыз: «{0}, {1}»",
    "Управление голосом выключено":
        "Дауыспен басқару өшірілді",
    "Голос: {0}. Откройте «Настройка» → «Звук».":
        "Дауыс: {0}. «Баптау» → «Дыбыс» бөлімін ашыңыз.",
    "Команда: {0}":
        "Пәрмен: {0}",
    "Пока не на что отвечать":
        "Әзірге жауап беретін ештеңе жоқ",
    "Автовыбор модели выключен в настройке":
        "Модельді автотаңдау баптауда өшірулі",
    "Выключить управление голосом":
        "Дауыспен басқаруды өшіру",
    "Управление голосом":
        "Дауыспен басқару",
    "Включать вместе с сессией":
        "Сессиямен бірге қосу",
    "Обращение":
        "Шақыру сөзі",
    "Голосовые команды":
        "Дауыстық пәрмендер",
    "Я договорил":
        "Айтып болдым",
    "Говорите…":
        "Айта беріңіз…",
    "Сначала скажите команду или вопрос":
        "Алдымен пәрменді немесе сұрақты айтыңыз",
    "Поиск в сети":
        "Желіден іздеу",
    "Ищу в сети…":
        "Желіден іздеп жатырмын…",
    "Читаю страницу…":
        "Бетті оқып жатырмын…",
    "Поиск включён: {0}":
        "Іздеу қосулы: {0}",
    "Поиск в сети включён":
        "Желіден іздеу қосулы",
    "Поиск в сети выключен":
        "Желіден іздеу өшірулі",
    "слишком много переадресаций":
        "қайта бағыттау тым көп",
    "не указан ключ Tavily":
        "Tavily кілті көрсетілмеген",
    "ключ Tavily не принят":
        "Tavily кілті қабылданбады",
    "лимит Tavily исчерпан":
        "Tavily лимиті таусылды",
    "неверный адрес":
        "мекенжай қате",
    "сайт ответил ошибкой ({0})":
        "сайт қате қайтарды ({0})",
    "это не текстовая страница":
        "бұл мәтіндік бет емес",
    "на странице нет текста":
        "бетте мәтін жоқ",
    "поисковик не ответил вовремя":
        "іздеу жүйесі уақытында жауап бермеді",
    "поисковик недоступен":
        "іздеу жүйесі қолжетімсіз",
    "нет соединения":
        "байланыс жоқ",
    "поисковик ответил ошибкой ({0})":
        "іздеу жүйесі қате қайтарды ({0})",
    "сайт не найден":
        "сайт табылмады",
    "это адрес внутри вашей сети":
        "бұл — сіздің желіңіздің ішкі мекенжайы",
    "сайт не ответил вовремя":
        "сайт уақытында жауап бермеді",
    "нет соединения с сайтом":
        "сайтпен байланыс жоқ",
    "нет ответа вовремя":
        "уақытында жауап болмады",
    "внутренняя ошибка":
        "ішкі қате",
    "Страница не прочитана: {0}":
        "Бет оқылмады: {0}",
    "Ответ без поиска: {0}":
        "Жауап іздеусіз берілді: {0}",
    "Начните фразу с обращения и сразу, без паузы, скажите команду или вопрос. Если слово часто звучит в разговоре и мешает, впишите своё. Список команд — в «Помощи». Пока режим включён, фразы с микрофона уходят на распознавание, выбранное в разделе «Звук».":
        "Сөйлемді шақыру сөзінен бастап, кідіріссіз пәрменді немесе сұрақты айтыңыз. Бұл сөз әңгімеде жиі кездесіп, кедергі жасаса, өз сөзіңізді жазыңыз. Пәрмендер тізімі — «Көмек» бөлімінде. Режим қосулы кезде микрофондағы сөздер «Дыбыс» бөлімінде таңдалған тану қызметіне жіберіледі.",
    "Перед ответом программа ищет по вашему вопросу и показывает источники. Включается глобусом в окне сессии. Текст вопроса, а при включённом звуке и услышанная фраза, уходит выбранному поисковику.":
        "Жауап алдында бағдарлама сұрағыңыз бойынша іздеп, дереккөздерді көрсетеді. Сессия терезесіндегі глобуспен қосылады. Сұрақ мәтіні, ал дыбыс қосулы болса, естілген сөз де таңдалған іздеу жүйесіне жіберіледі.",
    "Включать в начале сессии":
        "Сессия басында қосу",
    "Читать страницы по ссылкам из вопроса":
        "Сұрақтағы сілтемелер бойынша беттерді оқу",
    "Поисковик":
        "Іздеу жүйесі",
    "Результатов":
        "Нәтиже саны",
    "Включите режим клавишами {0} и говорите одной фразой: «{1}, {4}». Любые другие слова станут вопросом. Обращение работает только в начале фразы, одно оно ничего не делает. В суфлёре можно назвать скорость числом. Чтобы не ждать паузы, нажмите {2}: сказанное выполнится сразу, даже без обращения.\n\n{3}.":
        "Режимді {0} пернелерімен қосып, бір сөйлеммен айтыңыз: «{1}, {4}». Кез келген басқа сөз сұраққа айналады. Шақыру сөзі тек сөйлем басында жұмыс істейді, жалғыз өзі ештеңе істемейді. Суфлерде жылдамдықты санмен айтуға болады. Кідірісті күтпеу үшін {2} басыңыз: айтқаныңыз шақыру сөзінсіз де бірден орындалады.\n\n{3}.",
    "Показывать прокруткой":
        "Айналдырып көрсету",
    "Показывать фразами":
        "Сөз тіркесімен көрсету",
    "Полоска вверху экрана, под камерой. Чтобы глаза не бегали по строке, выберите узкую колонку или короткие фразы. Скорость меняет колесо мыши над полоской, размер букв зависит от её высоты.":
        "Экранның жоғарғы жағындағы, камера астындағы жолақ. Көз жол бойымен жүгірмеуі үшін тар бағанды немесе қысқа сөз тіркестерін таңдаңыз. Жылдамдықты жолақ үстіндегі тінтуір дөңгелегі өзгертеді, әріп өлшемі жолақ биіктігіне байланысты.",
    "Прокрутка":
        "Айналдыру",
    "Короткие фразы по 2–4 слова":
        "2–4 сөзден қысқа тіркестер",
    "Во всю полоску":
        "Бүкіл жолақ",
    "{0}, около 3 слов в строке":
        "{0}, жолда 3 сөздей",
    "Крупные буквы: видно с вытянутой руки":
        "Ірі әріптер: қол созым жерден көрінеді",
    "Показ":
        "Көрсету",
    "Ширина текста":
        "Мәтін ені",
    "Отступ сверху":
        "Жоғарыдан шегініс",
    "Экономия ресурсов: для слабого ноутбука и работы от батареи":
        "Ресурсты үнемдеу: әлсіз ноутбук пен батарея үшін",
    "Без анимаций и бликов, суфлёр обновляется реже, снимки экрана легче. Мелкий текст на снимках модель может разобрать хуже.":
        "Анимация мен жылтырсыз, суфлер сирегірек жаңарады, скриншоттар жеңілірек. Скриншоттағы ұсақ мәтінді модель нашарлау оқуы мүмкін.",
    "В Google Scholar":
        "Google Scholar-да",
    "Все":
        "Барлығы",
    "Выбрать автоматически":
        "Автоматты түрде таңдау",
    "Годы":
        "Жылдар",
    "Готовлю материалы: {0} из {1}…":
        "Материалдар дайындалуда: {1} ішінен {0}…",
    "Готово, фрагментов: {0}. Модель: {1}.":
        "Дайын, үзінді саны: {0}. Модель: {1}.",
    "Если камера не по центру экрана: минус сдвигает влево, плюс вправо. Полоску можно двигать и клавишами, которыми двигают окно.":
        "Камера экранның ортасында болмаса: минус солға, плюс оңға жылжытады. Жолақты терезені жылжытатын пернелермен де қозғауға болады.",
    "Искать и по смыслу":
        "Мағынасы бойынша да іздеу",
    "Ищу статьи…":
        "Мақалалар ізделуде…",
    "К вопросу добавляются подходящие фрагменты прошлых записей, они уходят модели. При поиске по смыслу все записи из папки уходят и провайдеру эмбеддингов.":
        "Сұраққа бұрынғы жазбалардың сәйкес үзінділері қосылып, модельге жіберіледі. Мағынасы бойынша іздеуде папкадағы барлық жазба эмбеддинг провайдеріне де жіберіледі.",
    "Как у основной модели":
        "Негізгі модельдікіндей",
    "Каталог":
        "Каталог",
    "Материалы небольшие и уходят целиком: искать в них не нужно.":
        "Материалдар шағын, толық жіберіледі: оларда іздеудің қажеті жоқ.",
    "Место и ширина хранятся отдельно для каждого профиля: сделайте по одному на каждую камеру.":
        "Орны мен ені әр профильде бөлек сақталады: әр камераға бір профиль жасаңыз.",
    "Монитор":
        "Монитор",
    "Название":
        "Атауы",
    "Научный поиск включён":
        "Ғылыми іздеу қосулы",
    "Научный поиск выключен":
        "Ғылыми іздеу өшірулі",
    "Научный поиск":
        "Ғылыми іздеу",
    "Научный поиск: {0}":
        "Ғылыми іздеу: {0}",
    "Не следить за голосом":
        "Дауысқа ілеспеу",
    "Обычно фрагменты ищутся по словам и на этом компьютере. Поиск по смыслу находит и то, что сказано другими словами, но для него все фрагменты больших файлов уходят выбранному провайдеру, а потом и каждый вопрос.":
        "Әдетте үзінділер сөздер бойынша осы компьютерде ізделеді. Мағынасы бойынша іздеу басқа сөзбен айтылғанды да табады, бірақ ол үшін үлкен файлдардың барлық үзіндісі, кейін әр сұрақ та таңдалған провайдерге жіберіледі.",
    "Ответ без научного поиска: {0}":
        "Ғылыми іздеусіз жауап: {0}",
    "Перед ответом программа ищет статьи по вашему вопросу и просит модель ссылаться только на найденное. Включается шапочкой в окне сессии. Текст вопроса, а при включённом звуке и услышанная фраза, уходит выбранному каталогу. На английском находится больше.":
        "Жауап берер алдында бағдарлама сұрағыңыз бойынша мақала іздейді, ал модельден тек табылғанға сілтеме жасау сұралады. Сессия терезесіндегі қалпақ белгісімен қосылады. Сұрақ мәтіні, ал дыбыс қосулы болса, естілген сөйлем де таңдалған каталогқа жіберіледі. Ағылшынша көбірек табылады.",
    "Поиск по смыслу не ответил, ищу по словам":
        "Мағынасы бойынша іздеу жауап бермеді, сөздер бойынша іздеймін",
    "Поиск по смыслу: {0}. Остальное ищется по словам.":
        "Мағынасы бойынша іздеу: {0}. Қалғаны сөздер бойынша ізделеді.",
    "Пока искать негде: добавьте файлы на главной странице.":
        "Әзірге іздейтін жер жоқ: басты бетте файл қосыңыз.",
    "Пока открыт суфлёр, микрофон слушает чтение, и фразы уходят на распознавание из раздела «Звук». Замолчите — текст остановится. Если распознавания нет, текст едет с обычной скоростью.":
        "Суфлер ашық тұрғанда микрофон оқуыңызды тыңдайды, сөйлемдер «Дыбыс» бөліміндегі тануға жіберіледі. Үндемесеңіз, мәтін тоқтайды. Тану болмаса, мәтін әдеттегі жылдамдықпен жүреді.",
    "Последние {0} лет":
        "Соңғы {0} жыл",
    "Прокручивать за голосом":
        "Дауысқа ілесіп айналдыру",
    "Профиль":
        "Профиль",
    "Сдвиг вбок":
        "Бүйірге жылжыту",
    "Скопировать цитату":
        "Дәйексөзді көшіру",
    "Профиль суфлёра":
        "Суфлер профилі",
    "Статей":
        "Мақала саны",
    "Статьи не найдены. Попробуйте спросить на английском":
        "Мақала табылмады. Ағылшынша сұрап көріңіз",
    "Суфлёр за голосом":
        "Дауысқа ілесу",
    "Суфлёр не следит за голосом":
        "Суфлер дауысқа ілеспейді",
    "Суфлёр следит за голосом":
        "Суфлер дауысқа ілесіп тұр",
    "Тот, где окно сессии":
        "Сессия терезесі тұрған",
    "У этого провайдера не указан адрес или ключ.":
        "Бұл провайдердің мекенжайы не кілті көрсетілмеген.",
    "Учитывать прошлые сессии (файлы .md из папки записей)":
        "Бұрынғы сессияларды ескеру (жазбалар папкасындағы .md файлдар)",
    "Цитата скопирована":
        "Дәйексөз көшірілді",
    "каталог не ответил вовремя":
        "каталог уақытында жауап бермеді",
    "каталог ответил ошибкой ({0})":
        "каталог қате қайтарды ({0})",
    "каталог отказал в доступе":
        "каталог қолжетімділікті бермеді",
    "лимит запросов исчерпан":
        "сұрау лимиті таусылды",
    "материалов слишком много, часть ищется только по словам":
        "материал тым көп, бір бөлігі тек сөздер бойынша ізделеді",
    "неожиданный ответ сервиса эмбеддингов":
        "эмбеддинг қызметінен күтпеген жауап",
    "непонятный ответ каталога":
        "каталогтың жауабы түсініксіз",
    "прошлые сессии":
        "бұрынғы сессиялар",
    "у провайдера нет моделей для поиска по смыслу":
        "провайдерде мағынасы бойынша іздейтін модель жоқ",
    "фрагмент":
        "үзінді",
    "фрагмента":
        "үзінді",
    "фрагментов":
        "үзінді",
    "цитирований: {0}":
        "дәйексөз: {0}",
    "Ноутбук":
        "Ноутбук",
    "Внешний монитор":
        "Сыртқы монитор",
    "Запасной":
        "Қосалқы",
}
