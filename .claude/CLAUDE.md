# EN-RU Translator Project

Streamlit-приложение для машинного перевода с английского на русский язык.

**Создан**: 2025-12-09
**Статус**: Production-ready с поддержкой NLLB-3.3B

---

## Обзор проекта

Локальный офлайн-переводчик EN→RU с поддержкой нескольких моделей.
Использует Hugging Face Transformers для стабильного инференса.

**Возможности**:
- Перевод текста вручную
- Загрузка файлов (.txt, .docx, .pdf)
- Выбор устройства (CPU/CUDA)
- Выбор модели перевода (3 модели)
- Скачивание результата перевода в DOCX

---

## Технологический стек

- **UI**: Streamlit >= 1.28.0
- **ML Backend**: Hugging Face Transformers (MarianMT, NLLB)
- **Модели**:
  - Helsinki-NLP/opus-mt-en-ru (быстрая)
  - facebook/nllb-200-distilled-600M (средняя)
  - facebook/nllb-200-3.3B (лучшее качество)
- **Токенизация текста**: NLTK (sent_tokenize)
- **Файлы**: python-docx, PyPDF2
- **Runtime**: PyTorch (CPU/CUDA), accelerate
- **Python**: 3.12.3 (venv)
- **GPU**: RTX 4080 12GB (рекомендуется для NLLB-3.3B)

---

## Структура проекта

```
en-ru-translator/
├── .claude/
│   └── CLAUDE.md           # Этот файл (память проекта)
├── .venv/                  # Виртуальное окружение Python
├── models/
│   └── opus-mt-en-ru-ct2/  # Конвертированная модель CTranslate2 (не используется)
├── src/
│   ├── __init__.py
│   ├── translator.py       # Класс Translator (multi-model)
│   ├── file_handlers.py    # Извлечение текста из файлов
│   ├── export_handlers.py  # Экспорт перевода в DOCX
│   └── app.py              # Streamlit приложение
├── tests/                  # Тесты (пока пусто)
└── requirements.txt        # Зависимости
```

---

## Ключевые компоненты

### src/translator.py

**Класс `Translator`** - основной компонент для перевода с поддержкой нескольких моделей:

```python
from src.translator import Translator, get_available_models

# Посмотреть доступные модели
print(get_available_models())

# Использование с разными моделями
t = Translator(model_key="nllb-3.3B", device="auto")  # Лучшее качество
t = Translator(model_key="nllb-600M", device="auto")  # Средняя
t = Translator(model_key="opus-mt", device="auto")    # Быстрая

result = t.translate("Hello, world!")
# -> "Привет, мир!"
```

**Доступные модели (MODEL_CONFIGS)**:
| Ключ | Модель | Качество | VRAM |
|------|--------|----------|------|
| opus-mt | Helsinki-NLP/opus-mt-en-ru | ⭐⭐⭐ | ~1 GB |
| nllb-600M | facebook/nllb-200-distilled-600M | ⭐⭐⭐⭐ | ~2 GB |
| nllb-3.3B | facebook/nllb-200-3.3B | ⭐⭐⭐⭐⭐ | ~8 GB |

**Особенности**:
- Автоматическая загрузка модели с HuggingFace Hub
- Кэширование моделей в `~/.cache/huggingface/hub/`
- Разбиение текста на предложения через NLTK sent_tokenize
- Адаптивный batch_size (уменьшается для текстов >5000 символов)
- Поддержка CPU и CUDA (device="auto" для автовыбора)
- Для NLLB-3.3B: torch_dtype=float16, device_map="auto"
- Beam search с защитой от повторений (no_repeat_ngram_size=3)
- Очистка CUDA памяти после каждого batch (torch.cuda.empty_cache())
- Финальная синхронизация GPU (torch.cuda.synchronize())

**Методы**:
- `__init__(model_key="nllb-3.3B", device="auto")` - инициализация
- `translate(text, batch_size=32)` - перевод текста
- `device` (property) - текущее устройство
- `model_name` (property) - отображаемое имя модели
- `model_quality` (property) - рейтинг качества

**Функции модуля**:
- `get_available_models()` - возвращает словарь доступных моделей

### src/file_handlers.py

**Функции извлечения текста из файлов**:

```python
from src.file_handlers import extract_text_from_file

text = extract_text_from_file(file_content, "document.pdf")
```

