# tournaments/templatetags/utils.py
from django import template

register = template.Library()

@register.filter
def split(value, sep=","):
    """Разделяет строку по разделителю."""
    return value.split(sep)