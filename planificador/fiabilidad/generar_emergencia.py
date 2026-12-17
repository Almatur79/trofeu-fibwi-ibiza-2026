"""Generate print-ready, offline operations documents from the approved snapshot."""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta
import hashlib
from itertools import groupby
import json
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.page import PageMargins
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import oraculo as ref

NAVY=colors.HexColor('#172941')
PALE=colors.HexColor('#eaf1f5')
STYLE=getSampleStyleSheet()
SMALL=ParagraphStyle('Cell',fontName='Helvetica',fontSize=7.6,leading=9.6,spaceAfter=0)
HEAD=ParagraphStyle('Header',parent=SMALL,fontName='Helvetica-Bold',textColor=colors.white)
FIXED=datetime(2026,12,2,12)
ROOT=Path(__file__).resolve().parents[2]


def cell(value,style=SMALL):
    return Paragraph(escape('' if value is None else str(value)),style)


def table(headers,rows,widths):
    source=[[cell(v,HEAD) for v in headers]]+[[cell(v) for v in r] for r in rows]
    grid=Table(source,colWidths=widths,repeatRows=1,hAlign='LEFT')
    grid.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),
                              ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),
                              ('VALIGN',(0,0),(-1,-1),'TOP'),
                              ('BOTTOMPADDING',(0,0),(-1,-1),5),
                              ('TOPPADDING',(0,0),(-1,-1),4),
                              ('LINEBELOW',(0,0),(-1,0),.5,NAVY)]))
    return grid


def section(text,description=None):
    rows=[cell(text,STYLE['Heading1'])]
    if description:
        rows+=[cell(description,STYLE['Normal']),Spacer(1,10)]
    return rows


def pdf(target,story,title):
    doc=SimpleDocTemplate(str(target),pagesize=landscape(A4),leftMargin=30,rightMargin=30,
                          topMargin=27,bottomMargin=31,title=title,author='Trofeu fibwi Ibiza 2026',
                          invariant=1,pageCompression=1)
    def footer(canvas,document):
        canvas.setFont('Helvetica',8)
        canvas.drawString(30,17,'Trofeu fibwi Ibiza 2026 · Copia de emergencia · Hora local de Ibiza (CET)')
        canvas.drawRightString(document.pagesize[0]-30,17,str(document.page))
    doc.build(story,onFirstPage=footer,onLaterPages=footer)


def sheet(book,title,headers,rows):
    ws=book.create_sheet(title)
    ws.append(headers)
    for row in rows:
        ws.append(row)
    for c in ws[1]:
        c.font=Font(name='Calibri',bold=True,color='FFFFFF')
        c.fill=PatternFill('solid',fgColor='172941')
    ws.freeze_panes='A2'
    ws.auto_filter.ref=ws.dimensions
    ws.print_title_rows='1:1'
    ws.sheet_view.showGridLines=False
    ws.page_setup.orientation='landscape'
    ws.page_setup.paperSize=ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth=1
    ws.sheet_properties.pageSetUpPr.fitToPage=True
    ws.page_margins=PageMargins(left=.28,right=.28,top=.35,bottom=.35,header=.12,footer=.12)
    for col in ws.columns:
        letter=col[0].column_letter
        ws.column_dimensions[letter].width=min(45,max(12,max(len(str(c.value or ''))+2 for c in col)))
        for c in col[1:]:
            c.alignment=Alignment(wrap_text=True,vertical='top')
    return ws


