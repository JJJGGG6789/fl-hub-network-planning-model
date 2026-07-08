# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.section import WD_SECTION

NAVY = RGBColor(0x1F, 0x4E, 0x78)
GREY = RGBColor(0x59, 0x59, 0x59)
RED = RGBColor(0xC0, 0x00, 0x00)

doc = Document()

# base font
style = doc.styles["Normal"]
style.font.name = "Arial"
style.font.size = Pt(10.5)
rpr = style.element.get_or_add_rPr()
rFonts = rpr.find(qn('w:rFonts'))
if rFonts is None:
    rFonts = OxmlElement('w:rFonts')
    rpr.append(rFonts)
rFonts.set(qn('w:eastAsia'), 'Microsoft YaHei')

sec = doc.sections[0]
sec.page_width = Cm(21.59); sec.page_height = Cm(27.94)
sec.top_margin = sec.bottom_margin = Cm(2.0)
sec.left_margin = sec.right_margin = Cm(2.0)

def set_cell_shading(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)

def shade_row(row, hex_color):
    for c in row.cells:
        set_cell_shading(c, hex_color)

def title_page():
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for _ in range(6): p.add_run().add_break()
    p2 = doc.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run("Florida Hub Network Planning Model")
    r.bold = True; r.font.size = Pt(30); r.font.color.rgb = NAVY
    p3 = doc.add_paragraph(); p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p3.add_run("系统设计蓝图 v1")
    r.bold = True; r.font.size = Pt(20); r.font.color.rgb = RGBColor(0x44,0x44,0x44)
    p4 = doc.add_paragraph(); p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p4.add_run("佛州Hub选址 · 干线/支线成本测算 · 班次预测与线路规划")
    r.font.size = Pt(13); r.font.color.rgb = GREY
    p5 = doc.add_paragraph(); p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p5.add_run("大件尾程配送业务 · 候选城市：Miami / Orlando / Tampa / Jacksonville")
    r.font.size = Pt(11)
    for _ in range(8): doc.add_paragraph()
    p6 = doc.add_paragraph(); p6.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p6.add_run("版本：v1（框架 + 假设数据占位版）")
    r.font.size = Pt(10); r.font.color.rgb = GREY
    p7 = doc.add_paragraph(); p7.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p7.add_run("配套文件：FL_Hub_Network_Planning_Model_v1.xlsx")
    r.font.size = Pt(10); r.font.color.rgb = GREY
    doc.add_page_break()

def h1(text):
    p = doc.add_heading(level=1)
    r = p.add_run(text)
    r.font.color.rgb = NAVY
    r.font.size = Pt(16)
    return p

def h2(text):
    p = doc.add_heading(level=2)
    r = p.add_run(text)
    r.font.size = Pt(13)
    return p

def para(text, italic=False, bold=False, color=None, mono=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic = italic; r.bold = bold
    if color: r.font.color.rgb = color
    if mono: r.font.name = "Consolas"
    p.paragraph_format.space_after = Pt(8)
    return p

def bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(it)

def note(text):
    para(text, italic=True, color=RED)

def table(headers, rows, widths_cm):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0]
    for i, htext in enumerate(headers):
        hdr.cells[i].text = htext
        for p in hdr.cells[i].paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.bold = True; r.font.color.rgb = RGBColor(0xFF,0xFF,0xFF); r.font.size = Pt(10)
    shade_row(hdr, "1F4E78")
    for ridx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
            for p in cells[i].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9.5)
        if ridx % 2 == 1:
            shade_row(t.rows[-1], "F2F2F2")
    for i, w in enumerate(widths_cm):
        for row in t.rows:
            row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t

# ================= Title =================
title_page()

