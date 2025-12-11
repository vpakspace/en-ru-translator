"""
Streamlit-приложение для перевода текста с английского на русский язык.

Поддерживает несколько моделей перевода:
- Helsinki-NLP/opus-mt-en-ru: быстрая, лёгкая модель
- facebook/nllb-200-distilled-600M: средняя модель NLLB
- facebook/nllb-200-3.3B: лучшее качество перевода

Поддерживает:
- Ввод текста вручную
- Загрузку файлов (.txt, .docx, .pdf)
- Выбор устройства (CPU/GPU)
- Выбор модели перевода
- Скачивание результата перевода

Запуск:
    streamlit run src/app.py
"""

import time

import streamlit as st
import torch

from translator import Translator, get_available_models
from file_handlers import extract_text_from_file, get_supported_extensions
from export_handlers import export_to_docx, generate_docx_filename


# =============================================================================
# Конфигурация страницы Streamlit
# =============================================================================
# Настраиваем заголовок вкладки браузера и layout страницы
st.set_page_config(
    page_title="Переводчик EN→RU",
    page_icon="🌐",
    layout="centered"
)


# =============================================================================
# Кэширование модели переводчика
# =============================================================================
# @st.cache_resource гарантирует, что модель загружается только один раз
# при первом запуске с данным устройством и моделью. При смене устройства
# или модели переводчик перезагружается.
@st.cache_resource
def load_translator(model_key: str, device: str) -> Translator:
    """
    Загружает и кэширует переводчик для указанной модели и устройства.

    Функция кэшируется по параметрам model_key и device. При изменении
    любого из них модель загружается заново.

    Args:
        model_key: Ключ модели ("opus-mt", "nllb-600M", "nllb-3.3B").
        device: Устройство для инференса ("auto", "cpu", "cuda").

    Returns:
        Translator: Экземпляр переводчика, готовый к использованию.
    """
    return Translator(model_key=model_key, device=device)


