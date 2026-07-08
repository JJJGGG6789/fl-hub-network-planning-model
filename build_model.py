import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

wb = Workbook()

# ---------- styles ----------
FONT_NAME = "Arial"
NAVY = "1F4E78"
LIGHTBLUE = "DCE6F1"
YELLOW = "FFFF00"
GREY = "F2F2F2"

def base_font(**kw):
    return Font(name=FONT_NAME, size=10, **kw)

TITLE_FONT = Font(name=FONT_NAME, size=14, bold=True, color="FFFFFF")
SUBTITLE_FONT = Font(name=FONT_NAME, size=10, italic=True, color="595959")
SECTION_FONT = Font(name=FONT_NAME, size=11, bold=True, color=NAVY)
HEADER_FONT = Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF")
INPUT_FONT = Font(name=FONT_NAME, size=10, color="0000FF")
FORMULA_FONT = Font(name=FONT_NAME, size=10, color="000000")
LINK_FONT = Font(name=FONT_NAME, size=10, color="008000")
BOLD_FONT = Font(name=FONT_NAME, size=10, bold=True)
NOTE_FONT = Font(name=FONT_NAME, size=9, italic=True, color="C00000")

HEADER_FILL = PatternFill("solid", fgColor=NAVY)
TITLE_FILL = PatternFill("solid", fgColor=NAVY)
ASSUMPTION_FILL = PatternFill("solid", fgColor=YELLOW)
SUBTOTAL_FILL = PatternFill("solid", fgColor=LIGHTBLUE)
STRIPE_FILL = PatternFill("solid", fgColor=GREY)

THIN = Side(style="thin", color="B7B7B7")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

CUR_FMT = '$#,##0;($#,##0);"-"'
NUM_FMT = '#,##0;(#,##0);"-"'
PCT_FMT = '0.0%'
MILE_FMT = '#,##0.0'

def sheet_title(ws, text, ncols, subtitle=None):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c = ws.cell(row=1, column=1, value=text)
    c.font = TITLE_FONT
    c.fill = TITLE_FILL
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 26
    if subtitle:
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
        c2 = ws.cell(row=2, column=1, value=subtitle)
        c2.font = SUBTITLE_FONT

def header_row(ws, row, headers, start_col=1):
    for i, h in enumerate(headers):
        c = ws.cell(row=row, column=start_col + i, value=h)
        c.font = HEADER_FONT
        c.fill = HEADER_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER

def style_cell(c, font=None, fmt=None, fill=None, align=None, border=True):
    if font: c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if align: c.alignment = align
    if border: c.border = BORDER

def set_col_widths(ws, widths):
    for i, w in enumerate(widths):
        ws.column_dimensions[get_column_letter(i+1)].width = w

HUBS = ["Miami", "Orlando", "Tampa", "Jacksonville"]

DESTS = [
    ("Miami", "Miami-Dade"), ("Fort Lauderdale", "Broward"), ("West Palm Beach", "Palm Beach"),
    ("Boca Raton", "Palm Beach"), ("Naples", "Collier"), ("Fort Myers", "Lee"),
    ("Sarasota", "Sarasota"), ("Tampa", "Hillsborough"), ("St. Petersburg", "Pinellas"),
    ("Clearwater", "Pinellas"), ("Lakeland", "Polk"), ("Orlando", "Orange"),
    ("Kissimmee", "Osceola"), ("Daytona Beach", "Volusia"), ("Melbourne", "Brevard"),
    ("Ocala", "Marion"), ("Gainesville", "Alachua"), ("Jacksonville", "Duval"),
    ("Tallahassee", "Leon"), ("Pensacola", "Escambia"), ("Panama City", "Bay"),
    ("Port St. Lucie", "St. Lucie"), ("Key West", "Monroe"), ("Sebring", "Highlands"),
]

# one-way road miles, placeholder assumptions [Miami, Orlando, Tampa, Jacksonville]
MILES = {
    "Miami": [15, 30, 70, 45, 110, 140, 220, 280, 265, 290, 230, 235, 220, 260, 170, 280, 335, 345, 480, 660, 560, 120, 160, 150],
    "Orlando": [235, 210, 170, 190, 200, 155, 130, 85, 100, 95, 55, 15, 20, 55, 70, 85, 115, 145, 255, 435, 335, 115, 375, 85],
    "Tampa": [280, 255, 215, 235, 155, 130, 60, 15, 25, 25, 35, 85, 100, 135, 150, 100, 130, 200, 245, 420, 320, 200, 420, 100],
    "Jacksonville": [345, 320, 280, 300, 350, 320, 260, 200, 220, 220, 170, 145, 160, 90, 195, 100, 70, 15, 165, 345, 250, 250, 490, 225],
}

