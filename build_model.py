import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.formatting.rule import FormulaRule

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
sheet_title(ws, "Florida Hub Network Planning Model — 佛州Hub网络规划模型 v1.1", 2,
            "大件尾程配送 · 佛州Hub选址与成本测算框架")

rows = [
    ("模型目的", "测算在Miami / Orlando / Tampa / Jacksonville四个候选城市开设Florida Hub的最优位置，"
                 "并给出干线/支线成本、周班次预测与线路规划建议。"),
    ("适用范围", "大件尾程配送业务；53尺挂车按700票/车计算容量；每条线路每天最多1班，每周最多7班（超出自动拆分为多条线路）。"),
    ("", ""),
    ("Sheet结构", "01 Hub候选城市参数 → 02 目的地网点清单 → 03 里程矩阵(支线) → 04 干线场景/评分权重参数 → "
                 "05 货量假设与预测 → 06 班次计算(含自动拆线) → 07 成本计算(周) → 08 成本计算(月) → 09 Hub排名对比"),
    ("", ""),
    ("v1.1 更新（相对v1）", ""),
    ("  仓租/人工", "已替换为2025-2026市场调研估算值（见01 Sheet备注列与数据来源），不再是纯拍脑袋占位值；员工人数/仓库面积仍为运营假设"),
    ("  周/月口径统一", "取消了独立的月度货量预测曲线。'月'统一定义为结算月=连续4周之和（M1=W1-W4，M2=W5-W8，M3=W9-W12），"
                       "货量/班次/成本的月度数字都由周度数字加总或取峰值派生，不再是另一套独立假设，Excel与WebApp口径一致"),
    ("  货量手动录入", "05 Sheet新增'手动实际票数'区块，可逐周直接填入真实历史/在手数据，留空的周继续用基准值×(1+增长率)预测"),
    ("  自动拆线", "任意线路（支线或干线）所需车次超过每周7班上限时，自动拆分为 CEILING(车次/7) 条并行线路，不再是硬性'超限预警'"),
    ("  Hub评分维度", "改为价格(总成本)·里程(平均支线里程)·发车路线(全网实际行驶总里程) 三维度，默认各约1/3权重，可在04 Sheet调整"),
    ("", ""),
    ("颜色规范", ""),
    ("  蓝色字体", "人工输入的假设值/参数，可自由修改"),
    ("  黑色字体", "公式自动计算，请勿手动覆盖"),
    ("  绿色字体", "引用自其他Sheet的数据"),
    ("  黄色底色", "关键假设或手动输入，正式使用前请核实/替换为真实数据"),
    ("", ""),
    ("当前版本局限", "1) 里程矩阵仍为占位估算值，非实测公路里程，等待替换；2) 员工人数/仓库面积为运营假设占位值；"
                    "3) 模型假设每个候选城市各自作为唯一Hub服务全佛州，暂未测试多Hub组合分区方案；"
                    "4) '月'为4周结算月，非自然日历月。"),
    ("下一步", "待实际里程、历史货量（可在05逐周手动填入）、真实仓租/人工报价到位后，替换黄色底色单元格即可自动重算全部结果。"),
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
ncols = 12
set_col_widths(ws, [6, 16, 14, 14, 16, 14, 12, 12, 12, 14, 14, 46])
sheet_title(ws, "01. Hub候选城市参数（仓租 · 人工）", ncols,
            "黄底=假设/调研估算值，请替换为实际报价/预算；仓租与人工时薪已用市场调研数据替换占位值（见备注列来源）")
headers = ["序号", "Hub候选城市", "所在County", "假设仓库面积\n(sqft)", "仓租单价\n($/sqft/月)",
           "月仓租($)", "假设员工\n人数(人)", "人均时薪\n($/hr)", "每周工时\n(hr/人)",
           "周人工成本($)", "月人工成本($)", "数据来源备注"]
header_row(ws, 4, headers)
ws.row_dimensions[4].height = 32

# rent_per_sqft($/sqft/月) 和 hourly_wage($/hr) 已替换为2025-2026市场调研估算值(非合同报价)：
#  Miami 仓租年化约$14.5-17.3/sqft NNN中值->月$1.20；人工Indeed地区均值~$18.6/hr，取$18.50
#  Orlando 仓租年化约$9.25/sqft NNN->月$0.75；人工~$18.9/hr，取$19.00
#  Tampa 仓租Class B~$7-9/sqft(Class A达$11-13)中值->月$0.75；人工~$18.5/hr
#  Jacksonville 仓租约$4.5-8.5基础+$1.5-3 NNN中值->月$0.65；人工缺城市级样本，按全州/周边估算取$17.50
hub_data = [
    ("Miami", "Miami-Dade", 60000, 1.20, 25, 18.50, 40,
     "仓租：Miami warehouse市场报告2025-2026年化$14.5-17.3/sqft NNN中值折算；人工：Indeed地区均值约$18.6/hr"),
    ("Orlando", "Orange", 55000, 0.75, 22, 19.00, 40,
     "仓租：Orlando industrial市场报告年化约$9.25/sqft NNN折算；人工：Indeed地区均值约$18.9/hr"),
    ("Tampa", "Hillsborough", 55000, 0.75, 22, 18.50, 40,
     "仓租：Tampa warehouse市场报告Class B约$7-9/sqft(Class A $11-13)中值折算；人工：Indeed地区均值约$18.5/hr"),
    ("Jacksonville", "Duval", 50000, 0.65, 20, 17.50, 40,
     "仓租：Jacksonville市场listing基础租金$4.5-8.5+NNN$1.5-3中值折算；人工：缺城市级样本，按全州/周边水平估算"),
]
r = 5
HUB_ROW = {}
for i, (city, county, area, rent, hc, wage, hrs, src) in enumerate(hub_data):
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
    c = ws.cell(row=r, column=12, value=src); c.font = NOTE_FONT; c.alignment = Alignment(wrap_text=True, vertical="top")
    for col in [1,2,3,9]:
        ws.cell(row=r, column=col).border = BORDER
    ws.cell(row=r, column=12).border = BORDER
    ws.row_dimensions[r].height = 30
    r += 1
ws.freeze_panes = "A5"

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
# Sheet 04: 干线场景/评分权重参数
# ============================================================
ws = wb.create_sheet("04_干线场景与成本参数")
set_col_widths(ws, [26, 18, 44])
sheet_title(ws, "04. 干线场景 · 评分权重 · 成本参数", 3,
            "车辆容量 · 拆线上限 · 支线单价 · 干线单价三场景 · 干线里程 · 综合评分权重")

r = 4
ws.cell(row=r, column=1, value="① 车辆容量与线路上限").font = SECTION_FONT; r += 1
header_row(ws, r, ["参数", "数值", "说明"]); r += 1
CAP_ROW = r
ws.cell(row=r, column=1, value="53尺挂车容量(票/车)")
c = ws.cell(row=r, column=2, value=700); style_cell(c, INPUT_FONT, NUM_FMT, ASSUMPTION_FILL)
ws.cell(row=r, column=3, value="每条线路每天最多1班").font = NOTE_FONT
for col in range(1,4): ws.cell(row=r, column=col).border = BORDER
r += 1
MAX_TRIPS_ROW = r
ws.cell(row=r, column=1, value="每条线路每周最多班次")
c = ws.cell(row=r, column=2, value=7); style_cell(c, INPUT_FONT, NUM_FMT, ASSUMPTION_FILL)
ws.cell(row=r, column=3, value="超过则自动拆分为CEILING(所需车次/本值)条并行线路").font = NOTE_FONT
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
r += 1

ws.cell(row=r, column=1, value="⑤ 综合评分权重（价格·里程·发车路线，建议合计=100%）").font = SECTION_FONT; r += 1
header_row(ws, r, ["评分维度", "权重", "说明"]); r += 1
WEIGHT_ROW = {}
weight_defs = [
    ("weight_price", "价格权重（总成本，中价场景）", 0.34, "总成本越低，该维度得分越高"),
    ("weight_mileage", "里程权重（平均支线里程）", 0.33, "该Hub到24个目的地的未加权平均距离，越低越优"),
    ("weight_route", "发车路线权重（全网行驶总里程）", 0.33, "支线里程×车次+干线里程×车次 之和，反映真实运营路网负担，越低越优"),
]
for key, label, val, note in weight_defs:
    WEIGHT_ROW[key] = r
    ws.cell(row=r, column=1, value=label)
    c = ws.cell(row=r, column=2, value=val); style_cell(c, INPUT_FONT, PCT_FMT, ASSUMPTION_FILL)
    ws.cell(row=r, column=3, value=note).font = NOTE_FONT
    for col in range(1,4): ws.cell(row=r, column=col).border = BORDER
    r += 1

SHEET04 = "'04_干线场景与成本参数'"
CAP_CELL = f"{SHEET04}!$B${CAP_ROW}"
MAX_TRIPS_CELL = f"{SHEET04}!$B${MAX_TRIPS_ROW}"
SPOKE_RATE_CELL = f"{SHEET04}!$B${SPOKE_RATE_ROW}"
SCEN_CELL = {1: f"{SHEET04}!$B${SCEN_ROW0}", 2: f"{SHEET04}!$B${SCEN_ROW0+1}", 3: f"{SHEET04}!$B${SCEN_ROW0+2}"}
LINEHAUL_MILE_CELL = {hub: f"{SHEET04}!$B${LINEHAUL_ROW[hub]}" for hub in HUBS}
WEIGHT_CELL = {k: f"{SHEET04}!$B${v}" for k, v in WEIGHT_ROW.items()}

# ============================================================
# Sheet 05: 货量假设与预测（周口径唯一来源，月度全部派生）
# ============================================================
ws = wb.create_sheet("05_货量假设与预测")
ncols = 14
set_col_widths(ws, [6, 18] + [9]*12)
sheet_title(ws, "05. 货量假设与预测（周维度 W1-W12 为唯一数据源，月维度 M1-M3 自动派生）", ncols,
            "月(结算月)=连续4周之和：M1=W1-W4，M2=W5-W8，M3=W9-W12，不再有独立的月度预测曲线")

BASE_WEEKLY = [900,650,500,350,250,400,300,850,500,350,300,800,350,300,300,250,250,750,300,250,200,300,100,120]

r = 4
ws.cell(row=r, column=1, value="① 周度手动实际值（可选，逐周填写；留空则按②自动用预测值）").font = SECTION_FONT
r += 1
man_headers = ["编号","目的地城市"] + [f"W{i}" for i in range(1,13)]
header_row(ws, r, man_headers)
ws.row_dimensions[r].height = 26
r += 1
MANUAL_START = r
for i, (city, county) in enumerate(DESTS):
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    for w in range(1, 13):
        c = ws.cell(row=r, column=2+w, value=None)
        style_cell(c, INPUT_FONT, NUM_FMT)
    for col in range(1, ncols+1):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
MANUAL_END = r - 1
manual_range = f"C{MANUAL_START}:N{MANUAL_END}"
ws.conditional_formatting.add(manual_range, FormulaRule(formula=[f'C{MANUAL_START}<>""'], fill=ASSUMPTION_FILL))
r += 1

def MANUAL_CELL(dest_row_offset, w):
    row = MANUAL_START + dest_row_offset
    col = get_column_letter(2 + w)
    return f"${col}${row}"

ws.cell(row=r, column=1, value="② 周度预测与最终使用票数（自动：①有手动值则优先使用，否则=基准值×(1+增长率)^期数）").font = SECTION_FONT
r += 1
used_headers = ["编号","目的地城市"] + [f"W{i}" for i in range(1,13)]
# add base/growth as columns 3,4 -> shift week columns to 5..16
ncols_used = 16
used_headers = ["编号","目的地城市","基准周票数\n(票)","周环比\n增长率"] + [f"W{i}" for i in range(1,13)]
header_row(ws, r, used_headers)
ws.row_dimensions[r].height = 28
r += 1
USED_START = r
for i, (city, county) in enumerate(DESTS):
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    c = ws.cell(row=r, column=3, value=BASE_WEEKLY[i]); style_cell(c, INPUT_FONT, NUM_FMT, ASSUMPTION_FILL)
    c = ws.cell(row=r, column=4, value=0.01); style_cell(c, INPUT_FONT, PCT_FMT, ASSUMPTION_FILL)
    dest_off = i
    for w in range(1, 13):
        col = 4 + w
        man_cell = MANUAL_CELL(dest_off, w)
        if w == 1:
            fallback = f"$C{r}"
        else:
            prev_col = get_column_letter(col-1)
            fallback = f"{prev_col}{r}*(1+$D{r})"
        f = f'=IF({man_cell}<>"",{man_cell},{fallback})'
        c = ws.cell(row=r, column=col, value=f)
        style_cell(c, FORMULA_FONT, NUM_FMT)
    for col in range(1, ncols_used+1):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
USED_END = r - 1
ws.cell(row=r, column=2, value="合计 Total").font = BOLD_FONT
for col in [3] + list(range(5, ncols_used+1)):
    letter = get_column_letter(col)
    c = ws.cell(row=r, column=col, value=f"=SUM({letter}{USED_START}:{letter}{USED_END})")
    style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
USED_TOTAL_ROW = r
r += 2

def USED_CELL(dest_row_offset, w):
    row = USED_START + dest_row_offset
    col = get_column_letter(4 + w)
    return f"${col}${row}"

def USED_TOTAL_CELL(w):
    col = get_column_letter(4 + w)
    return f"${col}${USED_TOTAL_ROW}"

ws.cell(row=r, column=1, value="③ 月度汇总（结算月=连续4周之和，自动派生，不可单独编辑）").font = SECTION_FONT
r += 1
header_row(ws, r, ["编号","目的地城市","M1\n(W1-W4)","M2\n(W5-W8)","M3\n(W9-W12)"])
r += 1
MONTH_START = r
MONTH_WEEKS = {1: (1,4), 2: (5,8), 3: (9,12)}
for i, (city, county) in enumerate(DESTS):
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    dest_off = i
    for m in range(1, 4):
        w0, w1 = MONTH_WEEKS[m]
        c0, c1 = get_column_letter(4+w0), get_column_letter(4+w1)
        f = f"=SUM({c0}{USED_START+dest_off}:{c1}{USED_START+dest_off})"
        c = ws.cell(row=r, column=2+m, value=f)
        style_cell(c, FORMULA_FONT, NUM_FMT)
    for col in range(1,6):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
MONTH_END = r - 1
ws.cell(row=r, column=2, value="合计 Total").font = BOLD_FONT
for col in range(3,6):
    letter = get_column_letter(col)
    c = ws.cell(row=r, column=col, value=f"=SUM({letter}{MONTH_START}:{letter}{MONTH_END})")
    style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
MONTH_TOTAL_ROW = r
ws.freeze_panes = "C6"

def MONTH_CELL(dest_row_offset, m):
    row = MONTH_START + dest_row_offset
    col = get_column_letter(2 + m)
    return f"${col}${row}"

SHEET05 = "'05_货量假设与预测'"

# ============================================================
# Sheet 06: 班次计算（周度全序列 + 月度派生 + 自动拆线）
# ============================================================
ws = wb.create_sheet("06_班次计算")
sheet_title_cols = 2 + 12 + 12 + 3 + 3
ws = wb["06_班次计算"]
set_col_widths(ws, [6, 20] + [7]*12 + [7]*12 + [9]*3 + [9]*3)
sheet_title(ws, "06. 班次计算（周度所需车次/线路数 · 月度派生 · 超7班/周自动拆线）", sheet_title_cols,
            f"所需车次=ROUNDUP(票数/{{车辆容量}},0)；所需线路数=ROUNDUP(车次/{{每线每周上限}},0)，>1即为自动拆线")
r = 4
head1 = ["编号","目的地城市"] + [f"W{i}车次" for i in range(1,13)] + [f"W{i}线路" for i in range(1,13)] + \
        ["M1车次","M2车次","M3车次"] + ["M1线路","M2线路","M3线路"]
header_row(ws, r, head1)
ws.row_dimensions[r].height = 34
r += 1
FREQ_START = r
for i, (city, county) in enumerate(DESTS):
    dest_off = i
    ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
    ws.cell(row=r, column=2, value=city)
    # weekly trucks (cols 3..14)
    for w in range(1, 13):
        col = 2 + w
        uc = USED_CELL(dest_off, w)
        f = f"=ROUNDUP({SHEET05}!{uc}/{CAP_CELL},0)"
        c = ws.cell(row=r, column=col, value=f); style_cell(c, FORMULA_FONT, NUM_FMT)
    # weekly lines (cols 15..26)
    for w in range(1, 13):
        col = 14 + w
        truck_col = get_column_letter(2+w)
        f = f"=ROUNDUP({truck_col}{r}/{MAX_TRIPS_CELL},0)"
        c = ws.cell(row=r, column=col, value=f); style_cell(c, FORMULA_FONT, NUM_FMT)
    # monthly trucks = sum of 4 weekly trucks (cols 27,28,29)
    for m in range(1, 4):
        w0, w1 = MONTH_WEEKS[m]
        c0, c1 = get_column_letter(2+w0), get_column_letter(2+w1)
        f = f"=SUM({c0}{r}:{c1}{r})"
        col = 26 + m
        c = ws.cell(row=r, column=col, value=f); style_cell(c, FORMULA_FONT, NUM_FMT)
    # monthly lines = max of 4 weekly lines (cols 30,31,32)
    for m in range(1, 4):
        w0, w1 = MONTH_WEEKS[m]
        c0, c1 = get_column_letter(14+w0), get_column_letter(14+w1)
        f = f"=MAX({c0}{r}:{c1}{r})"
        col = 29 + m
        c = ws.cell(row=r, column=col, value=f); style_cell(c, FORMULA_FONT, NUM_FMT)
    for col in range(1, sheet_title_cols+1):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
FREQ_END = r - 1
ws.freeze_panes = "C5"

def FREQ_WEEK_TRUCK_CELL(dest_off, w):
    return f"${get_column_letter(2+w)}${FREQ_START+dest_off}"

def FREQ_MONTH_TRUCK_CELL(dest_off, m):
    return f"${get_column_letter(26+m)}${FREQ_START+dest_off}"

r += 2
ws.cell(row=r, column=1, value="◆ Hub进货干线（全网合计，与Hub选址无关，取决于全网总货量）").font = SECTION_FONT
r += 1
header_row(ws, r, head1)
r += 1
LH_ROW = r
ws.cell(row=r, column=1, value="-")
ws.cell(row=r, column=2, value="全网合计").font = BOLD_FONT
for w in range(1, 13):
    col = 2 + w
    utc = USED_TOTAL_CELL(w)
    f = f"=ROUNDUP({SHEET05}!{utc}/{CAP_CELL},0)"
    c = ws.cell(row=r, column=col, value=f); style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
for w in range(1, 13):
    col = 14 + w
    truck_col = get_column_letter(2+w)
    f = f"=ROUNDUP({truck_col}{r}/{MAX_TRIPS_CELL},0)"
    c = ws.cell(row=r, column=col, value=f); style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
for m in range(1, 4):
    w0, w1 = MONTH_WEEKS[m]
    c0, c1 = get_column_letter(2+w0), get_column_letter(2+w1)
    f = f"=SUM({c0}{r}:{c1}{r})"
    col = 26 + m
    c = ws.cell(row=r, column=col, value=f); style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
for m in range(1, 4):
    w0, w1 = MONTH_WEEKS[m]
    c0, c1 = get_column_letter(14+w0), get_column_letter(14+w1)
    f = f"=MAX({c0}{r}:{c1}{r})"
    col = 29 + m
    c = ws.cell(row=r, column=col, value=f); style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
for col in range(1, sheet_title_cols+1):
    ws.cell(row=r, column=col).border = BORDER

def LH_WEEK_TRUCK_CELL(w):
    return f"${get_column_letter(2+w)}${LH_ROW}"

def LH_MONTH_TRUCK_CELL(m):
    return f"${get_column_letter(26+m)}${LH_ROW}"

def LH_MONTH_LINE_CELL(m):
    return f"${get_column_letter(29+m)}${LH_ROW}"

SHEET06 = "'06_班次计算'"

# ============================================================
# Sheet 07: 成本计算（周）— 支线成本明细(以W1为示例周) + 4城市汇总
# ============================================================
ws = wb.create_sheet("07_成本计算_周")
ncols = 6
set_col_widths(ws, [6, 20, 12, 12, 12, 14])
sheet_title(ws, "07. 成本计算（周维度，以W1为示例周）— 支线成本明细 + 4城市汇总", ncols,
            "每个候选Hub独立测算：假设该城市为佛州唯一Hub，直接服务全部24个目的地网点")

SHEET03 = "'03_里程矩阵_支线'"
SHEET01 = "'01_Hub候选城市参数'"

r = 4
SPOKE_TOTAL_ROW = {}
for hub in HUBS:
    ws.cell(row=r, column=1, value=f"◆ Hub候选：{hub} — 支线成本明细（W1示例周）").font = SECTION_FONT
    r += 1
    header_row(ws, r, ["编号","目的地城市","里程(mi)","W1所需车次","支线单价($/mi)","W1支线成本($)"])
    r += 1
    blk_start = r
    mcol = MILE_COL[hub]
    for i, (city, county) in enumerate(DESTS):
        dest3_row = DEST3_ROW[city]
        truck_cell = FREQ_WEEK_TRUCK_CELL(i, 1)
        ws.cell(row=r, column=1, value=i+1).alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=2, value=city)
        c = ws.cell(row=r, column=3, value=f"={SHEET03}!${mcol}${dest3_row}"); style_cell(c, LINK_FONT, MILE_FMT)
        c = ws.cell(row=r, column=4, value=f"={SHEET06}!{truck_cell}"); style_cell(c, LINK_FONT, NUM_FMT)
        c = ws.cell(row=r, column=5, value=f"={SPOKE_RATE_CELL}"); style_cell(c, LINK_FONT, '$#,##0.00')
        c = ws.cell(row=r, column=6, value=f"=C{r}*D{r}*E{r}"); style_cell(c, FORMULA_FONT, CUR_FMT)
        for col in range(1, ncols+1):
            ws.cell(row=r, column=col).border = BORDER
        r += 1
    blk_end = r - 1
    ws.cell(row=r, column=2, value=f"{hub} 支线成本合计（W1示例周）").font = BOLD_FONT
    c = ws.cell(row=r, column=6, value=f"=SUM(F{blk_start}:F{blk_end})")
    style_cell(c, BOLD_FONT, CUR_FMT, SUBTOTAL_FILL)
    SPOKE_TOTAL_ROW[hub] = r
    r += 2
