"""脱敏字段用「字段名 + 右侧勾选」的列表展示，按数据对象联动。"""
from django import forms
from django.utils.safestring import mark_safe


class FieldChecklistWidget(forms.Widget):
    """按模型分组的复选列表：左边字段名，右边开关。"""

    template_name = ""

    def __init__(self, attrs=None):
        super().__init__(attrs)

    def render(self, name, value, attrs=None, renderer=None):
        from django.utils.html import escape

        values = set(value or [])
        groups = getattr(self, "groups", [])
        rows = []
        for group_label, options in groups:
            items = []
            for field_value, field_label in options:
                checked = " checked" if field_value in values else ""
                items.append(
                    '<label class="fcl__row">'
                    f'<span class="fcl__name">{escape(field_label)}</span>'
                    f'<input type="checkbox" class="fcl__box" name="{escape(name)}" '
                    f'value="{escape(field_value)}"{checked}>'
                    "</label>"
                )
            rows.append(
                f'<div class="fcl__group" data-group="{escape(group_label)}">'
                f'<div class="fcl__group-title">{escape(group_label)}</div>'
                + "".join(items)
                + "</div>"
            )
        return mark_safe(
            '<div class="fcl">'
            + "".join(rows)
            + '<p class="fcl__empty">请先选择上方的数据对象</p>'
            + "</div>"
        )

    def value_from_datadict(self, data, files, name):
        return data.getlist(name)