# =============================================================================
# Sidebar — выбор модели, устройства и статус
# =============================================================================
with st.sidebar:
    st.header("⚙️ Настройки")

    # -------------------------------------------------------------------------
    # Выбор модели перевода
    # -------------------------------------------------------------------------
    st.markdown("**Модель перевода:**")

    # Получаем список доступных моделей
    available_models = get_available_models()

    # Создаём список опций для selectbox
    model_options = {
        key: f"{config['display_name']} {config['quality']}"
        for key, config in available_models.items()
    }

    # Selectbox для выбора модели (по умолчанию nllb-3.3B)
    selected_model = st.selectbox(
        label="Выберите модель:",
        options=list(model_options.keys()),
        format_func=lambda x: model_options[x],
        index=2,  # По умолчанию "nllb-3.3B" (индекс 2)
        help="Выберите модель. NLLB-3.3B — лучшее качество, но требует GPU."
    )

    # Показываем описание выбранной модели
    model_config = available_models[selected_model]
    st.caption(f"📝 {model_config['description']}")
    st.caption(f"💾 VRAM: {model_config['vram_required']}")

    st.markdown("---")

    # -------------------------------------------------------------------------
    # Выбор устройства для инференса
    # -------------------------------------------------------------------------
    st.markdown("**Устройство:**")

    # Проверяем доступность CUDA для отображения в интерфейсе
    cuda_available = torch.cuda.is_available()

    # Создаём список опций с пояснениями
    device_options = {
        "auto": "Auto (автовыбор)",
        "cpu": "CPU (процессор)",
        "cuda": f"CUDA (GPU) {'✅' if cuda_available else '❌ недоступно'}"
    }

    # Selectbox для выбора устройства
    selected_device = st.selectbox(
        label="Выберите устройство:",
        options=list(device_options.keys()),
        format_func=lambda x: device_options[x],
        index=0,  # По умолчанию "auto"
        help="Auto — автоматически выбирает GPU если доступен, иначе CPU"
    )

    # Предупреждение если выбрана CUDA, но она недоступна
    if selected_device == "cuda" and not cuda_available:
        st.warning(
            "⚠️ CUDA недоступна на этом устройстве. "
            "Будет использован CPU."
        )
        # Переопределяем на CPU
        actual_device = "cpu"
    else:
        actual_device = selected_device

    # Предупреждение для больших моделей на CPU
    if selected_model == "nllb-3.3B" and actual_device == "cpu":
        st.warning(
            "⚠️ NLLB-3.3B на CPU будет работать очень медленно. "
            "Рекомендуется GPU с 8+ GB VRAM."
        )

    st.markdown("---")

    # -------------------------------------------------------------------------
    # Информация о модели и статус загрузки
    # -------------------------------------------------------------------------
    st.header("ℹ️ Статус")

    # Отображаем название модели
    st.markdown("**Выбранная модель:**")
    st.code(model_config["name"], language=None)

    # Качество модели
    st.markdown(f"**Качество:** {model_config['quality']}")

    # Статус загрузки модели
    st.markdown("**Статус:**")

    # Пытаемся загрузить модель и отобразить статус
    translator = None
    try:
        with st.spinner(f"Загрузка {model_config['display_name']}..."):
            translator = load_translator(selected_model, actual_device)
        st.success("✅ Модель загружена")

        # Показываем реальное используемое устройство
        st.markdown(f"**Используется:** `{translator.device.upper()}`")

        # Показываем информацию о GPU если используется CUDA
        if translator.device == "cuda":
            gpu_name = torch.cuda.get_device_name(0)
            st.markdown(f"**GPU:** `{gpu_name}`")

    except Exception as e:
        st.error(f"❌ Ошибка загрузки: {e}")

    # Информация о примерном времени перевода
    st.markdown("---")
    st.markdown("**Примерное время перевода:**")

    # Время зависит от устройства и модели
    if translator and translator.device == "cuda":
        if selected_model == "nllb-3.3B":
            st.markdown("""
            - Короткий текст: ~1 сек
            - Средний текст: ~3-5 сек
            - Длинный текст: ~10-20 сек
            """)
        else:
            st.markdown("""
            - Короткий текст: ~0.3 сек
            - Средний текст: ~1-2 сек
            - Длинный текст: ~3-5 сек
            """)
    else:
        st.markdown("""
        - Короткий текст: ~1-3 сек
        - Средний текст: ~5-15 сек
        - Длинный текст: ~30+ сек
        """)

    # Дополнительная информация
    st.markdown("---")
    st.markdown("**Поддерживаемые форматы:**")
    st.markdown("`.txt`, `.docx`, `.pdf`")


# =============================================================================
# Основной интерфейс приложения
# =============================================================================
# Заголовок страницы
st.title("🌐 Переводчик EN→RU (офлайн)")

# Краткое описание
st.markdown("""
Введите текст на английском языке или загрузите файл для перевода.
""")

# -----------------------------------------------------------------------------
# Tabs для выбора способа ввода
# -----------------------------------------------------------------------------
tab_text, tab_file = st.tabs(["📝 Ввод текста", "📁 Загрузка файла"])

# Переменная для хранения текста для перевода
text_to_translate = ""

# -----------------------------------------------------------------------------
# Tab 1: Ввод текста вручную
# -----------------------------------------------------------------------------
with tab_text:
    with st.form(key="text_translation_form"):
        # Поле для ввода текста
        input_text = st.text_area(
            label="Текст на английском:",
            placeholder="Enter your English text here...",
            height=200,
            help="Введите текст, который хотите перевести на русский язык"
        )

        # Кнопка отправки формы
        text_submit = st.form_submit_button(
            label="🔄 Перевести",
            use_container_width=True
        )

    # Обработка нажатия кнопки
    if text_submit:
        if not input_text or not input_text.strip():
            st.warning("⚠️ Пожалуйста, введите текст для перевода.")
        else:
            text_to_translate = input_text

