# ============================================================
# 植物大战僵尸 - Python 简化版
# 使用 pygame 实现，包含植物、僵尸、阳光、小推车、铲子等机制
# ============================================================

import pygame
import random
import sys
import math
import os
from collections import defaultdict

# ============================================================
# 初始化
# ============================================================
pygame.init()

# ============================================================
# 基础配置（按背景图 930×545 设置）
# ============================================================
WIDTH, HEIGHT = 930, 545          # 窗口宽高（和背景图一致，避免缩放变形）
GRID_X, GRID_Y = 228, 66          # 草地网格左上角坐标（对齐背景图里的草地）
CELL_W, CELL_H = 78, 90           # 每个格子的宽高
COLS, ROWS = 9, 5                 # 草地共 9 列 5 行
FPS = 60                          # 帧率

# 创建窗口
# SCALED：自动缩放到实际窗口大小，鼠标坐标自动映射回逻辑分辨率
# RESIZABLE：允许窗口缩放
# DOUBLEBUF：双缓冲，减少画面撕裂
screen = pygame.display.set_mode(
    (WIDTH, HEIGHT),
    pygame.SCALED | pygame.RESIZABLE | pygame.DOUBLEBUF
)
pygame.display.set_caption("植物大战僵尸 - Python 简化版")
clock = pygame.time.Clock()

# ============================================================
# 字体（按用途分成不同大小）
# ============================================================
font = pygame.font.SysFont("simhei", 18)         # 常规文字
small_font = pygame.font.SysFont("simhei", 13)   # 小字（卡片阳光数等）
big_font = pygame.font.SysFont("simhei", 32, bold=True)   # 大字（横幅、胜利提示）
huge_font = pygame.font.SysFont("simhei", 42, bold=True)  # 超大（菜单标题）
tiny_font = pygame.font.SysFont("simhei", 11)    # 极小字（卡片植物名）

is_fullscreen = False   # 全屏状态标志，F11 切换

# ============================================================
# 颜色定义
# ============================================================
GREEN = (60, 160, 60)
DARK_GREEN = (40, 120, 40)
BROWN = (139, 90, 43)
YELLOW = (255, 220, 0)
RED = (200, 40, 40)
GRAY = (120, 120, 120)
WHITE = (255, 255, 255)
BLUE = (60, 120, 220)
ORANGE = (220, 140, 40)
DARK_GRAY = (80, 80, 80)
ICE_BLUE = (120, 200, 255)
DARK_ICE = (60, 140, 200)
PURPLE = (150, 90, 200)
NEWSPAPER = (230, 230, 210)
BLACK = (0, 0, 0)
SNOW_BLUE = (180, 230, 255)
PROGRESS_BG = (255, 255, 255)
PROGRESS_FILL = (200, 40, 40)
PROGRESS_BIG_MARK = (120, 0, 0)
BUTTON_BG = (60, 80, 60)
BUTTON_HOVER = (90, 130, 90)
BUTTON_TEXT = WHITE
CONFIRM_BG = (40, 40, 40)
CONFIRM_BORDER = (200, 200, 200)
SHOVEL_HIGHLIGHT = (255, 60, 60, 100)  # 铲子模式高亮格子的颜色（带透明度）

# ============================================================
# 冰西瓜参数
# ============================================================
ICEMELON_SPLASH_RADIUS = 85        # 溅射半径（像素）
ICEMELON_DAMAGE = 40               # 中心伤害
ICEMELON_SPLASH_DAMAGE = 25        # 边缘伤害
ICEMELON_SLOW_TIME = 3000          # 减速持续毫秒
ICEMELON_FLIGHT_TIME = 600         # 飞行时间毫秒
ICEMELON_CROSS_ROW = True          # 是否影响相邻行
ICEMELON_VERTICAL_WEIGHT = 0.5     # 垂直距离打折系数
ICEMELON_PROJECTILE_SIZE = 50      # 投掷物显示尺寸

# ============================================================
# 寒冰射手参数
# ============================================================
SNOWPEA_DAMAGE = 20                # 冰豌豆伤害
SNOWPEA_SLOW_TIME = 3000           # 减速持续毫秒

# ============================================================
# 豌豆/寒冰发射位置偏移（相对格子中心）
# ============================================================
PEA_MUZZLE_OFFSET_X = 22           # 嘴巴在中心右侧多少像素
PEA_MUZZLE_OFFSET_Y = -4           # 嘴巴在中心上方多少像素

# ============================================================
# 窝瓜参数
# ============================================================
SQUASH_TRIGGER_RANGE = 88          # 触发跳跃的僵尸水平距离
SQUASH_CRUSH_RANGE = 96            # 落地压扁范围（同排）
SQUASH_RISE_TIME = 300             # 起跳蓄力毫秒
SQUASH_FALL_TIME = 200             # 砸下毫秒
SQUASH_JUMP_HEIGHT = 66            # 跳跃高度（像素）

# ============================================================
# 阳光参数
# ============================================================
SUN_RADIUS = 26                    # 阳光半径
SUN_ROTATE_SPEED = 0.005           # 下落时旋转速度

# ============================================================
# 小推车尺寸
# ============================================================
MOWER_W = 56                       # 小推车宽
MOWER_H = CELL_H - 36              # 小推车高

# ============================================================
# 图片加载器
# 支持多格式、动图帧、边缘清理，找不到就回退色块
# ============================================================
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
_image_cache = {}                  # 缓存已加载的图片，避免重复读硬盘
SUPPORTED_EXTS = [".png", ".jpg", ".jpeg", ".bmp", ".webp"]

CLEAN_EDGES = True                 # 是否开启边缘清理
EDGE_CLEAN_WIDTH = 4               # 只清理最外几圈像素
ALPHA_THRESHOLD = 128              # alpha 低于此值 → 透明
BRIGHT_THRESHOLD = 235             # 三通道都高于此值 → 透明（去白底）


def _find_file(name):
    """按扩展名优先级查找 assets/name.*，返回完整路径或 None"""
    for ext in SUPPORTED_EXTS:
        p = os.path.join(ASSET_DIR, name + ext)
        if os.path.exists(p):
            return p
    return None


def _clean_edges(img):
    """只清理图片最外圈的纯白背景和虚线残留，内部完全不动"""
    img = img.convert_alpha()
    w, h = img.get_size()
    n = EDGE_CLEAN_WIDTH
    for x in range(w):
        for y in range(h):
            # 只处理最外 n 圈像素
            if not (x < n or y < n or x >= w - n or y >= h - n):
                continue
            r, g, b, a = img.get_at((x, y))
            if a == 0:
                continue
            if a < ALPHA_THRESHOLD:
                img.set_at((x, y), (r, g, b, 0))
                continue
            if r >= BRIGHT_THRESHOLD and g >= BRIGHT_THRESHOLD and b >= BRIGHT_THRESHOLD:
                img.set_at((x, y), (r, g, b, 0))
    return img


def load_img(name, size=None):
    """加载单个图片（可缩放），找不到返回 None，有缓存"""
    key = ("img", name, size)
    if key in _image_cache:
        return _image_cache[key]
    path = _find_file(name)
    if path is None:
        _image_cache[key] = None
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        if size:
            img = pygame.transform.smoothscale(img, size)
        if CLEAN_EDGES:
            img = _clean_edges(img)
        _image_cache[key] = img
        return img
    except Exception as e:
        print(f"[警告] 加载 {path} 失败: {e}")
        _image_cache[key] = None
        return None


def load_bg(name, size=None):
    """加载背景图（不做边缘清理，因为背景是整图）"""
    key = ("bg", name, size)
    if key in _image_cache:
        return _image_cache[key]
    path = _find_file(name)
    if path is None:
        _image_cache[key] = None
        return None
    try:
        img = pygame.image.load(path).convert()
        if size:
            img = pygame.transform.smoothscale(img, size)
        _image_cache[key] = img
        return img
    except Exception as e:
        print(f"[警告] 加载背景 {path} 失败: {e}")
        _image_cache[key] = None
        return None


def load_anim_frames(name, size=None):
    """加载动图帧（name_0.png、name_1.png…），返回帧列表"""
    key = ("anim", name, size)
    if key in _image_cache:
        return _image_cache[key]
    frames = []
    i = 0
    while True:
        path = _find_file(f"{name}_{i}")
        if path is None:
            break
        try:
            img = pygame.image.load(path).convert_alpha()
            if size:
                img = pygame.transform.smoothscale(img, size)
            if CLEAN_EDGES:
                img = _clean_edges(img)
            frames.append(img)
        except Exception as e:
            print(f"[警告] 加载 {path} 失败: {e}")
            break
        i += 1
    _image_cache[key] = frames
    return frames


