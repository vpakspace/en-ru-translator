# 🌐 Переводчик EN→RU (офлайн)

Локальный переводчик с английского на русский язык на базе нейросетевой модели Helsinki-NLP/opus-mt-en-ru. Работает полностью офлайн после первой загрузки модели, поддерживает GPU-ускорение.

## ✨ Возможности

- **Офлайн-перевод** — после загрузки модели интернет не требуется
- **GPU-ускорение** — поддержка NVIDIA CUDA для быстрого перевода
- **Загрузка файлов** — поддержка форматов .txt, .docx, .pdf
- **Экспорт в DOCX** — сохранение перевода в Word-формат с форматированием
- **Веб-интерфейс** — удобный UI на Streamlit

## 📋 Системные требования

| Компонент | Минимум | Рекомендуется |
|-----------|---------|---------------|
| ОС | Ubuntu 20.04+ / WSL2 | Ubuntu 22.04 / WSL2 |
| Python | 3.10+ | 3.11 |
| RAM | 4 ГБ | 8 ГБ |
| VRAM (GPU) | — | 4+ ГБ (NVIDIA) |
| Диск | 2 ГБ | 5 ГБ |

## 🚀 Установка

### 1. Клонирование или создание проекта
```bash
mkdir -p ~/projects/en-ru-translator
cd ~/projects/en-ru-translator
```

### 2. Создание виртуального окружения
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Установка зависимостей

**Вариант A: Только CPU (проще, но медленнее)**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Вариант B: С поддержкой GPU (рекомендуется для NVIDIA)**
```bash
pip install --upgrade pip
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
```

### 4. Проверка установки
```bash
python -c "import torch; print(f'PyTorch: {torch.__version__}')"
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}')"
```

## ▶️ Запуск
```bash
cd ~/projects/en-ru-translator
source .venv/bin/activate
streamlit run src/app.py
```

Откроется в браузере: **http://localhost:8501**

## 📖 Использование

### Перевод текста
1. Вкладка **"📝 Ввод текста"** → введите текст → **"Перевести"**

### Перевод файлов
1. Вкладка **"📁 Загрузка файла"** → загрузите .txt/.docx/.pdf → **"Перевести файл"**

### Выбор устройства
В боковой панели: **Auto** (авто) / **CPU** / **CUDA** (GPU)

## 📁 Структура проекта
```
en-ru-translator/
├── .venv/                  # Виртуальное окружение
├── src/
│   ├── app.py              # Streamlit-интерфейс
│   ├── translator.py       # Класс переводчика
│   ├── file_handlers.py    # Извлечение текста из файлов
│   └── export_handlers.py  # Экспорт в DOCX
├── requirements.txt
└── README.md
```

## 🔧 Настройка GPU в WSL2

1. Установите [NVIDIA Driver](https://www.nvidia.com/drivers) **в Windows** (не в WSL!)
2. Проверьте в WSL: `nvidia-smi`
3. Опционально — файл `%UserProfile%\.wslconfig`:
```ini
[wsl2]
memory=12GB
swap=4GB
```

## ❓ Решение проблем

### CUDA недоступна
```bash
pip uninstall torch torchvision torchaudio -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
```

### Медленный первый запуск
Модель (~300 МБ) загружается один раз и кэшируется в `~/.cache/huggingface/`

## 📊 Производительность

| Устройство | Скорость |
|------------|----------|
| CPU | 2-5 сек/предложение |
| RTX 4080 | 0.1-0.3 сек/предложение |

## 📄 Лицензия

Модель [Helsinki-NLP/opus-mt-en-ru](https://huggingface.co/Helsinki-NLP/opus-mt-en-ru) — **Apache 2.0**