**Функции**:
- `extract_text_from_txt(content, encoding)` - .txt файлы
- `extract_text_from_docx(content)` - .docx файлы (python-docx)
- `extract_text_from_pdf(content)` - .pdf файлы (PyPDF2)
- `extract_text_from_file(content, filename)` - универсальная
- `get_supported_extensions()` - список форматов

### src/export_handlers.py

**Функции экспорта перевода в файлы**:

```python
from src.export_handlers import export_to_docx, generate_docx_filename

docx_bytes = export_to_docx(translated_text, "source.txt")
filename = generate_docx_filename()  # "translation_20251209_143052.docx"
```

**Функции**:
- `export_to_docx(text, source_filename)` - создаёт DOCX с форматированием
- `generate_docx_filename()` - генерирует имя файла с датой/временем

**Форматирование DOCX**:
- Заголовок "Перевод" с датой и временем
- Информация об исходном файле (если был загружен)
- Текст разбит на абзацы по `\n\n`
- Шрифт Times New Roman 12pt
- Футер "Переведено с помощью EN→RU Translator"

### src/app.py

**Streamlit приложение** с функциями:

- **Tabs**: "📝 Ввод текста" и "📁 Загрузка файла"
- **Sidebar**:
  - Выбор модели перевода (selectbox с качеством)
  - Описание и VRAM выбранной модели
  - Выбор устройства (auto/cpu/cuda)
  - Предупреждения для NLLB-3.3B на CPU
  - Статус загрузки модели
  - Информация о GPU
- **File upload**: поддержка .txt, .docx, .pdf
- **Preview**: превью первых 500 символов загруженного файла
- **Download**: кнопка скачивания результата как .docx с форматированием
- **GPU support**: автоопределение CUDA, предупреждение при недоступности

---

## Важные решения

### CTranslate2 vs HuggingFace Transformers

**Проблема**: CTranslate2 конвертация модели Helsinki-NLP/opus-mt-en-ru
даёт нестабильные результаты - повторяющийся вывод (зацикливание).

**Решение**: Используем оригинальную модель через HuggingFace Transformers.
Она медленнее CTranslate2, но работает стабильно.

