"""
Модуль для извлечения текста из различных форматов файлов.

Поддерживаемые форматы:
- .txt — обычный текстовый файл
- .docx — документ Microsoft Word
- .pdf — документ PDF

Пример использования:
    >>> from file_handlers import extract_text_from_file
    >>> text = extract_text_from_file(uploaded_file)
"""

from io import BytesIO
from typing import Union

import docx
import PyPDF2


def extract_text_from_txt(file_content: bytes, encoding: str = "utf-8") -> str:
    """
    Извлекает текст из текстового файла (.txt).

    Args:
        file_content: Содержимое файла в байтах.
        encoding: Кодировка файла. По умолчанию UTF-8.
                  При ошибке декодирования пробует latin-1.

    Returns:
        Текстовое содержимое файла.

    Raises:
        UnicodeDecodeError: Если файл не удаётся декодировать.

    Example:
        >>> content = uploaded_file.read()
        >>> text = extract_text_from_txt(content)
    """
    try:
        # Пытаемся декодировать как UTF-8
        return file_content.decode(encoding)
    except UnicodeDecodeError:
        # Если не получилось — пробуем latin-1 (поддерживает все байты)
        return file_content.decode("latin-1")


def extract_text_from_docx(file_content: bytes) -> str:
    """
    Извлекает текст из документа Word (.docx).

    Читает все параграфы документа и объединяет их в единый текст.
    Каждый параграф разделяется переносом строки.

    Args:
        file_content: Содержимое файла в байтах.

    Returns:
        Текстовое содержимое документа.

    Raises:
        docx.opc.exceptions.PackageNotFoundError: Если файл повреждён.

    Example:
        >>> content = uploaded_file.read()
        >>> text = extract_text_from_docx(content)
    """
    # Создаём файловый объект из байтов для библиотеки python-docx
    doc_stream = BytesIO(file_content)

    # Открываем документ
    document = docx.Document(doc_stream)

    # Извлекаем текст из всех параграфов
    # Каждый параграф — это отдельный блок текста в документе
    paragraphs = []
    for paragraph in document.paragraphs:
        # Пропускаем пустые параграфы
        if paragraph.text.strip():
            paragraphs.append(paragraph.text)

    # Объединяем параграфы с переносом строки
    return "\n".join(paragraphs)


def extract_text_from_pdf(file_content: bytes) -> str:
    """
    Извлекает текст из PDF-документа (.pdf).

    Читает все страницы документа и объединяет их текст.
    Каждая страница разделяется переносом строки.

    Примечание: Работает только с текстовыми PDF.
    Сканированные документы (изображения) не поддерживаются.

    Args:
        file_content: Содержимое файла в байтах.

    Returns:
        Текстовое содержимое документа.

    Raises:
        PyPDF2.errors.PdfReadError: Если файл повреждён или зашифрован.

    Example:
        >>> content = uploaded_file.read()
        >>> text = extract_text_from_pdf(content)
    """
    # Создаём файловый объект из байтов
    pdf_stream = BytesIO(file_content)

    # Создаём PDF reader
    pdf_reader = PyPDF2.PdfReader(pdf_stream)

    # Извлекаем текст со всех страниц
    pages_text = []
    for page in pdf_reader.pages:
        # extract_text() возвращает текст страницы
        page_text = page.extract_text()
        if page_text and page_text.strip():
            pages_text.append(page_text)

    # Объединяем страницы с переносом строки
    return "\n".join(pages_text)


def extract_text_from_file(
    file_content: bytes,
    filename: str
) -> Union[str, None]:
    """
    Извлекает текст из файла на основе его расширения.

    Автоматически определяет формат файла по расширению
    и вызывает соответствующую функцию извлечения.

    Args:
        file_content: Содержимое файла в байтах.
        filename: Имя файла с расширением (например, "document.docx").

    Returns:
        Текстовое содержимое файла или None при ошибке.

    Raises:
        ValueError: Если формат файла не поддерживается.

    Example:
        >>> content = uploaded_file.read()
        >>> text = extract_text_from_file(content, uploaded_file.name)
    """
    # Получаем расширение файла в нижнем регистре
    extension = filename.lower().split(".")[-1]

    # Выбираем функцию извлечения на основе расширения
    if extension == "txt":
        return extract_text_from_txt(file_content)
    elif extension == "docx":
        return extract_text_from_docx(file_content)
    elif extension == "pdf":
        return extract_text_from_pdf(file_content)
    else:
        raise ValueError(
            f"Неподдерживаемый формат файла: .{extension}. "
            f"Поддерживаются: .txt, .docx, .pdf"
        )


def get_supported_extensions() -> list:
    """
    Возвращает список поддерживаемых расширений файлов.

    Returns:
        Список расширений в формате для st.file_uploader.

    Example:
        >>> extensions = get_supported_extensions()
        >>> # ['txt', 'docx', 'pdf']
    """
    return ["txt", "docx", "pdf"]
