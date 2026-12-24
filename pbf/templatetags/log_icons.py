from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils.html import format_html

from pbf.models import colors_to_circle_color_map, colors_to_emoji_map

register = template.Library()


@register.filter
def color_icons(text: str) -> str:
    for color, emoji in colors_to_emoji_map.items():
        if text.startswith(emoji + ' '):
            rest = text[len(emoji) + 1:]
            spirit = rest.split(' ', 1)[0]
            icon = ''
            path = f'pbf/spirit-icon-{spirit}.png'
            if finders.find(path):
                icon = format_html(
                    '<img src="{}" alt="" style="height:1.2em;vertical-align:middle"> ',
                    static(path),
                )
            return format_html(
                '<svg width="0.9em" height="0.9em" viewBox="0 0 10 10" aria-label="{}">'
                '<circle cx="5" cy="5" r="5" fill="{}"/></svg> {}{}',
                color, colors_to_circle_color_map[color], icon, rest,
            )
    return text