**Папка models/opus-mt-en-ru-ct2/** содержит конвертированную модель,
но она НЕ используется из-за проблем со стабильностью.

### NLLB-3.3B и управление памятью

**Проблема**: CUDA OOM при переводе длинных текстов с NLLB-3.3B.

**Решения**:
1. `device_map="auto"` для автоматического распределения по GPU/CPU
2. `torch_dtype=torch.float16` для экономии памяти
3. Адаптивный batch_size=8 для текстов >5000 символов
4. `torch.cuda.empty_cache()` после каждого batch
5. `torch.cuda.synchronize()` в конце перевода
6. Определение устройства через `next(self.model.parameters()).device`

### Расположение моделей

Модели автоматически скачиваются и кэшируются:
- **Путь**: `~/.cache/huggingface/hub/`
- **NLLB-3.3B**: `models--facebook--nllb-200-3.3B/` (~17 GB)

---

## Зависимости (requirements.txt)

```
streamlit>=1.28.0
ctranslate2>=4.0.0       # Не используется (проблемы с моделью)
transformers>=4.35.0     # Основной backend
sentencepiece>=0.1.99
nltk>=3.8.0
sacremoses>=0.1.1        # Для MarianTokenizer
python-docx>=1.1.0       # Для .docx файлов
PyPDF2>=3.0.0            # Для .pdf файлов
accelerate               # Для device_map="auto"
torch (CUDA)
```

---

## Команды

### Активация окружения
```bash
source ~/projects/en-ru-translator/.venv/bin/activate
```

### Запуск Streamlit приложения
```bash
cd ~/projects/en-ru-translator/src
streamlit run app.py
```

### Запуск тестов (CLI)
```bash
cd ~/projects/en-ru-translator
python -c "from src.translator import Translator; t = Translator(model_key='opus-mt'); print(t.translate('Hello!'))"
```

---

## TODO

- [x] Создать Streamlit UI (app.py)
- [x] Добавить поддержку загрузки файлов (.txt, .docx, .pdf)
- [x] Добавить выбор устройства (CPU/CUDA)
- [x] Добавить кнопку скачивания результата
- [x] Экспорт в DOCX с форматированием
- [x] Добавить поддержку NLLB-200-3.3B (лучшее качество)
- [x] Выбор модели в UI
- [x] Оптимизация памяти GPU (empty_cache, адаптивный batch_size)
- [ ] Добавить тесты в tests/
- [ ] Добавить историю переводов
- [ ] Добавить поддержку RU→EN направления

---

## Changelog

### 2025-12-10 - NLLB-3.3B + GPU оптимизация

**Добавлено в translator.py**:
- Поддержка нескольких моделей через MODEL_CONFIGS
- NLLB_LANG_CODES для маппинга языков (eng_Latn, rus_Cyrl)
- Функция `get_available_models()`
- Класс Translator с параметром `model_key`
- Для NLLB-3.3B: torch_dtype=float16, device_map="auto"
- Адаптивный batch_size для длинных текстов (>5000 символов → batch_size=8)
- torch.cuda.empty_cache() после каждого batch
- torch.cuda.synchronize() в конце перевода
- Определение устройства через next(self.model.parameters()).device

**Обновлено в app.py**:
- Selectbox для выбора модели (opus-mt, nllb-600M, nllb-3.3B)
- Отображение качества модели (⭐), описания и VRAM
- Предупреждение при использовании NLLB-3.3B на CPU
- Кэширование load_translator(model_key, device)

**Установлено**:
- accelerate (для device_map="auto")

### 2025-12-09 (ночь) - Экспорт в DOCX

**Создано**:
- `src/export_handlers.py` - функции экспорта перевода в DOCX

**Функции export_handlers.py**:
- `export_to_docx(text, source_filename)` - создаёт DOCX документ
- `generate_docx_filename()` - генерирует имя файла с timestamp

**Форматирование DOCX**:
- Заголовок "Перевод" с датой и временем создания
- Информация об исходном файле (если был загружен)
- Текст разбивается на абзацы по двойным переносам (`\n\n`)
- Шрифт Times New Roman 12pt, выравнивание по ширине
- Футер "Переведено с помощью EN→RU Translator"

**Обновлено в app.py**:
- Кнопка скачивания теперь экспортирует .docx вместо .txt
- Имя файла: `translation_YYYYMMDD_HHMMSS.docx`
- MIME-тип: `application/vnd.openxmlformats-officedocument.wordprocessingml.document`

### 2025-12-09 (вечер) - Streamlit UI + загрузка файлов + GPU

**Создано**:
- `src/app.py` - полноценное Streamlit приложение
- `src/file_handlers.py` - функции извлечения текста из файлов

**Добавлено в app.py**:
- Tabs для выбора способа ввода (текст / файл)
- st.file_uploader с поддержкой .txt, .docx, .pdf
- Превью первых 500 символов загруженного файла
- Checkbox "Перевести весь текст"
- Кнопка скачивания результата
- Selectbox для выбора устройства (auto/cpu/cuda)
- Предупреждение при недоступности CUDA
- Отображение реального используемого устройства
- Информация о GPU при использовании CUDA

**Обновлено**:
- requirements.txt: добавлены python-docx, PyPDF2, sacremoses

### 2025-12-09 (день) - Инициализация проекта

**Создано**:
- Структура проекта (models/, src/, tests/)
- Виртуальное окружение .venv (Python 3.12.3)
- requirements.txt с зависимостями
- src/translator.py с классом Translator
- src/__init__.py

**Попытки с CTranslate2**:
- Конвертация модели в int8 - нестабильный вывод
- Конвертация в float16 - нестабильный вывод
- Конвертация без квантизации - нестабильный вывод
- **Вывод**: CTranslate2 не работает корректно с этой моделью

**Решение**:
- Переход на HuggingFace Transformers (MarianMTModel)
- Стабильный перевод подтверждён тестами

**Тестирование**:
```
EN: Hello, world! → RU: Привет, мир!
EN: How are you today? → RU: Как ты сегодня?
EN: Machine translation is amazing. → RU: Машинный перевод потрясающий.
```

---

## Ресурсы

- **Модели**:
  - https://huggingface.co/Helsinki-NLP/opus-mt-en-ru
  - https://huggingface.co/facebook/nllb-200-distilled-600M
  - https://huggingface.co/facebook/nllb-200-3.3B
- **Transformers docs**: https://huggingface.co/docs/transformers
- **Streamlit docs**: https://docs.streamlit.io/
- **NLTK**: https://www.nltk.org/
- **python-docx**: https://python-docx.readthedocs.io/
- **PyPDF2**: https://pypdf2.readthedocs.io/

---

**Последнее обновление**: 2025-12-10