# -----------------------------------------------------------------------------
# Tab 2: Загрузка файла
# -----------------------------------------------------------------------------
with tab_file:
    # File uploader для поддерживаемых форматов
    uploaded_file = st.file_uploader(
        label="Выберите файл:",
        type=get_supported_extensions(),
        help="Поддерживаются форматы: .txt, .docx, .pdf"
    )

    # Если файл загружен — извлекаем текст
    if uploaded_file is not None:
        try:
            # Читаем содержимое файла
            file_content = uploaded_file.read()

            # Извлекаем текст с помощью file_handlers
            extracted_text = extract_text_from_file(
                file_content,
                uploaded_file.name
            )

            # Показываем информацию о файле
            st.success(f"✅ Файл загружен: {uploaded_file.name}")
            st.info(f"📊 Извлечено символов: {len(extracted_text)}")

            # Показываем превью первых 500 символов с возможностью редактирования
            st.markdown("**Превью текста (первые 500 символов):**")

            # Форма для редактирования и перевода
            with st.form(key="file_translation_form"):
                # Текстовое поле с превью (можно редактировать)
                preview_length = min(500, len(extracted_text))
                preview_text = extracted_text[:preview_length]
                if len(extracted_text) > 500:
                    preview_text += "..."

                # Показываем превью
                st.text_area(
                    label="Превью:",
                    value=preview_text,
                    height=150,
                    disabled=True
                )

                # Checkbox для перевода всего текста или только превью
                translate_full = st.checkbox(
                    "Перевести весь текст",
                    value=True,
                    help="Если выключено — переведётся только превью (500 символов)"
                )

                # Кнопка перевода
                file_submit = st.form_submit_button(
                    label="🔄 Перевести файл",
                    use_container_width=True
                )

            # Обработка нажатия кнопки
            if file_submit:
                if translate_full:
                    text_to_translate = extracted_text
                else:
                    text_to_translate = extracted_text[:500]

        except Exception as e:
            st.error(f"❌ Ошибка при чтении файла: {e}")

# -----------------------------------------------------------------------------
# Выполнение перевода (общее для обоих табов)
# -----------------------------------------------------------------------------
if text_to_translate:
    if translator is None:
        st.error("❌ Модель не загружена. Перезагрузите страницу.")
    else:
        # Выполняем перевод с индикатором загрузки
        with st.spinner("🔄 Перевод..."):
            # Засекаем время для отображения статистики
            start_time = time.time()

            try:
                # Вызываем метод перевода
                translated_text = translator.translate(text_to_translate)

                # Вычисляем время выполнения
                elapsed_time = time.time() - start_time

                # Отображаем результат перевода
                st.markdown("---")
                st.markdown("### 📄 Результат перевода:")
                st.text_area(
                    label="Текст на русском:",
                    value=translated_text,
                    height=200,
                    disabled=True,
                    help="Переведённый текст на русском языке"
                )

                # Показываем статистику перевода
                col1, col2 = st.columns(2)
                with col1:
                    st.info(f"⏱️ Время: {elapsed_time:.2f} сек")
                with col2:
                    st.info(f"📊 Символов: {len(translated_text)}")

                # -------------------------------------------------------------
                # Кнопка скачивания результата в формате DOCX
                # -------------------------------------------------------------
                # Определяем имя исходного файла (если был загружен файл)
                source_name = None
                if uploaded_file is not None:
                    source_name = uploaded_file.name

                # Генерируем DOCX документ с форматированием
                docx_bytes = export_to_docx(
                    text=translated_text,
                    source_filename=source_name
                )

                # Генерируем имя файла с датой и временем
                docx_filename = generate_docx_filename()

                # Кнопка скачивания DOCX
                st.download_button(
                    label="📥 Скачать перевод (.docx)",
                    data=docx_bytes,
                    file_name=docx_filename,
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )

            except Exception as e:
                # Обработка ошибок перевода
                st.error(f"❌ Ошибка перевода: {e}")


# =============================================================================
# Footer
# =============================================================================
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: gray;'>"
    "Powered by Helsinki-NLP & Meta NLLB • "
    "Hugging Face Transformers"
    "</div>",
    unsafe_allow_html=True
)
