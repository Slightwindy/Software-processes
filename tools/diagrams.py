# -*- coding: utf-8 -*-
"""生成报告所需的全部示意图（SVG -> HTML，再由 Chrome 截图成 PNG）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from svgkit import (  # noqa: E402
    SVG, save_html, text_w, wrap, INK, SUB, LINE, FILL, TINT, BRAND, BRAND_SOFT,
    AMBER, AMBER_SOFT, MINT, MINT_SOFT, ROSE, ROSE_SOFT, SKY, SKY_SOFT,
)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "docs", "figs_src")


def actor(svg, x, y, name, color=INK):
    svg.add(f'<circle cx="{x}" cy="{y}" r="10" fill="{color}"/>')
    svg.line(x, y + 10, x, y + 42, color, 2)
    svg.line(x - 17, y + 22, x + 17, y + 22, color, 2)
    svg.line(x, y + 42, x - 15, y + 68, color, 2)
    svg.line(x, y + 42, x + 15, y + 68, color, 2)
    svg.text(x, y + 88, name, 13.5, INK, "middle", "600")


# --------------------------------------------------------------- 2.1 功能结构
def fig_function_tree():
    svg = SVG(920, 404)
    svg.text(460, 26, "宿舍智造局 · 功能结构", 15, SUB, "middle", "600")

    root = (385, 44, 150, 38)
    svg.rect(*root, BRAND_SOFT, "#c9c4ff", 10)
    svg.text(460, 63, "宿舍智造局", 15, "#4038b8", "middle", "700")

    mods = [
        ("我的宿舍", ["创建/加入宿舍", "虚拟设备管理", "设备手动控制", "成员与邀请码"]),
        ("场景配方", ["场景编辑器", "触发条件", "设备动作", "一键运行"]),
        ("场景集市", ["分类与榜单", "点赞与收藏", "一键导入", "导入记录"]),
        ("宿舍投票", ["发起提案", "成员表决", "通过判定", "结果执行"]),
        ("宿舍拼团", ["场景同款商品", "拼团进度", "成团订单", "我的拼团"]),
        ("我的", ["我的场景", "我的收藏", "消息动态", "设置"]),
    ]
    centers = [85, 235, 385, 535, 685, 835]
    bus_y = 100

    svg.line(460, 82, 460, bus_y, LINE, 1.4)
    svg.line(centers[0], bus_y, centers[-1], bus_y, LINE, 1.4)

    for (title, items), cx in zip(mods, centers):
        svg.line(cx, bus_y, cx, 112, LINE, 1.4)
        svg.rect(cx - 66, 112, 132, 36, FILL, "#c9c4ff", 9)
        svg.text(cx, 130, title, 13, INK, "middle", "700")
        busx = cx - 52
        y_first = 168
        y_last = y_first + (len(items) - 1) * 44 + 17
        svg.line(busx, 148, busx, y_last - 17, LINE, 1.2)
        for i, it in enumerate(items):
            y = y_first + i * 44
            svg.line(busx, y + 17, busx + 12, y + 17, LINE, 1.2)
            svg.rect(busx + 12, y, 118, 34, "#fbfbfe", LINE, 7)
            svg.text(busx + 22, y + 18, it, 11.5, SUB)
    return svg


# --------------------------------------------------------------- 3.1 用例图
def fig_usecase():
    svg = SVG(900, 764)
    svg.text(450, 24, "系统用例图", 15, SUB, "middle", "600")
    svg.rect(228, 44, 570, 690, "#fdfdff", "#d8d6ea", 18)
    svg.text(513, 70, "宿舍智造局 · 虚拟宿舍与场景集市子系统", 13, "#5b56b8", "middle", "600")

    cases = [
        "创建 / 加入宿舍", "管理虚拟设备", "控制设备状态", "编辑场景配方",
        "运行场景配方", "发布场景到集市", "一键导入场景", "发起宿舍投票",
        "参与宿舍投票", "发起 / 参与拼团",
    ]
    ys = [112 + i * 62 for i in range(len(cases))]
    cx = 430
    for name, y in zip(cases, ys):
        svg.ellipse(cx, y, 118, 23, FILL, "#bcb8e8", 1.4)
        svg.text(cx, y + 1, name, 12.5, INK, "middle")
        svg.line(150, 402, cx - 118, y, "#d5d3e6", 1.1)

    actor(svg, 118, 372, "宿舍成员")

    # include 关系
    for (src_y, tgt_y, tgt_label) in [(ys[4], 470, "更新虚拟设备状态"), (ys[6], 590, "设备自动匹配")]:
        svg.ellipse(690, tgt_y, 86, 21, "#f8f7ff", "#c9c4f5", 1.2)
        svg.text(690, tgt_y + 1, tgt_label, 10.5, "#5b56b8", "middle")
        svg.arrow(cx + 118, src_y, 604, tgt_y - 6, "#a9a3e0", 1.2, dash="6 4")
        svg.text(600, (src_y + tgt_y) / 2 - 14, "«include»", 9.5, "#8f89c8", "middle")

    svg.text(228, 754, "注：所有用例均以「纯虚拟」方式完成，不依赖真实硬件与学校系统。", 10.5, SUB, "start")
    return svg


# --------------------------------------------------------------- 4.1 架构图
def fig_architecture():
    svg = SVG(940, 700)
    layers = [
        ("手机端（H5 / 混合 App）", 30, 150, "#f6f6ff", "#d9d6f5", [
            ("宿舍总览", "状态 · 运行 · 动态"),
            ("场景编辑器", "触发条件 · 设备动作"),
            ("场景集市", "分类 · 榜单 · 导入"),
            ("宿舍投票", "提案 · 表决 · 执行"),
            ("宿舍拼团", "进度 · 成团 · 订单"),
        ]),
    ]
    # 客户端层
    title, y, h, bg, bd, boxes = layers[0]
    svg.rect(40, y, 860, h, bg, bd, 16)
    svg.text(60, y + 24, title, 13.5, "#4038b8", "start", "700")
    for i, (name, desc) in enumerate(boxes):
        bx = 56 + i * 168
        svg.rect(bx, y + 46, 152, 74, FILL, "#d9d6f5", 10)
        svg.text(bx + 76, y + 68, name, 12.5, INK, "middle", "600")
        svg.text(bx + 76, y + 92, desc, 9.5, SUB, "middle")

    # 接口层
    svg.arrow(470, 180, 470, 214, "#b7b3e6", 1.6)
    svg.text(486, 198, "HTTPS / JSON", 10, SUB)
    svg.rect(40, 218, 860, 74, "#fffdf7", "#f0dfc0", 14)
    svg.text(60, 240, "接口层 · REST API（/api/*）", 13, "#a06a10", "start", "700")
    apis = ["/devices", "/scenes", "/scenes/{id}/import", "/votes", "/products/{id}/join"]
    for i, a in enumerate(apis):
        svg.rect(56 + i * 168, 252, 152, 28, FILL, "#f0dfc0", 8)
        svg.text(132 + i * 168, 266, a, 9.5, "#8a6414", "middle")

    # 服务层
    svg.arrow(470, 292, 470, 326, "#b7b3e6", 1.6)
    svg.rect(40, 330, 860, 176, "#f4fbf8", "#c8e8db", 16)
    svg.text(60, 354, "服务层 · 业务服务", 13.5, MINT, "start", "700")
    services = [
        ("场景执行引擎", ["解析动作", "匹配设备", "写回状态"]),
        ("场景集市服务", ["发布 · 榜单", "点赞 · 收藏", "导入 · 去重"]),
        ("投票服务", ["提案 · 计票", "过半判定", "通过即执行"]),
        ("拼团服务", ["开团 · 参团", "成团判定", "生成订单"]),
        ("宿舍与设备服务", ["成员 · 邀请码", "设备增删改", "执行日志"]),
    ]
    for i, (name, items) in enumerate(services):
        bx = 56 + i * 168
        svg.rect(bx, 368, 152, 122, FILL, "#c8e8db", 10)
        svg.text(bx + 76, 390, name, 12, "#0b7a5c", "middle", "700")
        for j, it in enumerate(items):
            svg.text(bx + 76, 414 + j * 20, it, 9.5, SUB, "middle")

    # 数据层
    svg.arrow(470, 506, 470, 540, "#b7b3e6", 1.6)
    svg.rect(40, 544, 860, 104, "#f8f8fc", "#dcdcec", 14)
    svg.text(60, 566, "数据层 · 本地文档存储（无外部依赖）", 13, "#4a4a63", "start", "700")
    data = [("db.json", "宿舍 / 场景 / 投票 / 拼团"), ("seed.js", "首次运行的种子数据"), ("public/", "静态资源与前端代码")]
    for i, (name, desc) in enumerate(data):
        bx = 56 + i * 280
        svg.rect(bx, 580, 264, 52, FILL, "#dcdcec", 10)
        svg.text(bx + 132, 600, name, 12, INK, "middle", "600")
        svg.text(bx + 132, 620, desc, 9.5, SUB, "middle")

    svg.text(40, 676, "说明：所有数据由用户手动录入或系统按规则生成，不接入真实智能硬件，也不对接学校教务系统。", 10.5, SUB)
    return svg


# --------------------------------------------------------------- 4.3 类图
def _cls(svg, x, y, name, attrs, methods, w=200, color=INK):
    h_head = 28
    h_attr = 18 * len(attrs) + 8
    h_meth = 18 * len(methods) + 8
    h = h_head + h_attr + h_meth
    svg.rect(x, y, w, h, FILL, "#c2c0dd", 8)
    svg.add(f'<path d="M{x} {y + 8} a8 8 0 0 1 8 -8 h{w - 16} a8 8 0 0 1 8 8 v{h_head - 8} h{-w} z" fill="{BRAND_SOFT}"/>')
    svg.text(x + w / 2, y + 15, name, 12.5, "#4038b8", "middle", "700")
    svg.line(x, y + h_head, x + w, y + h_head, "#c2c0dd", 1.1)
    for i, a in enumerate(attrs):
        svg.text(x + 10, y + h_head + 16 + i * 18, a, 9.5, SUB)
    svg.line(x, y + h_head + h_attr, x + w, y + h_head + h_attr, "#c2c0dd", 1.1)
    for i, m in enumerate(methods):
        svg.text(x + 10, y + h_head + h_attr + 16 + i * 18, m, 9.5, "#0b7a5c")
    return h


def fig_class():
    svg = SVG(940, 690)
    svg.text(470, 22, "系统类图（核心领域模型）", 15, SUB, "middle", "600")

    c1 = _cls(svg, 40, 46, "User 用户", ["- id: String", "- name: String", "- studentNo: String", "- role: String"], ["+ isHost(): bool"])
    c2 = _cls(svg, 370, 46, "Dorm 宿舍", ["- id: String", "- code: String", "- currentSceneId: String", "- members: List"], ["+ addMember(u)", "+ applyScene(s)"])
    c3 = _cls(svg, 700, 46, "Device 虚拟设备", ["- id: String", "- type: String", "- name: String", "- state: Object"], ["+ setState(o)", "+ summary(): String"])
    c4 = _cls(svg, 40, 288, "Scene 场景配方", ["- id: String", "- name: String", "- cover: String", "- published: bool"], ["+ publish()", "+ run(dorm)"])
    c5 = _cls(svg, 370, 288, "SceneAction 动作", ["- deviceType: String", "- state: Object", "- label: String"], ["+ apply(device)"])
    c6 = _cls(svg, 700, 288, "Product 宿舍神器", ["- id: String", "- groupPrice: Number", "- minMembers: int", "- sceneIds: List"], ["+ joinGroup(u)"])
    c7 = _cls(svg, 40, 528, "Vote 投票", ["- id: String", "- title: String", "- deadline: Long", "- status: String"], ["+ tally()", "+ close()"])
    c8 = _cls(svg, 370, 528, "Ballot 表决", ["- userId: String", "- choice: String", "- at: Long"], ["+ isYes(): bool"])
    c9 = _cls(svg, 700, 528, "GroupOrder 拼团", ["- id: String", "- memberIds: List", "- status: String", "- order: Object"], ["+ checkSuccess()"])

    # 关联线
    def rel(x1, y1, x2, y2, l1, l2, label, dash=None, color="#b9b7d2"):
        svg.arrow(x1, y1, x2, y2, color, 1.3, dash)
        lx1 = x1 + (x2 - x1) * 0.26
        lx2 = x1 + (x2 - x1) * 0.74
        ly1 = y1 + (y2 - y1) * 0.26
        ly2 = y1 + (y2 - y1) * 0.74
        svg.text(lx1, ly1 - 8, l1, 10, SUB, "middle")
        svg.text(lx2, ly2 - 8, l2, 10, SUB, "middle")
        if label:
            svg.text((x1 + x2) / 2, (y1 + y2) / 2 - 10, label, 10, "#8f8ea8", "middle")

    rel(240, 110, 370, 110, "1", "*", "参与")
    rel(570, 110, 700, 110, "1", "*", "拥有")
    rel(430, 200, 210, 288, "1", "*", "管理")
    rel(240, 350, 370, 350, "1", "*", "包含")
    rel(700, 350, 570, 350, "1", "*", "绑定")
    rel(240, 592, 370, 592, "1", "*", "表决")
    rel(570, 592, 700, 592, "1", "*", "成团")

    # 场景 <> 商品（挂载，多对多）
    svg.arrow_path([(140, 440), (140, 472), (800, 472), (800, 422)], "#b9b7d2", 1.3, dash="7 5", head=False)
    svg.text(150, 466, "*", 10, SUB)
    svg.text(808, 466, "*", 10, SUB)
    svg.text(470, 462, "挂载场景同款商品（多对多）", 10, "#8f8ea8", "middle")

    # 用户—投票（左侧总线）
    svg.arrow_path([(40, 150), (20, 150), (20, 566), (40, 566)], "#b9b7d2", 1.3)
    svg.text(30, 178, "1", 10, SUB)
    svg.text(30, 540, "*", 10, SUB)
    svg.text(26, 500, "发起", 10, "#8f8ea8")

    svg.text(470, 668, "注：场景与商品为多对多挂载关系；投票通过后由场景执行引擎写回设备状态。", 10.5, SUB, "middle")
    return svg


# --------------------------------------------------------------- 顺序图工具
def seq_diagram(svg, parts, msgs, top=56, step=44):
    n = len(parts)
    w = svg.w
    xs = [90 + i * ((w - 180) / (n - 1)) for i in range(n)] if n > 1 else [w / 2]
    box_w = [max(104, text_w(p, 12.5) + 30) for p in parts]
    bottom = top + 44 + len(msgs) * step + 16
    for (p, x, bw) in zip(parts, xs, box_w):
        svg.rect(x - bw / 2, top, bw, 34, "#f2f1ff", "#c9c4f5", 8)
        svg.text(x, top + 18, p, 12.5, "#4038b8", "middle", "600")
        svg.line(x, top + 34, x, bottom, "#c9c8dd", 1.1, dash="6 5")

    y = top + 34 + 30
    for i, (a, b, label, style) in enumerate(msgs):
        dashed = style == "return"
        x1, x2 = xs[a], xs[b]
        color = "#8f8ea8" if dashed else "#6f6bb0"
        if a == b:
            svg.add(f'<path d="M{x1} {y} h58 v24 h-58" fill="none" stroke="{color}" stroke-width="1.3"/>')
            svg.arrow_head(x1 + 4, y + 24, 180, color)
            svg.text(x1 + 68, y + 13, label, 11, INK)
            y += step * 1.6
        else:
            svg.arrow(x1, y, x2, y, color, 1.3, dash="6 4" if dashed else None)
            mid = (x1 + x2) / 2
            svg.text(mid, y - 10, label, 11.2, INK, "middle")
            y += step
    return bottom


def fig_seq_publish():
    svg = SVG(940, 560)
    svg.text(470, 24, "顺序图：创建并发布场景配方", 15, SUB, "middle", "600")
    seq_diagram(svg, ["用户", "手机端界面", "服务端", "数据存储"], [
        (0, 1, "填写名称、触发条件与设备动作", "sync"),
        (1, 2, "POST /api/scenes", "sync"),
        (2, 2, "校验名称与动作列表", "sync"),
        (2, 3, "写入 scenes（published=false）", "sync"),
        (3, 2, "返回场景对象", "return"),
        (2, 1, "201 场景草稿", "return"),
        (1, 0, "提示「已保存为草稿」", "return"),
        (0, 1, "点击「发布到场景集市」", "sync"),
        (1, 2, "POST /api/scenes/{id}/publish", "sync"),
        (2, 2, "校验作者身份", "sync"),
        (2, 3, "published = true 并记录时间", "sync"),
        (2, 1, "返回发布结果", "return"),
        (1, 0, "卡片显示「已发布」", "return"),
    ], top=50, step=36)
    return svg


def fig_seq_import():
    svg = SVG(940, 540)
    svg.text(470, 24, "顺序图：一键导入他人场景", 15, SUB, "middle", "600")
    seq_diagram(svg, ["用户", "手机端界面", "服务端", "数据存储"], [
        (0, 1, "在集市点击「一键导入」", "sync"),
        (1, 2, "POST /api/scenes/{id}/import", "sync"),
        (2, 3, "查询原场景与动作列表", "sync"),
        (3, 2, "返回场景数据", "return"),
        (2, 2, "校验：是否本人 / 是否已导入", "sync"),
        (2, 2, "按 deviceType 匹配本宿舍设备", "sync"),
        (2, 3, "写入场景副本（authorId=本人）", "sync"),
        (3, 2, "返回副本 id", "return"),
        (2, 2, "原场景 stats.imports++", "sync"),
        (2, 1, "返回结果（含跳过设备数）", "return"),
        (1, 0, "提示「已导入我的场景」", "return"),
    ], top=50, step=38)
    svg.text(30, 520, "说明：本宿舍未添加的设备类型会被跳过，不会导致导入失败。", 10.5, SUB)
    return svg


def fig_seq_vote():
    svg = SVG(940, 540)
    svg.text(470, 24, "顺序图：设备开关投票与执行", 15, SUB, "middle", "600")
    seq_diagram(svg, ["提议成员", "其他成员", "服务端", "数据存储", "设备状态"], [
        (0, 2, "POST /api/votes（设备 + 目标状态）", "sync"),
        (2, 2, "生成提案，deadline = 30 分钟后", "sync"),
        (2, 3, "保存 votes 记录", "sync"),
        (2, 1, "推送待投票提醒（轮询）", "return"),
        (1, 2, "POST /votes/{id}/ballot {yes}", "sync"),
        (2, 2, "累计票数，判断参与人数 ≥ 半数", "sync"),
        (2, 3, "写回 ballots", "sync"),
        (2, 4, "通过则写回设备状态", "sync"),
        (2, 1, "广播投票结果", "return"),
        (2, 0, "更新提案状态与执行记录", "return"),
    ], top=50, step=38)
    svg.text(30, 520, "说明：未达半数或赞成票不多于反对票时，提案自动流局，设备状态保持不变。", 10.5, SUB)
    return svg


def fig_seq_group():
    svg = SVG(940, 520)
    svg.text(470, 24, "顺序图：参团与成团判定", 15, SUB, "middle", "600")
    seq_diagram(svg, ["用户", "手机端界面", "服务端", "数据存储"], [
        (0, 1, "点击「立即参团」", "sync"),
        (1, 2, "POST /api/products/{id}/join", "sync"),
        (2, 3, "查询该商品进行中的团", "sync"),
        (3, 2, "返回团与成员列表", "return"),
        (2, 2, "校验是否已在团内", "sync"),
        (2, 2, "成员数 +1，判断 ≥ minMembers", "sync"),
        (2, 3, "写回 group，必要时生成订单", "sync"),
        (2, 1, "返回团状态与订单金额", "return"),
        (1, 0, "提示「已成团 / 还差 N 人」", "return"),
    ], top=50, step=40)
    return svg


# --------------------------------------------------------------- ER 图
def _entity(svg, x, y, name, fields, w=186, h=None):
    h = h or (34 + len(fields) * 17 + 8)
    svg.rect(x, y, w, h, FILL, "#c2c0dd", 9)
    svg.add(f'<path d="M{x} {y + 9} a9 9 0 0 1 9 -9 h{w - 18} a9 9 0 0 1 9 9 v25 h{-w} z" fill="#eef0fb"/>')
    svg.text(x + w / 2, y + 17, name, 11.5, "#3d3a8c", "middle", "700")
    for i, f in enumerate(fields):
        svg.text(x + 10, y + 34 + i * 17, f, 9.2, SUB)
    return h


def fig_er():
    svg = SVG(960, 720)
    svg.text(480, 24, "数据库实体关系图（ER 图）", 15, SUB, "middle", "600")

    h = 93
    _entity(svg, 30, 50, "USER 用户", ["PK id", "name / studentNo", "role"])
    _entity(svg, 265, 50, "DORM_MEMBER 成员", ["PK id", "FK dormId", "FK userId / role"])
    _entity(svg, 500, 50, "DORM 宿舍", ["PK id", "name / code", "FK currentSceneId"])
    _entity(svg, 735, 50, "DEVICE 设备", ["PK id", "FK dormId", "type / state"])

    _entity(svg, 30, 300, "PRODUCT 商品", ["PK id", "groupPrice / minMembers", "sceneIds"])
    _entity(svg, 265, 300, "SCENE_PRODUCT 挂载", ["PK id", "FK sceneId", "FK productId"])
    _entity(svg, 500, 300, "SCENE 场景", ["PK id", "FK dormId / authorId", "trigger / published"])
    _entity(svg, 735, 300, "SCENE_ACTION 动作", ["PK id", "FK sceneId", "deviceType / state"])

    _entity(svg, 30, 550, "GROUP_ORDER 拼团", ["PK id", "FK productId", "status / order"])
    _entity(svg, 500, 550, "BALLOT 表决", ["PK id", "FK voteId", "FK userId / choice"])
    _entity(svg, 735, 550, "VOTE 投票", ["PK id", "FK dormId / deviceType", "status / deadline"])

    def lab(x, y, s, anchor="middle"):
        svg.text(x, y, s, 10, SUB, anchor)

    # 横向关系
    svg.arrow(216, 96, 265, 96, "#a8a6c4", 1.3); lab(232, 88, "1"); lab(258, 88, "N")
    svg.arrow(451, 96, 500, 96, "#a8a6c4", 1.3); lab(466, 88, "N"); lab(492, 88, "1")
    svg.arrow(686, 96, 735, 96, "#a8a6c4", 1.3); lab(700, 88, "1"); lab(728, 88, "N")

    # 宿舍 -> 场景
    svg.arrow(593, 143, 593, 300, "#a8a6c4", 1.3); lab(602, 160, "1", "start"); lab(602, 292, "N", "start")

    # 场景 -> 场景动作
    svg.arrow(686, 346, 735, 346, "#a8a6c4", 1.3); lab(700, 338, "1"); lab(728, 338, "N")
    # 场景 -> 挂载（左向）
    svg.arrow(500, 346, 451, 346, "#a8a6c4", 1.3); lab(492, 338, "1", "end"); lab(466, 338, "N", "start")
    # 挂载 -> 商品
    svg.arrow(265, 346, 216, 346, "#a8a6c4", 1.3); lab(256, 338, "N", "end"); lab(230, 338, "1", "start")

    # 商品 -> 拼团
    svg.arrow(123, 393, 123, 550, "#a8a6c4", 1.3); lab(132, 470, "1", "start"); lab(132, 540, "N", "start")

    # 投票 -> 表决
    svg.arrow(735, 596, 686, 596, "#a8a6c4", 1.3); lab(728, 588, "1", "end"); lab(700, 588, "N", "start")

    # 宿舍 -> 投票（右侧绕行）
    svg.arrow_path([(660, 143), (660, 240), (936, 240), (936, 596), (921, 596)], "#a8a6c4", 1.3)
    lab(672, 196, "1", "start"); lab(928, 572, "N", "end")

    svg.text(30, 690, "注：PK 为主键，FK 为外键；一个宿舍拥有多台设备、多个场景与多次投票，场景通过 SCENE_PRODUCT 与商品多对多挂载。", 10.3, SUB)
    return svg


# --------------------------------------------------------------- 设备状态机
def fig_state_device():
    svg = SVG(820, 400)
    svg.text(410, 24, "状态图：单台虚拟设备的状态迁移", 15, SUB, "middle", "600")

    def state(x, y, name, sub, color=INK, fill="#f7f7fd"):
        svg.rect(x, y, 150, 62, fill, "#c2c0dd", 14)
        svg.text(x + 75, y + 26, name, 13, color, "middle", "700")
        svg.text(x + 75, y + 46, sub, 9.5, SUB, "middle")

    svg.add('<circle cx="60" cy="141" r="8" fill="#2b2b45"/>')
    svg.arrow(68, 141, 110, 141, "#8b88ad", 1.5)

    state(110, 110, "关闭", "on = false", "#6b4d9e")
    state(380, 110, "运行中", "on = true", MINT, "#f2fdf9")
    state(650, 110, "断电保护", "插座断电 · 电池供电", ROSE, "#fff5f6")
    state(380, 250, "待机", "on = false / 低功耗", AMBER, "#fffaf1")

    svg.arrow(260, 126, 380, 126, "#8b88ad", 1.4)
    svg.text(320, 114, "开启 / 场景执行", 9.5, SUB, "middle")
    svg.arrow(380, 154, 260, 154, "#b8b6d0", 1.2, dash="6 4")
    svg.text(320, 170, "手动关闭", 9.5, SUB, "middle")

    svg.arrow(530, 126, 650, 126, "#e0a3ad", 1.4)
    svg.text(590, 114, "断电应急", 9.5, ROSE, "middle")

    svg.arrow(455, 172, 455, 250, "#8b88ad", 1.4)
    svg.text(465, 212, "空闲超时", 9.5, SUB)
    svg.arrow(425, 250, 425, 172, "#b8b6d0", 1.2, dash="6 4")
    svg.text(415, 212, "唤醒", 9.5, SUB, "end")

    svg.arrow_path([(700, 172), (700, 340), (185, 340), (185, 172)], "#b8b6d0", 1.3, dash="6 4")
    svg.text(442, 356, "恢复供电后复位", 9.5, SUB, "middle")

    svg.text(30, 388, "说明：场景执行、手动控制与投票通过都可以触发迁移，迁移结果统一写入 Device.state 并生成执行日志。", 10.2, SUB)
    return svg


# --------------------------------------------------------------- 场景执行活动图
def fig_activity():
    svg = SVG(840, 660)
    svg.text(420, 24, "活动图：场景执行引擎", 15, SUB, "middle", "600")

    def act(y, label, h=40, fill="#f7f7fd"):
        svg.rect(266, y, 308, h, fill, "#c2c0dd", 10)
        svg.text(420, y + h / 2 + 1, label, 12, INK, "middle", "600")

    def dec(cy, label, w=270, h=74):
        svg.diamond(420, cy, w, h)
        svg.text(420, cy + 1, label, 11, "#8a5a00", "middle", "600")

    svg.add('<circle cx="420" cy="62" r="11" fill="#2b2b45"/>')
    svg.text(432, 84, "开始", 10, SUB)
    svg.arrow(420, 73, 420, 92, "#8b88ad", 1.4)

    act(92, "读取场景配方（触发条件 + 动作列表）")
    svg.arrow(420, 132, 420, 160, "#8b88ad", 1.4)

    act(160, "取出一条动作，按类型匹配设备")
    svg.arrow(420, 200, 420, 232, "#8b88ad", 1.4)

    dec(268, "本宿舍已添加该设备？")

    # 否 -> 记录跳过
    svg.poly([[285, 268], [250, 268], [250, 322], [258, 322]], "#c9a2ab", 1.3)
    svg.arrow(250, 322, 258, 322, "#c9a2ab", 1.3)
    svg.text(246, 258, "否", 10, SUB, "end")
    svg.rect(58, 300, 200, 44, "#fff5f6", "#e8b7bf", 10)
    svg.text(158, 322, "记录「设备缺失，已跳过」", 10.5, "#a33a4d", "middle")

    # 是 -> 写回状态
    svg.arrow(420, 305, 420, 336, "#8b88ad", 1.4)
    svg.text(430, 322, "是", 10, SUB)
    act(336, "写回 Device.state 并更新时间戳")

    # 汇合
    svg.poly([[158, 344], [158, 400], [416, 400]], "#c9a2ab", 1.3)
    svg.arrow(420, 376, 420, 400, "#8b88ad", 1.3)
    svg.add('<circle cx="420" cy="400" r="4" fill="#8b88ad"/>')

    act(412, "写入宿舍动态与执行日志")
    svg.arrow(420, 452, 420, 476, "#8b88ad", 1.4)

    dec(512, "还有未处理的设备动作？")

    # 否 -> 结束
    svg.arrow(420, 549, 420, 580, "#8b88ad", 1.4)
    svg.text(430, 568, "否", 10, SUB)
    svg.add('<circle cx="420" cy="598" r="12" fill="none" stroke="#2b2b45" stroke-width="1.8"/>')
    svg.add('<circle cx="420" cy="598" r="6.5" fill="#2b2b45"/>')

    # 是 -> 回到「取出一条设备动作」
    svg.poly([[555, 512], [640, 512], [640, 180], [578, 180]], "#8b88ad", 1.4)
    svg.arrow(578, 180, 574, 180, "#8b88ad", 1.4)
    svg.text(552, 530, "是（继续下一条）", 9.5, SUB, "start")

    svg.text(30, 646, "说明：动作执行是幂等的——同一场景重复执行，只会把设备重新写回配方中的目标状态，不会叠加副作用。", 10.2, SUB)
    return svg


# --------------------------------------------------------------- 拼团状态图
def fig_state_group():
    svg = SVG(820, 380)
    svg.text(410, 24, "状态图：拼团订单", 15, SUB, "middle", "600")

    def node(x, y, name, color=INK, fill="#f7f7fd"):
        svg.rect(x, y, 140, 54, fill, "#c2c0dd", 12)
        svg.text(x + 70, y + 30, name, 12.5, color, "middle", "700")

    svg.add('<circle cx="60" cy="90" r="8" fill="#2b2b45"/>')
    svg.arrow(68, 90, 118, 90, "#8b88ad", 1.5)
    node(118, 62, "待成团", AMBER, "#fffaf1")
    node(360, 62, "已成团", MINT, "#f2fdf9")
    node(600, 62, "已发货", SKY, "#f2fbff")
    node(600, 210, "已完成", INK, "#f7f7fd")
    node(118, 210, "已失效", "#8a8a9e", "#fbfbfe")

    svg.arrow(258, 89, 360, 89, "#8b88ad", 1.4)
    svg.text(309, 80, "人数 ≥ minMembers", 9, SUB, "middle")
    svg.arrow(500, 89, 600, 89, "#8b88ad", 1.4)
    svg.text(550, 80, "平台发货", 9, SUB, "middle")
    svg.arrow(670, 116, 670, 210, "#8b88ad", 1.4)
    svg.text(680, 168, "确认收货", 9, SUB)
    svg.arrow(188, 116, 188, 210, "#c0c0d0", 1.2, dash="6 4")
    svg.text(198, 168, "24h 未成团", 9, SUB)
    svg.arrow(360, 116, 258, 210, "#c0c0d0", 1.2, dash="6 4")
    svg.text(300, 178, "主动取消 / 退款", 9, SUB, "middle")

    svg.text(30, 350, "说明：成团判定与订单生成在同一个请求内完成，保证「已成团」与订单数据一致。", 10.2, SUB)
    return svg


FIGURES = [
    ("fig-2-1-function", 920, 404, fig_function_tree),
    ("fig-3-1-usecase", 900, 764, fig_usecase),
    ("fig-4-1-architecture", 940, 700, fig_architecture),
    ("fig-4-3-class", 940, 690, fig_class),
    ("fig-4-4-seq-publish", 940, 560, fig_seq_publish),
    ("fig-4-5-seq-import", 940, 540, fig_seq_import),
    ("fig-4-6-seq-vote", 940, 540, fig_seq_vote),
    ("fig-4-7-seq-group", 940, 520, fig_seq_group),
    ("fig-4-8-er", 960, 720, fig_er),
    ("fig-5-2-state-device", 820, 400, fig_state_device),
    ("fig-5-3-activity", 840, 660, fig_activity),
    ("fig-5-4-state-group", 820, 380, fig_state_group),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = []
    for name, w, h, fn in FIGURES:
        svg = fn()
        assert svg.w == w and svg.h == h, f"{name}: {svg.w}x{svg.h} != {w}x{h}"
        path = os.path.join(OUT, name + ".html")
        pw, ph = save_html(svg, path)
        manifest.append((name, pw, ph))
        print(f"{name:24s} {pw}x{ph}")
    import json
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