LINEHAUL_MILES = {"Miami": 660, "Orlando": 440, "Tampa": 465, "Jacksonville": 345}

# ============================================================
# Sheet 00: 说明_ReadMe
# ============================================================
ws = wb.active
ws.title = "00_说明ReadMe"
set_col_widths(ws, [28, 90])
sheet_title(ws, "Florida Hub Network Planning Model — 佛州Hub网络规划模型 v1", 2,
            "大件尾程配送 · 佛州Hub选址与成本测算框架（假设数据占位版，待替换为实际数据）")

rows = [
    ("模型目的", "测算在Miami / Orlando / Tampa / Jacksonville四个候选城市开设Florida Hub的最优位置，"
                 "并给出干线/支线成本、周班次预测与线路规划建议。"),
    ("适用范围", "大件尾程配送业务；53尺挂车按700票/车计算容量；每条线路每天最多1班，每周最多7班。"),
    ("", ""),
    ("Sheet结构", "01 Hub候选城市参数 → 02 目的地网点清单 → 03 里程矩阵(支线) → 04 干线场景与成本参数 → "
                 "05 货量假设与预测 → 06 班次计算 → 07 成本计算(周) → 08 成本计算(月) → 09 Hub排名对比"),
    ("", ""),
    ("颜色规范", ""),
    ("  蓝色字体", "人工输入的假设值/参数，可自由修改"),
    ("  黑色字体", "公式自动计算，请勿手动覆盖"),
    ("  绿色字体", "引用自其他Sheet的数据"),
    ("  黄色底色", "关键假设，当前为占位数据，正式使用前请替换为真实数据（仓租、人工、里程、货量）"),
    ("", ""),
    ("当前版本局限", "1) 里程矩阵为占位估算值，非实测公路里程；2) 货量为假设基准值+增长率生成，非历史真实数据；"
                    "3) 月度预测采用简化换算（周×4.33），未按自然月天数精确对齐，v2需改进；"
                    "4) 模型假设每个候选城市各自作为唯一Hub服务全佛州，暂未测试多Hub组合方案。"),
    ("下一步", "待实际仓租报价、人工成本、历史货量、精确里程数据到位后，替换黄色底色单元格即可自动重算全部结果。"),
]
r = 4
for label, text in rows:
    if label == "":
        r += 1
        continue
    c1 = ws.cell(row=r, column=1, value=label)
    c1.font = BOLD_FONT if not label.startswith(" ") else base_font()
    c1.alignment = Alignment(vertical="top")
    c2 = ws.cell(row=r, column=2, value=text)
    c2.alignment = Alignment(wrap_text=True, vertical="top")
    c2.font = base_font()
    ws.row_dimensions[r].height = 30
    r += 1

# ============================================================
# Sheet 01: Hub候选城市参数
# ============================================================
ws = wb.create_sheet("01_Hub候选城市参数")
ncols = 11
set_col_widths(ws, [6, 16, 14, 14, 16, 14, 12, 12, 12, 14, 14])
sheet_title(ws, "01. Hub候选城市参数（仓租 · 人工）", ncols, "黄色底色=占位假设值，请替换为实际报价/预算")
headers = ["序号", "Hub候选城市", "所在County", "假设仓库面积\n(sqft)", "仓租单价\n($/sqft/月)",
           "月仓租($)", "假设员工\n人数(人)", "人均时薪\n($/hr)", "每周工时\n(hr/人)",
           "周人工成本($)", "月人工成本($)"]
header_row(ws, 4, headers)
ws.row_dimensions[4].height = 32

