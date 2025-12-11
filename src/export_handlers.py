"""
Модуль для экспорта переведённого текста в различные форматы.

Поддерживаемые форматы:
- .docx — документ Microsoft Word с форматированием

Пример использования:
    >>> from export_handlers import export_to_docx
    >>> docx_bytes = export_to_docx("Привет, мир!", "source.txt")
    >>> with open("result.docx", "wb") as f:
    ...     f.write(docx_bytes)
"""

import io
from datetime import datetime
from typing import Optional

from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE


def export_to_docx(
    text: str,
    source_filename: Optional[str] = None
) -> bytes:
    """
    Экспортирует текст в формат DOCX с базовым форматированием.

    Создаёт документ Word с:
    - Заголовком "Перевод" и датой/временем
    - Информацией об исходном файле (если указан)
    - Текстом перевода, разбитым на абзацы
    - Читаемым шрифтом Times New Roman 12pt

    Args:
        text: Переведённый текст для экспорта.
        source_filename: Имя исходного файла (опционально).
                         Если указано, добавляется в документ.

    Returns:
        Содержимое DOCX файла в байтах.

    Example:
        >>> docx_bytes = export_to_docx("Привет!\\n\\nКак дела?")
        >>> # docx_bytes можно сохранить в файл или отдать пользователю
    """
    # -------------------------------------------------------------------------
    # Создание документа
    # -------------------------------------------------------------------------
    document = Document()

    # -------------------------------------------------------------------------
    # Настройка стилей документа
    # -------------------------------------------------------------------------
    # Получаем стиль Normal и настраиваем шрифт по умолчанию
    style = document.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(12)

    # -------------------------------------------------------------------------
    # Добавление заголовка
    # -------------------------------------------------------------------------
    # Заголовок документа "Перевод"
    title = document.add_heading('Перевод', level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # -------------------------------------------------------------------------
    # Добавление метаинформации
    # -------------------------------------------------------------------------
    # Дата и время создания
    now = datetime.now()
    date_str = now.strftime("%d.%m.%Y %H:%M:%S")

    # Создаём параграф с метаинформацией
    meta_paragraph = document.add_paragraph()
    meta_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # Добавляем дату
    meta_run = meta_paragraph.add_run(f"Дата: {date_str}")
    meta_run.font.size = Pt(10)
    meta_run.font.italic = True

    # Если указан исходный файл — добавляем информацию о нём
    if source_filename:
        meta_paragraph.add_run("\n")
        source_run = meta_paragraph.add_run(f"Исходный файл: {source_filename}")
        source_run.font.size = Pt(10)
        source_run.font.italic = True

    # Добавляем разделитель
    document.add_paragraph("─" * 50)

    # -------------------------------------------------------------------------
    # Добавление текста перевода
    # -------------------------------------------------------------------------
    # Разбиваем текст на абзацы по двойным переносам строк
    paragraphs = text.split('\n\n')

    for para_text in paragraphs:
        # Пропускаем пустые абзацы
        if not para_text.strip():
            continue

        # Заменяем одинарные переносы на пробелы внутри абзаца
        # (сохраняем читаемость)
        clean_text = para_text.replace('\n', ' ').strip()

        # Добавляем абзац в документ
        paragraph = document.add_paragraph(clean_text)

        # Настраиваем форматирование абзаца
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        # Настраиваем шрифт для всего текста абзаца
        for run in paragraph.runs:
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)

    # -------------------------------------------------------------------------
    # Добавление футера
    # -------------------------------------------------------------------------
    document.add_paragraph()  # Пустая строка
    footer_paragraph = document.add_paragraph()
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer_paragraph.add_run(
        "Переведено с помощью EN→RU Translator"
    )
    footer_run.font.size = Pt(9)
    footer_run.font.italic = True

    # -------------------------------------------------------------------------
    # Сохранение документа в байты
    # -------------------------------------------------------------------------
    # Создаём буфер в памяти
    buffer = io.BytesIO()

    # Сохраняем документ в буфер
    document.save(buffer)

    # Возвращаем указатель в начало буфера
    buffer.seek(0)

    # Возвращаем байты
    return buffer.getvalue()


def generate_docx_filename() -> str:
    """
    Генерирует имя файла для DOCX документа с текущей датой и временем.

    Формат: translation_YYYYMMDD_HHMMSS.docx

    Returns:
        Строка с именем файла.

    Example:
        >>> filename = generate_docx_filename()
        >>> # "translation_20251209_143052.docx"
    """
    now = datetime.now()
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    return f"translation_{timestamp}.docx"
