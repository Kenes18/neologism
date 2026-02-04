from django import template
import re

register = template.Library()

@register.filter
def replace_unicode(value):
    r"""
    Заменяет \\uXXXX в тексте на соответствующие символы,
    но не перекодирует уже нормальные UTF-8 строки.
    """
    if not isinstance(value, str):
        return value

    if "\\u" in value:
        try:
            return re.sub(
                r'\\u([0-9A-Fa-f]{4})',
                lambda m: chr(int(m.group(1), 16)),
                value
            )
        except Exception:
            return value
    return value