hub_data = [
    ("Miami", "Miami-Dade", 60000, 0.85, 25, 18.0, 40),
    ("Orlando", "Orange", 55000, 0.65, 22, 17.0, 40),
    ("Tampa", "Hillsborough", 55000, 0.60, 22, 17.0, 40),
    ("Jacksonville", "Duval", 50000, 0.55, 20, 16.5, 40),
]
r = 5
HUB_ROW = {}
for i, (city, county, area, rent, hc, wage, hrs) in enumerate(hub_data):
    HUB_ROW[city] = r
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city).font = BOLD_FONT
    ws.cell(row=r, column=3, value=county)
    c = ws.cell(row=r, column=4, value=area); style_cell(c, INPUT_FONT, NUM_FMT, ASSUMPTION_FILL)
    c = ws.cell(row=r, column=5, value=rent); style_cell(c, INPUT_FONT, '$#,##0.00', ASSUMPTION_FILL)
    c = ws.cell(row=r, column=6, value=f"=D{r}*E{r}"); style_cell(c, FORMULA_FONT, CUR_FMT)
    c = ws.cell(row=r, column=7, value=hc); style_cell(c, INPUT_FONT, NUM_FMT, ASSUMPTION_FILL)
    c = ws.cell(row=r, column=8, value=wage); style_cell(c, INPUT_FONT, '$#,##0.00', ASSUMPTION_FILL)
    c = ws.cell(row=r, column=9, value=hrs); style_cell(c, INPUT_FONT, NUM_FMT)
    c = ws.cell(row=r, column=10, value=f"=G{r}*H{r}*I{r}"); style_cell(c, FORMULA_FONT, CUR_FMT)
    c = ws.cell(row=r, column=11, value=f"=J{r}*4.33"); style_cell(c, FORMULA_FONT, CUR_FMT)
    for col in [1,2,3,9]:
        ws.cell(row=r, column=col).border = BORDER
    r += 1
ws.freeze_panes = "A5"

# stash for later sheets
HUB_LABEL_ROW = 4

# ============================================================
# Sheet 02: 目的地网点清单
# ============================================================
ws = wb.create_sheet("02_目的地网点清单")
set_col_widths(ws, [6, 20, 16, 40])
sheet_title(ws, "02. 目的地网点清单（20-30个代表城市/商圈）", 4, "覆盖全佛州主要人口与货量集中区域")
header_row(ws, 4, ["编号", "目的地城市", "所属County", "备注"])
r = 5
DEST_ROW = {}
for i, (city, county) in enumerate(DESTS):
    DEST_ROW[city] = r
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    ws.cell(row=r, column=3, value=county)
    note = "同时为Hub候选城市（本地配送）" if city in HUBS else ""
    c = ws.cell(row=r, column=4, value=note); c.font = NOTE_FONT
    for col in range(1,5):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
ws.freeze_panes = "A5"

# ============================================================
# Sheet 03: 里程矩阵_支线
# ============================================================
ws = wb.create_sheet("03_里程矩阵_支线")
set_col_widths(ws, [6, 20, 14, 14, 14, 16])
sheet_title(ws, "03. Hub → 目的地 支线里程矩阵（单程英里）", 6,
            "黄色底色=占位假设值，请替换为实际公路里程测量结果（如Google Maps）")
header_row(ws, 4, ["编号", "目的地城市", "Miami\n里程(mi)", "Orlando\n里程(mi)", "Tampa\n里程(mi)", "Jacksonville\n里程(mi)"])
r = 5
DEST3_ROW = {}
for i, (city, county) in enumerate(DESTS):
    DEST3_ROW[city] = r
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    for j, hub in enumerate(HUBS):
        c = ws.cell(row=r, column=3+j, value=MILES[hub][i])
        style_cell(c, INPUT_FONT, MILE_FMT, ASSUMPTION_FILL)
    for col in range(1,7):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
DEST3_LAST = r - 1
ws.freeze_panes = "A5"
MILE_COL = {"Miami": "C", "Orlando": "D", "Tampa": "E", "Jacksonville": "F"}

# ============================================================
# Sheet 04: 干线场景与成本参数
# ============================================================
ws = wb.create_sheet("04_干线场景与成本参数")
set_col_widths(ws, [26, 18, 40])
sheet_title(ws, "04. 干线场景与成本参数", 3, "车辆容量 · 支线单价 · 干线单价三场景 · 干线里程")

r = 4
ws.cell(row=r, column=1, value="① 车辆容量参数").font = SECTION_FONT; r += 1
header_row(ws, r, ["参数", "数值", "说明"]); r += 1
CAP_ROW = r
ws.cell(row=r, column=1, value="53尺挂车容量(票/车)")
c = ws.cell(row=r, column=2, value=700); style_cell(c, INPUT_FONT, NUM_FMT, ASSUMPTION_FILL)
ws.cell(row=r, column=3, value="每周每条线路最多1班/天，即最多7班/周").font = NOTE_FONT
for col in range(1,4): ws.cell(row=r, column=col).border = BORDER
r += 2