# ================= 1. Background =================
h1("一、项目背景与建模假设")
para("本项目旨在为佛州（Florida）大件尾程配送业务测算最优Hub开设位置，并建立可迭代的成本与线路规划模型。候选Hub城市为Miami、Orlando、Tampa、Jacksonville四座城市，模型覆盖干线（跨州）成本、支线（Hub到目的地）成本、仓租、人工四大类成本，并按周、月两个时间维度输出结果。")
para("核心业务假设如下：")
bullets([
    "车辆容量：53尺挂车按700票/车计算。",
    "干线（跨州）单价测算三种场景：$2.5/mile（低）、$3.5/mile（中，默认）、$4/mile（高）。",
    "支线（Hub到目的地）单价先按$3.5/mile固定测算。",
    "成本构成 = 仓租 + 人工 + 干线成本 + 支线成本。",
    "每条线路每天最多发1班，即每条线路每周最多7班；超过7班需拆分线路或提升运力。",
    "支线目的地覆盖佛州20-30个代表性城市/商圈，本版本选取24个代表点。",
])
note("说明：当前v1版本尚无真实历史货量、仓租报价、人工成本、精确里程数据，模型采用可调整的假设占位值搭建框架逻辑；正式数据到位后，替换Excel中黄色底色单元格即可自动重算全部结果。")

# ================= 2. System structure =================
h1("二、系统功能结构")
para("系统由8个功能模块构成，覆盖从数据输入到最终Hub排名与路线输出的完整链路：")
table(
    ["模块", "核心功能"],
    [
        ["A. 数据输入模块", "候选Hub城市参数、目的地网点清单、货量假设/历史数据、成本参数（仓租/人工/干线/支线单价）、车辆容量参数的统一录入与管理"],
        ["B. 距离与里程计算", "Hub↔目的地支线里程矩阵、Hub↔跨州干线终点里程的维护；v1为手工/占位录入，v2可接入地图API批量计算"],
        ["C. 货量预测模块", "按目的地、按周/月维度预测票数；v1采用「基准值×(1+增长率)^期数」的简化模型，v2可接入历史数据做移动平均/同比/季节性预测"],
        ["D. 班次计算模块", "预测票数÷700票/车并向上取整得到所需车次；校验每条线路是否超过7班/周上限，超限则触发预警"],
        ["E. 成本计算模块", "按周、按月分别计算仓租、人工、干线成本、支线成本及总成本，支持三种干线单价场景切换"],
        ["F. Hub排名模块", "对4个候选城市在3种干线场景下的总成本进行横向对比，输出排名及综合得分建议"],
        ["G. 路线规划模块", "输出每个Hub到各目的地的建议班次与线路成本明细，供人工核对与执行"],
        ["H. 报表与看板模块", "周报/月报、成本构成分析、Hub对比看板（v2软件化后加入地图可视化）"],
    ],
    [4.5, 12.5]
)
para("模块间的数据流为：A→B/C（提供基础参数）→D（依据C的预测和车辆容量计算班次）→E（依据B的里程、D的班次、A的成本参数计算成本）→F（汇总E的结果做四城市对比排名）→G/H（输出最终路线建议与报表）。")

