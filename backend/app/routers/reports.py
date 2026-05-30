from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from datetime import date, datetime
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from app.database import get_db
from app.auth.dependencies import get_current_user, require_role

router = APIRouter(prefix="/api/reports", tags=["reports"])

# Вспомогательный класс для проверки xhtml2pdf
try:
    from xhtml2pdf import pisa
    HAS_XHTML2PDF = True
except ImportError:
    HAS_XHTML2PDF = False

# Стили для Excel
font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
fill_header = PatternFill(start_color="1E3C72", end_color="1E3C72", fill_type="solid")
font_title = Font(name="Calibri", size=14, bold=True, color="1E3C72")
border_thin = Border(
    left=Side(style='thin', color='DDDDDD'),
    right=Side(style='thin', color='DDDDDD'),
    top=Side(style='thin', color='DDDDDD'),
    bottom=Side(style='thin', color='DDDDDD')
)

def format_excel_sheet(ws):
    """Форматирует ширину колонок в Excel листе автоматически."""
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 10)

def render_html_report(title: str, headers: list[str], rows: list[list], summary: Optional[str] = None) -> str:
    """Генерирует стилизованный HTML-отчет для печати/экспорта."""
    rows_html = ""
    for r in rows:
        cells_html = "".join(f"<td>{cell}</td>" for cell in r)
        rows_html += f"<tr>{cells_html}</tr>"
        
    headers_html = "".join(f"<th>{h}</th>" for h in headers)
    
    summary_html = f"<div class='summary-box'>{summary}</div>" if summary else ""
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{title}</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{
                box-sizing: border-box;
            }}
            @font-face {{
                font-family: 'Arial';
                src: url('file:///C:/Windows/Fonts/arial.ttf');
            }}
            @page {{
                size: auto;
                margin: 0mm;
            }}
            @media print {{
                .no-print {{ display: none !important; }}
                body {{
                    margin: 0;
                    padding: 20mm 15mm !important;
                    font-size: 10pt;
                    background-color: #fff !important;
                    font-family: 'Arial', sans-serif;
                    width: 100% !important;
                    max-width: 100% !important;
                }}
                .report-container {{
                    padding: 0 !important;
                    border: none !important;
                    box-shadow: none !important;
                    max-width: 100% !important;
                    width: 100% !important;
                }}
                th, td {{
                    padding: 6px 8px !important;
                    font-size: 8.5pt !important;
                    word-wrap: break-word !important;
                    overflow-wrap: break-word !important;
                }}
                table {{
                    page-break-inside: auto;
                    width: 100% !important;
                    table-layout: auto !important;
                }}
                tr {{ page-break-inside: avoid; page-break-after: auto; }}
                thead {{ display: table-header-group; }}
            }}
            body {{
                font-family: 'Arial', 'Inter', system-ui, -apple-system, sans-serif;
                margin: 40px auto;
                max-width: 1000px;
                color: #2D3748;
                background-color: #F7FAFC;
                padding: 0 20px;
            }}
            .report-container {{
                background: #ffffff;
                padding: 40px;
                border-radius: 12px;
                box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
                border: 1px solid #E2E8F0;
                overflow-x: auto;
            }}
            .header-block {{
                display: flex;
                justify-content: space-between;
                align-items: flex-start;
                border-bottom: 2px solid #3182CE;
                padding-bottom: 20px;
                margin-bottom: 30px;
            }}
            .report-meta {{
                flex: 1;
                min-width: 0;
                margin-right: 20px;
            }}
            .company-info {{
                flex-shrink: 0;
                text-align: right;
            }}
            .company-info h2 {{
                margin: 0;
                color: #2B6CB0;
                font-size: 24px;
                font-weight: 700;
                letter-spacing: -0.5px;
            }}
            .company-info p {{
                margin: 4px 0 0 0;
                color: #718096;
                font-size: 14px;
            }}
            .report-title {{
                margin: 0;
                font-size: 22px;
                color: #1A202C;
                font-weight: 600;
                word-wrap: break-word;
                overflow-wrap: break-word;
            }}
            .date-info {{
                color: #718096;
                font-size: 14px;
                margin-top: 5px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 20px;
                margin-bottom: 30px;
            }}
            th {{
                background-color: #E2E8F0;
                color: #2D3748;
                text-align: left;
                padding: 12px 16px;
                font-weight: 600;
                font-size: 13px;
                text-transform: uppercase;
                border-bottom: 2px solid #CBD5E0;
                word-wrap: break-word;
                overflow-wrap: break-word;
            }}
            td {{
                padding: 12px 16px;
                border-bottom: 1px solid #E2E8F0;
                font-size: 14px;
                color: #4A5568;
                word-wrap: break-word;
                overflow-wrap: break-word;
            }}
            tr:nth-child(even) {{
                background-color: #F8FAFC;
            }}
            .summary-box {{
                margin-top: 30px;
                padding: 20px;
                background-color: #EBF8FF;
                border-left: 4px solid #3182CE;
                border-radius: 4px;
                font-size: 15px;
                font-weight: 500;
                color: #2B6CB0;
                line-height: 1.6;
            }}
            .actions {{
                display: flex;
                justify-content: flex-end;
                margin-bottom: 20px;
            }}
            .btn-print {{
                background-color: #3182CE;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: 600;
                border-radius: 6px;
                cursor: pointer;
                display: inline-flex;
                align-items: center;
                gap: 8px;
                transition: background-color 0.2s;
            }}
            .btn-print:hover {{
                background-color: #2B6CB0;
            }}
        </style>
    </head>
    <body>
        <div class="actions no-print">
            <button class="btn-print" onclick="window.print()">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"></polyline><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"></path><rect x="6" y="14" width="12" height="8"></rect></svg>
                Распечатать отчет / Сохранить в PDF
            </button>
        </div>
        <div class="report-container">
            <div class="header-block">
                <div class="report-meta">
                    <h1 class="report-title">{title}</h1>
                    <div class="date-info">Сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M')}</div>
                </div>
                <div class="company-info">
                    <h2>GigBoard</h2>
                    <p>Venue Management System</p>
                </div>
            </div>
            {summary_html}
            <table>
                <thead>
                    <tr>{headers_html}</tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>
        <script>
            window.onload = function() {{
                setTimeout(function() {{
                    window.print();
                }}, 500);
            }};
        </script>
    </body>
    </html>
    """
    return html

def output_report(title: str, headers: list[str], rows: list[list], format: str, summary: Optional[str] = None, xlsx_title: str = "Отчет"):
    """Возвращает отчет в нужном формате (Excel или PDF/HTML)."""
    if format.lower() == "xlsx":
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = xlsx_title
        
        # Заголовок отчета
        ws.cell(row=1, column=1, value=title).font = font_title
        ws.row_dimensions[1].height = 25
        
        # Шапка таблицы
        start_row = 3
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col_idx, value=h)
            cell.font = font_header
            cell.fill = fill_header
            cell.alignment = Alignment(horizontal="center")
            
        # Данные
        current_row = start_row + 1
        for r in rows:
            for col_idx, val in enumerate(r, 1):
                cell = ws.cell(row=current_row, column=col_idx, value=val)
                cell.border = border_thin
            current_row += 1
            
        if summary:
            ws.cell(row=current_row + 1, column=1, value=summary).font = Font(bold=True)
            
        format_excel_sheet(ws)
        
        buf = io.BytesIO()
        wb.save(buf)
        return Response(
            content=buf.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={xlsx_title}.xlsx"}
        )
    else:
        # PDF или HTML
        html_content = render_html_report(title, headers, rows, summary)
        if format.lower() == "pdf" and HAS_XHTML2PDF:
            pdf_buf = io.BytesIO()
            pisa_status = pisa.CreatePDF(html_content, dest=pdf_buf)
            if not pisa_status.err:
                return Response(
                    content=pdf_buf.getvalue(),
                    media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename={xlsx_title}.pdf"}
                )
        
        # Возвращаем HTML (который браузер может напечатать или сохранить в PDF)
        return Response(
            content=html_content.encode('utf-8'),
            media_type="text/html",
            headers={"Content-Disposition": f"inline; filename={xlsx_title}.html"}
        )

# ============================================================
# ЭНДПОИНТЫ ОТЧЕТОВ
# ============================================================

@router.get("/event/{event_id}/financial")
def get_event_financial_report(
    event_id: int,
    format: str = Query("html", description="Формат: pdf, xlsx, html"),
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer"]))
):
    """Генерирует финансовый отчет по конкретному мероприятию."""
    sql = text("SELECT * FROM v_event_financial_summary WHERE event_id = :event_id")
    row = db.execute(sql, {"event_id": event_id}).fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Финансовая сводка по мероприятию не найдена")
        
    title = f"Финансовый отчет по мероприятию: {row.title}"
    headers = [
        "Название", "Дата проведения", 
        "Площадка", "Выручка (₽)", "Расходы (₽)", "Чистая прибыль (₽)",
        "Продано билетов", "Всего билетов"
    ]
    rows = [[
        row.title,
        row.event_date.strftime('%d.%m.%Y %H:%M') if row.event_date else '',
        row.venue_name,
        float(row.total_revenue),
        float(row.total_expenses),
        float(row.net_profit),
        row.tickets_sold,
        row.tickets_total
    ]]
    
    summary = f"Итог: Чистая прибыль составляет {row.net_profit} ₽. Заполняемость зала: {row.tickets_sold} из {row.tickets_total} мест."
    return output_report(title, headers, rows, format, summary, f"event_{event_id}_financial")

@router.get("/sales")
def get_sales_report(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    format: str = Query("html", description="Формат: pdf, xlsx, html"),
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer"]))
):
    """Генерирует отчет по продажам билетов за период времени."""
    sql = """
        SELECT e.title, e.event_date, t.category, COUNT(t.ticket_id) as sold_count, SUM(t.price) as revenue
        FROM ticket t
        JOIN event e ON t.event_id = e.event_id
        WHERE t.status = 'sold'
    """
    params = {}
    if date_from:
        sql += " AND e.event_date >= :date_from"
        params["date_from"] = datetime.combine(date_from, datetime.min.time())
    if date_to:
        sql += " AND e.event_date <= :date_to"
        params["date_to"] = datetime.combine(date_to, datetime.max.time())
        
    sql += " GROUP BY e.event_id, e.title, e.event_date, t.category ORDER BY e.event_date DESC"
    
    result = db.execute(text(sql), params).fetchall()
    
    title = "Отчет по продажам билетов"
    if date_from or date_to:
        title += f" за период {date_from or '...'} - {date_to or '...'}"
        
    headers = ["Мероприятие", "Дата проведения", "Категория билета", "Количество продано", "Выручка (₽)"]
    rows = []
    total_revenue = 0.0
    total_qty = 0
    
    for row in result:
        rows.append([
            row.title,
            row.event_date.strftime('%d.%m.%Y %H:%M') if row.event_date else '',
            row.category,
            row.sold_count,
            float(row.revenue)
        ])
        total_revenue += float(row.revenue)
        total_qty += row.sold_count
        
    summary = f"Всего продано билетов: {total_qty} шт. Общая выручка: {total_revenue} ₽."
    return output_report(title, headers, rows, format, summary, "tickets_sales_report")

@router.get("/venue-load")
def get_venue_load_report(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    format: str = Query("html", description="Формат: pdf, xlsx, html"),
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer"]))
):
    """Генерирует отчет по загруженности концертной площадки по месяцам."""
    sql = "SELECT * FROM v_venue_load_monthly"
    params = {}
    conditions = []
    if date_from:
        conditions.append("month >= :date_from")
        params["date_from"] = datetime.combine(date_from, datetime.min.time())
    if date_to:
        conditions.append("month <= :date_to")
        params["date_to"] = datetime.combine(date_to, datetime.max.time())
        
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
        
    sql += " ORDER BY month DESC, venue_name ASC"
    
    result = db.execute(text(sql), params).fetchall()
    
    title = "Сводный отчет по загруженности площадки"
    headers = ["ID Площадки", "Название", "Месяц", "Всего мероприятий", "Завершено", "Средняя заполняемость (%)"]
    rows = []
    
    for row in result:
        rows.append([
            row.venue_id,
            row.venue_name,
            row.month.strftime('%m.%Y') if row.month else '',
            row.events_count,
            row.completed_count,
            float(row.avg_fill_pct) if row.avg_fill_pct is not None else 0.0
        ])
        
    return output_report(title, headers, rows, format, None, "venue_load_report")

@router.get("/artists")
def get_artists_report(
    format: str = Query("html", description="Формат: pdf, xlsx, html"),
    db: Session = Depends(get_db),
    current_user = Depends(require_role(["organizer"]))
):
    """Генерирует аналитический отчет о выступлениях артистов."""
    sql = "SELECT * FROM v_artist_summary ORDER BY total_bookings DESC"
    result = db.execute(text(sql)).fetchall()
    
    title = "Сводный аналитический отчет по артистам"
    headers = ["ID Артиста", "Имя/Название", "Жанр", "Всего бронирований", "Подтверждено выступлений", "Средний гонорар (₽)", "Последнее выступление"]
    rows = []
    
    for row in result:
        rows.append([
            row.artist_id,
            row.artist_name,
            row.genre or '',
            row.total_bookings,
            row.confirmed_bookings,
            float(row.avg_fee) if row.avg_fee is not None else 0.0,
            row.last_performance.strftime('%d.%m.%Y') if row.last_performance else 'Нет выступлений'
        ])
        
    return output_report(title, headers, rows, format, None, "artists_performance_report")