ws.cell(row=r, column=1, value="② 支线单价（固定假设）").font = SECTION_FONT; r += 1
header_row(ws, r, ["参数", "数值", "说明"]); r += 1
SPOKE_RATE_ROW = r
ws.cell(row=r, column=1, value="支线单价($/mile)")
c = ws.cell(row=r, column=2, value=3.5); style_cell(c, INPUT_FONT, '$#,##0.00', ASSUMPTION_FILL)
ws.cell(row=r, column=3, value="Hub到各目的地末端配送单价").font = NOTE_FONT
for col in range(1,4): ws.cell(row=r, column=col).border = BORDER
r += 2

ws.cell(row=r, column=1, value="③ 干线单价三场景").font = SECTION_FONT; r += 1
header_row(ws, r, ["场景", "单价($/mile)", "说明"]); r += 1
SCEN_ROW0 = r
scenarios = [("场景1-低价", 2.5), ("场景2-中价(默认)", 3.5), ("场景3-高价", 4.0)]
for name, rate in scenarios:
    ws.cell(row=r, column=1, value=name)
    c = ws.cell(row=r, column=2, value=rate); style_cell(c, INPUT_FONT, '$#,##0.00', ASSUMPTION_FILL)
    for col in range(1,4): ws.cell(row=r, column=col).border = BORDER
    r += 1
r += 1

ws.cell(row=r, column=1, value="④ 干线里程（Hub → 跨州转运终点，占位）").font = SECTION_FONT; r += 1
ws.cell(row=r, column=1, value="干线终点(可编辑)")
c = ws.cell(row=r, column=2, value="Atlanta, GA (代表跨州转运中心)")
style_cell(c, INPUT_FONT, None, ASSUMPTION_FILL)
r += 1
header_row(ws, r, ["Hub候选城市", "干线单程里程(mi)", "说明"]); r += 1
LINEHAUL_ROW = {}
for hub in HUBS:
    LINEHAUL_ROW[hub] = r
    ws.cell(row=r, column=1, value=hub)
    c = ws.cell(row=r, column=2, value=LINEHAUL_MILES[hub]); style_cell(c, INPUT_FONT, MILE_FMT, ASSUMPTION_FILL)
    ws.cell(row=r, column=3, value="占位估算，请替换为实际干线里程").font = NOTE_FONT
    for col in range(1,4): ws.cell(row=r, column=col).border = BORDER
    r += 1

SHEET04 = "'04_干线场景与成本参数'"
CAP_CELL = f"{SHEET04}!$B${CAP_ROW}"
SPOKE_RATE_CELL = f"{SHEET04}!$B${SPOKE_RATE_ROW}"
SCEN_CELL = {1: f"{SHEET04}!$B${SCEN_ROW0}", 2: f"{SHEET04}!$B${SCEN_ROW0+1}", 3: f"{SHEET04}!$B${SCEN_ROW0+2}"}
LINEHAUL_MILE_CELL = {hub: f"{SHEET04}!$B${LINEHAUL_ROW[hub]}" for hub in HUBS}

# ============================================================
# Sheet 05: 货量假设与预测
# ============================================================
ws = wb.create_sheet("05_货量假设与预测")
ncols = 16
set_col_widths(ws, [6, 18] + [12, 12] + [9]*12)
sheet_title(ws, "05. 货量假设与预测（周维度 W1-W12 / 月维度 M1-M3）", ncols,
            "黄色底色=占位假设值，请替换为历史真实货量数据；预测公式=基准值×(1+增长率)^期数")

BASE_WEEKLY = [900,650,500,350,250,400,300,850,500,350,300,800,350,300,300,250,250,750,300,250,200,300,100,120]

r = 4
ws.cell(row=r, column=1, value="① 周维度预测（票数/周）").font = SECTION_FONT
r += 1
wk_headers = ["编号","目的地城市","基准周票数\n(票)","周环比\n增长率"] + [f"W{i}" for i in range(1,13)]
header_row(ws, r, wk_headers)
ws.row_dimensions[r].height = 28
WK_HEADER_ROW = r
r += 1
WK_START = r
for i, (city, county) in enumerate(DESTS):
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    c = ws.cell(row=r, column=3, value=BASE_WEEKLY[i]); style_cell(c, INPUT_FONT, NUM_FMT, ASSUMPTION_FILL)
    c = ws.cell(row=r, column=4, value=0.01); style_cell(c, INPUT_FONT, PCT_FMT, ASSUMPTION_FILL)
    for w in range(1, 13):
        col = 4 + w
        if w == 1:
            f = f"=$C{r}"
        else:
            prev_col = get_column_letter(col-1)
            f = f"={prev_col}{r}*(1+$D{r})"
        c = ws.cell(row=r, column=col, value=f)
        style_cell(c, FORMULA_FONT, NUM_FMT)
    for col in range(1, ncols+1):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