ws.freeze_panes = "A5"

# ---- Summary block (W1 示例周) ----
ws.cell(row=r, column=1, value="◆ 四城市成本汇总对比（W1示例周）").font = SECTION_FONT
r += 1
header_row(ws, r, ["Hub候选城市","支线成本\n合计(W1)","仓租\n(周)","人工\n(周)","干线里程\n(mi)","干线车次\n(W1)",
                    "干线成本\n场景1-低($2.5)","干线成本\n场景2-中($3.5)","干线成本\n场景3-高($4.0)",
                    "总成本\n场景1-低","总成本\n场景2-中","总成本\n场景3-高"], start_col=1)
ws.row_dimensions[r].height = 34
r += 1
SUMMARY07_START = r
SUMMARY07_ROW = {}
lh_w1_cell = LH_WEEK_TRUCK_CELL(1)
for hub in HUBS:
    SUMMARY07_ROW[hub] = r
    hub_row1 = HUB_ROW[hub]
    ws.cell(row=r, column=1, value=hub).font = BOLD_FONT
    c = ws.cell(row=r, column=2, value=f"=F{SPOKE_TOTAL_ROW[hub]}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=3, value=f"={SHEET01}!$F${hub_row1}/4.33"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=4, value=f"={SHEET01}!$J${hub_row1}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=5, value=f"={LINEHAUL_MILE_CELL[hub]}"); style_cell(c, LINK_FONT, MILE_FMT)
    c = ws.cell(row=r, column=6, value=f"={SHEET06}!{lh_w1_cell}"); style_cell(c, LINK_FONT, NUM_FMT)
    for k, scen in enumerate([1,2,3]):
        col = 7 + k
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
# Sheet 08: 成本计算（月）— M1由周度数据SUMPRODUCT汇总，与07口径一致
# ============================================================
ws = wb.create_sheet("08_成本计算_月")
ncols = 13
set_col_widths(ws, [16, 14, 12, 12, 12, 12, 15, 15, 15, 15, 15, 15, 14])
sheet_title(ws, "08. 成本计算（月维度，M1=W1-W4）— 四城市汇总（口径与周维度完全一致：支线/干线成本=当月4周实际车次×里程×单价之和）", ncols,
            "支线成本(月)=SUMPRODUCT(里程矩阵, 该Hub各目的地M1车次)×支线单价；不再用'周成本×4.33'的简化换算")
