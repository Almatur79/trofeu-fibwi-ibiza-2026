"""Genera el Excel de diagnóstico a partir de la foto deportiva."""
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from exportar import PHASE
from planificar import ROOT, VENUES, load, paths

def main():
    data,matches,teams,groups=load()
    names={c['id']:c['name'] for c in data['categories']}
    workbook=Workbook()
    summary=workbook.active
    summary.title='Diagnóstico'
    for row in [
        ('Control','Resultado'),
        ('Estado','Inviable. Este archivo no asigna horarios.'),
        ('Datos','146 partidos, 51 equipos, 6 categorías'),
        ('Conflicto','CD Génova de Cadete y Sub-11 debe quedar libre de coincidencias y disponer de traslado.'),
        ('Cadete','Al menos siete cruces el 29 en una sede.'),
        ('Sub-11','Al menos dos partidos de grupos, las semifinales y la final el 29.'),
        ('Misma sede','Inviable a minutos exactos incluso con los tiempos reglamentarios mínimos.'),
        ('Sedes distintas','Inviable incluso con 17 minutos de margen, incluida la citación de 15 minutos.'),
        ('Informe','Consultar validacion.md en el mismo directorio.'),
    ]:
        summary.append(row)
    fixtures=workbook.create_sheet('146 encuentros')
    fixtures.append(('Categoría','Fase','Grupo','Local u origen','Visitante u origen','Identificador'))
    roster=workbook.create_sheet('51 equipos')
    roster.append(('Equipo','Categoría','Grupo','Identificador'))
    site=workbook.create_sheet('Sedes disponibles')
    site.append(('Instalación','Configuración','Ubicación adicional'))
    trails=workbook.create_sheet('Cruces posibles')
    trails.append(('Equipo','Categoría','Grupo','Puesto','Resultado de semifinal','Partidos posibles en esta trayectoria'))
    def label(m,side):
        if team:=m[side+'_team_id']:
            return teams[team]['name']
        src=m[side+'_source']
        if ':' in src:
            kind,previous=src.split(':')
            return ('Ganador de ' if kind=='W' else 'Perdedor de ')+previous
        return src[:-1]+'.º grupo '+src[-1]
    for mid,m in matches.items():
        fixtures.append((names[m['category_id']],PHASE[m['phase']],m['group_name'],label(m,'home'),label(m,'away'),mid))
    for tid,t in teams.items():
        roster.append((t['name'],names[t['category_id']],t['group_name'],tid))
    for code,name in VENUES.items():
        config='1 F11' if code in ('antoni','kiko') else '2 F7/F8 o 1 F11'
        site.append((name,config,'Carrer des Cubells 12, Eivissa' if code=='canto' else ''))
    for tid,rank,win,ids in paths(matches,teams,groups):
        if tid not in ('cad-02','u11-02','u11-03'):
            continue
        t=teams[tid]
        trails.append((t['name'],names[t['category_id']],t['group_name'],rank,'Victoria' if win else 'Derrota',', '.join(sorted(ids))))
    for ws in workbook:
        ws.freeze_panes='A2'
        if ws!=summary:
            ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:
            cell.font=Font(color='FFFFFF',bold=True)
            cell.fill=PatternFill('solid',fgColor='192B52')
        for col in ws.columns:
            ws.column_dimensions[get_column_letter(col[0].column)].width=min(112,2+max(len(str(c.value or '')) for c in col))
    filename=ROOT/'Trofeu-Ibiza-2026-diagnostico.xlsx'
    workbook.save(filename)
    check=load_workbook(filename,read_only=True)
    assert check['146 encuentros'].max_row==147
    assert check['51 equipos'].max_row==52
    assert check['Sedes disponibles'].max_row==7

if __name__=='__main__':
    main()