WK_END = r - 1
# total row (skip growth-rate column D)
ws.cell(row=r, column=2, value="合计 Total").font = BOLD_FONT
for col in [3] + list(range(5, ncols+1)):
    letter = get_column_letter(col)
    c = ws.cell(row=r, column=col, value=f"=SUM({letter}{WK_START}:{letter}{WK_END})")
    style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
WK_TOTAL_ROW = r
r += 3

ws.cell(row=r, column=1, value="② 月维度预测（票数/月，简化独立测算，v1近似）").font = SECTION_FONT
r += 1
mo_headers = ["编号","目的地城市","基准月票数\n(票)","月环比\n增长率","M1","M2","M3"]
header_row(ws, r, mo_headers)
ws.row_dimensions[r].height = 28
r += 1
MO_START = r
for i, (city, county) in enumerate(DESTS):
    base_month = round(BASE_WEEKLY[i]*4.33)
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    c = ws.cell(row=r, column=3, value=base_month); style_cell(c, INPUT_FONT, NUM_FMT, ASSUMPTION_FILL)
    c = ws.cell(row=r, column=4, value=0.04); style_cell(c, INPUT_FONT, PCT_FMT, ASSUMPTION_FILL)
    for m in range(1, 4):
        col = 4 + m
        if m == 1:
            f = f"=$C{r}"
        else:
            prev_col = get_column_letter(col-1)
            f = f"={prev_col}{r}*(1+$D{r})"
        c = ws.cell(row=r, column=col, value=f)
        style_cell(c, FORMULA_FONT, NUM_FMT)
    for col in range(1, 8):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
MO_END = r - 1
ws.cell(row=r, column=2, value="合计 Total").font = BOLD_FONT
for col in [3] + list(range(5, 8)):
    letter = get_column_letter(col)
    c = ws.cell(row=r, column=col, value=f"=SUM({letter}{MO_START}:{letter}{MO_END})")
    style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
MO_TOTAL_ROW = r
ws.freeze_panes = "C6"

SHEET05 = "'05_货量假设与预测'"
WK_COL_W1 = "E"   # column E = W1 (4 + 1)
MO_COL_M1 = "E"   # column E = M1 (4 + 1)

# ============================================================
# Sheet 06: 班次计算（Hub独立，货量与Hub选择无关）
# ============================================================
ws = wb.create_sheet("06_班次计算")
ncols = 7
set_col_widths(ws, [6, 20, 14, 12, 14, 14, 12])
sheet_title(ws, "06. 班次计算（每周所需车次，与Hub选址无关，取决于货量与车辆容量）", ncols,
            f"所需车次 = ROUNDUP(票数/{{车辆容量}},0)；超过7班/周需拆线或增加运力预警")
r = 4
header_row(ws, r, ["编号","目的地城市","本周预测票数\n(W1)","所需车次\n(周)","超限预警\n(周)","本月预测票数\n(M1)","所需车次\n(月,参考)"])
ws.row_dimensions[r].height = 30
r += 1
FREQ_START = r
for i, (city, county) in enumerate(DESTS):
    wk_row = WK_START + i
    mo_row = MO_START + i
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    c = ws.cell(row=r, column=3, value=f"={SHEET05}!${WK_COL_W1}${wk_row}")
    style_cell(c, LINK_FONT, NUM_FMT)
    c = ws.cell(row=r, column=4, value=f"=ROUNDUP(C{r}/{CAP_CELL},0)")
    style_cell(c, FORMULA_FONT, NUM_FMT)
    c = ws.cell(row=r, column=5, value=f'=IF(D{r}>7,"⚠超限,需拆线/加大运力","正常")')
    style_cell(c, FORMULA_FONT)
    c = ws.cell(row=r, column=6, value=f"={SHEET05}!${MO_COL_M1}${mo_row}")
    style_cell(c, LINK_FONT, NUM_FMT)
    c = ws.cell(row=r, column=7, value=f"=ROUNDUP(F{r}/{CAP_CELL},0)")
    style_cell(c, FORMULA_FONT, NUM_FMT)
    for col in range(1, ncols+1):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
