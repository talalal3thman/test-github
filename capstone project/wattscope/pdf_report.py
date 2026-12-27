"""Render a branded, printable report from the same summaries as the dashboard."""
from datetime import datetime, timezone
from io import BytesIO
from threading import Lock
from textwrap import fill

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import Circle, FancyBboxPatch, Polygon
from matplotlib.lines import Line2D
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

INK = '#102a2a'
MUTED = '#4f6864'
GREEN = '#087b60'
COLORS = ['#0b9870', '#307cae', '#ad662d', '#7e5ab6']
print_lock = Lock()


def page(heading, description, report_date):
    figure = Figure(figsize=(8.27, 11.69), facecolor='white')
    figure.add_artist(FancyBboxPatch((0.075, .921), .045, .032, boxstyle='round,pad=0.004', transform=figure.transFigure, color=GREEN, linewidth=0))
    for x, y in [([.084,.084,.091,.091],[.928,.94,.944,.928]),
                 ([.106,.106,.097,.097],[.928,.942,.946,.941]),
                 ([.084,.106],[.928,.928])]:
        figure.add_artist(Line2D(x, y, transform=figure.transFigure, color='#d5fbe9', linewidth=1.1))
    figure.add_artist(Polygon([(.099,.942),(.092,.935),(.097,.935),(.095,.928),(.105,.937),(.099,.937)], transform=figure.transFigure, color='#cbfb78', linewidth=0))
    figure.add_artist(Circle((.106,.946),.0019,transform=figure.transFigure,color='#cbfb78',linewidth=0))
    figure.text(.131, .937, 'WattScope', size=15, weight='bold', color=INK, va='center')
    figure.text(.925, .937, report_date, ha='right', va='center', size=9, color=MUTED)
    figure.text(.075, .862, heading, size=27, weight='bold', color=INK)
    figure.text(.075, .827, description, size=10, color=MUTED)
    return figure


def value_or_missing(value):
    return f'{value:,.2f}' if value is not None else 'Unavailable'


def axes_style(axis):
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.set_axisbelow(True)
    axis.grid(axis='y', color='#dce9e4', linewidth=.6)
    axis.tick_params(length=0, pad=6, labelsize=8, colors=MUTED)
    axis.yaxis.label.set_color(MUTED)
    axis.yaxis.label.set_size(8)


def render_pdf(payload):
    buffer = BytesIO()
    generated = datetime.now(timezone.utc).strftime('%d %b %Y')
    building = payload['building']
    selected = ', '.join(m['label'] for m in payload['meters'])
    coverage = f'{payload["start"]} to {payload["end"]}  ·  {payload["resolution"].title()} totals  ·  {payload["modelLabel"]}'
    with print_lock, PdfPages(buffer, metadata={'Title': f'WattScope | Building {building["id"]}', 'Author': 'WattScope'}) as pdf:
        summary = page(f'Building {building["id"]}', coverage, generated)
        details = [
            ('Primary use', building['use']), ('Site ID', building['site']),
            ('Floor area', f'{building["area"]:,} ft²'), ('Construction year', building['year'] or 'Unavailable'),
            ('Floors', building['floors'] or 'Unavailable'), ('Available meters', len(building['meters'])),
            ('Selected meters', selected),
        ]
        for index, (label, value) in enumerate(details):
            y = .779 - .028 * index
            summary.text(.075, y, label, size=10, color=MUTED)
            summary.text(.33, y, str(value), size=10, color=INK, weight='bold')
        summary.text(.075, .551, 'Prediction summary', size=15, weight='bold', color=INK)
        axis = summary.add_axes([.075, .305, .85, .225])
        axis.axis('off')
        rows = [[m['label'], m['unit'], value_or_missing(m['total']), value_or_missing(m['daily']), value_or_missing(m['peak']), f'{m["count"]:,}'] for m in payload['meters']]
        table = axis.table(cellText=rows, colLabels=['Meter', 'Unit', 'Total', 'Daily avg.', 'Peak hour', 'Predictions'], colWidths=[.19, .18, .16, .16, .16, .15], cellLoc='center', loc='upper center')
        table.auto_set_font_size(False)
        table.set_fontsize(8)
        table.scale(1, 1.7)
        for (row, _), cell in table.get_celld().items():
            cell.set_linewidth(0)
            cell.set_facecolor(GREEN if row == 0 else ('#e9f5ef' if row % 2 else 'white'))
            cell.get_text().set_color('white' if row == 0 else INK)
        summary.text(.075, .288, 'Data limitations', size=15, weight='bold', color=INK)
        for index, text in enumerate(payload['limitations']):
            summary.text(.075, .253 - index * .038, fill(text, 108), size=9, color=MUTED)
        summary.text(.075, .055, f'Source  ·  ASHRAE Education test panel and the capstone’s saved {payload["modelLabel"]}', size=8, color=MUTED)
        pdf.savefig(summary)
        for meter in payload['meters']:
            title = f'{meter["label"]} analysis'
            unit = meter['unit']
            note = f'Building {building["id"]}  ·  {coverage}  ·  {meter["count"]:,} of {meter["expected"]:,} hours'
            figure = page(title, note, generated)
            timeline = figure.add_axes([.13, .591, .78, .18])
            timeline.set_title('Predicted consumption over time', loc='left', color=INK, weight='bold', fontsize=12, pad=12)
            times = pd.to_datetime(meter['trend']['starts'])
            values = np.array(meter['trend']['values'], dtype='float64')
            timeline.plot(times, values, color=COLORS[meter['id']], linewidth=1.15, marker='o' if len(values) == 1 else None)
            timeline.fill_between(times, 0, values, alpha=.12, color=COLORS[meter['id']])
            locator = mdates.AutoDateLocator(minticks=3, maxticks=6)
            timeline.xaxis.set_major_locator(locator)
            timeline.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
            timeline.set_ylabel(unit)
            axes_style(timeline)
            typical = figure.add_axes([.13, .339, .78, .15])
            typical.set_title('Typical day by hour', loc='left', color=INK, weight='bold', fontsize=12, pad=12)
            typical.plot(range(24), meter['profile']['weekday'], label='Weekdays', color=COLORS[meter['id']], linewidth=2)
            typical.plot(range(24), meter['profile']['weekend'], label='Weekends', color='#6656ae', linewidth=1.5, linestyle='--')
            typical.set_xticks(range(0, 24, 3), [f'{h:02d}:00' for h in range(0, 24, 3)])
            typical.set_ylabel(f'{unit} / hour')
            typical.legend(frameon=False, labelcolor=INK, fontsize=8)
            axes_style(typical)
            figure.text(.075, .252, 'Energy insights', size=15, weight='bold', color=INK)
            lines = [item['body'] for item in meter['insights']] or ['No complete model windows are available during this selection.']
            for index, text in enumerate(lines):
                figure.text(.075, .215 - index * .045, fill(text, 108), size=9, color=MUTED)
            pdf.savefig(figure)
    buffer.seek(0)
    return buffer
