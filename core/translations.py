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
    "Скрыть":
        "Hide",
    "Думаю…":
        "Thinking…",
    "Прозрачность":
        "Transparency",
    "Спросить…":
        "Ask…",
    "Убрать {0}":
        "Remove {0}",
    "Нажмите сочетание… Esc — отмена":
        "Press a shortcut… Esc to cancel",
    "Убрать":
        "Remove",
    "Модель":
        "Model",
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
    "Выбрать":
        "Choose",
    "Замечать скопированный текст во время сессии":
        "Notice copied text during a session",
    "Тот, на котором курсор":
        "The one with the cursor",
    "Папка для файлов":
        "Folder for files",
    "Снимать монитор":
        "Monitor to capture",
    "Чёткость снимка":
        "Screenshot quality",
    "Окно":
        "Window",
    "Скрывать окна {0} от записи экрана":
        "Hide {0} windows from screen recording",
    "Размер шрифта":
        "Font size",
    "Звук":
        "Audio",
    "Основное устройство Windows":
        "Default Windows device",
    "Облачное":
        "Cloud",
    "Пусто — ключ провайдера с тем же адресом":
        "Empty: use the key of the provider with the same address",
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
    "Начать сессию":
        "Start session",
    "Завершить":
        "End",
    "Материалы":
        "Materials",
    "Документы ({0})":
        "Documents ({0})",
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
    "Отвечать умной моделью":
        "Answer with the smart model",
    "Здесь появится ответ":
        "The answer will appear here",
    "Дальше отвечает {0}":
        "Next answer: {0}",
    "Снять экран и отправить":
        "Capture the screen and send",
    "Вернуться в обычное окно":
        "Back to the normal window",
    "{0} слов/мин":
        "{0} wpm",
    " точек":
        " px",
    " слов/мин":
        " wpm",
    "Автовыбор модели":
        "Model routing",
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
    "Прокрутка":
        "Scrolling",
    "Короткие фразы по 2–4 слова":
        "Short phrases, 2–4 words",
    "Во всю полоску":
        "Full strip",
    "{0}, около 3 слов в строке":
        "{0}, about 3 words per line",
    "Показ":
        "Display",
    "Ширина текста":
        "Text width",
    "Отступ сверху":
        "Gap from the top",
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
    "Искать и по смыслу":
        "Also search by meaning",
    "Ищу статьи…":
        "Looking for papers…",
    "Как у основной модели":
        "Same as the main model",
    "Каталог":
        "Catalogue",
    "Материалы небольшие и уходят целиком: искать в них не нужно.":
        "The materials are small and are sent whole: no search is needed.",
    "Монитор":
        "Monitor",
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
    "Ответ без научного поиска: {0}":
        "Answered without scholar search: {0}",
    "Поиск по смыслу не ответил, ищу по словам":
        "Search by meaning did not respond, searching by words",
    "Поиск по смыслу: {0}. Остальное ищется по словам.":
        "Search by meaning: {0}. The rest is searched by words.",
    "Пока искать негде: добавьте файлы на главной странице.":
        "Nothing to search yet: add files on the home page.",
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
    "Звук и голос": "Audio and voice",
    "Поиск и файлы": "Search and files",
    "Окно и клавиши": "Window and keys",
    "Система": "System",
    "резервная {0}": "fallback {0}",
    "первые слова через {0} с": "first words in {0} s",
    "из файлов: {0}": "from files: {0}",
    "Остался один шаг: укажите адрес сервиса.": "One step left: enter the service address.",
    "Указать адрес": "Enter address",
    "Голос: {0}. Откройте «Настройка» → «Звук и голос».":
        "Voice: {0}. Open Settings → Audio and voice.",
    "ответ через {0} с": "answered in {0} s",
    "Остался один шаг: добавьте API-ключ.": "One step left: add an API key.",
    "Добавить ключ": "Add key",
    "{0}: выберите модель": "{0}: choose a model",
    "Остался один шаг: выберите модель.": "One step left: choose a model.",
    "Выбрать модель": "Choose model",
    "Клики проходят сквозь окно": "Clicks go through the window",
    "Прозрачность (Ctrl + колесо мыши)": "Transparency (Ctrl + mouse wheel)",
    "Ещё": "More",
    "Отвечает умная модель. Нажмите, чтобы выключить":
        "The smart model answers. Click to turn it off",
    "Новый разговор": "New conversation",
    "Отвечаю": "Answering",
    "Жду команду голосом": "Waiting for a voice command",
    "Слушаю разговор": "Listening",
    "Не слушать звук": "Stop listening",
    "Длина ответа": "Answer length",
    "Продолжить": "Resume",
    "Пауза": "Pause",
    "Дополнительно": "Advanced",
    "Кто отвечает на вопросы. Выберите сервис, вставьте ключ и загрузите список моделей.":
        "Who answers your questions. Choose a service, paste the key and load the list of models.",
    "API-ключ": "API key",
    "Чем меньше, тем быстрее первые слова ответа":
        "The less it thinks, the sooner the first words come",
    "Адрес сервиса. Меняйте, только если он свой: подходит любой OpenAI-совместимый":
        "Service address. Change it only for your own one: any OpenAI-compatible service works",
    "Сколько ждать первых слов, прежде чем спросить резервную":
        "How long to wait for the first words before asking the fallback",
    "Умную модель можно включить и вручную: кнопка с тремя точками в окне сессии.":
        "You can also turn the smart model on yourself: the three-dot button in the session window.",
    "Подбирать модель под задачу": "Pick the model for the task",
    "Быстрая отвечает на текст и речь, умная разбирает снимки экрана":
        "The fast one answers text and speech, the smart one reads screenshots",
    "История и записи": "History and records",
    "Хранятся только на этом компьютере.": "Kept on this computer only.",
    "Сохранять историю": "Keep history",
    "Сохранять запись сессии в файл": "Save the session to a file",
    "Добавлять итог": "Add a summary",
    "Прошлые вопросы и ответы видны на экране «История»":
        "Past questions and answers are on the History screen",
    "Ответы и расшифровка разговора в формате .md": "Answers and the transcript as an .md file",
    "Краткий вывод в конце записи, ещё один запрос к модели":
        "A short conclusion at the end of the record, one more request to the model",
    "Текст ждёт в памяти и уходит модели только по вашей команде":
        "The text waits in memory and goes to the model only when you say so",
    "Экономия ресурсов": "Save resources",
    "Окна не видны в Zoom, Teams и на записи. Проверить можно в «Помощи»":
        "The windows are not visible in Zoom, Teams or recordings. Check it in Help",
    "Для слабого ноутбука: без анимаций, снимки экрана менее чёткие":
        "For a slow laptop: no animations, less detailed screenshots",
    "Мелкий приглушённый текст без рамок, незаметный со стороны":
        "Small muted text without frames, hard to notice from aside",
    "Ответ едет полоской вверху экрана, под камерой, и взгляд остаётся на собеседнике.":
        "The answer moves in a strip at the top of the screen, under the camera, so you keep eye contact.",
    "Крупные буквы": "Large letters",
    "Начинать сессию с суфлёра": "Start the session with the teleprompter",
    "Вы читаете, и текст едет; вы молчите, и он стоит. Звук с микрофона уходит на распознавание":
        "The text moves while you read and stops when you pause. Microphone audio goes to speech recognition",
    "Видно с вытянутой руки": "Readable at arm's length",
    "Короткие фразы сменяются на одном месте, и глаза не бегают":
        "Short phrases change in one place, so your eyes stay still",
    "Скорость": "Speed",
    "На ходу её меняет колесо мыши над полоской":
        "Change it on the go with the mouse wheel over the strip",
    "Узкая колонка держит взгляд у камеры": "A narrow column keeps your eyes near the camera",
    "У каждой камеры свои монитор, место и ширина":
        "Each camera has its own monitor, place and width",
    "Название профиля": "Profile name",
    "От неё зависит размер букв": "The letter size depends on it",
    "Если камера не по центру: минус влево, плюс вправо":
        "If the camera is off centre: minus is left, plus is right",
    "Программа слышит разговор и отвечает на вопросы из него.":
        "The app hears the conversation and answers questions from it.",
    "Слушать с начала сессии": "Listen from the start of the session",
    "Отвечать самой, без вашей команды": "Answer on its own, without your command",
    "После каждой фразы собеседника. Ваши слова с микрофона ответа не вызывают":
        "After each phrase of the other person. Your own words in the microphone do not trigger an answer",
    "С микрофоном нужны наушники, иначе он услышит и собеседника":
        "With a microphone use headphones, or it hears the other person too",
    "Превращает речь в текст. Без неё программа не слышит":
        "Turns speech into text. Without it the app cannot hear",
    "Скачается при первом использовании": "Downloads on first use",
    "Сервис распознавания может быть другим, чем у основной модели":
        "Speech recognition can use a different service than the main model",
    "Речь не слышна — уменьшите. Мешает шум — увеличьте":
        "Speech is not heard: lower it. Noise gets in the way: raise it",
    "Сколько последних фраз модель видит вместе с вопросом":
        "How many recent phrases the model sees with the question",
    "Скажите обращение и сразу, без паузы, команду или вопрос. Список команд — в «Помощи».":
        "Say the call word and, without a pause, a command or a question. The commands are listed in Help.",
    "Включать с начала сессии": "Turn on at the start of the session",
    "Пока режим включён, фразы с микрофона уходят на распознавание":
        "While it is on, microphone phrases go to speech recognition",
    "Слово часто звучит в разговоре и мешает? Впишите своё":
        "Does the word come up often and get in the way? Enter your own",
    "Перед ответом программа ищет по вашему вопросу и показывает источники. Текст вопроса или услышанная фраза уходит поисковику.":
        "Before answering, the app searches for your question and shows the sources. The question or the heard phrase goes to the search engine.",
    "В окне сессии поиск включает и выключает глобус":
        "In the session window the globe turns search on and off",
    "Работает и без поиска, если в вопросе есть адрес страницы":
        "Works without search too if the question has a page address",
    "Перед ответом программа ищет статьи и просит модель ссылаться только на них. Текст вопроса или услышанная фраза уходит каталогу.":
        "Before answering, the app finds papers and asks the model to cite only them. The question or the heard phrase goes to the catalogue.",
    "В окне сессии его включает и выключает шапочка":
        "In the session window the cap turns it on and off",
    "Ключ не нужен. На английском находится больше": "No key needed. English finds more",
    "Файлы добавляются на главной. Здесь — как искать в них ответ.":
        "Files are added on the Home screen. Here you choose how to search them.",
    "Учитывать прошлые сессии": "Use past sessions",
    "Подходящие места из сохранённых записей уходят модели вместе с вопросом":
        "Matching parts of saved records go to the model with the question",
    "Находит и сказанное другими словами. Файлы, записи сессий и вопросы уходят сервису поиска":
        "Finds things said in other words too. Files, session records and questions go to the search service",
    "Сервис поиска": "Search service",
    "Обновлять автоматически": "Update automatically",
    "Новая версия скачается сама и поставится при следующем запуске":
        "A new version downloads by itself and installs at the next start",
    "Нажмите на сочетание, чтобы заменить его. Сочетания с одним Ctrl и стрелками работают, только пока окно сессии на экране, и не мешают другим программам, когда оно скрыто.":
        "Click a shortcut to change it. Shortcuts with Ctrl alone or with arrows work only while the session window is on screen, so they do not get in the way of other programs when it is hidden.",
    "Изменения сохраняются сразу": "Changes are saved at once",
    "Защита выключена или не сработала: окно видно в записи. Проверьте переключатель в настройке, раздел «Окно и клавиши».":
        "The protection is off or did not work: the window is visible in recordings. Check the switch in Settings, section “Window and keys”.",
    "Как отвечать": "How to answer",
    "Язык разговора": "Conversation language",
    "Инструкции": "Instructions",
    "Перетащите файлы сюда или нажмите, чтобы выбрать": "Drop files here or click to choose",
    "PDF, DOCX, TXT, MD. Ответы будут опираться на них":
        "PDF, DOCX, TXT, MD. Answers will be based on them",
    "Распознавание речи": "Speech recognition",
    "Не подходит: {0}. Нужны PDF, DOCX, TXT или MD.":
        "Not suitable: {0}. Use PDF, DOCX, TXT or MD.",
    "Включить на старте": "Turn on at start",
    "Слышит разговор и отвечает на вопросы из него":
        "Hears the conversation and answers questions from it",
    "Перед ответом ищет свежие данные в интернете":
        "Looks up fresh information on the web before answering",
    "Статьи": "Papers",
    "Перед ответом ищет научные статьи": "Finds research papers before answering",
    "Ответ едет полоской у камеры, как у телеведущих":
        "The answer moves in a strip near the camera, like on TV",
    "Включится": "Will turn on",
    "Выключено": "Off",
    "Прикреплено: {0}": "Attached: {0}",
    "Файлов пока нет": "No files yet",
    "Ключ не принят ({0}). Проверьте API-ключ в настройках.":
        "The key was not accepted ({0}). Check the API key in Settings.",
    "Не выбрана модель. Откройте настройки и выберите её.":
        "No model selected. Open Settings and choose one.",
    "Почини код: {0}":
        "Fix the code: {0}",
    "Готовлю карточки…":
        "Making cards…",
    "Сделать из этой сессии карточки для запоминания? Это один запрос к модели.":
        "Make study cards from this session? It takes one request to the model.",
    "Экспорт в Anki (.csv)":
        "Export to Anki (.csv)",
    "Авто-снимок работает, только пока окна скрыты от записи экрана":
        "Auto screenshot works only while the windows are hidden from screen capture",
    "Экран снимается сам, когда меняется":
        "The screen is captured when it changes",
    "Авто-снимок выключен":
        "Auto screenshot is off",
    "Карточки не готовы: {0}":
        "The cards are not ready: {0}",
    "карточка":
        "card",
    "карточки":
        "cards",
    "карточек":
        "cards",
    "В этой сессии пока нет ответов.":
        "This session has no answers yet.",
    "Модель не нашла, что запоминать в этой сессии.":
        "The model found nothing to memorize in this session.",
    "Готово, {0}: {1}":
        "Done, {0}: {1}",
    "Открыть папку":
        "Open folder",
    "Слишком много вывода, программа остановлена":
        "Too much output, the program was stopped",
    "Не закончилась за {0} с. Возможно, бесконечный цикл":
        "Did not finish in {0} s. It may be an endless loop",
    "Код не запущен: {0}":
        "The code was not run: {0}",
    "Для проверки JavaScript нужен Node.js, а его на компьютере нет: nodejs.org":
        "Checking JavaScript needs Node.js, which is not on this computer: nodejs.org",
    "Для проверки нужен Python, а его на компьютере нет: python.org":
        "Checking needs Python, which is not on this computer: python.org",
    "Остановлено":
        "Stopped",
    "Программа завершилась с кодом {0}":
        "The program exited with code {0}",
    "Открепить":
        "Unpin",
    "Закрепить вверху окна":
        "Pin to the top of the window",
    "Проверить ещё раз":
        "Check again",
    "Проверить код":
        "Check the code",
    "Починить":
        "Fix",
    "Проверяю…":
        "Checking…",
    "Экран снимается сам при изменении. Нажмите, чтобы выключить":
        "The screen is captured when it changes. Click to turn off",
    "Авто-снимок при изменении":
        "Auto screenshot on change",
    "Слежу за экраном":
        "Watching the screen",
    "Развернуть":
        "Expand",
    "Свернуть":
        "Collapse",
    "Снимки экрана":
        "Screenshots",
    "В начале сессии. Новый слайд или вопрос на экране сам уходит модели, каждый снимок — отдельный запрос":
        "Turns on with the session. A new slide or question on the screen goes to the model by itself; each screenshot is a separate request",
    "Проверять каждые":
        "Check every",
    "Снимать не чаще":
        "At most once per",
    "Один снимок за это время, даже если экран меняется чаще":
        "One screenshot in this time, even if the screen changes more often",
    "Чувствительность":
        "Sensitivity",
    "Высокая: новая строка или окно":
        "High: a new line or window",
    "Обычная: новый вопрос или слайд":
        "Normal: a new question or slide",
    "Низкая: сменился почти весь экран":
        "Low: most of the screen changed",
    "Модель сделает из сессии карточки «вопрос — ответ», это один запрос":
        "The model turns the session into question and answer cards; it takes one request",
    "Авто-снимок":
        "Auto capture",
    "Сам снимает экран, когда на нём новый слайд или вопрос":
        "Captures the screen when a new slide or question appears",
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
    "Скрыть":
        "Жасыру",
    "Думаю…":
        "Ойланудамын…",
    "Прозрачность":
        "Мөлдірлік",
    "Спросить…":
        "Сұрау…",
    "Убрать {0}":
        "{0} алып тастау",
    "Нажмите сочетание… Esc — отмена":
        "Пернелерді басыңыз… Esc — бас тарту",
    "Убрать":
        "Алып тастау",
    "Модель":
        "Модель",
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
    "Выбрать":
        "Таңдау",
    "Замечать скопированный текст во время сессии":
        "Сессия кезінде көшірілген мәтінді байқау",
    "Тот, на котором курсор":
        "Меңзер тұрған монитор",
    "Папка для файлов":
        "Файлдар қалтасы",
    "Снимать монитор":
        "Түсірілетін монитор",
    "Чёткость снимка":
        "Скриншот анықтығы",
    "Окно":
        "Терезе",
    "Скрывать окна {0} от записи экрана":
        "{0} терезелерін экран жазбасынан жасыру",
    "Размер шрифта":
        "Қаріп өлшемі",
    "Звук":
        "Дыбыс",
    "Основное устройство Windows":
        "Windows жүйесінің негізгі құрылғысы",
    "Облачное":
        "Бұлттық",
    "Пусто — ключ провайдера с тем же адресом":
        "Бос болса — мекенжайы бірдей провайдердің кілті",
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
    "Начать сессию":
        "Сессияны бастау",
    "Завершить":
        "Аяқтау",
    "Материалы":
        "Материалдар",
    "Документы ({0})":
        "Құжаттар ({0})",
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
    "Отвечать умной моделью":
        "Ақылды модельмен жауап беру",
    "Здесь появится ответ":
        "Жауап осы жерде шығады",
    "Дальше отвечает {0}":
        "Келесі жауап: {0}",
    "Снять экран и отправить":
        "Экранды түсіріп жіберу",
    "Вернуться в обычное окно":
        "Кәдімгі терезеге оралу",
    "{0} слов/мин":
        "{0} сөз/мин",
    " точек":
        " нүкте",
    " слов/мин":
        " сөз/мин",
    "Автовыбор модели":
        "Модельді автотаңдау",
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
    "Прокрутка":
        "Айналдыру",
    "Короткие фразы по 2–4 слова":
        "2–4 сөзден қысқа тіркестер",
    "Во всю полоску":
        "Бүкіл жолақ",
    "{0}, около 3 слов в строке":
        "{0}, жолда 3 сөздей",
    "Показ":
        "Көрсету",
    "Ширина текста":
        "Мәтін ені",
    "Отступ сверху":
        "Жоғарыдан шегініс",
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
    "Искать и по смыслу":
        "Мағынасы бойынша да іздеу",
    "Ищу статьи…":
        "Мақалалар ізделуде…",
    "Как у основной модели":
        "Негізгі модельдікіндей",
    "Каталог":
        "Каталог",
    "Материалы небольшие и уходят целиком: искать в них не нужно.":
        "Материалдар шағын, толық жіберіледі: оларда іздеудің қажеті жоқ.",
    "Монитор":
        "Монитор",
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
    "Ответ без научного поиска: {0}":
        "Ғылыми іздеусіз жауап: {0}",
    "Поиск по смыслу не ответил, ищу по словам":
        "Мағынасы бойынша іздеу жауап бермеді, сөздер бойынша іздеймін",
    "Поиск по смыслу: {0}. Остальное ищется по словам.":
        "Мағынасы бойынша іздеу: {0}. Қалғаны сөздер бойынша ізделеді.",
    "Пока искать негде: добавьте файлы на главной странице.":
        "Әзірге іздейтін жер жоқ: басты бетте файл қосыңыз.",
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
    "Звук и голос": "Дыбыс пен дауыс",
    "Поиск и файлы": "Іздеу мен файлдар",
    "Окно и клавиши": "Терезе мен пернелер",
    "Система": "Жүйе",
    "резервная {0}": "қосалқы {0}",
    "первые слова через {0} с": "алғашқы сөздер {0} с кейін",
    "из файлов: {0}": "файлдардан: {0}",
    "Остался один шаг: укажите адрес сервиса.": "Бір қадам қалды: сервис мекенжайын көрсетіңіз.",
    "Указать адрес": "Мекенжайды көрсету",
    "Голос: {0}. Откройте «Настройка» → «Звук и голос».":
        "Дауыс: {0}. «Баптау» → «Дыбыс пен дауыс» бөлімін ашыңыз.",
    "ответ через {0} с": "жауап {0} с кейін",
    "Остался один шаг: добавьте API-ключ.": "Бір қадам қалды: API кілтін қосыңыз.",
    "Добавить ключ": "Кілт қосу",
    "{0}: выберите модель": "{0}: модельді таңдаңыз",
    "Остался один шаг: выберите модель.": "Бір қадам қалды: модельді таңдаңыз.",
    "Выбрать модель": "Модель таңдау",
    "Клики проходят сквозь окно": "Басулар терезе арқылы өтеді",
    "Прозрачность (Ctrl + колесо мыши)": "Мөлдірлік (Ctrl + тінтуір дөңгелегі)",
    "Ещё": "Тағы",
    "Отвечает умная модель. Нажмите, чтобы выключить":
        "Ақылды модель жауап береді. Өшіру үшін басыңыз",
    "Новый разговор": "Жаңа әңгіме",
    "Отвечаю": "Жауап беріп жатырмын",
    "Жду команду голосом": "Дауыстық пәрмен күтудемін",
    "Слушаю разговор": "Әңгімені тыңдап тұрмын",
    "Не слушать звук": "Дыбысты тыңдамау",
    "Длина ответа": "Жауап ұзындығы",
    "Продолжить": "Жалғастыру",
    "Пауза": "Кідірту",
    "Дополнительно": "Қосымша",
    "Кто отвечает на вопросы. Выберите сервис, вставьте ключ и загрузите список моделей.":
        "Сұрақтарға кім жауап береді. Сервисті таңдап, кілтті қойыңыз да, модельдер тізімін жүктеңіз.",
    "API-ключ": "API кілті",
    "Чем меньше, тем быстрее первые слова ответа": "Аз ойланса, алғашқы сөздер тезірек келеді",
    "Адрес сервиса. Меняйте, только если он свой: подходит любой OpenAI-совместимый":
        "Сервис мекенжайы. Өз сервисіңіз болса ғана өзгертіңіз: OpenAI-мен үйлесімдінің бәрі жарайды",
    "Сколько ждать первых слов, прежде чем спросить резервную":
        "Қосалқы модельден сұрағанға дейін алғашқы сөздерді қанша күту керек",
    "Умную модель можно включить и вручную: кнопка с тремя точками в окне сессии.":
        "Ақылды модельді қолмен де қосуға болады: сессия терезесіндегі үш нүктелі түйме.",
    "Подбирать модель под задачу": "Модельді тапсырмаға қарай таңдау",
    "Быстрая отвечает на текст и речь, умная разбирает снимки экрана":
        "Жылдам модель мәтін мен сөзге жауап береді, ақылдысы скриншоттарды талдайды",
    "История и записи": "Тарих пен жазбалар",
    "Хранятся только на этом компьютере.": "Тек осы компьютерде сақталады.",
    "Сохранять историю": "Тарихты сақтау",
    "Сохранять запись сессии в файл": "Сессия жазбасын файлға сақтау",
    "Добавлять итог": "Қорытынды қосу",
    "Прошлые вопросы и ответы видны на экране «История»":
        "Бұрынғы сұрақтар мен жауаптар «Тарих» бетінде көрінеді",
    "Ответы и расшифровка разговора в формате .md": "Жауаптар мен әңгіме мәтіні .md пішімінде",
    "Краткий вывод в конце записи, ещё один запрос к модели":
        "Жазба соңындағы қысқа түйін, модельге тағы бір сұрау",
    "Текст ждёт в памяти и уходит модели только по вашей команде":
        "Мәтін жадта күтеді, модельге тек сіздің пәрменіңізбен жіберіледі",
    "Экономия ресурсов": "Ресурсты үнемдеу",
    "Окна не видны в Zoom, Teams и на записи. Проверить можно в «Помощи»":
        "Терезелер Zoom, Teams және жазбада көрінбейді. «Көмек» бөлімінде тексеруге болады",
    "Для слабого ноутбука: без анимаций, снимки экрана менее чёткие":
        "Әлсіз ноутбукке: анимациясыз, скриншоттар анықтығы төменірек",
    "Мелкий приглушённый текст без рамок, незаметный со стороны":
        "Жиексіз ұсақ күңгірт мәтін, сырттан байқалмайды",
    "Ответ едет полоской вверху экрана, под камерой, и взгляд остаётся на собеседнике.":
        "Жауап экранның жоғарғы жағында, камераның астында жылжиды, көзіңіз әңгімелесушіде қалады.",
    "Крупные буквы": "Ірі әріптер",
    "Начинать сессию с суфлёра": "Сессияны суфлерден бастау",
    "Вы читаете, и текст едет; вы молчите, и он стоит. Звук с микрофона уходит на распознавание":
        "Оқысаңыз, мәтін жылжиды, үндемесеңіз, тоқтайды. Микрофон дыбысы тануға жіберіледі",
    "Видно с вытянутой руки": "Қол созым жерден көрінеді",
    "Короткие фразы сменяются на одном месте, и глаза не бегают":
        "Қысқа фразалар бір орында ауысады, көз жүгірмейді",
    "Скорость": "Жылдамдық",
    "На ходу её меняет колесо мыши над полоской":
        "Жүріп тұрғанда жолақ үстінде тінтуір дөңгелегімен өзгереді",
    "Узкая колонка держит взгляд у камеры": "Тар баған көзді камера жанында ұстайды",
    "У каждой камеры свои монитор, место и ширина": "Әр камераның өз мониторы, орны мен ені бар",
    "Название профиля": "Профиль атауы",
    "От неё зависит размер букв": "Әріп өлшемі осыған байланысты",
    "Если камера не по центру: минус влево, плюс вправо":
        "Камера ортада болмаса: минус солға, плюс оңға",
    "Программа слышит разговор и отвечает на вопросы из него.":
        "Бағдарлама әңгімені естіп, ондағы сұрақтарға жауап береді.",
    "Слушать с начала сессии": "Сессия басынан тыңдау",
    "Отвечать самой, без вашей команды": "Пәрменсіз өзі жауап беру",
    "После каждой фразы собеседника. Ваши слова с микрофона ответа не вызывают":
        "Әңгімелесушінің әр сөзінен кейін. Микрофондағы өз сөзіңізге жауап берілмейді",
    "С микрофоном нужны наушники, иначе он услышит и собеседника":
        "Микрофонмен құлаққап керек, әйтпесе ол әңгімелесушіні де естиді",
    "Превращает речь в текст. Без неё программа не слышит":
        "Сөзді мәтінге айналдырады. Онсыз бағдарлама естімейді",
    "Скачается при первом использовании": "Алғаш қолданғанда жүктеледі",
    "Сервис распознавания может быть другим, чем у основной модели":
        "Тану сервисі негізгі модельдікінен басқа бола алады",
    "Речь не слышна — уменьшите. Мешает шум — увеличьте":
        "Сөз естілмесе, азайтыңыз. Шу кедергі болса, көбейтіңіз",
    "Сколько последних фраз модель видит вместе с вопросом":
        "Модель сұрақпен бірге соңғы неше фразаны көреді",
    "Скажите обращение и сразу, без паузы, команду или вопрос. Список команд — в «Помощи».":
        "Шақыру сөзін айтып, кідіріссіз пәрменді немесе сұрақты айтыңыз. Пәрмендер тізімі «Көмек» бөлімінде.",
    "Включать с начала сессии": "Сессия басынан қосу",
    "Пока режим включён, фразы с микрофона уходят на распознавание":
        "Режим қосулы кезде микрофондағы сөздер тануға жіберіледі",
    "Слово часто звучит в разговоре и мешает? Впишите своё":
        "Бұл сөз әңгімеде жиі кездесіп, кедергі ме? Өз сөзіңізді жазыңыз",
    "Перед ответом программа ищет по вашему вопросу и показывает источники. Текст вопроса или услышанная фраза уходит поисковику.":
        "Жауап алдында бағдарлама сұрағыңыз бойынша іздеп, дереккөздерді көрсетеді. Сұрақ мәтіні немесе естілген сөз іздеу жүйесіне жіберіледі.",
    "В окне сессии поиск включает и выключает глобус":
        "Сессия терезесінде іздеуді глобус қосып-өшіреді",
    "Работает и без поиска, если в вопросе есть адрес страницы":
        "Сұрақта бет мекенжайы болса, іздеусіз де жұмыс істейді",
    "Перед ответом программа ищет статьи и просит модель ссылаться только на них. Текст вопроса или услышанная фраза уходит каталогу.":
        "Жауап алдында бағдарлама мақалаларды тауып, модельден тек соларға сілтеме жасауды сұрайды. Сұрақ мәтіні немесе естілген сөз каталогқа жіберіледі.",
    "В окне сессии его включает и выключает шапочка": "Сессия терезесінде оны қалпақ қосып-өшіреді",
    "Ключ не нужен. На английском находится больше": "Кілт керек емес. Ағылшынша көбірек табылады",
    "Файлы добавляются на главной. Здесь — как искать в них ответ.":
        "Файлдар басты бетте қосылады. Мұнда олардан қалай іздеу керегі таңдалады.",
    "Учитывать прошлые сессии": "Бұрынғы сессияларды ескеру",
    "Подходящие места из сохранённых записей уходят модели вместе с вопросом":
        "Сақталған жазбалардың сәйкес жерлері сұрақпен бірге модельге жіберіледі",
    "Находит и сказанное другими словами. Файлы, записи сессий и вопросы уходят сервису поиска":
        "Басқа сөзбен айтылғанды да табады. Файлдар, сессия жазбалары мен сұрақтар іздеу сервисіне жіберіледі",
    "Сервис поиска": "Іздеу сервисі",
    "Обновлять автоматически": "Автоматты жаңарту",
    "Новая версия скачается сама и поставится при следующем запуске":
        "Жаңа нұсқа өзі жүктеліп, келесі іске қосқанда орнатылады",
    "Нажмите на сочетание, чтобы заменить его. Сочетания с одним Ctrl и стрелками работают, только пока окно сессии на экране, и не мешают другим программам, когда оно скрыто.":
        "Ауыстыру үшін тіркесімді басыңыз. Жалғыз Ctrl және көрсеткі пернелері бар тіркесімдер сессия терезесі экранда тұрғанда ғана жұмыс істейді, ол жасырын кезде басқа бағдарламаларға кедергі жасамайды.",
    "Изменения сохраняются сразу": "Өзгерістер бірден сақталады",
    "Защита выключена или не сработала: окно видно в записи. Проверьте переключатель в настройке, раздел «Окно и клавиши».":
        "Қорғау өшірулі немесе іске қосылмады: терезе жазбада көрінеді. Баптаудағы «Терезе мен пернелер» бөлімінен ауыстырғышты тексеріңіз.",
    "Как отвечать": "Қалай жауап беру керек",
    "Язык разговора": "Әңгіме тілі",
    "Инструкции": "Нұсқаулар",
    "Перетащите файлы сюда или нажмите, чтобы выбрать":
        "Файлдарды осында сүйреңіз немесе таңдау үшін басыңыз",
    "PDF, DOCX, TXT, MD. Ответы будут опираться на них":
        "PDF, DOCX, TXT, MD. Жауаптар соларға сүйенеді",
    "Распознавание речи": "Сөзді тану",
    "Не подходит: {0}. Нужны PDF, DOCX, TXT или MD.":
        "Жарамайды: {0}. PDF, DOCX, TXT немесе MD керек.",
    "Включить на старте": "Басында қосу",
    "Слышит разговор и отвечает на вопросы из него":
        "Әңгімені естіп, ондағы сұрақтарға жауап береді",
    "Перед ответом ищет свежие данные в интернете":
        "Жауап алдында интернеттен жаңа деректерді іздейді",
    "Статьи": "Мақалалар",
    "Перед ответом ищет научные статьи": "Жауап алдында ғылыми мақалаларды іздейді",
    "Ответ едет полоской у камеры, как у телеведущих":
        "Жауап камера жанындағы жолақпен жылжиды, теледидардағыдай",
    "Включится": "Қосылады",
    "Выключено": "Өшірулі",
    "Прикреплено: {0}": "Тіркелді: {0}",
    "Файлов пока нет": "Әзірге файл жоқ",
    "Ключ не принят ({0}). Проверьте API-ключ в настройках.":
        "Кілт қабылданбады ({0}). Баптаудағы API кілтін тексеріңіз.",
    "Не выбрана модель. Откройте настройки и выберите её.":
        "Модель таңдалмаған. Баптауды ашып, модельді таңдаңыз.",
    "Почини код: {0}":
        "Кодты түзет: {0}",
    "Готовлю карточки…":
        "Карточкалар дайындалуда…",
    "Сделать из этой сессии карточки для запоминания? Это один запрос к модели.":
        "Осы сессиядан жаттауға арналған карточкалар жасау керек пе? Бұл модельге бір сұрау.",
    "Экспорт в Anki (.csv)":
        "Anki-ге экспорт (.csv)",
    "Авто-снимок работает, только пока окна скрыты от записи экрана":
        "Автоскриншот терезелер экран жазбасынан жасырылғанда ғана жұмыс істейді",
    "Экран снимается сам, когда меняется":
        "Экран өзгергенде өзі түсіріледі",
    "Авто-снимок выключен":
        "Автоскриншот өшірулі",
    "Карточки не готовы: {0}":
        "Карточкалар дайын емес: {0}",
    "карточка":
        "карточка",
    "карточки":
        "карточка",
    "карточек":
        "карточка",
    "В этой сессии пока нет ответов.":
        "Бұл сессияда әзірге жауап жоқ.",
    "Модель не нашла, что запоминать в этой сессии.":
        "Модель бұл сессиядан жаттайтын ештеңе таппады.",
    "Готово, {0}: {1}":
        "Дайын, {0}: {1}",
    "Открыть папку":
        "Қалтаны ашу",
    "Слишком много вывода, программа остановлена":
        "Шығыс тым көп, бағдарлама тоқтатылды",
    "Не закончилась за {0} с. Возможно, бесконечный цикл":
        "{0} с ішінде аяқталмады. Шексіз цикл болуы мүмкін",
    "Код не запущен: {0}":
        "Код іске қосылмады: {0}",
    "Для проверки JavaScript нужен Node.js, а его на компьютере нет: nodejs.org":
        "JavaScript тексеру үшін Node.js керек, бұл компьютерде ол жоқ: nodejs.org",
    "Для проверки нужен Python, а его на компьютере нет: python.org":
        "Тексеру үшін Python керек, бұл компьютерде ол жоқ: python.org",
    "Остановлено":
        "Тоқтатылды",
    "Программа завершилась с кодом {0}":
        "Бағдарлама {0} кодымен аяқталды",
    "Открепить":
        "Бекітуді алу",
    "Закрепить вверху окна":
        "Терезенің жоғарғы жағына бекіту",
    "Проверить ещё раз":
        "Қайта тексеру",
    "Проверить код":
        "Кодты тексеру",
    "Починить":
        "Түзету",
    "Проверяю…":
        "Тексерілуде…",
    "Экран снимается сам при изменении. Нажмите, чтобы выключить":
        "Экран өзгергенде өзі түсіріледі. Өшіру үшін басыңыз",
    "Авто-снимок при изменении":
        "Өзгергенде автоскриншот",
    "Слежу за экраном":
        "Экранды бақылап тұрмын",
    "Развернуть":
        "Жаю",
    "Свернуть":
        "Жию",
    "Снимки экрана":
        "Скриншоттар",
    "В начале сессии. Новый слайд или вопрос на экране сам уходит модели, каждый снимок — отдельный запрос":
        "Сессиямен бірге қосылады. Экрандағы жаңа слайд немесе сұрақ модельге өзі жіберіледі, әр скриншот — бөлек сұрау",
    "Проверять каждые":
        "Тексеру аралығы",
    "Снимать не чаще":
        "Түсіру аралығы",
    "Один снимок за это время, даже если экран меняется чаще":
        "Экран жиірек өзгерсе де, осы уақытта бір скриншот",
    "Чувствительность":
        "Сезімталдық",
    "Высокая: новая строка или окно":
        "Жоғары: жаңа жол не терезе",
    "Обычная: новый вопрос или слайд":
        "Қалыпты: жаңа сұрақ не слайд",
    "Низкая: сменился почти весь экран":
        "Төмен: экранның көбі өзгерді",
    "Модель сделает из сессии карточки «вопрос — ответ», это один запрос":
        "Модель сессиядан «сұрақ — жауап» карточкаларын жасайды, бұл бір сұрау",
    "Авто-снимок":
        "Автоскриншот",
    "Сам снимает экран, когда на нём новый слайд или вопрос":
        "Экранда жаңа слайд не сұрақ пайда болса, өзі түсіреді",
}