FREQ_END = r - 1
ws.cell(row=r, column=2, value="合计 Total").font = BOLD_FONT
c = ws.cell(row=r, column=3, value=f"=SUM(C{FREQ_START}:C{FREQ_END})"); style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
c = ws.cell(row=r, column=6, value=f"=SUM(F{FREQ_START}:F{FREQ_END})"); style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
FREQ_TOTAL_ROW = r
r += 1
ws.cell(row=r, column=2, value="Hub进货干线所需车次(周)").font = BOLD_FONT
c = ws.cell(row=r, column=3, value=f"=ROUNDUP(C{FREQ_TOTAL_ROW}/{CAP_CELL},0)")
style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
LINEHAUL_FREQ_ROW = r
r += 1
ws.cell(row=r, column=2, value="干线超限预警(周)").font = BOLD_FONT
c = ws.cell(row=r, column=3, value=f'=IF(C{LINEHAUL_FREQ_ROW}>7,"⚠超限,需拆线/加大运力","正常")')
style_cell(c, BOLD_FONT)
ws.freeze_panes = "C5"

SHEET06 = "'06_班次计算'"
FREQ_CELL = lambda i: f"{SHEET06}!$D${FREQ_START+i}"
LINEHAUL_FREQ_CELL = f"{SHEET06}!$C${LINEHAUL_FREQ_ROW}"

# ============================================================
# Sheet 07: 成本计算_周
# ============================================================
ws = wb.create_sheet("07_成本计算_周")
ncols = 6
set_col_widths(ws, [6, 20, 12, 12, 12, 14])
sheet_title(ws, "07. 成本计算（周维度）— 支线成本明细 + 4城市汇总", ncols,
            "每个候选Hub独立测算：假设该城市为佛州唯一Hub，直接服务全部24个目的地网点")

SHEET03 = "'03_里程矩阵_支线'"
SHEET01 = "'01_Hub候选城市参数'"

r = 4
SPOKE_TOTAL_ROW = {}
for hub in HUBS:
    ws.cell(row=r, column=1, value=f"◆ Hub候选：{hub} — 支线成本明细（周）").font = SECTION_FONT
    r += 1
    header_row(ws, r, ["编号","目的地城市","里程(mi)","周所需车次","支线单价($/mi)","周支线成本($)"])
    r += 1
    blk_start = r
    mcol = MILE_COL[hub]
    for i, (city, county) in enumerate(DESTS):
        dest3_row = DEST3_ROW[city]
        freq_row = FREQ_START + i
        ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=2, value=city)
        c = ws.cell(row=r, column=3, value=f"={SHEET03}!${mcol}${dest3_row}"); style_cell(c, LINK_FONT, MILE_FMT)
        c = ws.cell(row=r, column=4, value=f"={SHEET06}!$D${freq_row}"); style_cell(c, LINK_FONT, NUM_FMT)
        c = ws.cell(row=r, column=5, value=f"={SPOKE_RATE_CELL}"); style_cell(c, LINK_FONT, '$#,##0.00')
        c = ws.cell(row=r, column=6, value=f"=C{r}*D{r}*E{r}"); style_cell(c, FORMULA_FONT, CUR_FMT)
        for col in range(1, ncols+1):
            ws.cell(row=r, column=col).border = BORDER
        r += 1
    blk_end = r - 1
    ws.cell(row=r, column=2, value=f"{hub} 支线成本合计(周)").font = BOLD_FONT
    c = ws.cell(row=r, column=6, value=f"=SUM(F{blk_start}:F{blk_end})")
    style_cell(c, BOLD_FONT, CUR_FMT, SUBTOTAL_FILL)
    SPOKE_TOTAL_ROW[hub] = r
    r += 2
ws.freeze_panes = "A5"

# ---- Summary block ----
ws.cell(row=r, column=1, value="◆ 四城市成本汇总对比（周维度）").font = SECTION_FONT
r += 1
SUMMARY07_HEADER = r
header_row(ws, r, ["Hub候选城市","支线成本\n合计(周)","仓租\n(周)","人工\n(周)","干线里程\n(mi)","干线车次\n(周)",
                    "干线成本\n场景1-低($2.5)","干线成本\n场景2-中($3.5)","干线成本\n场景3-高($4.0)",
                    "总成本\n场景1-低","总成本\n场景2-中","总成本\n场景3-高"], start_col=1)
