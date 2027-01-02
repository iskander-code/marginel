**English** · [Русский](README.ru.md) · [Қазақша](README.kk.md)

# Marginel

An AI assistant in the margin of your screen: it hears the conversation, sees the screen and answers in a small window on top of the others. Its windows stay out of screen recordings and screen sharing. Works with any OpenAI-compatible API.

The interface is available in English, Russian and Kazakh. Requires 64-bit Windows 10 version 2004 or later.

## Installation

Download the installer from the [latest release](https://github.com/storm98320/marginel/releases/latest) and run it. You don't need Python or administrator rights. The installer is not signed, so Windows may show a blue SmartScreen window: **More info** → **Run anyway**.

Settings, keys and history are stored in `%LOCALAPPDATA%\Marginel`, session files in `Documents\Marginel`. To uninstall, use Windows **Settings** → **Apps**.

Marginel updates itself: it checks GitHub for a new version and installs it at the next start. Nothing is installed during a session, and your settings are kept. To turn this off: **Settings** → **System**. Nothing about you is sent, but GitHub sees your IP address, as any website does.

## First setup

1. **Settings** → **Model**: choose a provider, paste an API key (not needed for Ollama), click **Load models** and pick a model. To answer questions about screenshots, it must understand images.
2. On the same tab, **Fallback models**: add one or two, preferably from another provider. The field for its key appears in the same place, with a **Get a key** button next to it.
3. **Audio and voice**: click **Load models** and pick a speech model. For Google Gemini the same key works. For Groq and other services, change the Base URL under **Advanced**.
4. On the **Home** screen, write your own instructions, choose the answer length and language, drop in files if you like, pick what to turn on at start, and click **Start session**.

Changes are saved right away. The interface language is under **Settings** → **Window and keys**: the app restarts by itself, or switches at the next start if a session is running.

## Answer speed

Most of the wait is the model thinking. By default Marginel asks it to think as little as possible (**Settings** → **Model** → **Reasoning**). Raise the level for hard problems. The time to the first words is shown next to the model name.

## Features

- **Teleprompter.** The window folds into a narrow strip at the top of the screen, under the camera, and the answer scrolls by itself. The mouse wheel changes the speed; click the strip and press Space to pause. The usual speed and the strip size are in Settings. To keep your eyes near the camera, Settings also has a narrow text column (about 3 words per line), short phrases of 2–4 words that replace each other in one place, large letters and a gap from the top of the screen.
- **Questions without leaving the teleprompter.** Rest the mouse on the strip or press Ctrl+Alt+A: a panel slides out with a question field and buttons for audio, voice control, a screenshot, pause, following your voice and the normal window. Enter sends, Esc closes the panel and returns the keyboard to the program you were typing in.
- **Teleprompter that follows your voice.** The button on the strip or Ctrl+Alt+F: the text moves as you read, stops when you are silent and catches up if you skip a part. Recognition arrives every few seconds; in between, Marginel keeps your pace. It needs the speech model from **Audio and voice** and uses up its limit while the teleprompter is open. Without recognition the text moves at its normal speed.
- **Teleprompter profiles.** Three sets of monitor, position and width for different cameras. Switch them in Settings or with Ctrl+Alt+P; fine-tune the position with the keys that move the window.
- **Voice control.** Say “alright” and, without a pause, a command: “Alright, look at the screen”, “open the teleprompter”, “faster”, “speed 150”, “next answer”, “copy the code”. Any other words become a question. Commands work in English, Russian and Kazakh; the full list is in Help, and the call word can be changed in Settings. It works only at the start of a phrase and does nothing on its own; if it comes up often in your conversations, choose a rarer one. It needs a speech model from the Audio section. While voice control is on, microphone phrases are sent to speech recognition and use up its limit. Speech not addressed to the app is not saved, unless the microphone is selected in Audio.
- **Web search.** The globe button turns it on: Marginel searches DuckDuckGo (no key needed) or Tavily (your key) before answering, and shows up to three sources under the answer. When it is off, nothing is searched, unless you ask by voice: “Alright, search …”. Links in a question or in copied text are opened and read even when search is off; you can turn this off in Settings. Pages that need a sign-in or are built entirely by scripts cannot be read.
- **Scholar search.** The cap button: before answering, Marginel looks for papers in OpenAlex and Semantic Scholar; no key is needed. The model is asked to cite only what was found, for example [Smith et al., 2024], but still check its words against the paper: it sees only abstracts. Cards under the answer have the PDF, DOI, a Google Scholar link and a citation in APA or BibTeX. By voice: “Alright, find papers …”. English finds more. Free catalogues have limits; if a catalogue does not respond, you get the answer without papers.
- **Code check.** Python and JavaScript in an answer have a **Check the code** link: the code runs on your computer for up to 5 seconds, and the output or the error appears under it. **Fix** sends the error back to the model. Python or Node.js must be installed. The code runs with reduced rights and cannot change or delete your files, but it can read them and use the network, so look at it before running.
- **Auto screenshot.** When a new slide or question appears, the screen is captured and sent by itself. It is off by default: turn it on with the tile on the home screen or in the three-dot menu; interval and sensitivity are in Settings → Window and keys. Repeated pictures and playing video are not sent. Every screenshot is a request to the model.
- **Pinned answers.** The pin under an answer keeps it at the top of the window while you ask more. Up to two at once; they disappear with the conversation.
- **Cards for Anki.** The **Export to Anki (.csv)** button in History, in the three-dot menu and after a session makes question and answer cards with one request and saves them to `Documents\Marginel`. Check the cards before learning them: the model can be wrong.
- **Saving resources.** For a slow laptop or battery power, turn on “Save resources” in Settings → Window and keys: no animations, the teleprompter refreshes less often, screenshots are smaller.
- **Model routing.** A fast model answers text and speech; a smart one answers screenshots and the questions that follow them. You can turn the smart model on by hand in the three-dot menu. Screenshots are never sent to the fast model. Turn it on in **Settings** → **Model**; when it is off, one model does everything.
- **Fallback models.** On a rate limit (429), a timeout or another failure, the same question goes to the next model. The failed one rests for about a minute, or for as long as the server asked.
- **Several screenshots.** Up to three in one question. They stay in the conversation, so you can ask follow-up questions.
- **Clipboard.** Text copied during a session waits in memory and is sent to the model only when you press the hotkey. Copies marked by a password manager are skipped.
- **Materials.** PDF, DOCX, TXT, MD. Small files are sent whole; from large ones, the relevant fragments are picked. Normally the search is by words and runs on your computer. Under **Settings** → **Search and files** you can add search by meaning: it also finds what is said in other words and uses your provider's embeddings. The results are kept on your computer and are not computed again until the file changes; if the service does not respond, search by words remains. Past sessions are turned on in the same place: Marginel takes matching passages from their records. The number of fragments sent with a question is shown under the answer. Scans are read offline by the text recognition built into Windows; the document's language must be installed in Windows.
- **Audio.** Computer sound, microphone or both. When you change headphones, capture switches by itself.
- **Session record.** After a session, an .md file with the answers, transcript and summary appears in `Documents\Marginel`.

## Hotkeys

| Keys | Action |
|---|---|
| Ctrl+\ | Show or hide the windows |
| Ctrl+Enter | Capture the screen and send it with the screenshots added so far |
| Ctrl+Alt+S | Add a screenshot without sending |
| Ctrl+Alt+V | Explain the copied text |
| Ctrl+Alt+A | Type a question |
| Ctrl+Shift+L | Listen to audio |
| Ctrl+Alt+M | Voice control |
| Ctrl+Alt+D | Done speaking: carry out what was said without waiting for a pause |
| Ctrl+Alt+G | Turn web search on or off |
| Ctrl+Alt+H | Turn scholar search on or off |
| Ctrl+M | Click-through |
| Ctrl+Alt+Enter | Window size |
| Ctrl+Shift+T | Teleprompter: a strip at the top of the screen |
| Ctrl+Shift+Space | Pause the teleprompter |
| Ctrl+Alt+F | Teleprompter follows your voice |
| Ctrl+Alt+P | Next teleprompter profile |
| Ctrl+[ / Ctrl+] | Previous / next answer; in the teleprompter, slower / faster |
| Ctrl+Shift+Up / Down | Scroll the answer |
| Ctrl+Alt+C | Copy the code; press again for the next block |
| Ctrl+Alt+Up / Down | Less / more transparent. Also: Ctrl + mouse wheel over the session window, or its half-circle button |
| Ctrl+arrows | Move the window |
| Ctrl+Shift+E | Clear the conversation from the screen and hide the windows |

The session window is a chat: the whole conversation runs in one column, with copy and answer-again buttons under each answer. The button at the top or a double click on the top bar changes the size; drag the bottom right corner for an exact one. Shift+Enter starts a new line.

Enter in an empty field sends the added screenshots or answers what was heard.

While Marginel is running, these key combinations do not reach other programs. Those with Ctrl alone or with arrows are taken only while the session window is on screen: hide it (Ctrl+\) and they work everywhere again. You can change any of them in Settings.

## What stays visible

- All windows, lists and tooltips are hidden from capture. **The tray icon is visible** in a recording of the whole screen; move it to the hidden icons in Windows.
- The process is visible in Task Manager. The app does not disguise it.
- A camera and some capture programs get around the protection. Test your program beforehand: **Help** → **Check**.

## Your data

- Questions, screenshots, phrases from the conversation and fragments of materials go to the provider you chose. If it does not answer, the fallback one receives the same. With cloud speech recognition, audio is sent too. The session summary is one more request.
- When web search is on, the text of your question, and the phrase heard if audio is on, goes to the search engine you chose: DuckDuckGo or Tavily. When a link is read, its site sees your IP address, and the page text goes to the model's provider. Screenshots and materials are not sent to the search engine.
- With scholar search on, the text of your question, and the phrase heard if audio is on, goes to the catalogue you chose. By default that is both OpenAlex and Semantic Scholar. The catalogue sees your IP address. Screenshots and materials are not sent to it.
- With search by meaning on, every fragment of large files and, if past sessions are on, of all .md records in the sessions folder goes to the embeddings provider you chose. After that, each question goes there too, together with what was heard recently. Only numbers, without text, are kept on your computer, in the `rag_cache` folder next to the settings. Without search by meaning, only the matching fragments go to the model provider.
- While the teleprompter is open and follows your voice, microphone audio is sent for recognition. What you say is compared with the text and is not saved, unless the microphone is selected under **Audio and voice**.
- While auto screenshot is on and the session window is visible, every new picture on the chosen monitor goes to the model's provider without asking. Comparison happens on your computer.
- Questions, answers and transcripts are stored as plain text on your computer, in the folders listed under Installation. Screenshots and audio are not saved. Turning history off in Settings also turns off the .md files. Clearing the conversation removes it from the screen but not from these folders; deleting on the History screen does not touch the .md files.
- In many countries, recording and transcribing other people requires their consent, and assistants like this are often forbidden in exams and interviews. Following the rules is up to you.

## Troubleshooting

- **Voice control doesn't notice that you finished:** press Ctrl+Alt+D.
- **Speech is not recognized:** lower the **Volume threshold** (**Audio and voice** → **Advanced**). If phrases don't end because of background noise, raise it.
- **Answers repeat your own words:** use headphones with the microphone, otherwise it hears the other person too.
- **Error 429:** add a fallback model or turn off automatic answers after every phrase.
- **Internal error:** see `%LOCALAPPDATA%\Marginel\app.log` for details.

## Running from source

For those who would rather not install the ready-made app. Requires Python 3.10+. In PowerShell, from the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Settings and history are then kept in the project folder. Offline speech recognition is available only this way; the model is downloaded on first use:

```powershell
.\.venv\Scripts\python.exe -m pip install faster-whisper
```

## How to release

For the maintainer. Installed apps update themselves, so a published version reaches every user.

1. Set the new number in `core/version.py`, for example `APP_VERSION = "2.4.2"`.
2. In `CHANGELOG.md`, rename `## Unreleased` to `## 2.4.2 — 2027-01-31`. This text becomes the release description.
3. Commit, push to `main` and wait for the green check in **Actions** → **CI**.
4. Push the tag:

```powershell
git tag v2.4.2
git push origin v2.4.2
```

GitHub runs the tests, builds the installer and publishes it with `SHA256SUMS.txt`. If the tag, the version and the changelog disagree or a test fails, nothing is published.

To try a build without publishing: **Actions** → **Release** → **Run workflow**, leave **Publish** off and download the files from the finished run. To build on your own computer: `packaging\build.ps1`.

## License

[GPL-3.0](LICENSE). You may use, change and share the code, but modified versions you distribute must stay open under the same license.