def tint_blue(img):
    """把图片染色成蓝色（用于减速僵尸）"""
    tinted = img.copy()
    tinted.fill((80, 160, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
    blue_overlay = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    blue_overlay.fill((100, 180, 255, 120))
    tinted.blit(blue_overlay, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return tinted


def draw_entity(surf, name, rect, fallback_fn, frame_index=0, tint=False):
    """通用绘制：优先动图帧，其次单张图，最后回退自定义绘制"""
    frames = load_anim_frames(name, (rect.width, rect.height))
    if frames:
        img = frames[frame_index % len(frames)]
        if tint:
            img = tint_blue(img)
        surf.blit(img, img.get_rect(center=rect.center))
        return
    img = load_img(name, (rect.width, rect.height))
    if img:
        if tint:
            img = tint_blue(img)
        surf.blit(img, img.get_rect(center=rect.center))
        return
    fallback_fn(surf, rect)


# ============================================================
# 阳光系统
# ============================================================
sun_ref = [50]                 # 当前阳光数（用列表是为了在函数里修改）
SUN_VALUE = 25                 # 每颗阳光的价值
NATURAL_SUN = 25               # 天上掉的阳光价值
sun_timer = 0                  # 自然阳光计时器
SUN_INTERVAL = 10000           # 自然阳光掉落间隔（毫秒）
sun_entities = []              # 场上所有可点击收集的阳光
flying_suns = []               # 收集后飞向计数器的阳光动画
SUN_FALL_SPEED = 2             # 阳光下落速度
SUN_LIFETIME = 8000            # 落地后存活时间，超时消失

# ============================================================
# 植物定义
# cost：阳光造价
# hp：血量
# cooldown：种植冷却（毫秒）
# img：贴图文件名（不含扩展名）
# draw_w / draw_h：绘制尺寸（不填就用格子大小）
# ============================================================
PLANT_TYPES = {
    "sunflower":  {"cost": 50,  "hp": 100, "color": YELLOW,   "cooldown": 7500,  "name": "向日葵",   "img": "sunflower",  "draw_w": 66, "draw_h": 66},
    "peashooter": {"cost": 100, "hp": 100, "color": GREEN,    "cooldown": 7500,  "name": "豌豆射手", "img": "peashooter", "draw_w": 52, "draw_h": 56},
    "snowpea":    {"cost": 150, "hp": 100, "color": SNOW_BLUE,"cooldown": 7500,  "name": "寒冰射手", "img": "snowpea",    "draw_w": 52, "draw_h": 56},
    "wallnut":    {"cost": 50,  "hp": 800, "color": BROWN,    "cooldown": 30000, "name": "坚果墙",   "img": "wallnut"},
    "icemelon":   {"cost": 275, "hp": 120, "color": ICE_BLUE, "cooldown": 50000, "name": "冰西瓜",   "img": "icemelon",   "draw_w": 78, "draw_h": 64},
    "squash":     {"cost": 50,  "hp": 100, "color": PURPLE,   "cooldown": 30000, "name": "窝瓜",     "img": "squash",     "draw_w": 66, "draw_h": 56},
}

# ============================================================
# 僵尸定义
# hp：血量
# speed：移动速度（像素/帧）
# damage：啃食伤害
# img：贴图名
# scale：显示放大倍数
# offset_y：向下平移量（露出血条）
# ============================================================
# hp = 本体血量；armor = 护甲血量（先扣护甲，护甲归零后贴图换成普通僵尸）
# hp + armor 的总量保持不变，所以原有关卡难度不会被这套改动改变
ZOMBIE_TYPES = {
    "normal":    {"hp": 100, "armor": 0,   "speed": 0.30, "color": GRAY,      "damage": 0.5, "name": "普通僵尸",   "img": "zombie_normal",    "scale": 1.35, "offset_y": 16},
    "cone":      {"hp": 140, "armor": 60,  "speed": 0.30, "color": ORANGE,    "damage": 0.5, "name": "路障僵尸",   "img": "zombie_cone",      "scale": 1.35, "offset_y": 16},
    "bucket":    {"hp": 250, "armor": 150, "speed": 0.25, "color": DARK_GRAY, "damage": 0.5, "name": "铁桶僵尸",   "img": "zombie_bucket",    "scale": 1.35, "offset_y": 16},
    "newspaper": {"hp": 150, "armor": 0,   "speed": 0.30, "color": NEWSPAPER, "damage": 0.5, "name": "报纸僵尸",   "img": "zombie_newspaper", "scale": 1.35, "offset_y": 20},
    "football":  {"hp": 350, "armor": 250, "speed": 0.55, "color": (180, 60, 60), "damage": 0.8, "name": "橄榄球僵尸", "img": "zombie_football", "scale": 1.35, "offset_y": 16},
}

# ============================================================
# 关卡配置
# 每关有 phases 列表，每个阶段按顺序执行：
#   scatter 阶段：持续 duration 毫秒，每 interval 毫秒出一只僵尸
#   wave 阶段：一次性出 count 只僵尸，每 interval 毫秒一只
#   gap：阶段结束后等待多久进入下一阶段
# prep_time：开局准备时间
# ============================================================
LEVELS = [
    {
        "name": "第 1 关 · 初来乍到",
        "desc": "只有普通僵尸，熟悉操作",
        "start_sun": 75,
        "prep_time": 18000,
        "phases": [
            {"type": "scatter", "duration": 45000, "interval": 13000, "weights": {"normal": 1.0}, "gap": 12000},
            {"type": "wave",    "count": 5,  "interval": 700, "weights": {"normal": 1.0}, "gap": 18000},
            {"type": "scatter", "duration": 30000, "interval": 10000, "weights": {"normal": 1.0}, "gap": 10000},
            {"type": "wave",    "count": 8,  "interval": 600, "weights": {"normal": 1.0}, "gap": 0},
        ],
    },
    {
        "name": "第 2 关 · 路障来袭",
        "desc": "路障僵尸登场，小心它的血量",
        "start_sun": 75,
        "prep_time": 16000,
        "phases": [
            {"type": "scatter", "duration": 45000, "interval": 12000, "weights": {"normal": 1.0}, "gap": 10000},
            {"type": "wave",    "count": 6,  "interval": 650, "weights": {"normal": 0.8, "cone": 0.2}, "gap": 18000},
            {"type": "scatter", "duration": 30000, "interval": 10000, "weights": {"normal": 0.7, "cone": 0.3}, "gap": 10000},
            {"type": "wave",    "count": 9,  "interval": 550, "weights": {"normal": 0.6, "cone": 0.4}, "gap": 18000},
            {"type": "wave",    "count": 10, "interval": 500, "weights": {"normal": 0.5, "cone": 0.5}, "gap": 0},
        ],
    },
    {
        "name": "第 3 关 · 报纸与铁桶",
        "desc": "报纸僵尸会暴走，铁桶僵尸很耐打",
        "start_sun": 75,
        "prep_time": 15000,
        "phases": [
            {"type": "scatter", "duration": 45000, "interval": 12000, "weights": {"normal": 1.0}, "gap": 10000},
            {"type": "wave",    "count": 7,  "interval": 650, "weights": {"normal": 0.6, "cone": 0.25, "newspaper": 0.15}, "gap": 18000},
            {"type": "scatter", "duration": 30000, "interval": 9500, "weights": {"normal": 0.5, "cone": 0.25, "bucket": 0.1, "newspaper": 0.15}, "gap": 10000},
            {"type": "wave",    "count": 10, "interval": 550, "weights": {"normal": 0.45, "cone": 0.25, "bucket": 0.15, "newspaper": 0.15}, "gap": 18000},
            {"type": "wave",    "count": 12, "interval": 500, "weights": {"normal": 0.4, "cone": 0.25, "bucket": 0.2, "newspaper": 0.15}, "gap": 0},
        ],
    },
    {
        "name": "第 4 关 · 橄榄球冲锋",
        "desc": "橄榄球僵尸又快又厚，快用冰西瓜",
        "start_sun": 100,
        "prep_time": 15000,
        "phases": [
            {"type": "scatter", "duration": 42000, "interval": 11500, "weights": {"normal": 1.0}, "gap": 10000},
            {"type": "wave",    "count": 8,  "interval": 650, "weights": {"normal": 0.5, "cone": 0.25, "newspaper": 0.15, "football": 0.1}, "gap": 18000},
            {"type": "scatter", "duration": 28000, "interval": 9500, "weights": {"normal": 0.4, "cone": 0.25, "bucket": 0.15, "newspaper": 0.1, "football": 0.1}, "gap": 10000},
            {"type": "wave",    "count": 12, "interval": 550, "weights": {"normal": 0.35, "cone": 0.25, "bucket": 0.15, "newspaper": 0.15, "football": 0.1}, "gap": 18000},
            {"type": "wave",    "count": 14, "interval": 500, "weights": {"normal": 0.3, "cone": 0.25, "bucket": 0.2, "newspaper": 0.15, "football": 0.1}, "gap": 0},
        ],
    },
    {
        "name": "第 5 关 · 尸潮汹涌",
        "desc": "三种大波次连番来袭，撑住就是胜利",
        "start_sun": 100,
        "prep_time": 14000,
        "phases": [
            {"type": "scatter", "duration": 40000, "interval": 11000, "weights": {"normal": 1.0}, "gap": 10000},
            {"type": "wave",    "count": 9,  "interval": 600, "weights": {"normal": 0.45, "cone": 0.25, "bucket": 0.15, "newspaper": 0.15}, "gap": 18000},
            {"type": "scatter", "duration": 28000, "interval": 9000, "weights": {"normal": 0.4, "cone": 0.25, "bucket": 0.2, "newspaper": 0.15}, "gap": 10000},
            {"type": "wave",    "count": 14, "interval": 550, "weights": {"normal": 0.3, "cone": 0.25, "bucket": 0.2, "newspaper": 0.15, "football": 0.1}, "gap": 18000},
            {"type": "wave",    "count": 20, "interval": 450, "weights": {"normal": 0.2, "cone": 0.2, "bucket": 0.2, "newspaper": 0.15, "football": 0.25}, "gap": 0},
        ],
    },
    {
        "name": "第 6 关 · 无尽噩梦",
        "desc": "极限难度，僵尸如潮水般涌来",
        "start_sun": 150,
        "prep_time": 13000,
        "phases": [
            {"type": "scatter", "duration": 40000, "interval": 11000, "weights": {"normal": 1.0}, "gap": 8000},
            {"type": "wave",    "count": 10, "interval": 600, "weights": {"normal": 0.4, "cone": 0.25, "bucket": 0.2, "newspaper": 0.15}, "gap": 14000},
            {"type": "scatter", "duration": 25000, "interval": 9000, "weights": {"normal": 0.35, "cone": 0.25, "bucket": 0.2, "newspaper": 0.15}, "gap": 8000},
            {"type": "wave",    "count": 14, "interval": 500, "weights": {"normal": 0.3, "cone": 0.2, "bucket": 0.2, "newspaper": 0.15, "football": 0.15}, "gap": 14000},
            {"type": "wave",    "count": 16, "interval": 450, "weights": {"normal": 0.25, "cone": 0.2, "bucket": 0.2, "newspaper": 0.15, "football": 0.2}, "gap": 14000},
            {"type": "wave",    "count": 22, "interval": 400, "weights": {"normal": 0.15, "cone": 0.2, "bucket": 0.2, "newspaper": 0.15, "football": 0.3}, "gap": 0},
        ],
    },
]


def total_zombies_in_level(lv):
    """估算本关僵尸总数（用于进度条）"""
    total = 1  # 加上开局首只单独刷的僵尸
    for ph in lv["phases"]:
        if ph["type"] == "scatter":
            total += max(1, ph["duration"] // ph["interval"])
        else:
            total += ph["count"]
    return total


# ============================================================
# 阳光类
# ============================================================
class Sun:
    def __init__(self, x, y, target_y):
        self.x = x              # 当前 x
        self.y = y              # 当前 y
        self.target_y = target_y  # 目标落地高度
        self.landed = False     # 是否已落地
        self.land_timer = 0     # 落地后计时
        self.collected = False  # 是否已被收集/超时
        self.radius = SUN_RADIUS
        self.spin = 0           # 旋转角度

    def rect(self):
        """点击判定范围"""
        return pygame.Rect(int(self.x) - self.radius,
                           int(self.y) - self.radius,
                           self.radius * 2, self.radius * 2)

    def update(self, dt):
        """下落 + 落地计时 + 旋转"""
        if not self.landed:
            self.y += SUN_FALL_SPEED * dt / 16
            self.spin += dt * SUN_ROTATE_SPEED
            if self.y >= self.target_y:
                self.y = self.target_y
                self.landed = True
        else:
            self.land_timer += dt
            if self.land_timer >= SUN_LIFETIME:
                self.collected = True  # 超时消失

    def draw(self, surf):
        """绘制阳光：有图用图并旋转，无图画光芒圆"""
        img = load_img("sun", (self.radius * 2, self.radius * 2))
        if img:
            rotated = pygame.transform.rotate(img, -math.degrees(self.spin))
            surf.blit(rotated, rotated.get_rect(center=(int(self.x), int(self.y))))
            return
        # 无贴图回退
        for i in range(8):
            ang = self.spin + i * math.pi / 4
            x1 = self.x + math.cos(ang) * (self.radius - 4)
            y1 = self.y + math.sin(ang) * (self.radius - 4)
            x2 = self.x + math.cos(ang) * (self.radius + 8)
            y2 = self.y + math.sin(ang) * (self.radius + 8)
            pygame.draw.line(surf, (255, 240, 120), (x1, y1), (x2, y2), 3)
        pygame.draw.circle(surf, (255, 220, 60), (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surf, (255, 255, 180), (int(self.x), int(self.y)), self.radius - 8)
        # 快消失时闪烁
        if self.landed and self.land_timer > SUN_LIFETIME - 2000:
            if int(self.land_timer / 150) % 2 == 0:
                pygame.draw.circle(surf, (255, 255, 255), (int(self.x), int(self.y)), self.radius, 3)


class FlyingSun:
    """收集阳光时飞向左上角计数的动画（只影响手感，不参与结算）"""

    def __init__(self, x, y):
        self.start = (x, y)
        self.x, self.y = x, y
        self.t = 0.0
        self.done = False

    def target(self):
        return (40, CARD_Y + CARD_H + 16)

    def update(self, dt):
        self.t = min(1.0, self.t + dt / 420.0)
        tx, ty = self.target()
        ease = self.t * self.t          # 先慢后快，像被吸过去
        self.x = self.start[0] + (tx - self.start[0]) * ease
        self.y = self.start[1] + (ty - self.start[1]) * ease
        if self.t >= 1.0:
            self.done = True

    def draw(self, surf):
        radius = max(5, int(SUN_RADIUS * (1.0 - 0.55 * self.t)))
        img = load_img("sun", (radius * 2, radius * 2))
        if img:
            surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))
        else:
            pygame.draw.circle(surf, (255, 220, 60), (int(self.x), int(self.y)), radius)


# ============================================================
# 冰西瓜投掷物类
# ============================================================
class IceMelon:
    def __init__(self, start_x, start_y, target_x, target_y, row):
        self.start_x = start_x
        self.start_y = start_y
        self.target_x = target_x      # 落点 x
        self.target_y = target_y      # 落点 y
        self.row = row                # 属于哪一行
        self.t = 0.0                  # 飞行进度 0~1
        self.flight_time = ICEMELON_FLIGHT_TIME
        self.x = start_x
        self.y = start_y
        self.landed = False

    def update(self, dt):
        """抛物线飞行：水平线性插值，垂直加正弦弧"""
        if self.landed:
            return
        self.t += dt / self.flight_time
        if self.t >= 1.0:
            self.t = 1.0
            self.landed = True
        self.x = self.start_x + (self.target_x - self.start_x) * self.t
        base_y = self.start_y + (self.target_y - self.start_y) * self.t
        arc = -105 * math.sin(math.pi * self.t)  # 弧高
        self.y = base_y + arc

    def rect(self):
        half = ICEMELON_PROJECTILE_SIZE // 2
        return pygame.Rect(int(self.x) - half, int(self.y) - half,
                           ICEMELON_PROJECTILE_SIZE, ICEMELON_PROJECTILE_SIZE)

    def explode(self, zombies):
        """落地爆炸：对范围内（含相邻行）僵尸造成伤害 + 减速"""
        cx, cy = self.x, self.y
        for z in zombies[:]:
            if z.dying:
                continue
            row_diff = abs(z.row - self.row)
            if ICEMELON_CROSS_ROW:
                if row_diff > 1:
                    continue  # 只影响本行+相邻两行
            else:
                if row_diff != 0:
                    continue
            zr = z.rect()
            dx = abs(zr.centerx - cx)
            dy = abs(zr.centery - cy)
            # 垂直距离打折，避免相邻行因 dy=CELL_H 被完全排除
            weighted_dist = math.hypot(dx, dy * ICEMELON_VERTICAL_WEIGHT)
            if weighted_dist <= ICEMELON_SPLASH_RADIUS:
                ratio = 1.0 - weighted_dist / ICEMELON_SPLASH_RADIUS
                dmg = ICEMELON_DAMAGE * ratio + ICEMELON_SPLASH_DAMAGE * (1 - ratio)
                z.slow_timer = ICEMELON_SLOW_TIME
                if z.take_damage(dmg):
                    z.die()

    def draw(self, surf):
        size = ICEMELON_PROJECTILE_SIZE
        img = load_img("bullet_ice", (size, size))
        if img:
            surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))
        else:
            r = size // 2
            pygame.draw.circle(surf, ICE_BLUE, (int(self.x), int(self.y)), r)
            pygame.draw.circle(surf, WHITE, (int(self.x), int(self.y)), r, 2)


# ============================================================
# 植物类
# ============================================================
class Plant:
    def __init__(self, row, col, ptype):
        self.row, self.col = row, col   # 所在格子
        self.type = ptype               # 植物类型
        self.hp = PLANT_TYPES[ptype]["hp"]
        self.max_hp = self.hp
        self.timer = 0                  # 攻击/产阳光计时
        # 窝瓜状态机：idle → rising → falling → done
        self.squash_state = "idle"
        self.squash_timer = 0
        self.squash_jump_y = 0          # 垂直偏移（负值向上）
        self.squash_scale_y = 1.0       # 压扁系数
        self.squash_cur_x = None        # 窝瓜当前水平位置
        self.squash_start_x = None
        self.squash_target_x = None
        # 动画帧
        self.anim_timer = 0
        self.anim_frame = 0
        self.anim_speed = 150

    def rect(self):
        """碰撞盒（略小于格子）"""
        return pygame.Rect(GRID_X + self.col * CELL_W + 12,
                           GRID_Y + self.row * CELL_H + 12,
                           CELL_W - 24, CELL_H - 24)

    def cell_center(self):
        """返回格子中心的绝对坐标（用于绘制和发射）"""
        cx = GRID_X + self.col * CELL_W + CELL_W // 2
        cy = GRID_Y + self.row * CELL_H + CELL_H // 2
        return cx, cy

    def _draw_size(self):
        """获取绘制尺寸（有自定义就用，否则用格子尺寸）"""
        info = PLANT_TYPES[self.type]
        r = self.rect()
        return info.get("draw_w", r.width), info.get("draw_h", r.height)

    def muzzle_pos(self):
        """豌豆/寒冰的嘴巴位置"""
        cx, cy = self.cell_center()
        return (cx + PEA_MUZZLE_OFFSET_X, cy + PEA_MUZZLE_OFFSET_Y)

    def update(self, dt, plants, zombies, bullets, sun_ref):
        """植物主逻辑更新"""
        self.timer += dt
        self.anim_timer += dt
        if self.anim_timer >= self.anim_speed:
            self.anim_timer = 0
            self.anim_frame += 1

        if self.type == "sunflower":
            # 每 7.5 秒产一颗阳光
            if self.timer >= 7500:
                self.timer = 0
                cx, cy = self.cell_center()
                sx = cx + random.randint(-20, 20)
                sun_entities.append(Sun(sx, cy - 26, cy + 16))

        elif self.type == "peashooter":
            # 每 1.4 秒射一发豌豆（本行前方有僵尸才射，和原版射速一致）
            if self.timer >= 1400:
                cx, cy = self.cell_center()
                for z in zombies:
                    if z.row == self.row and z.x > cx:
                        self.timer = 0
                        mx, my = self.muzzle_pos()
                        bullets.append(Bullet(self.row, mx, my, btype="pea"))
                        break

        elif self.type == "snowpea":
            # 和豌豆射手一样，但发射冰豌豆（减速）
            if self.timer >= 1400:
                cx, cy = self.cell_center()
                for z in zombies:
                    if z.row == self.row and z.x > cx:
                        self.timer = 0
                        mx, my = self.muzzle_pos()
                        bullets.append(Bullet(self.row, mx, my, btype="snow"))
                        break

        elif self.type == "icemelon":
            # 每 2.5 秒投掷一颗冰西瓜
            if self.timer >= 2500:
                cx, cy = self.cell_center()
                target = None
                for z in zombies:
                    if z.row == self.row and z.x > cx:
                        if target is None or z.x < target.x:
                            target = z  # 锁定本行最靠前的僵尸
                if target:
                    self.timer = 0
                    ice_melons.append(IceMelon(
                        cx, cy - 8,
                        target.x, GRID_Y + self.row * CELL_H + CELL_H // 2,
                        self.row
                    ))

        elif self.type == "squash":
            self._update_squash(dt, plants, zombies)

    def _update_squash(self, dt, plants, zombies):
        """窝瓜状态机：发现近处僵尸 → 跳起 → 砸下 → 压扁 → 消失"""
        cx, cy = self.cell_center()
        if self.squash_cur_x is None:
            self.squash_cur_x = cx

        if self.squash_state == "idle":
            # 检测同排近距离僵尸
            for z in zombies:
                if z.row == self.row and abs(z.rect().centerx - cx) < SQUASH_TRIGGER_RANGE:
                    self.squash_state = "rising"
                    self.squash_timer = 0
                    self.squash_start_x = cx
                    self.squash_target_x = z.rect().centerx
                    break

        elif self.squash_state == "rising":
            # 上升阶段：垂直向上 + 水平追踪目标
            self.squash_timer += dt
            t = min(1.0, self.squash_timer / SQUASH_RISE_TIME)
            self.squash_jump_y = -SQUASH_JUMP_HEIGHT * t
            self.squash_scale_y = 1.0 + 0.2 * t
            self.squash_cur_x = self.squash_start_x + (self.squash_target_x - self.squash_start_x) * t
            if t >= 1.0:
                self.squash_state = "falling"
                self.squash_timer = 0

        elif self.squash_state == "falling":
            # 下落阶段：砸到目标头顶，落地时压死范围内僵尸
            self.squash_timer += dt
            t = min(1.0, self.squash_timer / SQUASH_FALL_TIME)
            self.squash_jump_y = -SQUASH_JUMP_HEIGHT * (1.0 - t)
            self.squash_scale_y = 1.2 - 0.7 * t
            self.squash_cur_x = self.squash_target_x
            if t >= 1.0:
                self.squash_jump_y = 0
                self.squash_scale_y = 0.5
                tcx = self.squash_cur_x
                for z in zombies[:]:
                    if z.row == self.row and abs(z.rect().centerx - tcx) < SQUASH_CRUSH_RANGE:
                        z.die()
                self.squash_state = "done"
                self.squash_timer = 0

        elif self.squash_state == "done":
            # 压扁状态持续 150ms 后消失
            self.squash_timer += dt
            if self.squash_timer >= 150:
                if self in plants:
                    plants.remove(self)

    def draw(self, surf):
        """绘制植物：按格子中心对齐，窝瓜额外应用跳跃偏移和压扁"""
        cx, cy = self.cell_center()
        info = PLANT_TYPES[self.type]
        dw, dh = self._draw_size()

        if self.type == "squash":
            dh = int(dh * self.squash_scale_y)

        draw_rect = pygame.Rect(0, 0, dw, dh)
        if self.type == "squash" and self.squash_cur_x is not None:
            draw_rect.centerx = int(self.squash_cur_x)
        else:
            draw_rect.centerx = cx
        if self.type == "squash":
            draw_rect.centery = cy + int(self.squash_jump_y)
        else:
            # 原版植物会轻轻呼吸摇摆：这里用一条正弦做 1~2 像素的上下浮动
            bob = math.sin(pygame.time.get_ticks() / 650.0
                           + self.row * 1.7 + self.col * 0.9) * 1.6
            draw_rect.centery = cy + int(bob)

        base = info["img"]

        def fallback(s, rect):
            """无贴图时的兜底绘制"""
            color = info["color"]
            c = rect.center
            if self.type == "icemelon":
                pygame.draw.circle(s, color, c, rect.width // 2)
                pygame.draw.circle(s, DARK_ICE, c, rect.width // 2, 3)
                pygame.draw.line(s, WHITE, (c[0] - 12, c[1]), (c[0] + 12, c[1]), 2)
                pygame.draw.line(s, WHITE, (c[0], c[1] - 12), (c[0], c[1] + 12), 2)
            elif self.type == "snowpea":
                pygame.draw.circle(s, color, c, rect.width // 2)
                pygame.draw.circle(s, WHITE, c, rect.width // 2, 2)
            else:
                pygame.draw.circle(s, color, c, rect.width // 2)
                pygame.draw.circle(s, BLACK, c, rect.width // 2, 2)

        draw_entity(surf, base, draw_rect, fallback, self.anim_frame)

        # 血条（窝瓜不显示）
        if self.hp < self.max_hp and self.type != "squash":
            r = self.rect()
            hp_rect = pygame.Rect(r.x, r.y - 8, r.width, 5)
            pygame.draw.rect(surf, RED, hp_rect)
            hp_w = int(r.width * self.hp / self.max_hp)
            pygame.draw.rect(surf, GREEN, (r.x, r.y - 8, hp_w, 5))
            pygame.draw.rect(surf, BLACK, hp_rect, 1)


# ============================================================
# 子弹类（豌豆 / 冰豌豆）
# ============================================================
class Bullet:
    def __init__(self, row, x, y, btype="pea"):
        self.row = row
        self.type = btype       # "pea" 或 "snow"
        self.x = x
        self.y = y
        self.speed = 8
        if btype == "snow":
            self.damage = SNOWPEA_DAMAGE
            self.slow = True
        else:
            self.damage = 25
            self.slow = False

    def update(self):
        self.x += self.speed

    def draw(self, surf):
        radius = 8
        rect = pygame.Rect(int(self.x) - radius, int(self.y) - radius,
                           radius * 2, radius * 2)

        if self.type == "snow":
            img_name = "bullet_snow"
            default_color = SNOW_BLUE
        else:
            img_name = "bullet_pea"
            default_color = (100, 255, 100)

        def fallback(s, r):
            pygame.draw.circle(s, default_color, r.center, radius)
            if self.type == "snow":
                pygame.draw.circle(s, WHITE, r.center, radius, 2)

        draw_entity(surf, img_name, rect, fallback)


# ============================================================
# 僵尸类
# ============================================================
class Zombie:
    def __init__(self, row, ztype="normal"):
        self.row = row
        self.type = ztype
        info = ZOMBIE_TYPES[ztype]
        self.hp = info["hp"]
        self.armor = info.get("armor", 0)      # 剩余护甲（路障/铁桶/头盔）
        self.max_hp = self.hp + self.armor     # 血条按总量算，和改动前一致
        self.base_speed = info["speed"]
        self.speed = self.base_speed
        self.damage = info["damage"]
        self.x = WIDTH - 20           # 从右侧出现
        self.attacking = False        # 是否在啃植物
        self.slow_timer = 0           # 减速剩余时间
        self.enraged = False          # 报纸僵尸狂暴标志
        self.armor_broken = False     # 护甲是否已被打掉
        self.dying = False            # 正在播放死亡动画
        self.death_timer = 0
        self.anim_timer = 0
        self.anim_frame = 0
        self.anim_speed = 200
        self.hp_bar_offset = 0        # 血条向上偏移层数（防重叠）

    def take_damage(self, amount):
        """先扣护甲，护甲破掉后换普通僵尸贴图；返回本次是否被打死"""
        if self.dying:
            return False
        if self.armor > 0:
            absorbed = min(self.armor, amount)
            self.armor -= absorbed
            amount -= absorbed
            if self.armor <= 0:
                self.armor = 0
                self.armor_broken = True
        if amount > 0:
            self.hp -= amount
        return self.hp <= 0

    def die(self):
        """进入倒地动画，而不是立刻从场上消失"""
        if self.dying:
            return
        self.dying = True
        self.death_timer = 0
        self.attacking = False

    def rect(self):
        """碰撞盒（比显示略窄）"""
        return pygame.Rect(int(self.x) - 24,
                           GRID_Y + self.row * CELL_H + 16,
                           48, CELL_H - 32)

    def update(self, dt, plants):
        """僵尸更新：减速 → 报纸狂暴 → 啃植物 / 前进"""
        if self.dying:
            self.death_timer += dt
            return

        self.anim_timer += dt
        if self.anim_timer >= self.anim_speed:
            self.anim_timer = 0
            self.anim_frame += 1

        # 减速状态
        if self.slow_timer > 0:
            self.slow_timer -= dt
            self.speed = self.base_speed * 0.5
        else:
            self.speed = self.base_speed

        # 报纸僵尸血量低于一半后狂暴
        if self.type == "newspaper" and self.hp <= self.max_hp * 0.5 and not self.enraged:
            self.enraged = True
            self.base_speed *= 2.2
            self.damage = 0.8

        # 啃植物判定
        self.attacking = False
        for p in plants:
            if p.row == self.row and self.rect().colliderect(p.rect()):
                self.attacking = True
                p.hp -= self.damage * dt / 16
                if p.hp <= 0:
                    plants.remove(p)
                return
        # 没啃到植物就前进
        self.x -= self.speed * dt / 16

    def current_img_name(self):
        """护甲被打掉后，路障/铁桶/头盔僵尸换成普通僵尸贴图"""
        if self.armor_broken and self.type in ("cone", "bucket", "football"):
            return "zombie_normal"
        return ZOMBIE_TYPES[self.type]["img"]

    def draw(self, surf):
        """绘制僵尸：放大 + 向下平移露出血条 + 减速染蓝"""
        r = self.rect()
        info = ZOMBIE_TYPES[self.type]
        scale = info.get("scale", 1.0)
        offset_y = info.get("offset_y", 0)

        dw = int(r.width * scale)
        dh = int(r.height * scale)
        draw_rect = pygame.Rect(0, 0, dw, dh)
        draw_rect.centerx = r.centerx
        draw_rect.bottom = r.bottom + offset_y

        is_slowed = self.slow_timer > 0

        def fallback(s, rect):
            """无贴图时的色块绘制"""
            color = info["color"]
            if is_slowed:
                color = (max(0, color[0] - 40), min(255, color[1] + 40), min(255, color[2] + 80))
            if self.type == "newspaper" and self.enraged:
                color = (240, 120, 120)
            pygame.draw.rect(s, color, rect)
            pygame.draw.rect(s, BLACK, rect, 2)

            # 不同类型僵尸的装饰
            if self.type == "cone":
                pygame.draw.polygon(s, ORANGE, [
                    (rect.centerx, rect.y - 20), (rect.x + 5, rect.y), (rect.right - 5, rect.y)])
                pygame.draw.polygon(s, BLACK, [
                    (rect.centerx, rect.y - 20), (rect.x + 5, rect.y), (rect.right - 5, rect.y)], 2)
            elif self.type == "bucket":
                bucket = pygame.Rect(rect.x + 5, rect.y - 22, rect.width - 10, 22)
                pygame.draw.rect(s, (150, 150, 150), bucket)
                pygame.draw.rect(s, BLACK, bucket, 2)
            elif self.type == "football":
                helmet = pygame.Rect(rect.x + 2, rect.y - 18, rect.width - 4, 18)
                pygame.draw.rect(s, (200, 30, 30), helmet)
                pygame.draw.rect(s, BLACK, helmet, 2)
                pygame.draw.line(s, BLACK, (rect.x + 4, rect.y - 6), (rect.right - 4, rect.y - 6), 2)
            elif self.type == "newspaper" and not self.enraged:
                paper = pygame.Rect(rect.x - 5, rect.y + 10, rect.width + 10, 25)
                pygame.draw.rect(s, NEWSPAPER, paper)
                pygame.draw.rect(s, BLACK, paper, 1)
                for i in range(3):
                    pygame.draw.line(s, GRAY,
                                     (paper.x + 4, paper.y + 5 + i * 6),
                                     (paper.right - 4, paper.y + 5 + i * 6), 1)

        if self.dying:
            # 倒地动画：一边旋转一边淡出，而不是瞬间消失
            progress = min(1.0, self.death_timer / 600)
            sprite = load_img(self.current_img_name(), (dw, dh))
            if sprite:
                rotated = pygame.transform.rotate(sprite, -80 * progress)
                rotated.set_alpha(int(255 * (1.0 - progress)))
                surf.blit(rotated, rotated.get_rect(
                    center=(draw_rect.centerx, draw_rect.bottom - 6)))
            else:
                fallback(surf, draw_rect)
            return

        draw_entity(surf, self.current_img_name(), draw_rect, fallback, self.anim_frame, tint=is_slowed)

        # 血条（防重叠：按 hp_bar_offset 向上叠）
        bar_y = r.y - 8 - self.hp_bar_offset * 7
        hp_rect = pygame.Rect(r.x, bar_y, r.width, 5)
        pygame.draw.rect(surf, RED, hp_rect)
        hp_w = int(r.width * (self.hp + self.armor) / self.max_hp)
        pygame.draw.rect(surf, GREEN, (r.x, bar_y, hp_w, 5))
        pygame.draw.rect(surf, BLACK, hp_rect, 1)


# ============================================================
# 小推车类
# ============================================================
class LawnMower:
    def __init__(self, row):
        self.row = row
        self.x = GRID_X - 42          # 起始位置（草坪左侧）
        self.active = False            # 是否正在冲刺
        self.used = False              # 是否已经用过
        self.speed = 10

    def rect(self):
        return pygame.Rect(int(self.x) - MOWER_W // 2,
                           GRID_Y + self.row * CELL_H + 16,
                           MOWER_W, MOWER_H)

    def update(self, dt, zombies):
        """激活后向右横扫本行僵尸"""
        if self.active:
            self.x += self.speed * dt / 16
            for z in zombies[:]:
                if z.dying:
                    continue
                if z.row == self.row and self.rect().colliderect(z.rect()):
                    z.die()
            if self.x > WIDTH:
                self.active = False
                self.used = True

    def draw(self, surf):
        if self.used and not self.active:
            return
        r = self.rect()

        def fallback(s, rect):
            color = (220, 60, 60) if self.active else (180, 180, 180)
            pygame.draw.rect(s, color, rect)
            pygame.draw.rect(s, BLACK, rect, 2)
            pygame.draw.circle(s, (40, 40, 40), (rect.x + 10, rect.bottom), 8)
            pygame.draw.circle(s, (40, 40, 40), (rect.right - 10, rect.bottom), 8)

        draw_entity(surf, "lawnmower", r, fallback)


# ============================================================
# 全局游戏状态
# ============================================================
plants = []                         # 场上所有植物
zombies = []                        # 场上所有僵尸
bullets = []                        # 场上所有子弹
ice_melons = []                     # 场上所有冰西瓜投掷物
lawnmowers = [LawnMower(r) for r in range(ROWS)]  # 每行一个小推车
selected = None                     # 当前选中的卡片 key
cooldowns = {k: 0 for k in PLANT_TYPES}  # 每张卡片的冷却剩余时间

shovel_selected = False             # 是否处于铲除模式

current_level = 0                   # 当前关卡索引
game_over = False
victory = False

# 出怪阶段状态机
phase_index = 0                     # 当前阶段索引
phase_timer = 0                     # 当前阶段已过时间
phase_spawn_timer = 0               # 阶段内刷怪计时
phase_zombies_left = 0              # wave 阶段剩余僵尸数
phase_gap_timer = 0                 # 阶段间等待计时
big_wave_banner_timer = 0           # "一大波僵尸"横幅剩余显示时间
first_zombie_spawned = False        # 是否已刷过开局第一只

level_total_zombies = 0             # 本关总僵尸数（估算）
level_spawned_zombies = 0           # 已刷出僵尸数
level_progress = 0.0                # 整关进度 0~1

# ============================================================
# 植物栏卡片布局
# ============================================================
CARD_W, CARD_H = 70, 78             # 卡片宽高
CARD_Y = 8                          # 卡片纵坐标
CARD_GAP = 6                        # 卡片间隔
card_rects = {}
for i, key in enumerate(PLANT_TYPES):
    card_rects[key] = pygame.Rect(15 + i * (CARD_W + CARD_GAP), CARD_Y, CARD_W, CARD_H)

# 铲子按钮（在卡片栏右侧）
SHOVEL_SIZE = CARD_H
SHOVEL_X = 15 + len(PLANT_TYPES) * (CARD_W + CARD_GAP) + 8
SHOVEL_Y = CARD_Y
SHOVEL_RECT = pygame.Rect(SHOVEL_X, SHOVEL_Y, SHOVEL_SIZE, SHOVEL_SIZE)

# ============================================================
# 菜单按钮布局
# ============================================================
MENU_BTN_W, MENU_BTN_H = 440, 54
MENU_BTN_X = WIDTH // 2 - MENU_BTN_W // 2
MENU_BTN_Y0 = 105
MENU_BTN_GAP = 8
menu_buttons = []
for i in range(len(LEVELS)):
    rect = pygame.Rect(MENU_BTN_X, MENU_BTN_Y0 + i * (MENU_BTN_H + MENU_BTN_GAP),
                       MENU_BTN_W, MENU_BTN_H)
    menu_buttons.append(rect)

# 退出按钮（菜单右下角）
EXIT_BTN_W, EXIT_BTN_H = 130, 44
EXIT_BTN_RECT = pygame.Rect(WIDTH - EXIT_BTN_W - 15, HEIGHT - EXIT_BTN_H - 15,
                            EXIT_BTN_W, EXIT_BTN_H)

# 右下角进度条
BAR_W, BAR_H = 240, 20
BAR_X = WIDTH - BAR_W - 15
BAR_Y = HEIGHT - BAR_H - 15

# 右上角暂停按钮
PAUSE_BTN_SIZE = 36
PAUSE_BTN_RECT = pygame.Rect(WIDTH - PAUSE_BTN_SIZE - 12, 12, PAUSE_BTN_SIZE, PAUSE_BTN_SIZE)

# 暂停菜单
PAUSE_MENU_W = 240
PAUSE_MENU_H = 54
PAUSE_MENU_X = WIDTH // 2 - PAUSE_MENU_W // 2
PAUSE_MENU_Y0 = HEIGHT // 2 - 100
PAUSE_MENU_GAP = 12
pause_buttons = []
for i, action in enumerate(["resume", "restart", "menu"]):
    rect = pygame.Rect(PAUSE_MENU_X, PAUSE_MENU_Y0 + i * (PAUSE_MENU_H + PAUSE_MENU_GAP),
                       PAUSE_MENU_W, PAUSE_MENU_H)
    pause_buttons.append((rect, action))

PAUSE_LABELS = {
    "resume": "继续游戏",
    "restart": "重新开始",
    "menu": "选择关卡",
}

# 确认弹窗
CONFIRM_W = 380
CONFIRM_H = 180
CONFIRM_X = WIDTH // 2 - CONFIRM_W // 2
CONFIRM_Y = HEIGHT // 2 - CONFIRM_H // 2
CONFIRM_BTN_W = 110
CONFIRM_BTN_H = 46
CONFIRM_BTN_Y = CONFIRM_Y + CONFIRM_H - 70
confirm_buttons = [
    (pygame.Rect(CONFIRM_X + 40, CONFIRM_BTN_Y, CONFIRM_BTN_W, CONFIRM_BTN_H), "yes"),
    (pygame.Rect(CONFIRM_X + CONFIRM_W - CONFIRM_BTN_W - 40, CONFIRM_BTN_Y,
                 CONFIRM_BTN_W, CONFIRM_BTN_H), "no"),
]
CONFIRM_TEXTS = {
    "restart": "确定要重新开始本关吗？",
    "menu": "确定要返回关卡选择吗？",
}

pause_confirm_action = None         # None / "restart" / "menu"


# ============================================================
# 工具函数
# ============================================================
def cell_from_pos(pos):
    """把鼠标位置转成格子行列，不在草坪返回 None"""
    x, y = pos
    if GRID_X <= x < GRID_X + COLS * CELL_W and GRID_Y <= y < GRID_Y + ROWS * CELL_H:
        return (y - GRID_Y) // CELL_H, (x - GRID_X) // CELL_W
    return None


def occupied(row, col):
    """该格子是否已被植物占用"""
    return any(p.row == row and p.col == col for p in plants)


def pick_type_from_weights(weights):
    """按权重随机选一个僵尸类型"""
    types = list(weights.keys())
    return random.choices(types, weights=[weights[t] for t in types])[0]


def start_level(idx):
    """开始指定关卡，重置所有游戏状态"""
    global plants, zombies, bullets, ice_melons, lawnmowers, selected, cooldowns
    global shovel_selected
    global current_level, game_over, victory, sun_timer
    global phase_index, phase_timer, phase_spawn_timer, phase_zombies_left, phase_gap_timer
    global big_wave_banner_timer, first_zombie_spawned
    global level_total_zombies, level_spawned_zombies, level_progress

    current_level = idx
    lv = LEVELS[idx]

    plants = []
    zombies = []
    bullets = []
    ice_melons = []
    sun_entities.clear()
    flying_suns.clear()
    lawnmowers = [LawnMower(r) for r in range(ROWS)]
    selected = None
    shovel_selected = False
    cooldowns = {k: 0 for k in PLANT_TYPES}
    sun_ref[0] = lv["start_sun"]
    sun_timer = 0
    game_over = False
    victory = False

    phase_index = 0
    phase_timer = 0
    phase_spawn_timer = 0
    phase_zombies_left = 0
    phase_gap_timer = lv["prep_time"]
    big_wave_banner_timer = 0
    first_zombie_spawned = False

    level_total_zombies = total_zombies_in_level(lv)
    level_spawned_zombies = 0
    level_progress = 0.0


def draw_button(surf, rect, text, hover_color=BUTTON_HOVER, base_color=BUTTON_BG):
    """画一个带悬停效果的按钮"""
    hover = rect.collidepoint(pygame.mouse.get_pos())
    color = hover_color if hover else base_color
    pygame.draw.rect(surf, color, rect, border_radius=8)
    pygame.draw.rect(surf, WHITE, rect, 2, border_radius=8)
    txt = font.render(text, True, BUTTON_TEXT)
    surf.blit(txt, (rect.centerx - txt.get_width() // 2,
                    rect.centery - txt.get_height() // 2))


def toggle_fullscreen():
    """切换全屏/窗口"""
    global is_fullscreen
    is_fullscreen = not is_fullscreen
    if is_fullscreen:
        pygame.display.set_mode((WIDTH, HEIGHT),
                                pygame.SCALED | pygame.FULLSCREEN | pygame.DOUBLEBUF)
    else:
        pygame.display.set_mode((WIDTH, HEIGHT),
                                pygame.SCALED | pygame.RESIZABLE | pygame.DOUBLEBUF)


# ============================================================
# 场景状态
# ============================================================
scene = "menu"   # menu / playing / paused


# ============================================================
# 主循环
# ============================================================
running = True
while running:
    # 控制帧率，dt 是距上一帧的毫秒数
    dt = clock.tick(FPS)
    mouse_pos = pygame.mouse.get_pos()

    # ========================================================
    # 事件处理
    # ========================================================
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # 切出窗口时自动暂停（原版行为）
        if (event.type == pygame.WINDOWFOCUSLOST and scene == "playing"
                and not game_over and not victory):
            scene = "paused"
            pause_confirm_action = None
            selected = None
            shovel_selected = False

        # -------- 键盘事件 --------
        if event.type == pygame.KEYDOWN:
            # 全屏切换
            if event.key == pygame.K_F11:
                toggle_fullscreen()
                continue

            if scene == "playing":
                if event.key == pygame.K_ESCAPE:
                    # 暂停并清空选择
                    scene = "paused"
                    pause_confirm_action = None
                    selected = None
                    shovel_selected = False
                elif event.key == pygame.K_r and (game_over or victory):
                    # 游戏结束后按 R 重开
                    start_level(current_level)
            elif scene == "paused":
                if event.key == pygame.K_ESCAPE:
                    # 有确认弹窗先关弹窗，否则恢复游戏
                    if pause_confirm_action is not None:
                        pause_confirm_action = None
                    else:
                        scene = "playing"

        # -------- 鼠标事件 --------
        if event.type == pygame.MOUSEBUTTONDOWN:
            pos = pygame.mouse.get_pos()

            # === 菜单场景 ===
            if scene == "menu":
                for i, rect in enumerate(menu_buttons):
                    if rect.collidepoint(pos):
                        start_level(i)
                        scene = "playing"
                        break
                else:
                    if EXIT_BTN_RECT.collidepoint(pos):
                        running = False

            # === 游戏场景 ===
            elif scene == "playing":
                # 右键取消所有选择
                if event.button == 3:
                    selected = None
                    shovel_selected = False
                    continue

                # 暂停按钮
                if PAUSE_BTN_RECT.collidepoint(pos) and not game_over and not victory:
                    scene = "paused"
                    pause_confirm_action = None
                    continue

                if not game_over and not victory:
                    # 1. 优先检测阳光收集
                    collected = False
                    for s in sun_entities[:]:
                        if s.rect().collidepoint(pos):
                            sun_ref[0] += NATURAL_SUN
                            flying_suns.append(FlyingSun(s.x, s.y))
                            sun_entities.remove(s)
                            collected = True
                            break
                    if collected:
                        continue

                    # 2. 铲子按钮
                    if SHOVEL_RECT.collidepoint(pos):
                        shovel_selected = not shovel_selected
                        selected = None
                        continue

                    # 3. 铲除模式：点格子铲植物
                    if shovel_selected:
                        cell = cell_from_pos(pos)
                        if cell:
                            r, c = cell
                            for p in plants[:]:
                                if p.row == r and p.col == c:
                                    plants.remove(p)
                                    break
                        shovel_selected = False
                        continue

                    # 4. 卡片选择（再点同一张取消）
                    clicked_card = False
                    for key, rect in card_rects.items():
                        if rect.collidepoint(pos):
                            if selected == key:
                                selected = None
                            elif cooldowns[key] <= 0 and sun_ref[0] >= PLANT_TYPES[key]["cost"]:
                                selected = key
                                shovel_selected = False
                            clicked_card = True
                            break

                    # 5. 种植
                    if not clicked_card and selected:
                        cell = cell_from_pos(pos)
                        if cell:
                            r, c = cell
                            if not occupied(r, c) and sun_ref[0] >= PLANT_TYPES[selected]["cost"]:
                                plants.append(Plant(r, c, selected))
                                sun_ref[0] -= PLANT_TYPES[selected]["cost"]
                                cooldowns[selected] = PLANT_TYPES[selected]["cooldown"]
                                selected = None

            # === 暂停场景 ===
            elif scene == "paused":
                if pause_confirm_action is None:
                    # 暂停主菜单按钮
                    for rect, action in pause_buttons:
                        if rect.collidepoint(pos):
                            if action == "resume":
                                scene = "playing"
                            elif action in ("restart", "menu"):
                                pause_confirm_action = action
                            break
                else:
                    # 确认弹窗按钮
                    for rect, action in confirm_buttons:
                        if rect.collidepoint(pos):
                            if action == "yes":
                                if pause_confirm_action == "restart":
                                    start_level(current_level)
                                    scene = "playing"
                                elif pause_confirm_action == "menu":
                                    scene = "menu"
                                pause_confirm_action = None
                            elif action == "no":
                                pause_confirm_action = None
                            break

    # ========================================================
    # 逻辑更新（只在 playing 状态执行）
    # ========================================================
    if scene == "playing" and not game_over and not victory:
        lv = LEVELS[current_level]
        phases = lv["phases"]

        # -------- 卡片冷却递减 --------
        for k in cooldowns:
            if cooldowns[k] > 0:
                cooldowns[k] -= dt

        # -------- 自然阳光 --------
        sun_timer += dt
        if sun_timer >= SUN_INTERVAL:
            sun_timer = 0
            x = random.randint(GRID_X + 40, GRID_X + COLS * CELL_W - 40)
            target_y = random.randint(GRID_Y + 60, GRID_Y + ROWS * CELL_H - 40)
            sun_entities.append(Sun(x, GRID_Y - 30, target_y))

        # -------- 出怪状态机 --------
        if phase_index < len(phases):
            current_phase = phases[phase_index]

            if phase_gap_timer > 0:
                # 阶段间隙
                phase_gap_timer -= dt
                if phase_gap_timer <= 0:
                    phase_gap_timer = 0
                    phase_timer = 0
                    phase_spawn_timer = 0
                    if current_phase["type"] == "wave":
                        phase_zombies_left = current_phase["count"]
                        big_wave_banner_timer = 2500  # 显示横幅
                    else:
                        phase_zombies_left = -1
            else:
                # 正在出怪
                phase_timer += dt
                phase_spawn_timer += dt
                interval = current_phase["interval"]

                # 开局第一只僵尸单独刷
                if not first_zombie_spawned and current_phase["type"] == "scatter":
                    row = random.randint(0, ROWS - 1)
                    zombies.append(Zombie(row, "normal"))
                    first_zombie_spawned = True
                    level_spawned_zombies += 1
                    level_progress = min(1.0, level_spawned_zombies / max(1, level_total_zombies))

                # 按间隔刷怪
                if phase_spawn_timer >= interval:
                    phase_spawn_timer = 0
                    if current_phase["type"] == "wave":
                        can_spawn = phase_zombies_left > 0
                    else:
                        can_spawn = phase_timer < current_phase["duration"]

                    if can_spawn:
                        row = random.randint(0, ROWS - 1)
                        ztype = pick_type_from_weights(current_phase["weights"])
                        zombies.append(Zombie(row, ztype))
                        level_spawned_zombies += 1
                        level_progress = min(1.0, level_spawned_zombies / max(1, level_total_zombies))
                        if current_phase["type"] == "wave":
                            phase_zombies_left -= 1

                # 判断阶段是否结束
                if current_phase["type"] == "wave":
                    phase_done = (phase_zombies_left <= 0)
                else:
                    phase_done = (phase_timer >= current_phase["duration"])

                if phase_done:
                    phase_index += 1
                    if phase_index < len(phases):
                        phase_gap_timer = current_phase["gap"]
                    else:
                        level_progress = 1.0

        # 胜利判定：所有阶段走完且场上没僵尸
        if phase_index >= len(phases) and len(zombies) == 0:
            victory = True

        if big_wave_banner_timer > 0:
            big_wave_banner_timer -= dt

        # -------- 植物更新 --------
        for p in plants[:]:
            p.update(dt, plants, zombies, bullets, sun_ref)

        # -------- 阳光更新 --------
        for s in sun_entities[:]:
            s.update(dt)
            if s.collected:
                sun_entities.remove(s)

        for fs in flying_suns[:]:
            fs.update(dt)
            if fs.done:
                flying_suns.remove(fs)

        # -------- 子弹更新 --------
        for b in bullets[:]:
            b.update()
            if b.x > WIDTH:
                bullets.remove(b)
                continue
            for z in zombies[:]:
                if z.dying:
                    continue
                if z.row == b.row and z.rect().collidepoint(b.x, b.y):
                    if b.slow:
                        z.slow_timer = SNOWPEA_SLOW_TIME
                    if z.take_damage(b.damage):
                        z.die()
                    if b in bullets:
                        bullets.remove(b)
                    break

        # -------- 冰西瓜投掷物更新 --------
        for m in ice_melons[:]:
            m.update(dt)
            if m.landed:
                m.explode(zombies)
                ice_melons.remove(m)

        # -------- 僵尸更新 --------
        for z in zombies[:]:
            z.update(dt, plants)
            if z.dying:
                if z.death_timer >= 600:
                    zombies.remove(z)
                continue
            # 触发小推车
            mower = lawnmowers[z.row]
            if (not mower.used and not mower.active
                    and z.x <= GRID_X + 10 and z.x > GRID_X - 58):
                mower.active = True

        # -------- 血条防重叠：同一行水平重叠时往上叠 --------
        rows_zombies = defaultdict(list)
        for z in zombies:
            rows_zombies[z.row].append(z)
        for row, zlist in rows_zombies.items():
            zlist.sort(key=lambda z: z.x)
            for i, z in enumerate(zlist):
                z.hp_bar_offset = 0
                for j in range(i):
                    other = zlist[j]
                    if abs(z.x - other.x) < z.rect().width:
                        z.hp_bar_offset = max(z.hp_bar_offset, other.hp_bar_offset + 1)

        # -------- 小推车更新 --------
        for m in lawnmowers:
            m.update(dt, zombies)

        # -------- 失败判定 --------
        for z in zombies:
            if z.dying:
                continue
            mower = lawnmowers[z.row]
            if z.x < GRID_X - 42 and mower.used:
                game_over = True

    # ========================================================
    # 绘制
    # ========================================================
    screen.fill((30, 30, 30))

    # -------- 菜单绘制 --------
    if scene == "menu":
        title = huge_font.render("植物大战僵尸", True, GREEN)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 30))
        subtitle = font.render("选择关卡", True, WHITE)
        screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 82))

        # 关卡按钮
        for i, rect in enumerate(menu_buttons):
            lv = LEVELS[i]
            hover = rect.collidepoint(mouse_pos)
            base_color = (50, 90, 50) if not hover else (70, 130, 70)
            pygame.draw.rect(screen, base_color, rect, border_radius=8)
            pygame.draw.rect(screen, WHITE, rect, 2, border_radius=8)

            name_surf = font.render(lv["name"], True, WHITE)
            screen.blit(name_surf, (rect.x + 16, rect.y + 6))
            desc_surf = small_font.render(lv["desc"], True, (200, 200, 200))
            screen.blit(desc_surf, (rect.x + 16, rect.y + 30))
            total = total_zombies_in_level(lv)
            wave_count = sum(1 for ph in lv["phases"] if ph["type"] == "wave")
            wave_surf = small_font.render(f"共 {total} 僵尸 / {wave_count} 大波", True, YELLOW)
            screen.blit(wave_surf, (rect.right - 150, rect.y + 20))

        hint = small_font.render("鼠标点击选择关卡，F11 全屏切换", True, GRAY)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 30))

        draw_button(screen, EXIT_BTN_RECT, "退出游戏",
                    hover_color=(150, 60, 60), base_color=(100, 40, 40))

    # -------- 游戏/暂停绘制 --------
    elif scene in ("playing", "paused"):
        lv = LEVELS[current_level]
        phases = lv["phases"]

        # 背景图（找不到就画格子草坪）
        bg_img = load_bg("background", (WIDTH, HEIGHT))
        if bg_img:
            screen.blit(bg_img, (0, 0))
        else:
            for r in range(ROWS):
                for c in range(COLS):
                    color = GREEN if (r + c) % 2 == 0 else DARK_GREEN
                    pygame.draw.rect(screen, color,
                                     (GRID_X + c * CELL_W, GRID_Y + r * CELL_H, CELL_W, CELL_H))

        # 铲除模式：高亮鼠标下的格子
        if shovel_selected and not game_over and not victory:
            cell = cell_from_pos(mouse_pos)
            if cell:
                r, c = cell
                if occupied(r, c):
                    hi_rect = pygame.Rect(GRID_X + c * CELL_W,
                                          GRID_Y + r * CELL_H,
                                          CELL_W, CELL_H)
                    hi_surf = pygame.Surface((CELL_W, CELL_H), pygame.SRCALPHA)
                    hi_surf.fill(SHOVEL_HIGHLIGHT)
                    screen.blit(hi_surf, hi_rect.topleft)

        # 选中植物时：在鼠标所在格子上画半透明预览，可种/不可种用绿红区分
        if selected and not game_over and not victory:
            cell = cell_from_pos(mouse_pos)
            if cell:
                r, c = cell
                info = PLANT_TYPES[selected]
                can_plant = (not occupied(r, c)) and sun_ref[0] >= info["cost"]
                cell_rect = pygame.Rect(GRID_X + c * CELL_W, GRID_Y + r * CELL_H,
                                        CELL_W, CELL_H)
                hi = pygame.Surface((CELL_W, CELL_H), pygame.SRCALPHA)
                hi.fill((80, 255, 80, 70) if can_plant else (255, 80, 80, 70))
                screen.blit(hi, cell_rect.topleft)
                pygame.draw.rect(screen, (120, 255, 120) if can_plant else (255, 120, 120),
                                 cell_rect, 2)

                ghost_w = info.get("draw_w", CELL_W)
                ghost_h = info.get("draw_h", CELL_H)
                ghost = load_img(info["img"], (ghost_w, ghost_h))
                if ghost:
                    ghost = ghost.copy()
                    ghost.set_alpha(150 if can_plant else 80)
                    screen.blit(ghost, ghost.get_rect(center=cell_rect.center))

        # -------- 植物栏卡片 --------
        sun = sun_ref[0]
        for key, rect in card_rects.items():
            info = PLANT_TYPES[key]
            cd = cooldowns[key]
            affordable = sun >= info["cost"] and cd <= 0

            pygame.draw.rect(screen, (60, 80, 60), rect)

            # 卡片图片
            img_rect = pygame.Rect(rect.x + 6, rect.y + 3, rect.width - 12, rect.height - 30)
            card_frames = load_anim_frames(info["img"], (img_rect.width, img_rect.height))
            if card_frames:
                screen.blit(card_frames[0], img_rect.topleft)
            else:
                card_img = load_img(info["img"], (img_rect.width, img_rect.height))
                if card_img:
                    screen.blit(card_img, img_rect.topleft)

            # 卡片边框
            pygame.draw.rect(screen, WHITE, rect, 2)
            if selected == key:
                pygame.draw.rect(screen, BLUE, rect, 3)

            # 买不起或冷却中：加深色遮罩
            if not affordable:
                overlay = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 120))
                screen.blit(overlay, rect.topleft)

            # 冷却进度条（从下往上恢复）
            if cd > 0:
                total_cd = info["cooldown"]
                ratio = cd / total_cd
                bar_h = int(rect.height * ratio)
                cd_overlay = pygame.Surface((rect.width, bar_h), pygame.SRCALPHA)
                cd_overlay.fill((0, 0, 0, 150))
                screen.blit(cd_overlay, (rect.x, rect.y))

            # 卡片文字（名称 + 造价）
            name = tiny_font.render(info["name"], True, WHITE)
            cost = small_font.render(str(info["cost"]), True, WHITE)
            screen.blit(name, (rect.x + 3, rect.y + rect.height - 32))
            screen.blit(cost, (rect.x + 3, rect.y + rect.height - 18))

        # -------- 铲子按钮 --------
        shovel_hover = SHOVEL_RECT.collidepoint(mouse_pos)
        if shovel_selected:
            shovel_bg = (150, 60, 60)
        elif shovel_hover:
            shovel_bg = (90, 130, 90)
        else:
            shovel_bg = (60, 80, 60)
        pygame.draw.rect(screen, shovel_bg, SHOVEL_RECT, border_radius=8)

        shovel_img = load_img("shovel", (SHOVEL_SIZE - 16, SHOVEL_SIZE - 16))
        if shovel_img:
            screen.blit(shovel_img, shovel_img.get_rect(center=SHOVEL_RECT.center))
        else:
            # 无贴图回退：画个简易铲子
            cx, cy = SHOVEL_RECT.center
            pygame.draw.line(screen, (200, 200, 200), (cx - 8, cy - 16), (cx + 4, cy + 8), 4)
            pygame.draw.polygon(screen, (180, 180, 180), [
                (cx + 4, cy + 8), (cx + 14, cy + 4), (cx + 8, cy + 18)
            ])

        if shovel_selected:
            pygame.draw.rect(screen, (255, 100, 100), SHOVEL_RECT, 3, border_radius=8)
        else:
            pygame.draw.rect(screen, WHITE, SHOVEL_RECT, 2, border_radius=8)

        # 阳光文字
        sun_text = font.render(f"阳光: {int(sun)}", True, YELLOW)
        screen.blit(sun_text, (15, CARD_Y + CARD_H + 8))

        # 阶段文字
        if phase_index < len(phases):
            stage_text = f"阶段 {phase_index + 1}/{len(phases)}"
        else:
            stage_text = "最后一波！"
        stage_surf = font.render(stage_text, True, WHITE)
        screen.blit(stage_surf, (15, CARD_Y + CARD_H + 34))

        # -------- 绘制所有实体 --------
        for m in lawnmowers:
            m.draw(screen)
        for p in plants:
            p.draw(screen)
        for s in sun_entities:
            s.draw(screen)
        for fs in flying_suns:
            fs.draw(screen)
        for b in bullets:
            b.draw(screen)
        for m in ice_melons:
            m.draw(screen)
        for z in zombies:
            z.draw(screen)

        # -------- 右下角整关进度条 --------
        pygame.draw.rect(screen, PROGRESS_BG, (BAR_X, BAR_Y, BAR_W, BAR_H), border_radius=4)
        fill_w = int(BAR_W * level_progress)
        if fill_w > 0:
            pygame.draw.rect(screen, PROGRESS_FILL, (BAR_X, BAR_Y, fill_w, BAR_H), border_radius=4)

        # 大波刻度线
        if level_total_zombies > 0:
            cum = 0
            for ph in phases:
                if ph["type"] == "wave":
                    cum += ph["count"]
                    mark_x = BAR_X + int(BAR_W * (cum / level_total_zombies))
                    pygame.draw.line(screen, PROGRESS_BIG_MARK,
                                     (mark_x, BAR_Y), (mark_x, BAR_Y + BAR_H), 3)
                else:
                    cum += max(1, ph["duration"] // ph["interval"])

        pygame.draw.rect(screen, BLACK, (BAR_X, BAR_Y, BAR_W, BAR_H), 2, border_radius=4)

        label_surf = tiny_font.render(
            f"关卡进度  {level_spawned_zombies}/{level_total_zombies}", True, BLACK)
        screen.blit(label_surf, (BAR_X + 5, BAR_Y - 14))

        # -------- 一大波僵尸横幅 --------
        if big_wave_banner_timer > 0:
            banner = big_font.render("一大波僵尸正在接近！", True, RED)
            bg = pygame.Surface((banner.get_width() + 40, banner.get_height() + 20))
            bg.set_alpha(200)
            bg.fill((0, 0, 0))
            screen.blit(bg, (WIDTH // 2 - bg.get_width() // 2, HEIGHT // 2 - 60))
            screen.blit(banner, (WIDTH // 2 - banner.get_width() // 2, HEIGHT // 2 - 50))

        # -------- 暂停按钮 --------
        if not game_over and not victory:
            hover_pause = PAUSE_BTN_RECT.collidepoint(mouse_pos)
            pygame.draw.rect(screen, (90, 130, 90) if hover_pause else (60, 80, 60),
                             PAUSE_BTN_RECT, border_radius=8)
            pygame.draw.rect(screen, WHITE, PAUSE_BTN_RECT, 2, border_radius=8)
            # 两条竖线
            bar_w = 5
            bar_h = 18
            bar_gap = 5
            cx = PAUSE_BTN_RECT.centerx
            cy = PAUSE_BTN_RECT.centery
            pygame.draw.rect(screen, WHITE, (cx - bar_gap - bar_w, cy - bar_h // 2, bar_w, bar_h))
            pygame.draw.rect(screen, WHITE, (cx + bar_gap, cy - bar_h // 2, bar_w, bar_h))

        # -------- 结束提示 --------
        if game_over:
            over = font.render("僵尸吃掉了你的脑子！按 R 重开，ESC 回菜单", True, RED)
            screen.blit(over, (WIDTH // 2 - over.get_width() // 2, HEIGHT // 2))
        elif victory:
            win = big_font.render("关卡通过！按 R 重开，ESC 回菜单", True, YELLOW)
            screen.blit(win, (WIDTH // 2 - win.get_width() // 2, HEIGHT // 2 - 20))

        # -------- 暂停遮罩 + 暂停菜单 --------
        if scene == "paused":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))

            pause_title = big_font.render("暂停", True, WHITE)
            screen.blit(pause_title, (WIDTH // 2 - pause_title.get_width() // 2,
                                      PAUSE_MENU_Y0 - 60))

            for rect, action in pause_buttons:
                draw_button(screen, rect, PAUSE_LABELS[action])

            # 二次确认弹窗
            if pause_confirm_action is not None:
                dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                dim.fill((0, 0, 0, 120))
                screen.blit(dim, (0, 0))

                confirm_rect = pygame.Rect(CONFIRM_X, CONFIRM_Y, CONFIRM_W, CONFIRM_H)
                pygame.draw.rect(screen, CONFIRM_BG, confirm_rect, border_radius=12)
                pygame.draw.rect(screen, CONFIRM_BORDER, confirm_rect, 3, border_radius=12)

                text = CONFIRM_TEXTS[pause_confirm_action]
                text_surf = font.render(text, True, WHITE)
                screen.blit(text_surf, (confirm_rect.centerx - text_surf.get_width() // 2,
                                        CONFIRM_Y + 45))

                for rect, action in confirm_buttons:
                    label = "是" if action == "yes" else "否"
                    if action == "yes":
                        color_hover = (200, 80, 80)
                        color_base = (150, 50, 50)
                    else:
                        color_hover = BUTTON_HOVER
                        color_base = BUTTON_BG
                    draw_button(screen, rect, label,
                                hover_color=color_hover, base_color=color_base)

    # 刷新屏幕
    pygame.display.flip()

# 退出
pygame.quit()
sys.exit()