ws.row_dimensions[r].height = 34
r += 1
SUMMARY07_START = r
SUMMARY07_ROW = {}
for hub in HUBS:
    SUMMARY07_ROW[hub] = r
    hub_row1 = HUB_ROW[hub]
    ws.cell(row=r, column=1, value=hub).font = BOLD_FONT
    c = ws.cell(row=r, column=2, value=f"=F{SPOKE_TOTAL_ROW[hub]}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=3, value=f"={SHEET01}!$F${hub_row1}/4.33"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=4, value=f"={SHEET01}!$J${hub_row1}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=5, value=f"={LINEHAUL_MILE_CELL[hub]}"); style_cell(c, LINK_FONT, MILE_FMT)
    c = ws.cell(row=r, column=6, value=f"={LINEHAUL_FREQ_CELL}"); style_cell(c, LINK_FONT, NUM_FMT)
    for k, scen in enumerate([1,2,3]):
        col = 7 + k
        letter = get_column_letter(col)
        c = ws.cell(row=r, column=col, value=f"=$E{r}*{SCEN_CELL[scen]}*$F{r}")
        style_cell(c, FORMULA_FONT, CUR_FMT)
    for k, scen in enumerate([1,2,3]):
        col = 10 + k
        src_col = get_column_letter(7+k)
        c = ws.cell(row=r, column=col, value=f"=$B{r}+$C{r}+$D{r}+{src_col}{r}")
        style_cell(c, BOLD_FONT, CUR_FMT)
    for col in range(1, 13):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
SUMMARY07_END = r - 1

SHEET07 = "'07_成本计算_周'"

# ============================================================
# Sheet 08: 成本计算_月（简化换算：周×4.33，v1近似）
# ============================================================
ws = wb.create_sheet("08_成本计算_月")
ncols = 12
set_col_widths(ws, [16, 14, 12, 12, 12, 12, 15, 15, 15, 15, 15, 15])
sheet_title(ws, "08. 成本计算（月维度）— 四城市汇总（简化换算：周成本×4.33周/月）", ncols,
            "v1简化：支线/仓租/人工按周×4.33或Sheet01月度值直接取用；干线车次按月度总票数独立计算")
r = 4
header_row(ws, r, ["Hub候选城市","支线成本\n合计(月)","仓租\n(月)","人工\n(月)","干线里程\n(mi)","干线车次\n(月)",
                    "干线成本\n场景1-低","干线成本\n场景2-中","干线成本\n场景3-高",
                    "总成本\n场景1-低(月)","总成本\n场景2-中(月)","总成本\n场景3-高(月)"])
ws.row_dimensions[r].height = 34
r += 1
SUMMARY08_START = r
SUMMARY08_ROW = {}
for hub in HUBS:
    SUMMARY08_ROW[hub] = r
    hub_row1 = HUB_ROW[hub]
    wk_row = SUMMARY07_ROW[hub]
    ws.cell(row=r, column=1, value=hub).font = BOLD_FONT
    c = ws.cell(row=r, column=2, value=f"={SHEET07}!$B${wk_row}*4.33"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=3, value=f"={SHEET01}!$F${hub_row1}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=4, value=f"={SHEET01}!$K${hub_row1}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=5, value=f"={LINEHAUL_MILE_CELL[hub]}"); style_cell(c, LINK_FONT, MILE_FMT)
    c = ws.cell(row=r, column=6, value=f"=ROUNDUP({SHEET06}!$F${FREQ_TOTAL_ROW}/{CAP_CELL},0)")
    style_cell(c, FORMULA_FONT, NUM_FMT)
    for k, scen in enumerate([1,2,3]):
        col = 7 + k
        c = ws.cell(row=r, column=col, value=f"=$E{r}*{SCEN_CELL[scen]}*$F{r}")
        style_cell(c, FORMULA_FONT, CUR_FMT)
    for k, scen in enumerate([1,2,3]):
        col = 10 + k
        src_col = get_column_letter(7+k)
        c = ws.cell(row=r, column=col, value=f"=$B{r}+$C{r}+$D{r}+{src_col}{r}")
        style_cell(c, BOLD_FONT, CUR_FMT)
    for col in range(1, ncols+1):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
SUMMARY08_END = r - 1

SHEET08 = "'08_成本计算_月'"

# ============================================================
# Sheet 09: Hub排名对比
# ============================================================
ws = wb.create_sheet("09_Hub排名对比")
ncols = 14
set_col_widths(ws, [16, 15, 8, 15, 8, 15, 8, 16, 13, 14, 14, 12, 10, 10])
sheet_title(ws, "09. Hub排名对比（三种干线场景敏感性分析 + 综合建议）", ncols,
            "综合得分权重：总成本60% + 单票成本20% + 平均支线里程10% + 班次可行性10%（默认场景2-中价$3.5/mile）")
