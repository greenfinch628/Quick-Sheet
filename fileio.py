"""File adapters; Excel support is an optional, lazily loaded dependency."""
import csv
import json
import re
from pathlib import Path
from datetime import date, datetime
from sheet import Sheet, coordinates, address

def excel_module():
    try: import openpyxl
    except ImportError as error: raise ValueError('XLSX support requires openpyxl. Install with: python -m pip install -r requirements.txt') from error
    return openpyxl

def read_sheet(path):
    path=Path(path); ext=path.suffix.lower()
    if ext=='.mini': return Sheet.from_data(json.loads(path.read_text(encoding='utf-8-sig')))
    sheet=Sheet()
    if ext in ('.csv','.tsv'):
        if path.stat().st_size > 32*1024*1024:
            raise ValueError('Delimited file exceeds the 32 MiB import limit')
        count=0
        with path.open(encoding='utf-8-sig',newline='') as stream:
            try:
                for r,row in enumerate(csv.reader(stream,delimiter='\t' if ext=='.tsv' else ',',strict=True)):
                    count += len(row)
                    if count > 1000000 or r >= 1000000:
                        raise ValueError('Delimited file exceeds the 1,000,000 cell/row import limit')
                    for c,value in enumerate(row):
                        if value: sheet.cells[address(r,c)]=value
            except csv.Error as error:
                raise ValueError(f'Malformed or oversized delimited data: {error}') from error
        return sheet
    if ext!='.xlsx': raise ValueError('Use .mini, .csv, .tsv, or .xlsx')
    ox=excel_module(); wb=ox.load_workbook(path,data_only=False)
    try:
        ws=wb.active
        if ws.max_row*ws.max_column>1000000: raise ValueError('Excel sheet exceeds the lightweight import limit (1,000,000 cells)')
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is None and not cell.has_style: continue
                key=cell.coordinate; value=cell.value
                if isinstance(value,(date,datetime)): value=value.isoformat(sep=' ') if isinstance(value,datetime) else value.isoformat()
                if value is not None: sheet.cells[key]=str(value)
                st={}
                fmt=cell.number_format
                if cell.is_date: st['format']='Date/time' if any(x in fmt.lower() for x in ('h','s')) else 'Date'
                elif '%' in fmt: st['format']='Percentage'
                elif '$' in fmt: st['format']='Currency'
                elif fmt=='@': st['format']='Text'
                elif fmt!='General': st['format']='Decimal'
                if fmt not in ('General','@') and not cell.is_date: st['decimals']=0
                if '.' in fmt: st['decimals']=len(re.match(r'[0#]*',fmt.split('.',1)[1])[0])
                st.update(bold=bool(cell.font.bold),italic=bool(cell.font.italic),underline=bool(cell.font.underline))
                if cell.font.name: st['font_family']=cell.font.name
                if cell.font.sz: st['font_size']=int(cell.font.sz)
                if cell.alignment.horizontal in ('left','center','right'): st['alignment']=cell.alignment.horizontal
                if cell.font.color and cell.font.color.type=='rgb': st['foreground']='#'+cell.font.color.rgb[-6:]
                if cell.fill.fill_type=='solid' and cell.fill.fgColor.type=='rgb': st['background']='#'+cell.fill.fgColor.rgb[-6:]
                sheet.styles[key]=st
        for key,dim in ws.column_dimensions.items():
            if dim.width: sheet.col_widths[str(coordinates(key+'1')[1])]=round(dim.width*7+5)
        for key,dim in ws.row_dimensions.items():
            if dim.height: sheet.row_heights[str(key-1)]=round(dim.height*4/3)
        sheet.table=ws.freeze_panes=='A2'
        return sheet
    finally: wb.close()

