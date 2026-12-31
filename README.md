<p align="center">
  <img src="assets/pivac-banner.svg" alt="PIVAC BETA — Personal Immersive VR Assistant & Companion" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/codboy-labs/PIVAC-BETA/releases/tag/v1.0.0-beta.1">⬇️ Скачать PIVAC.BETA.exe · Beta 1.0.0</a>
  &nbsp;•&nbsp; 🪟 Windows 10/11
  &nbsp;•&nbsp; 🎮 Meta Quest 2 / 3 / 3S
  &nbsp;•&nbsp; 🌐 Русский / English
</p>

<p align="center">🇷🇺 Русский &nbsp;|&nbsp; <a href="README.en.md">🇬🇧 English</a></p>

# PIVAC BETA

**Personal Immersive VR Assistant & Companion** — помощник для владельцев Meta Quest 2, Quest 3 и Quest 3S.

Версия: **1.0.0-beta.1**. Однофайловое приложение Windows 10/11 включает ADB с USB-библиотеками и интерфейс на русском и английском языках.

## 🚀 Запуск

Скачайте [PIVAC.BETA.exe из релиза 1.0.0-beta.1](https://github.com/codboy-labs/PIVAC-BETA/releases/download/v1.0.0-beta.1/PIVAC.BETA.exe) и откройте его. Python и отдельная установка ADB не требуются.


## ✨ Основные возможности

- PIVAC Ready показывает состояние Quest, заряд, свободное место и версию Android.
- Диагностика ADB и подключённого шлема с отчётом без серийного номера и пути к ADB.
- Проверка выбранного APK, сравнение архитектур с Quest и локальная сверка SHA-256.
- Установка APK только после отдельного подтверждения пользователя.
- Инструменты Quest: список пользовательских приложений и подтверждаемое удаление, Wi-Fi ADB, копирование выбранных OBB-файлов, снимки экрана и сведения о батарее, памяти и хранилище.
- Сообщества и проверенные ссылки.

## 🔐 Безопасность и ограничения

APK-проверки не доказывают безопасность приложения. Совпадение SHA-256 подтверждает только совпадение с указанным хэшем. Проверка на физическом шлеме нужна для подтверждения работы ADB и установки.

Удаление приложений, включение Wi-Fi ADB и копирование OBB требуют отдельного подтверждения. Новые инструменты рассчитаны на подключённый и разрешённый Quest 2, Quest 3 или Quest 3S.

## 🧪 Тесты

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 🛠️ Пересборка EXE

Сборка использует `PIVAC BETA.spec`: в EXE включены необходимые для интерфейса Qt Widgets-компоненты и ADB-файлы, а неиспользуемые Qt-модули и Android-утилиты исключены.

```powershell
python -m PyInstaller --noconfirm --clean "PIVAC BETA.spec"
```

## ⚖️ Лицензия

MIT-лицензия в [LICENSE](LICENSE) распространяется на код и документацию PIVAC, за исключением компонентов со своими условиями. Перед повторным использованием проверьте [описание сторонних компонентов и области лицензии](THIRD-PARTY-NOTICES.md).
