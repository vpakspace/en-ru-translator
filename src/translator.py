"""
Модуль перевода текста с английского на русский язык.

Поддерживает несколько моделей перевода:
- Helsinki-NLP/opus-mt-en-ru: быстрая, лёгкая модель
- facebook/nllb-200-distilled-600M: средняя модель NLLB
- facebook/nllb-200-3.3B: лучшее качество перевода

Пример использования:
    >>> from translator import Translator, get_available_models
    >>> print(get_available_models())
    >>> t = Translator(model_key="nllb-3.3B")
    >>> t.translate("Hello, world!")
    'Привет, мир!'
"""

import os
from typing import Dict, List, Optional, Any

import nltk
import torch
from transformers import (
    AutoModelForSeq2SeqLM,
    AutoTokenizer,
    MarianMTModel,
    MarianTokenizer
)


# =============================================================================
# Автоматическая загрузка punkt tokenizer при первом импорте модуля
# =============================================================================
try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt_tab', quiet=True)


# =============================================================================
# Конфигурация моделей
# =============================================================================
# Словарь с настройками для каждой поддерживаемой модели
MODEL_CONFIGS: Dict[str, Dict[str, Any]] = {
    "opus-mt": {
        "name": "Helsinki-NLP/opus-mt-en-ru",
        "display_name": "Opus-MT (быстрая)",
        "quality": "⭐⭐⭐",
        "type": "marian",
        "description": "Быстрая и лёгкая модель. Хороша для коротких текстов.",
        "vram_required": "~1 GB"
    },
    "nllb-600M": {
        "name": "facebook/nllb-200-distilled-600M",
        "display_name": "NLLB-600M (средняя)",
        "quality": "⭐⭐⭐⭐",
        "type": "nllb",
        "description": "Средняя модель NLLB. Баланс скорости и качества.",
        "vram_required": "~2 GB"
    },
    "nllb-3.3B": {
        "name": "facebook/nllb-200-3.3B",
        "display_name": "NLLB-3.3B (лучшее качество)",
        "quality": "⭐⭐⭐⭐⭐",
        "type": "nllb",
        "description": "Лучшее качество перевода. Требует GPU с 8+ GB VRAM.",
        "vram_required": "~8 GB"
    }
}

# Коды языков для NLLB моделей
# NLLB использует специфические коды в формате xxx_Xxxx
NLLB_LANG_CODES: Dict[str, str] = {
    "en": "eng_Latn",  # Английский (латиница)
    "ru": "rus_Cyrl"   # Русский (кириллица)
}


def get_available_models() -> Dict[str, Dict[str, Any]]:
    """
    Возвращает словарь доступных моделей с их конфигурациями.

    Returns:
        Словарь {model_key: config} со всеми доступными моделями.

    Example:
        >>> models = get_available_models()
        >>> for key, config in models.items():
        ...     print(f"{key}: {config['display_name']}")
    """
    return MODEL_CONFIGS.copy()