r = 4
header_row(ws, r, ["Hub候选城市","支线成本\n合计(M1)","仓租\n(月)","人工\n(月)","干线里程\n(mi)","干线车次\n(M1)",
                    "干线成本\n场景1-低","干线成本\n场景2-中","干线成本\n场景3-高",
                    "总成本\n场景1-低(月)","总成本\n场景2-中(月)","总成本\n场景3-高(月)","全网行驶\n总里程(mi)"])
ws.row_dimensions[r].height = 34
r += 1
SUMMARY08_START = r
SUMMARY08_ROW = {}
lh_m1_cell = LH_MONTH_TRUCK_CELL(1)
mile_row_first = DEST3_ROW[DESTS[0][0]]
mile_row_last = DEST3_ROW[DESTS[-1][0]]
freq_m1_col = get_column_letter(27)  # M1 trucks column in sheet06 (col 26+1=27)
for hub in HUBS:
    SUMMARY08_ROW[hub] = r
    hub_row1 = HUB_ROW[hub]
    mcol = MILE_COL[hub]
    ws.cell(row=r, column=1, value=hub).font = BOLD_FONT
    spoke_f = f"=SUMPRODUCT({SHEET03}!${mcol}${mile_row_first}:${mcol}${mile_row_last},{SHEET06}!${freq_m1_col}${FREQ_START}:${freq_m1_col}${FREQ_END})*{SPOKE_RATE_CELL}"
    c = ws.cell(row=r, column=2, value=spoke_f); style_cell(c, FORMULA_FONT, CUR_FMT)
    c = ws.cell(row=r, column=3, value=f"={SHEET01}!$F${hub_row1}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=4, value=f"={SHEET01}!$K${hub_row1}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=5, value=f"={LINEHAUL_MILE_CELL[hub]}"); style_cell(c, LINK_FONT, MILE_FMT)
    c = ws.cell(row=r, column=6, value=f"={SHEET06}!{lh_m1_cell}"); style_cell(c, LINK_FONT, NUM_FMT)
    for k, scen in enumerate([1,2,3]):
        col = 7 + k
        c = ws.cell(row=r, column=col, value=f"=$E{r}*{SCEN_CELL[scen]}*$F{r}")
        style_cell(c, FORMULA_FONT, CUR_FMT)
    for k, scen in enumerate([1,2,3]):
        col = 10 + k
        src_col = get_column_letter(7+k)
        c = ws.cell(row=r, column=col, value=f"=$B{r}+$C{r}+$D{r}+{src_col}{r}")
        style_cell(c, BOLD_FONT, CUR_FMT)
    # total network miles driven = spoke_cost/spoke_rate + linehaul_miles*linehaul_trucks
    miles_f = f"=$B{r}/{SPOKE_RATE_CELL}+$E{r}*$F{r}"
    c = ws.cell(row=r, column=13, value=miles_f); style_cell(c, FORMULA_FONT, MILE_FMT)
    for col in range(1, ncols+1):
        ws.cell(row=r, column=col).border = BORDER
    r += 1