# ================= 3. Cost formulas =================
h1("三、成本计算公式")
h2("3.1 基础变量定义")
table(
    ["变量", "含义"],
    [
        ["V(d, t)", "目的地 d 在周期 t（周或月）的预测票数"],
        ["Cap", "车辆容量，固定700票/车（53尺挂车）"],
        ["N(d, t)", "目的地 d 在周期 t 所需车次 = ROUNDUP(V(d,t)/Cap, 0)，受「≤7班/周」上限约束"],
        ["Dist_spoke(h, d)", "候选Hub h 到目的地 d 的支线单程里程"],
        ["Rate_spoke", "支线单价，固定假设 $3.5/mile"],
        ["Dist_linehaul(h)", "候选Hub h 到跨州干线终点（如转运总部）的单程里程"],
        ["Rate_linehaul", "干线单价，三种场景：$2.5 / $3.5 / $4 每mile"],
        ["N_linehaul(h, t)", "Hub h 在周期 t 的干线所需车次 = ROUNDUP(ΣV(d,t)/Cap, 0)，同样受「≤7班/周」约束"],
    ],
    [5, 12]
)
h2("3.2 成本计算公式")
para("支线成本（周期 t） = Σ_d [ Dist_spoke(h, d) × Rate_spoke × N(d, t) ]", mono=True)
para("干线成本（周期 t） = Dist_linehaul(h) × Rate_linehaul × N_linehaul(h, t)", mono=True)
para("仓租成本（周） = 月仓租 ÷ 4.33；仓租成本（月） = 仓库面积(sqft) × 单位租金($/sqft/月)", mono=True)
para("人工成本（周） = 员工人数 × 人均时薪 × 每周工时；人工成本（月） = 人工成本（周）× 4.33", mono=True)
para("总成本（周期 t） = 仓租成本 + 人工成本 + 干线成本 + 支线成本", mono=True, bold=True)
para("单票成本（周期 t） = 总成本（周期 t） ÷ Σ_d V(d, t)　— 用于横向比较各Hub的运营效率", mono=True)
note("月度成本v1版本采用「周成本×4.33周/月」的简化换算（干线/支线部分），未按自然月实际天数精确对齐；仓租、人工月度值直接取月度参数。v2建议按日历周精确分摊。")

# ================= 4. Hub ranking =================
h1("四、Hub排名逻辑")
h2("4.1 目的地分配规则")
para("v1版本假设4个候选城市分别作为「佛州唯一Hub」独立测算——即假设该候选城市开Hub后，直接服务全部24个目的地网点，不做多Hub联合分摊。这样每个候选城市可以得到一套完整的「支线成本+干线成本+仓租+人工」总成本，便于横向对比选址优劣。若未来需要评估「多Hub组合」方案（如南北两个Hub分区服务），需在v2中增加「最近Hub分配」逻辑（即目的地按里程最短原则分配给对应Hub）。")
h2("4.2 综合评分模型")
para("为避免仅用总成本单一维度排名的片面性，模型引入四个维度加权计算综合得分，得分越高代表该候选城市越优：")
table(
    ["评分维度", "权重", "说明"],
    [
        ["月总成本（默认中价场景）", "60%", "四城市中月总成本最低者该项得分最高，采用极差归一化（Min-Max）计算"],
        ["单票成本（月）", "20%", "总成本÷月总票数，反映运营效率，值越低得分越高"],
        ["平均支线里程", "10%", "该Hub到24个目的地的平均里程，越低说明地理位置越居中、覆盖效率越高"],
        ["班次可行性", "10%", "检查该Hub所有支线及干线线路是否都能控制在7班/周以内；不达标则该项得0分"],
    ],
    [6, 3, 8]
)
para("综合得分 = 0.6×成本得分 + 0.2×单票成本得分 + 0.1×里程得分 + 0.1×可行性得分；四城市按综合得分从高到低排名，得分最高者为v1模型的首选建议。同时保留三种干线场景（低/中/高价）下的总成本与排名，供敏感性分析——若排名在三种场景下不一致，需结合公司对干线价格走势的判断谨慎决策。")
h2("4.3 v1模型的重要发现（基于占位假设数据）")
note("按当前假设的货量数据测算，佛州全境24个目的地周合计约9,600票，对应Hub入仓干线所需车次约14班/周，已超过「单条线路最多7班/周」的上限。这说明：若入仓干线只有一条线路，运力将不足以支撑整体货量，需要在v2模型中考虑拆分为2条以上干线线路，或使用更大运力的车型/多频次组合。这一发现将作为真实数据接入后的重点验证项。")