def write_sheet(sheet,path):
    path=Path(path); ext=path.suffix.lower()
    temp=path.with_name(path.stem+'.tmp'+ext)
    try:
        if ext=='.mini': temp.write_text(json.dumps(sheet.dump(),indent=2),encoding='utf-8')
        elif ext in ('.csv','.tsv'):
            with temp.open('w',encoding='utf-8-sig',newline='') as stream:
                writer=csv.writer(stream,delimiter='\t' if ext=='.tsv' else ',')
                rows,cols=sheet.extent()
                for r in range(rows): writer.writerow([sheet.display(r,c) for c in range(cols)])
        elif ext=='.xlsx':
            ox=excel_module(); wb=ox.Workbook(); ws=wb.active; ws.title='Quick-Sheet'
            from openpyxl.styles import Font, Alignment, PatternFill
            for key in sheet.cells.keys()|sheet.styles.keys():
                r,c=coordinates(key); raw=sheet.raw(r,c); st=sheet.style(r,c)
                target=ws.cell(r+1,c+1)
                if raw.startswith('=') and st.get('format')!='Text':
                    target.value=re.sub(r'^=\s*AUTOSUM(?=\s*\()', '=SUM',raw,flags=re.IGNORECASE)
                else:
                    value=sheet.value(r,c)
                    target.value=value if value!='' else None
                    if isinstance(value,str): target.data_type='s'
                decimals=int(st.get('decimals',0)); digits='.'+'0'*decimals if decimals else ''
                target.number_format={'Text':'@','Decimal':'#,##0'+digits,'Currency':'$#,##0'+digits,'Percentage':'0'+digits+'%','Date':'yyyy-mm-dd','Date/time':'yyyy-mm-dd hh:mm:ss'}.get(st.get('format'),'0'+digits)
                target.font=Font(name=st.get('font_family',sheet.cell_font),size=st.get('font_size',sheet.cell_size),underline='single' if st.get('underline') else None,bold=st.get('bold',False),italic=st.get('italic',False),color=st.get('foreground','#192c3b').lstrip('#'))
                target.alignment=Alignment(horizontal=st.get('alignment','left'))
                if st.get('background'): target.fill=PatternFill('solid',fgColor=st['background'].lstrip('#'))
            for key,value in sheet.col_widths.items(): ws.column_dimensions[address(0,int(key))[:-1]].width=max(1,(value-5)/7)
            for key,value in sheet.row_heights.items(): ws.row_dimensions[int(key)+1].height=value*3/4
            if sheet.table: ws.freeze_panes='A2'
            if sheet.table: ws.auto_filter.ref=ws.dimensions
            wb.save(temp); wb.close()
        else: raise ValueError('Use .mini, .csv, .tsv, or .xlsx')
        temp.replace(path)
    finally:
        if temp.exists(): temp.unlink()


def validate_workbook(data):
    """Validate the versioned native envelope before changing application state."""
    if not isinstance(data, dict) or data.get('format') != 'quick-sheet-workbook' or data.get('version') not in (1,2):
        raise ValueError('Unsupported Quick-Sheet workbook format or version')
    items=data.get('worksheets')
    if not isinstance(items,list) or not items:
        raise ValueError('A workbook must contain at least one worksheet')
    names=set()
    for item in items:
        if not isinstance(item,dict): raise ValueError('Invalid worksheet')
        name=item.get('name')
        if (not isinstance(name,str) or not name.strip() or len(name)>31
                or any(c in name for c in '[]:*?/\\') or name.casefold() in names):
            raise ValueError('Invalid or duplicate worksheet name')
        names.add(name.casefold())
        if not isinstance(item.get('sheet'),dict): raise ValueError('Invalid worksheet data')
        kind=item.get('type','spreadsheet')
        payload=item['sheet']
        if kind not in ('spreadsheet','text'): raise ValueError('Unsupported worksheet type')
        if kind=='text':
            if data['version']!=2 or payload.get('type')!='text' or not isinstance(payload.get('text'),str):
                raise ValueError('Invalid text worksheet data')
        else:
            if payload.get('type','spreadsheet')!='spreadsheet': raise ValueError('Unsupported worksheet data type')
            Sheet.from_data(payload)
    active=data.get('active',0)
    if type(active) is not int or not 0<=active<len(items):
        raise ValueError('Invalid active worksheet')
    return dict(data,active=active)


def read_workbook(path):
    return validate_workbook(json.loads(Path(path).read_text(encoding='utf-8-sig')))


def write_workbook(data,path):
    data=validate_workbook(data)
    path=Path(path)
    # Unique sibling temporary file makes replacement atomic on the same filesystem.
    import tempfile
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,
                                         prefix=path.name+'.',suffix='.tmp',delete=False) as stream:
            temp=Path(stream.name)
            json.dump(data,stream,ensure_ascii=False,indent=2)
        temp.replace(path)
    finally:
        if temp is not None: temp.unlink(missing_ok=True)