SUMMARY08_END = r - 1

SHEET08 = "'08_成本计算_月'"

# ============================================================
# Sheet 09: Hub排名对比（价格 · 里程 · 发车路线）
# ============================================================
ws = wb.create_sheet("09_Hub排名对比")
ncols = 12
set_col_widths(ws, [16, 15, 8, 15, 8, 15, 8, 16, 14, 12, 10, 10])
sheet_title(ws, "09. Hub排名对比（三种干线场景敏感性分析 + 综合建议）", ncols,
            "综合得分=价格权重×成本得分+里程权重×里程得分+发车路线权重×全网行驶里程得分（权重见04 Sheet⑤，默认各约1/3；默认场景2-中价$3.5/mile）")
r = 4
headers = ["Hub候选城市","周总成本\n场景1-低","排名1","周总成本\n场景2-中","排名2","周总成本\n场景3-高","排名3",
           "月总成本\n场景2(默认)","平均支线\n里程(mi)","全网行驶\n总里程(mi)","综合\n得分","综合\n排名"]
header_row(ws, r, headers)
ws.row_dimensions[r].height = 34
r += 1
S9_START = r
for hub in HUBS:
    wk_row = SUMMARY07_ROW[hub]
    mo_row = SUMMARY08_ROW[hub]
    mcol = MILE_COL[hub]
    ws.cell(row=r, column=1, value=hub).font = BOLD_FONT
    c = ws.cell(row=r, column=2, value=f"={SHEET07}!$J${wk_row}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=4, value=f"={SHEET07}!$K${wk_row}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=6, value=f"={SHEET07}!$L${wk_row}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=8, value=f"={SHEET08}!$K${mo_row}"); style_cell(c, LINK_FONT, CUR_FMT)
    c = ws.cell(row=r, column=9, value=f"=AVERAGE({SHEET03}!${mcol}${DEST3_ROW[DESTS[0][0]]}:${mcol}${DEST3_ROW[DESTS[-1][0]]})")
    style_cell(c, LINK_FONT, MILE_FMT)
    c = ws.cell(row=r, column=10, value=f"={SHEET08}!$M${mo_row}")
    style_cell(c, LINK_FONT, MILE_FMT)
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
    score_f = (f"={WEIGHT_CELL['weight_price']}*(1-(H{rr}-MIN($H${S9_START}:$H${S9_END}))/(MAX($H${S9_START}:$H${S9_END})-MIN($H${S9_START}:$H${S9_END})+0.0000001))"
               f"+{WEIGHT_CELL['weight_mileage']}*(1-(I{rr}-MIN($I${S9_START}:$I${S9_END}))/(MAX($I${S9_START}:$I${S9_END})-MIN($I${S9_START}:$I${S9_END})+0.0000001))"
               f"+{WEIGHT_CELL['weight_route']}*(1-(J{rr}-MIN($J${S9_START}:$J${S9_END}))/(MAX($J${S9_START}:$J${S9_END})-MIN($J${S9_START}:$J${S9_END})+0.0000001))")
    c = ws.cell(row=rr, column=11, value=score_f)
    style_cell(c, BOLD_FONT, '0.000', SUBTOTAL_FILL)
for rr in range(S9_START, S9_END+1):
    c = ws.cell(row=rr, column=12, value=f"=RANK(K{rr},$K${S9_START}:$K${S9_END},0)")
    style_cell(c, BOLD_FONT, NUM_FMT, SUBTOTAL_FILL)
r += 1
ws.cell(row=r, column=1, value="最终建议").font = SECTION_FONT
c = ws.cell(row=r, column=2, value=f'=INDEX($A${S9_START}:$A${S9_END},MATCH(MAX($K${S9_START}:$K${S9_END}),$K${S9_START}:$K${S9_END},0))&" 综合得分最高，建议作为首选Hub城市（价格/里程/发车路线三维加权，默认中价场景，请结合三场景敏感性与实际数据复核）"')
style_cell(c, BOLD_FONT)
ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=ncols)
ws.freeze_panes = "A5"

# save
out_path = "FL_Hub_Network_Planning_Model_v1.xlsx"
wb.save(out_path)
print("saved", out_path)