def run(output, *, calendar=None, source_sha256=None, fixtures=None, teams=None):
    output.mkdir(parents=True,exist_ok=True)
    label='Calendario candidato.'
    if fixtures is None:
        fixtures,teams,groups=ref.FIXTURES,ref.TEAMS,ref.GROUPS
    else:
        groups=defaultdict(list)
        for tid,team in teams.items():
            groups[team['category_id'],team['group_name']].append(tid)
    if calendar is None:
        file=ROOT/'planificacion/candidato/resultados/Calendario-candidato.xlsx'
        with file.open('rb') as raw:
            official=load_workbook(raw,read_only=True,data_only=True)
            data=list(official['Calendario general'].values)
            official.close()
        headers,rows=data[0],data[1:]
    else:
        headers,rows=calendar
        label=f'Calendario importado · Excel SHA-256 {source_sha256}.'
    assert len(rows)==len(fixtures) and {r[-1] for r in rows}==fixtures.keys()
    book=Workbook()
    del book[book.sheetnames[0]]
    book.properties.created=book.properties.modified=FIXED
    sheet(book,'Calendario general',headers,rows)
    if source_sha256:
        sheet(book,'Origen',('Algoritmo','Huella del Excel'),[('SHA-256',source_sha256)])
    sheet(book,'Por instalación y campo',headers,sorted(rows,key=lambda a:(a[4],a[5],a[0],a[1])))
    calendar=[]
    for day,entries in groupby(rows,key=lambda a:a[0]):
        if calendar:
            calendar.append(PageBreak())
        calendar+=section(f'Calendario general · {day}',
            label+' Antes de repartir, coteja con la última versión confirmada por dirección. Los orígenes del cuadro deben resolverse con el acta de clasificación.')
        calendar.append(table(('Inicio','Fin reg.','Fin reserva','Sede y campo','Categoría','Fase',
                              'Local u origen','Visitante u origen','ID'),
                         [(r[1],r[2],r[3],f'{r[4]} / {r[5]}',r[6],r[7],r[8],r[9],r[-1]) for r in entries],
                         (39,42,45,91,69,55,145,145,115)))
    pdf(output/'Calendario-emergencia.pdf',calendar,'Calendario de emergencia')

    forms=section('Acta imprimible de partido',
        'Usa un folio único y el ID del calendario. Guarda la hoja con firma del árbitro y del responsable de campo.')
    fields=[('Folio / ID','___________________________','Fecha y hora CET','___________________________'),
            ('Sede / campo','___________________________','Categoría / fase','___________________________'),
            ('Local','___________________________','Visitante','___________________________'),
            ('Marcador regl.','___________________________','Penaltis','___________________________'),
            ('Fair Play local','___________________________','Fair Play visitante','___________________________')]
    forms.append(table(('Dato','Registro','Dato','Registro'),fields,(110,275,110,275)))
    forms.append(Spacer(1,12))
    event_headers=('N.º','Minuto','Equipo','Dorsal','Evento o rectificación','Folio previo / referencia')
    forms.append(table(event_headers,[(i,'','','','______________________________','______________________') for i in range(1,15)],
                       (36,50,165,52,280,187)))
    forms.append(Spacer(1,12))
    forms.append(cell('Árbitro __________________    Responsable de campo __________________    Revisión de competición __________________',STYLE['Normal']))
    forms.append(PageBreak())
    forms+=section('Registro de conciliación',
                  'Conserva el folio original. Indica si el evento ya estaba guardado, se incorporó o queda en discrepancia.')
    reconcile=('Folio','ID partido','Revisión publicada','Resultado papel','Resultado digital','Estado','Responsable y hora')
    forms.append(table(reconcile,[('','','','','','','________________') for _ in range(15)],(66,110,84,108,108,120,174)))
    pdf(output/'Actas-y-conciliacion.pdf',forms,'Actas y conciliación')
    sheet(book,'Acta imprimible',('Dato','Registro','Dato','Registro'),fields)
    sheet(book,'Acontecimientos',event_headers,[(n,'','','','','') for n in range(1,31)])
    sheet(book,'Conciliación',reconcile,[('','','','','','','') for _ in range(len(rows))])

    bracket_pdf=[]
    g_headers=('Equipo','PJ','PG','PE','PP','Pts','DG máx. 9','GC ajust.','Fair Play','Orden','Acta sorteo')
    ranking_rows=[]
    for (category,group),members in sorted(groups.items()):
        group_rows=[(teams[t]['name'],*['']*10) for t in sorted(members)]
        ranking_rows.extend([(category,group,*r) for r in group_rows])
        if bracket_pdf:
            bracket_pdf.append(Spacer(1,16))
        bracket_pdf.extend(section(f'Clasificación · {category} · grupo {group}'))
        bracket_pdf.append(table(g_headers,group_rows,(220,38,38,38,38,38,70,69,69,50,96)))
    sheet(book,'Clasificación',('Categoría','Grupo',*g_headers),ranking_rows)
    b_headers=('ID','Categoría','Fase','Origen local','Origen visitante','Inicio CET','Resultado','Penaltis','Ganador')
    knockout=[]
    for r in rows:
        m=fixtures[r[-1]]
        if m['phase']!='group':
            knockout.append((m['id'],r[6],r[7],m['home_source'],m['away_source'],f'{r[0]} {r[1]}','','',''))
    sheet(book,'Cuadro de eliminatorias',b_headers,knockout)
    bracket_pdf.append(PageBreak())
    bracket_pdf+=section(f'Cuadro de eliminatorias · {len(knockout)} partidos',
                         '1A indica primero del grupo A. W y L indican ganador y perdedor. BR usa opciones A/B/C del mejor segundo de Sub-11. SF:1H/1V/2H/2V se resuelve con el cuadro aprobado.')
    bracket_pdf.append(table(b_headers,knockout,(95,78,66,100,100,94,63,59,105)))
    pdf(output/'Clasificaciones-y-eliminatorias.pdf',bracket_pdf,'Clasificaciones y eliminatorias')
    manual_file=Path(__file__).with_name('CONTINGENCIA.md')
    manual=[]
    for line in manual_file.read_text().splitlines():
        if line.startswith('# '):
            manual+=section(line[2:])
        elif line.startswith('## '):
            manual.append(cell(line[3:],STYLE['Heading2']))
        elif line and not line.startswith('|'):
            manual.append(cell(line.replace('**','').replace('`',''),STYLE['Normal']))
            manual.append(Spacer(1,6))
    pdf(output/'Manual-de-contingencia.pdf',manual,'Manual de contingencia')
    book.save(output/'Calendario-y-plantillas.xlsx')
    manifest={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(output.iterdir()) if f.suffix in ('.pdf','.xlsx')}
    (output/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with ZipFile(output/'Paquete-emergencia.zip','w',compression=ZIP_DEFLATED) as bundle:
        for name in sorted([*manifest,'SHA256.json']):
            bundle.writestr(ZipInfo(name,(2026,12,2,12,0,0)),(output/name).read_bytes(),compress_type=ZIP_DEFLATED)
        bundle.writestr(ZipInfo('Manual-de-contingencia.md',(2026,12,2,12,0,0)),
                        manual_file.read_bytes(),compress_type=ZIP_DEFLATED)

    print(json.dumps({'partidos':len(rows),'grupos':len(groups),'cruces':len(knockout),'archivos':list(manifest)},ensure_ascii=False))


def generate_official(output, source):
    batch=json.loads(source.read_text())
    fixtures={row['id']:row for row in batch['partidos']}
    teams={row['id']:row for row in batch['equipos']}
    assert len(fixtures)==145 and len(teams)==53
    headers=('Fecha','Inicio','Fin reglamentario','Fin con reserva','Sede','Campo','Categoría','Fase',
             'Local u origen','Visitante u origen','ID')
    category_names=dict(zip(('u9','u10','u11','u12','infantil','cadete'),
        ('Benjamín Sub-9','Benjamín Sub-10','Alevín Sub-11','Alevín Sub-12','Infantil','Cadete')))
    phases={'semifinal':'Semifinal','final':'Final','third_place':'Tercer puesto','consolation':'Consolación'}
    pitch_names={'canto-0':'Can Cantó · F11','antoni':'Sant Antoni','josep-0':'Sant Josep · F11',
                 'kiko1':'Kiko Serra 1','kiko2':'Kiko Serra 2','putxet1':'Es Putxet 1','putxet2':'Es Putxet 2',
                 'rafel1':'Sant Rafel 1','rafel2':'Sant Rafel 2'}
    rows=[]
    for match in sorted(fixtures.values(),key=lambda m:(m['kickoff_at'],m['pitch_id'],m['id'])):
        start=datetime.fromisoformat(match['kickoff_at'])
        regular=43 if match['category_id'] in ref.BIG else 39
        reserve={'group':0,'final':12}.get(match['phase'],8)
        phase=phases.get(match['phase']) or 'Grupo '+match['group_name']
        def name(side):
            tid=match[side+'_team_id']
            return teams[tid]['name'] if tid else match[side+'_source']
        rows.append((start.strftime('%d/%m/%Y'),start.strftime('%H:%M'),
                     (start+timedelta(minutes=regular)).strftime('%H:%M'),
                     (start+timedelta(minutes=regular+reserve)).strftime('%H:%M'),
                     match['venue'],pitch_names[match['pitch_id']],category_names[match['category_id']],
                     phase,name('home'),name('away'),match['id']))
    run(output,calendar=(headers,rows),source_sha256=batch['sha256_excel'],fixtures=fixtures,teams=teams)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('output',type=Path)
    args.add_argument('--inventario',type=Path)
    options=args.parse_args()
    if options.inventario:
        generate_official(options.output,options.inventario)
    else:
        run(options.output)