class Translator:
    """
    Класс для перевода текста с английского на русский язык.

    Поддерживает несколько моделей с разным качеством и скоростью.
    Для NLLB-3.3B рекомендуется GPU с 8+ GB VRAM.

    Attributes:
        model_key (str): Ключ выбранной модели.
        model_config (dict): Конфигурация модели.
        model: Модель перевода.
        tokenizer: Токенизатор.

    Example:
        >>> t = Translator(model_key="nllb-3.3B", device="auto")
        >>> result = t.translate("Hello, world!")
        >>> print(result)
        Привет, мир!
    """

    def __init__(
        self,
        model_key: str = "nllb-3.3B",
        device: str = "auto"
    ) -> None:
        """
        Инициализация переводчика.

        Args:
            model_key: Ключ модели из MODEL_CONFIGS.
                       Варианты: "opus-mt", "nllb-600M", "nllb-3.3B"
            device: Устройство для инференса.
                    - "auto": автоматический выбор (CUDA если доступен)
                    - "cpu": принудительно CPU
                    - "cuda": принудительно GPU

        Raises:
            ValueError: Если model_key не найден в MODEL_CONFIGS.
        """
        # Проверяем, что модель существует
        if model_key not in MODEL_CONFIGS:
            available = ", ".join(MODEL_CONFIGS.keys())
            raise ValueError(
                f"Неизвестная модель: {model_key}. "
                f"Доступные: {available}"
            )

        self.model_key = model_key
        self.model_config = MODEL_CONFIGS[model_key]

        # Определяем устройство
        if device == "auto":
            self._device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self._device = device

        # Загружаем модель в зависимости от типа
        if self.model_config["type"] == "marian":
            self._load_marian_model()
        else:
            self._load_nllb_model()

    def _load_marian_model(self) -> None:
        """
        Загружает модель Marian (opus-mt).

        Marian модели легковесные и быстро загружаются.
        """
        model_name = self.model_config["name"]

        # Загружаем токенизатор
        self.tokenizer = MarianTokenizer.from_pretrained(model_name)

        # Загружаем модель
        self.model = MarianMTModel.from_pretrained(model_name)

        # Перемещаем на устройство
        self.model = self.model.to(self._device)
        self.model.eval()

    def _load_nllb_model(self) -> None:
        """
        Загружает модель NLLB.

        Для больших моделей (3.3B) используется:
        - torch_dtype=float16 для экономии памяти
        - device_map="auto" для автоматического распределения по устройствам
        """
        model_name = self.model_config["name"]

        # Загружаем токенизатор
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)

        # Настройки загрузки зависят от размера модели
        if self.model_key == "nllb-3.3B":
            # Большая модель - используем float16 и device_map
            self.model = AutoModelForSeq2SeqLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16,
                device_map="auto"  # Автоматическое распределение по GPU/CPU
            )
            # device_map="auto" сам управляет размещением, не вызываем .to()
        else:
            # Меньшие модели - стандартная загрузка
            self.model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
            self.model = self.model.to(self._device)

        self.model.eval()

    def translate(self, text: str, batch_size: int = 32) -> str:
        """
        Перевод текста с английского на русский язык.

        Метод разбивает текст на предложения и переводит их пакетами.

        Args:
            text: Исходный текст на английском языке.
            batch_size: Размер пакета для обработки.
                        Автоматически уменьшается для длинных текстов.

        Returns:
            Переведённый текст на русском языке.
        """
        if not text or not text.strip():
            return text

        # Разбиваем на предложения
        sentences = nltk.sent_tokenize(text, language='english')
        if not sentences:
            return text

        # Адаптивный batch_size для длинных текстов (защита от OOM)
        if len(text) > 5000:
            batch_size = min(batch_size, 8)

        # Переводим в зависимости от типа модели
        if self.model_config["type"] == "marian":
            result = self._translate_marian(sentences, batch_size)
        else:
            result = self._translate_nllb(sentences, batch_size)

        # Финальная очистка CUDA памяти после перевода
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()

        return result

    def _translate_marian(
        self,
        sentences: List[str],
        batch_size: int
    ) -> str:
        """
        Перевод с помощью модели Marian.
        """
        translated_sentences: List[str] = []

        for i in range(0, len(sentences), batch_size):
            batch = sentences[i:i + batch_size]

            # Токенизация
            inputs = self.tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt"
            )

            # Перемещаем тензоры на устройство модели
            model_device = next(self.model.parameters()).device
            inputs = {k: v.to(model_device) for k, v in inputs.items()}

            # Генерация
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_length=512,
                    num_beams=4,
                    early_stopping=True,
                    no_repeat_ngram_size=3
                )

            # Декодирование
            decoded = self.tokenizer.batch_decode(
                outputs,
                skip_special_tokens=True
            )
            translated_sentences.extend(decoded)

            # Освобождаем память GPU после каждого batch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        return ' '.join(translated_sentences)

    def _translate_nllb(
        self,
        sentences: List[str],
        batch_size: int
    ) -> str:
        """
        Перевод с помощью модели NLLB.

        NLLB требует указания исходного и целевого языков через
        специальные токены.
        """
        translated_sentences: List[str] = []

        # Устанавливаем исходный язык для токенизатора
        src_lang = NLLB_LANG_CODES["en"]
        tgt_lang = NLLB_LANG_CODES["ru"]
        self.tokenizer.src_lang = src_lang

        # Получаем ID токена целевого языка для forced_bos
        forced_bos_token_id = self.tokenizer.convert_tokens_to_ids(tgt_lang)

        for i in range(0, len(sentences), batch_size):
            batch = sentences[i:i + batch_size]

            # Токенизация
            inputs = self.tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt"
            )

            # Перемещаем тензоры на устройство модели
            # Для device_map="auto" нужно определить устройство первого параметра
            model_device = next(self.model.parameters()).device
            inputs = {k: v.to(model_device) for k, v in inputs.items()}

            # Генерация с указанием целевого языка
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    forced_bos_token_id=forced_bos_token_id,
                    max_length=512,
                    num_beams=4,
                    early_stopping=True,
                    no_repeat_ngram_size=3
                )

            # Декодирование
            decoded = self.tokenizer.batch_decode(
                outputs,
                skip_special_tokens=True
            )
            translated_sentences.extend(decoded)

            # Освобождаем память GPU после каждого batch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        return ' '.join(translated_sentences)

    @property
    def device(self) -> str:
        """Возвращает используемое устройство."""
        return self._device

    @property
    def model_name(self) -> str:
        """Возвращает отображаемое имя модели."""
        return self.model_config["display_name"]

    @property
    def model_quality(self) -> str:
        """Возвращает рейтинг качества модели."""
        return self.model_config["quality"]

    def __repr__(self) -> str:
        return (
            f"Translator(model='{self.model_key}', "
            f"device='{self._device}')"
        )
