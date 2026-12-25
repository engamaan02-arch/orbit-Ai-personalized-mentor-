from django import template
from django.utils.html import format_html, format_html_join

register = template.Library()


@register.filter
def academic(text):
    """A pipe-delimited block is a table. Every cell and line is escaped."""
    lines = str(text).splitlines()
    if not any(line.startswith("|") and line.endswith("|") for line in lines):
        return text
    output = []
    for line in lines:
        if line.startswith("|") and line.endswith("|"):
            cells = format_html_join(
                "", "<td>{}</td>", ((x.strip(),) for x in line[1:-1].split("|"))
            )
            output.append(format_html("<tr>{}</tr>", cells))
        else:
            output.append(format_html('<tr><td colspan="100">{}</td></tr>', line))
    return format_html(
        '<div class="orbit-table"><table>{}</table></div>',
        format_html_join("", "{}", ((x,) for x in output)),
    )