r = 4
headers = ["Hub候选城市","周总成本\n场景1-低","排名1","周总成本\n场景2-中","排名2","周总成本\n场景3-高","排名3",
           "月总成本\n场景2(默认)","月总票数","单票成本\n场景2(月)","平均支线\n里程(mi)","班次\n可行性","综合\n得分","综合\n排名"]
header_row(ws, r, headers)
ws.row_dimensions[r].height = 34
r += 1
S9_START = r
mo_total_e = f"{SHEET05}!$E${MO_TOTAL_ROW}"
for hub in HUBS:
    wk_row = SUMMARY07_ROW[hub]
    mo_row = SUMMARY08_ROW[hub]
    mcol = MILE_COL[hub]
    ws.cell(row=r, column=1, value=hub).font = BOLD_FONT
    c = ws.cell(row=r, column=2, value=f"={SHEET07}!$J${wk_row}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=4, value=f"={SHEET07}!$K${wk_row}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=6, value=f"={SHEET07}!$L${wk_row}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=8, value=f"={SHEET08}!$K${mo_row}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=9, value=f"={mo_total_e}"); style_cell(c, LINK_FONT, NUM_FMT)
    c = ws.cell(row=r, column=10, value=f"=H{r}/I{r}"); style_cell(c, FORMULA_FONT, '$#,##0.00')
    c = ws.cell(row=r, column=11, value=f"=AVERAGE({SHEET03}!${mcol}${DEST3_ROW[DESTS[0][0]]}:${mcol}${DEST3_ROW[DESTS[-1][0]]})")
    style_cell(c, LINK_FONT, MILE_FMT)
    c = ws.cell(row=r, column=12, value=f'=IF(OR({SHEET06}!$E${LINEHAUL_FREQ_ROW}<>"正常",COUNTIF({SHEET06}!$E${FREQ_START}:$E${FREQ_END},"正常")<{len(DESTS)}),"⚠预警","达标")')
    style_cell(c, FORMULA_FONT)
    for col in range(1, ncols+1):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
S9_END = r - 1

for rr in range(S9_START, S9_END+1):
    ws.cell(row=rr, column=3, value=f"=RANK(B{rr},$B${S9_START}:$B${S9_END},1)")
    ws.cell(row=rr, column=5, value=f"=RANK(D{rr},$D${S9_START}:$D${S9_END},1)")
    ws.cell(row=rr, column=7, value=f"=RANK(F{rr},$F${S9_START}:$F${S9_END},1)")
    for col in [3,5,7]:
        style_cell(ws.cell(row=rr, column=col), BOLD_FONT, NUM_FMT)
    feas = f'IF(L{rr}="达标",1,0)'
    score_f = (f"=0.6*(1-(H{rr}-MIN($H${S9_START}:$H${S9_END}))/(MAX($H${S9_START}:$H${S9_END})-MIN($H${S9_START}:$H${S9_END})+0.0000001))"
               f"+0.2*(1-(J{rr}-MIN($J${S9_START}:$J${S9_END}))/(MAX($J${S9_START}:$J${S9_END})-MIN($J${S9_START}:$J${S9_END})+0.0000001))"
               f"+0.1*(1-(K{rr}-MIN($K${S9_START}:$K${S9_END}))/(MAX($K${S9_START}:$K${S9_END})-MIN($K${S9_START}:$K${S9_END})+0.0000001))"
               f"+0.1*{feas}")
    c = ws.cell(row=rr, column=13, value=score_f)
    style_cell(c, BOLD_FONT, '0.000', SUBTOTAL_FILL)
for rr in range(S9_START, S9_END+1):
    c = ws.cell(row=rr, column=14, value=f"=RANK(M{rr},$M${S9_START}:$M${S9_END},0)")
    style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
r += 1
ws.cell(row=r, column=1, value="最终建议").font = SECTION_FONT
c = ws.cell(row=r, column=2, value=f'=INDEX($A${S9_START}:$A${S9_END},MATCH(MAX($M${S9_START}:$M${S9_END}),$M${S9_START}:$M${S9_END},0))&" 综合得分最高，建议作为首选Hub城市（默认中价场景，请结合三场景敏感性与实际数据复核）"')
style_cell(c, BOLD_FONT)
ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=ncols)
ws.freeze_panes = "A5"

# save
out_path = "FL_Hub_Network_Planning_Model_v1.xlsx"
wb.save(out_path)
print("saved", out_path)