# ================= 5. Page structure =================
h1("五、页面结构（未来软件化设计蓝图）")
para("Excel模型验证通过后，建议按以下页面结构进行软件化开发，作为v2产品原型设计依据：")
table(
    ["页面", "核心功能"],
    [
        ["1. 总览 Dashboard", "关键KPI卡片：总成本、总票数、当前推荐Hub、各线路班次达成率；趋势图（周/月切换）"],
        ["2. 数据管理页", "候选城市管理、目的地网点管理、里程矩阵维护、历史/预测货量数据导入（支持Excel/CSV上传）"],
        ["3. 货量预测页", "历史+预测趋势图，支持周/月视图切换，支持调整增长率、移动平均窗口等预测参数"],
        ["4. 成本参数设置页", "仓租/人工/干线单价/支线单价可调整，支持多套参数场景保存与切换"],
        ["5. Hub对比分析页", "4城市对比（柱状图/雷达图），三种干线场景一键切换，排名结果与综合得分展示"],
        ["6. 路线规划页", "地图可视化Hub-目的地连线，每条线路班次/里程/成本明细表，支持导出Excel/PDF"],
        ["7. 报表中心", "周报/月报一键导出，成本构成分析图（仓租/人工/干线/支线占比）"],
        ["8. 系统设置页", "用户权限管理、参数版本管理、假设数据与实际数据的标记与切换"],
    ],
    [4.5, 12.5]
)

# ================= 6. Dev steps =================
h1("六、第一版开发步骤")
table(
    ["阶段", "建议周期", "关键任务", "阶段产出"],
    [
        ["阶段1：数据框架搭建", "第1-2周", "确定20-30个目的地代表点清单及坐标；获取Hub-目的地支线里程矩阵及Hub干线里程；锁定Excel输入模板结构", "已锁定的Excel输入模板（本次交付版本）"],
        ["阶段2：假设数据填充与核心计算", "第2-3周", "填充假设/历史货量数据；实现班次计算公式（取整+7班上限校验）；实现周/月成本计算公式", "可运行的成本计算Excel模型"],
        ["阶段3：Hub排名与场景分析", "第3-4周", "实现4城市×3干线场景成本矩阵；实现综合评分与排名逻辑；补充敏感性分析", "Hub排名对比结果与敏感性报告"],
        ["阶段4：模型验证与文档交付", "第4-5周", "检查公式健壮性（除0、超班次预警等边界情况）；用假设数据跑通全流程；完成设计蓝图文档", "验证通过的Excel模型 + 设计蓝图文档（本文件）"],
        ["阶段5：软件化开发（后续）", "第5周起", "按页面结构设计UI原型（Figma）；后端选型；接入地图可视化组件与真实数据源（ERP/WMS）", "可交付的Web/软件系统"],
    ],
    [4, 2.5, 7, 3.5]
)

# ================= Appendix =================
h1("附录：Excel模型Sheet说明与颜色规范")
table(
    ["Sheet名称", "内容说明"],
    [
        ["00_说明ReadMe", "模型使用说明、颜色规范、当前版本局限"],
        ["01_Hub候选城市参数", "4城市仓库面积、仓租单价、员工人数、时薪等假设参数"],
        ["02_目的地网点清单", "24个代表性目的地城市及所属County"],
        ["03_里程矩阵_支线", "4个Hub候选城市到24个目的地的支线里程（占位）"],
        ["04_干线场景与成本参数", "车辆容量、支线单价、干线单价三场景、干线里程"],
        ["05_货量假设与预测", "24个目的地的周维度（W1-W12）与月维度（M1-M3）货量预测"],
        ["06_班次计算", "各目的地及Hub干线所需车次，含超限预警"],
        ["07_成本计算_周", "各Hub支线成本明细+4城市周成本汇总对比"],
        ["08_成本计算_月", "4城市月成本汇总对比（简化换算）"],
        ["09_Hub排名对比", "三场景排名+综合得分+最终建议"],
    ],
    [5, 12]
)
table(
    ["颜色/格式", "含义"],
    [
        ["蓝色字体", "人工输入的假设值/参数，可自由修改"],
        ["黑色字体", "公式自动计算，请勿手动覆盖"],
        ["绿色字体", "引用自其他Sheet的数据"],
        ["黄色底色", "关键假设，当前为占位数据，正式使用前请替换为真实数据"],
    ],
    [5, 12]
)

doc.save("FL_Hub_Network_Planning_Model_设计蓝图_v1.docx")
print("saved")
