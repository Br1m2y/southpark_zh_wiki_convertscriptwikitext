#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ass2wiki.py —— 从「双语译文 + 英文维基剧本」生成中文剧本 wikitext

两种输入
--------
* 双语 ASS 字幕（--ass）：汉化组的成品字幕，中文 / 英文逐行对照，带时间轴。
* 双语纯文本（--text）：校对稿，一行英文一行中文，如 2904chs.txt。
  没有时间轴，因此不做片头/片尾裁剪。

两者都会被整理成同一种「有序句对」再进入比对，后面的流程完全一致。

用途
----
把译文按讲述人精确地搬进英文维基（Fandom 风格）的 {{ScriptDialog|...}} 项，
其余文本原样保留；讲述人按 character_roster.json 换成中文名。

三步流水线
----------
1. 字幕清洗（ASS / 纯文本 -> 有序句对）
   * 丢掉矢量图形事件（\\p1 绘图、logo/文字入场退场等无文本内容的事件）；
   * 丢掉屏幕顶部注释（\\pos 纵坐标偏上的译注、片名卡、字幕组广告）；
   * 丢掉片头主题曲（带 *歌词* 标记且位于片头时间窗内）与片尾字幕；
   * 一条事件内的 中文 / 英文 分行解析为 zh / en 句对；
   * 同一行用 '-' 分隔的「双人同屏台词」拆成两条独立句对；
   * 按句末标点（. ! ? … 以及截断的 -- ）把被拆散的同一句合并。

2. 维基剧本解析
   * 抽出每个 {{ScriptDialog|讲述人|正文}} 的正文与其在原文中的字节区间；
   * 正文只按 <br>、<i>/<poem> 等 HTML 标签切段（硬边界），''斜体'' 与
     [舞台提示] 留在句子里一起比对，替换后再按原位置放回去。

3. 逐句比对与替换
   * 比对键 = 去掉全部空白与标点、转小写、NFKC 归一化后的字符串
     （即忽略换行/空格/标点/大小写，只比字母数字与汉字）；
   * 一个维基片段允许匹配 1~N 条连续字幕（处理被拆散的句子）；
   * 两趟对齐：先拿「整条 Dialogue 完全相等」的锚点，再在锚点之间的空隙里
     逐句找；相似度兜底永远抢不走后面锚点已确定的字幕，所以讲述人不会错位；
   * 字幕把两句并成一条时，按中文标点把译文切开分别给两句（shared）；
   * 标点：字幕常省略句号，拼接时回查维基原文该处有没有 . ! ?，
     有就补上对应的中文标点，不会把三句话黏成一坨；
   * 只改写命中的片段，其余字节原样输出（含 BOM 与换行风格）。

4. 原文行
   * 译文行下方补一条 {{ScriptDialogEN|原文}}（原文取自输入剧本，一字不改），
     供维基端「显示原文 / 只看中文」按钮切换（见 wiki-templates/）；
   * 未命中、无需翻译的行不补原文行，避免同一句重复两遍；
   * 重跑安全：输入里已有的 {{ScriptDialogEN}} 会被回收成匹配用的英文原文，
     所以对已转换过的文件再跑一遍结果不变，也不会丢原文。

5. 讲述人姓名
   * 常驻角色表 character_roster.json 收录维基「角色列表」上的角色：
     en=正式英文名、zh=中文译名、alias=剧本里常见的简称（Cartman/Kyle/…）；
   * 查表顺序：整名 -> 去括号注释 -> `Server 3` 这类编号（用 Server 的译名加
     编号）-> `Kyle and Cartman` 这类合称；查不到的原样保留，并在报告里列出，
     补进 extra 后下次自动生效；
   * --speaker zh（默认）换中文名，keep 保持原样，en 换成正式英文名。

6. 舞台文本编辑（界面「舞台文本」页）
   * 把剧本里的 {{ScriptScene|…}} 与对白正文中的 [舞台提示] 全部列出来，
     一共多少条、在哪一行、属于谁，一眼能看全；
   * 选中即改，改完点「写入文件」直接回写剧本源码，不用去维基编辑器；
   * 写入时按原编码（BOM）与换行风格落盘，第一次覆盖前留一份 .bak；
   * 回写只动被改的那几段，其余字节不变；含 = 或 | 的文本会自动转义，
     {{ScriptScene|1=…}} / &#124; / &#61; 这些写法不会破坏模板参数。

未命中的行一律保留英文原样，并在报告里列出「维基英文 / 字幕英文 / 新译文」，
方便人工补译——工具不会为了凑数去猜讲述人。

用法
----
双击 ass2wiki.py（或 `python ass2wiki.py` 不带参数）打开图形界面，四页：
转换 / 角色表 / 舞台文本 / 结果。
双击时那个黑色提示符窗口会在界面显示出来之后自动隐藏（从终端里运行则不动）。
窗口图标取包内或同目录的 ass2wiki.ico / ass2wiki.png。

打包成 exe（Windows）：
    build_exe.bat          # 或 pyinstaller --noconfirm --clean ass2wiki.spec
产出 dist\\ass2wiki.exe，把 character_roster.json 放在 exe 同一目录即可
（角色表始终外置，程序改的就是磁盘上那份；图标已打进 exe）。

命令行仍然可用：

    python ass2wiki.py --text 2904chs.txt --wiki 2904.txt --out 2904.zh.txt
    python ass2wiki.py --ass sp2701.ass --wiki 2701.txt --out 2701.zh.txt
    python ass2wiki.py --ass sp2701.ass --wiki 2701.txt --check   # 只体检不写文件
    python ass2wiki.py --batch ./Script --out-dir ./out           # 批量配对
    python ass2wiki.py --text a.txt --wiki a.txt --dump-units     # 看句对清洗结果
    python ass2wiki.py --wiki a.txt --dump-stage                  # 列出全部舞台文本

    --strict        只接受精确匹配（不做相似度兜底，最保守）
    --threshold     相似度兜底阈值，默认 0.75
    --window        允许跳过/前瞻的字幕条数，默认 6
    --max-merge     单个片段最多合并几条字幕，默认 8
    --theme-window  片头主题曲时间窗（秒），默认 60（仅 ASS）
    --skip-before/--skip-after  手工裁掉片头/片尾（秒，仅 ASS）
    --cjk-space     中文字幕里空格的处理：comma（默认，转成「，」）
                    | keep（原样）| delete（删掉）
    --no-en         不生成 {{ScriptDialogEN|原文}} 行
    --en-template   原文行用的模板名，默认 ScriptDialogEN
    --speaker       讲述人姓名处理：zh（默认，换成中文名）| keep | en（换成正式英文名）
    --roster        角色表路径，默认与脚本同目录的 character_roster.json
    --add-char      EN=译名，临时补充本集角色，可重复
    --save-chars    把 --add-char 与本次识别到的新角色写回角色表
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import queue
import re
import shutil
import sys
import threading
import traceback
import unicodedata
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

# --------------------------------------------------------------------------
# 正则与字符类
# --------------------------------------------------------------------------

RE_OVERRIDE = re.compile(r"\{[^}]*\}")                 # ASS 覆写块 {\...}
RE_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
RE_LATIN = re.compile(r"[A-Za-z]")
RE_ASS_PATH = re.compile(r"^\s*[mlb]\s+-?\d")          # 矢量路径数据
RE_POS = re.compile(r"\\pos\(\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\)")
RE_DRAWING = re.compile(r"\\p[1-9]\d*")

# 句末标点：. ! ? … ；以及被截断的 -- / —
RE_TERMINAL = re.compile(r"""(?:[.!?…。！？]+["'”’)\]]*|--|——|[.?!]["'”’)\]]*—)\s*$""")

# 片尾/字幕组痕迹
RE_CREDIT = re.compile(
    r"^(?:subtitle[sd]?\s+by|translat(?:ed|ion)\s+by|sync(?:ed)?\s+by|"
    r"校对|翻译|时间轴|压制|字幕|本字幕|更多剧集|关注我们)",
    re.I,
)
# 屏幕注释/广告痕迹
RE_BOILERPLATE = re.compile(
    r"^(?:※|注[:：]|获取剧集|下载更全|本字幕仅供|禁止用于商业|"
    r"south-?park\.fandom|.*字幕组)"
)

# 维基正文里的结构标记：切分时作为「原样保留片段」
RE_WIKI_TOKEN = re.compile(
    r"""
      (?P<br><br\s*/?>)                                # 换行：硬边界
    | (?P<tag></?(?:i|b|u|em|strong|poem|center|small|big|span|div|p|sup|sub)\b[^>]{0,80}>)  # HTML 标签：硬边界
    """,
    re.X | re.I,
)

# 正文里的行内标记：''斜体'' 与 [舞台提示]。
# 它们不切断句子（否则 "He's ''what?''" 会被切成碎片，永远匹配不上），
# 只在拼接译文时按原位置把 [舞台提示] 放回去。
RE_INLINE_MARK = re.compile(r"''\[[^\]\n]{0,200}\]''|\[[^\]\n]{0,200}\]")

RE_DIALOG = re.compile(r"\{\{\s*ScriptDialog\s*\|", re.I)
# 一行里用 '-' 开头的「双人同屏台词」分隔点（英文侧：'-' 前是行首或空格）
RE_DUAL_EN = re.compile(r"(?:^|(?<=\s))-(?=[^\s\-–—])")
# 中文侧宽松些：'-' 前可以是行首、空格或中文标点/汉字
RE_DUAL_ZH = re.compile(r"(?:^|(?<=[\s\u3400-\u4dbf\u4e00-\u9fff。！？…，；：、”’）]))\s*-(?=[^\s\-–—])")

# --------------------------------------------------------------------------
# 数据结构
# --------------------------------------------------------------------------

@dataclass
class Unit:
    """一条字幕句对：一句（或半句）英文 + 对应中文。"""
    idx: int
    start: str
    end: str
    zh: str
    en: str
    source: str = ""

    @property
    def key(self) -> str:
        return norm_key(self.en)

    @property
    def end_time(self) -> float:
        return time_to_seconds(self.end)


@dataclass
class Dropped:
    start: str
    reason: str
    text: str


@dataclass
class Piece:
    """维基正文里的一段可替换文本。"""
    raw: str
    key: str
    matchable: bool


@dataclass
class Dialog:
    index: int
    speaker: str
    body: str
    start: int          # body 在原文中的起始偏移
    end: int
    line: int = 0
    # 对齐结果
    new_body: Optional[str] = None
    status: str = "pending"
    ratio: float = 0.0
    matched_units: List[Unit] = field(default_factory=list)
    sub_en: str = ""
    en_src: str = ""                   # 已有的 {{ScriptDialogEN}} 原文（重跑时用作匹配源）
    win: Tuple[int, int] = (0, 0)      # 允许使用的字幕区间 [lo, hi)
    note: str = ""
    speaker_new: str = ""              # 换成中文（或正式英文）后的讲述人
    speaker_hit: bool = False          # 角色表里查到了没有


@dataclass
class Options:
    strict: bool = False
    threshold: float = 0.75
    window: int = 6
    max_merge: int = 8
    theme_window: float = 60.0
    skip_before: float = 0.0
    skip_after: float = 0.0
    cjk_space: str = "comma"
    min_fuzzy_len: int = 6
    emit_en: bool = True                    # 译文下方附 {{ScriptDialogEN|原文}}
    en_template: str = "ScriptDialogEN"
    speaker_mode: str = "zh"                # zh=换中文名 / en=换正式英文名 / keep=原样
    roster_path: str = ""                   # 空 = 脚本同目录的 character_roster.json
    extra_chars: dict = field(default_factory=dict)   # 本集临时角色 {英文: 中文}


# --------------------------------------------------------------------------
# 基础工具
# --------------------------------------------------------------------------

def time_to_seconds(t: str) -> float:
    try:
        h, m, s = t.strip().split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    except Exception:
        return 0.0


def norm_key(s: str) -> str:
    """比对键：NFKC -> 小写 -> 去掉全部空白/标点，只留字母数字与汉字。"""
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s)
    s = (s.replace("\u2019", "'").replace("\u2018", "'")
          .replace("\u201c", '"').replace("\u201d", '"')
          .replace("\u2013", "-").replace("\u2014", "-")
          .replace("\u2026", "..."))
    s = s.lower()
    s = re.sub(r"\[[^\]\n]*\]", "", s)      # 去掉舞台提示（保险）
    s = re.sub(r"[^\w\u3400-\u4dbf\u4e00-\u9fff]+", "", s, flags=re.UNICODE)
    return s


def has_cjk(s: str) -> bool:
    return bool(RE_CJK.search(s))


def has_latin(s: str) -> bool:
    return bool(RE_LATIN.search(s))


def is_terminal(s: str) -> bool:
    """英文是否在句末（可在此处断句 / 视为一句完整台词）。"""
    s = s.rstrip()
    if not s:
        return False
    return bool(RE_TERMINAL.search(s))


def strip_lyric_marks(s: str) -> str:
    s = s.strip()
    s = re.sub(r"^\*+\s*", "", s)
    s = re.sub(r"\s*\*+$", "", s)
    s = re.sub(r"^[♪♫]+\s*", "", s)
    s = re.sub(r"\s*[♪♫]+$", "", s)
    return s.strip()


# ---- 路径：源码运行与 PyInstaller 打包后都要能用 -------------------------

def is_frozen() -> bool:
    """是否运行在 PyInstaller 打出来的 exe 里。"""
    return bool(getattr(sys, "frozen", False))


def app_dir() -> str:
    """程序目录：打包后是 exe 所在目录，源码运行时是脚本所在目录。

    角色表这类「用户要能改」的文件一律以这里为基准，不能用 __file__：
    打包后 __file__ 指向临时解包目录，重启就没了，改了也存不住。
    """
    if is_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def bundle_dir() -> str:
    """只读随包资源目录：打包后是 _MEIPASS，源码运行时与 app_dir 相同。"""
    return getattr(sys, "_MEIPASS", "") or app_dir()


def find_asset(name: str) -> str:
    """按顺序找随包资源（图标之类）：_MEIPASS -> 程序目录 -> 上一级 -> 当前目录。"""
    base = app_dir()
    for folder in (bundle_dir(), base, os.path.dirname(base), os.getcwd()):
        p = os.path.join(folder, name)
        if os.path.isfile(p):
            return p
    return ""


# --------------------------------------------------------------------------
# 1. ASS 解析与清洗
# --------------------------------------------------------------------------

def read_text(path: str) -> Tuple[str, bool]:
    with open(path, "rb") as f:
        raw = f.read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig") if bom else raw.decode("utf-8", errors="replace")
    return text, bom


def split_ass_fields(line: str) -> List[str]:
    """Dialogue: 行按逗号切 9 段，第 10 段是含逗号的正文。

    返回 [Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text]
    """
    _, _, tail = line.partition(":")
    return tail.split(",", 9)


def parse_ass(text: str) -> Tuple[List[Unit], List[Dropped], int]:
    play_res_y = 1080
    m = re.search(r"^PlayResY\s*:\s*(\d+)", text, re.M | re.I)
    if m:
        play_res_y = int(m.group(1))

    units: List[Unit] = []
    dropped: List[Dropped] = []

    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.startswith("Dialogue:"):
            continue
        f = split_ass_fields(line)
        if len(f) < 10:
            continue
        start, end, style, name, raw_text = f[1].strip(), f[2].strip(), f[3], f[4], f[9]

        plain = RE_OVERRIDE.sub("", raw_text).replace("\\h", " ").strip()

        # --- 矢量图形 / 无文本 ---
        if not plain or RE_ASS_PATH.match(plain):
            dropped.append(Dropped(start, "draw", plain[:60]))
            continue

        # --- 屏幕顶部注释（纵坐标明显高于字幕区） ---
        pm = RE_POS.search(raw_text)
        if pm and float(pm.group(2)) < play_res_y * 0.55:
            dropped.append(Dropped(start, "top", plain[:60]))
            continue
        if RE_BOILERPLATE.match(plain) and not (RE_CJK.search(plain) and RE_LATIN.search(plain)):
            dropped.append(Dropped(start, "note", plain[:60]))
            continue

        # --- 中英分行 ---
        segs = [s.strip() for s in re.split(r"\\N|\\n", plain)]
        zh_parts = [s for s in segs if s and has_cjk(s)]
        en_parts = [s for s in segs if s and not has_cjk(s) and has_latin(s)]

        if not zh_parts or not en_parts:
            dropped.append(Dropped(start, "monolingual", plain[:60]))
            continue

        for zh, en in zip_languages(zh_parts, en_parts):
            for z, e in split_dual(zh, en):
                units.append(Unit(len(units) + 1, start, end, z, e, f"L{lineno}"))

    return units, dropped, play_res_y


def zip_languages(zh_parts: List[str], en_parts: List[str]) -> List[Tuple[str, str]]:
    """中文段与英文段一一配对；数量不等时按顺序尽量配对。"""
    if len(zh_parts) == len(en_parts):
        return list(zip(zh_parts, en_parts))
    n = max(len(zh_parts), len(en_parts))
    zh_parts = zh_parts + [""] * (n - len(zh_parts))
    en_parts = en_parts + [""] * (n - len(en_parts))
    return list(zip(zh_parts, en_parts))


def split_dual(zh: str, en: str) -> List[Tuple[str, str]]:
    """把 '-A  -B' 形式的双人同屏台词拆成两条；拆不开就整体返回。

    中英文两侧的 '-' 分隔符不一定同时带空格，因此取「拆出的条数」较多的
    一侧作为基准，另一侧用更宽松的规则再拆一次，条数一致才接受。
    """
    en_parts = [p.strip() for p in RE_DUAL_EN.split(en) if p.strip()]
    zh_parts = [p.strip() for p in RE_DUAL_ZH.split(zh) if p.strip()]
    if len(zh_parts) == len(en_parts) and len(en_parts) > 1:
        return list(zip(zh_parts, en_parts))
    if len(en_parts) > len(zh_parts):
        zh_parts = [p.strip() for p in RE_DUAL_EN.split(zh) if p.strip()]
    elif len(zh_parts) > len(en_parts):
        en_parts = [p.strip() for p in RE_DUAL_ZH.split(en) if p.strip()]
    if len(zh_parts) > 1 and len(zh_parts) == len(en_parts):
        return list(zip(zh_parts, en_parts))
    return [(zh.strip(), en.strip())]


def parse_bilingual(text: str) -> Tuple[List[Unit], List[Dropped]]:
    """解析「一行英文 + 一行中文」的校对稿（如 2904chs.txt）。

    没有时间轴，也没有讲述人，只保证中英文交替出现；字幕把一句台词拆成
    两三行时，英文行会连着出现几行，各自配对紧随其后的中文行。因此按
    「见到中文就配给最早一条还没配对的英文」来配对，而不是死板的两行一组。

    中英夹在同一行（`You know what? 你知道吗`）时按第一个汉字切开。
    """
    units: List[Unit] = []
    dropped: List[Dropped] = []
    pending: List[Tuple[str, int]] = []          # 等待配对的英文 (文本, 行号)

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        # 纯注释 / 字幕组痕迹
        if RE_CREDIT.match(line) or RE_BOILERPLATE.match(line):
            dropped.append(Dropped(f"L{lineno}", "credit", line[:60]))
            continue

        m = RE_CJK.search(line)
        if m and m.start() > 0 and has_latin(line[:m.start()]):
            head = line[:m.start()].strip()
            tail = line[m.start():].strip()
            units.append(Unit(0, "", "", tail, head, f"L{lineno}"))
            continue
        if m:
            if pending:
                en, _ln = pending.pop(0)
                units.append(Unit(0, "", "", line, en, f"L{lineno}"))
            else:
                dropped.append(Dropped(f"L{lineno}", "zh-only", line[:60]))
            continue
        if has_latin(line):
            pending.append((line, lineno))
        else:
            dropped.append(Dropped(f"L{lineno}", "no-text", line[:60]))

    for en, ln in pending:
        dropped.append(Dropped(f"L{ln}", "en-only", en[:60]))

    for i, u in enumerate(units, 1):
        u.idx = i
    return units, dropped


def _have_time(u: Unit) -> bool:
    """这条句对带不带时间轴（ASS 有，纯文本没有）。"""
    return bool(re.match(r"^\d{1,2}:\d{2}:\d{2}", u.start or ""))


def is_theme_song(u: Unit, opt: Options) -> bool:
    """片头主题曲：带 *…* 歌词标记且落在片头时间窗内。"""
    if not _have_time(u):
        return False
    if time_to_seconds(u.start) > opt.theme_window:
        return False
    z, e = u.zh.strip(), u.en.strip()
    return (z.startswith("*") and z.endswith("*")) or z.startswith("♪")


def clean_units(units: List[Unit], opt: Options) -> Tuple[List[Unit], List[Dropped]]:
    out: List[Unit] = []
    dropped: List[Dropped] = []
    for u in units:
        t = time_to_seconds(u.start)
        if opt.skip_before and _have_time(u) and t < opt.skip_before:
            dropped.append(Dropped(u.start, "skip-before", u.en[:60]))
            continue
        if opt.skip_after and _have_time(u) and t > opt.skip_after:
            dropped.append(Dropped(u.start, "skip-after", u.en[:60]))
            continue
        if is_theme_song(u, opt):
            dropped.append(Dropped(u.start, "theme", u.en[:60]))
            continue
        if RE_CREDIT.match(u.zh.strip()) or RE_CREDIT.match(u.en.strip()):
            dropped.append(Dropped(u.start, "credit", u.en[:60]))
            continue

        zh = u.zh.strip()
        if zh.startswith("*") or zh.startswith("♪"):
            zh = strip_lyric_marks(zh)
        zh = apply_cjk_space(zh, opt.cjk_space)
        if not norm_key(zh) or not norm_key(u.en):
            dropped.append(Dropped(u.start, "empty", u.en[:60]))
            continue
        out.append(Unit(len(out) + 1, u.start, u.end, zh, u.en.strip(), u.source))
    return out, dropped


def apply_cjk_space(s: str, mode: str) -> str:
    if mode == "keep":
        return s
    if mode == "delete":
        return re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", s)
    if mode == "comma":
        return re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "，", s)
    return s


# --------------------------------------------------------------------------
# 1b. 角色表（讲述人姓名 -> 中文译名）
# --------------------------------------------------------------------------

ROSTER_FILENAME = "character_roster.json"

# 剧本里常见的书写差异：句点、多余空格、全角括号
RE_SPEAKER_CLEAN = re.compile(r"\s*[\(（][^)）]*[\)）]\s*$")
RE_SPEAKER_NUM = re.compile(r"^(.*?)[\s_#]*([0-9]+)$")
RE_SPEAKER_JOIN = re.compile(r"\s+and\s+|\s*&\s*|\s*\+\s*", re.I)


def default_roster_path(base_dir: str = "") -> str:
    """角色表位置：程序目录；找不到就往上找一级，再找当前目录。

    这样把脚本（或 exe）拷进单集文件夹里单独跑，也还能用到上一级的角色表。
    打包成 exe 后这里指向 exe 所在目录，所以角色表始终是外置、可改的。
    """
    base = base_dir or app_dir()
    p = os.path.join(base, ROSTER_FILENAME)
    if os.path.isfile(p):
        return p
    for folder in (os.path.dirname(base), os.getcwd()):
        q = os.path.join(folder, ROSTER_FILENAME)
        if os.path.isfile(q):
            return q
    return p


def norm_name(s: str) -> str:
    """角色名比对键：去括号注释、去句点、压空格、统一引号、小写。"""
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = RE_SPEAKER_CLEAN.sub("", s)
    s = s.replace(".", " ")
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


class Roster:
    """常驻角色表 + 本集新增角色。

    文件结构见 character_roster.json：resident 是维基「角色列表」里的正式
    条目，extra 是用到新角色时随手补的，两者都会参与查表；extra 优先，
    这样某一集对某个角色的特殊译法可以覆盖常驻译名。
    """

    def __init__(self, resident: List[dict], extra: List[dict], path: str):
        self.resident = resident
        self.extra = extra
        self.path = path
        self._index: Optional[dict] = None

    # -- 读写 -------------------------------------------------------------
    @classmethod
    def load(cls, path: str = "") -> "Roster":
        path = path or default_roster_path()
        resident: List[dict] = []
        extra: List[dict] = []
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8-sig") as f:
                    data = json.load(f)
                resident = [e for e in data.get("resident", []) if e.get("en")]
                extra = [e for e in data.get("extra", []) if e.get("en")]
            except Exception:
                resident, extra = [], []
        return cls(resident, extra, path)

    def save(self) -> None:
        data = {
            "version": 1,
            "note": "常驻角色表。en=角色列表上的正式英文名，zh=中文译名，"
                    "alias=剧本里常见的简称/旧名/别名。extra 是本集或后续新增的角色。",
            "resident": self.resident,
            "extra": self.extra,
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")

    # -- 查表 -------------------------------------------------------------
    def index(self) -> dict:
        if self._index is None:
            idx: dict = {}
            for e in self.resident + self.extra:
                for key in [e.get("en", "")] + list(e.get("alias") or []):
                    k = norm_name(key)
                    if k:
                        idx[k] = e
            self._index = idx
        return self._index

    def lookup(self, name: str) -> Optional[dict]:
        return self.index().get(norm_name(name))

    def translate(self, name: str, mode: str = "zh") -> Tuple[str, bool]:
        """返回 (要写进剧本的讲述人, 是否查到了)。

        依次尝试：整名 -> 去掉 (voice) 之类注释 -> `Server 3` 这类编号 ->
        `Kyle and Cartman` 这类合称。
        """
        name = (name or "").strip()
        if not name:
            return name, False
        if mode == "keep":
            return name, True
        entry = self.lookup(name)
        if entry:
            return (entry.get("zh") or entry["en"]) if mode == "zh" else entry["en"], True

        m = RE_SPEAKER_NUM.match(name)
        if m and m.group(1).strip():
            base, num = m.group(1).strip(), m.group(2)
            e2 = self.lookup(base)
            if e2:
                zh = (e2.get("zh") or e2["en"]) if mode == "zh" else e2["en"]
                return (f"{zh}{num}" if mode == "zh" else f"{zh} {num}"), True

        parts = RE_SPEAKER_JOIN.split(name)
        if len(parts) > 1:
            done, ok = [], True
            for p in parts:
                if not p.strip():
                    continue
                t, hit = self.translate(p.strip(), mode)
                ok = ok and hit
                done.append(t)
            if ok:
                return ("和".join(done) if mode == "zh" else " and ".join(done)), True
        return name, False

    # -- 维护 -------------------------------------------------------------
    def add(self, en: str, zh: str, resident: bool = False) -> dict:
        en, zh = en.strip(), zh.strip()
        entry = {"en": en, "zh": zh, "alias": []}
        bucket = self.resident if resident else self.extra
        for i, e in enumerate(bucket):
            if norm_name(e.get("en", "")) == norm_name(en):
                bucket[i] = {**e, "zh": zh}
                self._index = None
                return bucket[i]
        for i, e in enumerate(self.extra):          # 同名条目升级成常驻
            if resident and norm_name(e.get("en", "")) == norm_name(en):
                self.extra.pop(i)
                break
        bucket.append(entry)
        self._index = None
        return entry


RE_DIALOG_HEAD = re.compile(r"(\{\{\s*ScriptDialog\s*\|)([^|}\n]*)")


def rewrite_speakers(text: str, mapping: dict) -> str:
    """把 {{ScriptDialog|讲述人| 里的讲述人整条替换掉（找不到就原样留着）。"""
    if not mapping:
        return text

    def sub(m: "re.Match") -> str:
        old = m.group(2).strip()
        new = mapping.get(old)
        return m.group(1) + new if new else m.group(0)

    return RE_DIALOG_HEAD.sub(sub, text)


def speaker_plan(dialogs: List["Dialog"], roster: Roster,
                 mode: str = "zh") -> Tuple[dict, List[dict]]:
    """给每条 Dialogue 算出新讲述人，顺带收集查不到的角色。

    返回 (名字 -> 新名, 未知角色列表)，未知角色的「名字」已经去掉重复。
    """
    mapping: dict = {}
    unknown: dict = {}
    for d in dialogs:
        old = d.speaker.strip()
        if not old:
            continue
        new, hit = roster.translate(old, mode)
        d.speaker_new = new if mode != "keep" else old
        d.speaker_hit = hit
        if mode != "keep" and hit and new != old:
            mapping[old] = new
        if not hit and not has_cjk(old):
            unknown.setdefault(norm_name(old), {"name": old, "count": 0})
            unknown[norm_name(old)]["count"] += 1
    return mapping, sorted(unknown.values(), key=lambda x: -x["count"])


# --------------------------------------------------------------------------
# 2. 维基剧本解析
# --------------------------------------------------------------------------

def find_dialogs(text: str) -> List[Dialog]:
    dialogs: List[Dialog] = []
    pos = 0
    while True:
        m = RE_DIALOG.search(text, pos)
        if not m:
            break
        i = m.end()
        # 讲述人：到下一个顶层 '|'
        j = i
        while j < len(text) and text[j] not in "|}\n":
            j += 1
        if j >= len(text) or text[j] != "|":
            pos = m.end()
            continue
        speaker = text[i:j].strip()
        body_start = j + 1

        # 正文：配对 }}，允许内部嵌套 {{ }}
        depth, k = 1, body_start
        while k < len(text):
            if text.startswith("{{", k):
                depth += 1
                k += 2
                continue
            if text.startswith("}}", k):
                depth -= 1
                if depth == 0:
                    break
                k += 2
                continue
            k += 1
        body_end = k
        body = text[body_start:body_end]
        line = text.count("\n", 0, m.start()) + 1
        dialogs.append(Dialog(len(dialogs) + 1, speaker, body, body_start, body_end,
                              line=line))
        pos = body_end + 2
    return dialogs


def tokenize_body(body: str) -> List[Tuple[str, str]]:
    """切成 [(kind, text)]，kind 为 'keep'（原样保留）或 'text'（可替换片段）。

    <poem> 里的换行是排版结构（一行一句歌词），必须保留，因此单独作为 keep；
    普通正文里的换行只是源码折行，混在 text 片段里一起参与匹配。
    """
    poem = bool(re.search(r"<poem\b", body, re.I))
    tokens: List[Tuple[str, str]] = []
    last = 0
    for m in RE_WIKI_TOKEN.finditer(body):
        if m.start() > last:
            tokens.extend(_split_text(body[last:m.start()], poem))
        tokens.append(("keep", m.group(0)))
        last = m.end()
    if last < len(body):
        tokens.extend(_split_text(body[last:], poem))
    return tokens


def _split_text(chunk: str, poem: bool) -> List[Tuple[str, str]]:
    if not poem or "\n" not in chunk:
        return [("text", chunk)]
    out: List[Tuple[str, str]] = []
    parts = chunk.split("\n")
    for i, p in enumerate(parts):
        if i:
            out.append(("keep", "\n"))
        if p:
            out.append(("text", p))
    return out


def make_pieces(body: str) -> List[Piece]:
    """把正文切成「一句一段」的片段。

    只把 <br> / HTML 标签当作硬边界；''斜体'' 和 [舞台提示] 留在片段内部，
    这样 "Bro, thank God ''guys'' don't..." 仍然是一整句，可以整句匹配。
    """
    pieces: List[Piece] = []
    buf: List[str] = []

    def flush() -> None:
        if not buf:
            return
        raw = "".join(buf)
        buf.clear()
        key = norm_key(raw)
        pieces.append(Piece(raw, key, len(key) >= 2))

    for kind, chunk in tokenize_body(body):
        if kind == "keep":
            flush()
            pieces.append(Piece(chunk, "", False))
            continue
        buf.append(chunk)
    flush()
    return pieces


# --------------------------------------------------------------------------
# 3. 逐句比对
# --------------------------------------------------------------------------

class Aligner:
    """两趟对齐。

    第一趟：用「整条 Dialogue 的英文键」做精确匹配，得到一批可信锚点
            （锚点之间互相独立，一条 Dialogue 只能占用锚点范围内的字幕）。
    第二趟：锚点之间的空隙里，逐片段做精确 → 相似度兜底。
            --strict 时退化为纯精确匹配。

    这样相似度兜底永远不会抢走后面锚点已经确定的字幕，
    也就不可能出现「讲述人对得上、台词却错位」的情况。
    """

    def __init__(self, units: List[Unit], opt: Options):
        self.units = units
        self.opt = opt
        self.keys = [u.key for u in units]

    def span_key(self, s: int, n: int) -> str:
        return "".join(self.keys[s:s + n])

    def find_span(self, lo: int, hi: int, key: str,
                  max_n: Optional[int] = None, fuzzy: bool = False
                  ) -> Optional[Tuple[int, int, str, float]]:
        """在 [lo, hi) 内为一句话找 1..N 条连续字幕。"""
        if not key or lo >= hi:
            return None
        max_n = max_n or self.opt.max_merge

        # 1) 原位精确
        for n in range(1, max_n + 1):
            if lo + n > hi:
                break
            k = self.span_key(lo, n)
            if k == key:
                return lo, n, "exact", 1.0
            if len(k) > len(key) + 20:
                break

        # 2) 跳过前几条后精确（字幕里多出来的插话 / 旁白 / 歌词）
        for s in range(lo + 1, min(hi, lo + self.opt.window + 1)):
            for n in range(1, max_n + 1):
                if s + n > hi:
                    break
                k = self.span_key(s, n)
                if k == key:
                    return s, n, "exact-skip", 1.0
                if len(k) > len(key) + 20:
                    break

        if not fuzzy or self.opt.strict or len(key) < self.opt.min_fuzzy_len:
            return None

        # 3) 相似度兜底（对「跳过前面几条」轻微扣分，避免贪吃后面的话）
        best: Optional[Tuple[int, int, str, float]] = None
        best_score = -1.0
        for s in range(lo, min(hi, lo + self.opt.window + 1)):
            for n in range(1, max_n + 1):
                if s + n > hi:
                    break
                k = self.span_key(s, n)
                if not k:
                    break
                if len(k) > len(key) * 2 + 30:
                    break
                r = difflib.SequenceMatcher(None, key, k, autojunk=False).ratio()
                score = r - 0.015 * (s - lo)
                if score > best_score:
                    best_score = score
                    best = (s, n, "fuzzy", r)
                if r > 0.999:
                    break
        if best and best[3] >= self.opt.threshold:
            return best
        return None


@dataclass
class Hit:
    """一个片段（或片段里的一句话）的对齐结果。"""
    s: int = -1                 # 起始字幕下标，-1 表示没对上
    n: int = 0
    how: str = "unmatched"
    ratio: float = 0.0
    raw: str = ""               # 对应的维基原文，用于取句末标点
    zh: str = ""                # 直接给定的译文（共用一条字幕时，只取其中一小句）


@dataclass
class Sentence:
    text: str
    sep: str = ""               # 句后原有空白（未命中的英文句子保留时用）


# 常见的「不是句末」缩写
ABBREV = {
    "mr", "mrs", "ms", "dr", "st", "jr", "sr", "vs", "etc", "eg", "ie", "no",
    "prof", "gen", "rev", "sen", "rep", "mt", "ft", "capt", "lt", "col", "sgt",
    "inc", "ltd", "co", "univ", "dept", "approx", "gov", "pres", "supt", "messrs",
    "am", "pm", "cf", "al", "fig", "vol", "ch", "pp", "ed",
}
RE_SENT_BREAK = re.compile(r"""[.!?]+["'”’)\]]*\s+""")


def split_sentences(raw: str) -> List[Sentence]:
    """把一段英文按句末标点切句（跳过 Mr. / U.S. / 省略号之类）。"""
    out: List[Sentence] = []
    last = 0
    for m in RE_SENT_BREAK.finditer(raw):
        head = raw[last:m.start() + len(m.group(0))]
        nxt = raw[m.end():m.end() + 1]
        if not nxt or nxt.islower():
            continue
        punct = m.group(0)
        if punct.count(".") > 1:          # 省略号 ... 不算句末
            continue
        w = re.search(r"([A-Za-z][A-Za-z.]*)$", raw[last:m.start()])
        if w:
            word = w.group(1).rstrip(".").lower()
            if word in ABBREV or len(word) == 1:
                continue
        out.append(Sentence(raw[last:m.start() + len(punct.rstrip())].strip(),
                            raw[m.start() + len(punct.rstrip()):m.end()]))
        last = m.end()
    tail = raw[last:].strip()
    if tail:
        out.append(Sentence(tail, ""))
    return out or [Sentence(raw, "")]


def plan_piece(pc: Piece, al: Aligner, lo: int, hi: int, fuzzy: bool,
               prev_key: str, last_zh: str
               ) -> Tuple[List[Tuple[Sentence, Hit]], int, str]:
    """为一个片段挑字幕。

    优先级：整段精确 -> 逐句精确 -> 逐句兜底 -> 整段兜底。
    逐句是用户要求的「逐句比对」；只有在整段被字幕并成一条、
    或整句都找不到时才会退到整段兜底。
    """
    if not pc.matchable:
        return [], lo, last_zh

    whole = al.find_span(lo, hi, pc.key, fuzzy=False)
    if whole:
        s, n, how, ratio = whole
        return [(Sentence(pc.raw, ""), Hit(s, n, how, ratio, pc.raw))], s + n, \
            join_zh(al.units[s:s + n], pc.raw)

    sents = split_sentences(pc.raw)
    if len(sents) > 1:
        plan, cur, last = _plan_sentences(sents, al, lo, hi, fuzzy)
        got = sum(1 for _, h in plan if h.s >= 0)
        if got and (got == len(plan) or not fuzzy):
            return plan, cur, last
        if got:                     # 部分命中也好过整段瞎猜
            return plan, cur, last
    elif sents:
        # 整句在字幕里被并进了相邻的一句（"What's cuy? It's guinea pig on a stick."）：
        # 只取属于自己的那一小段，指针留在原处，让紧接着的台词继续用后半段
        sp = shared_part(al, lo, pc.key, 0, strict=True)
        if sp:
            j, parts = sp
            zh = shared_zh(sents[0], parts[j])
            cur = lo + 1 if j >= len(parts) - 1 else lo
            return [(Sentence(pc.raw, ""), Hit(lo, 1, "shared", 1.0, pc.raw, zh))], cur, zh

    if fuzzy:
        hit = al.find_span(lo, hi, pc.key, fuzzy=True)
        if hit:
            s, n, how, ratio = hit
            return [(Sentence(pc.raw, ""), Hit(s, n, how, ratio, pc.raw))], s + n, \
                join_zh(al.units[s:s + n], pc.raw)
    if prev_key and pc.key == prev_key and last_zh:
        return [(Sentence(pc.raw, ""), Hit(-1, 0, "repeat", 1.0, pc.raw))], lo, last_zh
    return [(Sentence(pc.raw, ""), Hit())], lo, last_zh


def _split_keep(zh: str, delims: str) -> List[str]:
    pat = "[" + re.escape(delims) + "]"
    segs = re.split("(?<=%s)" % pat, zh)
    return [s.strip() for s in segs if s.strip()]


def split_zh_punct(zh: str, k: int) -> Optional[List[str]]:
    """按中文标点把译文切成 k 段；切不出正好 k 段就放弃。

    先只认句末标点；段数对不上再放宽到逗号/分号——字幕常把
    "What do you think? You like that?" 译成 "你觉得怎么样，喜欢吗？"，
    中间只有逗号，不放宽就永远拆不出两句。
    """
    if k <= 1:
        return _split_keep(zh, "。！？!?") or None
    for delims in ("。！？!?", "。！？!?，,；;"):
        segs = _split_keep(zh, delims)
        if len(segs) == k:
            return segs
    return None


def shared_part(al: Aligner, u_idx: int, key: str, from_idx: int = 0,
                strict: bool = False) -> Optional[Tuple[int, List[str]]]:
    """字幕把两句话并成了一条时，按中文标点把译文切开分给各句。

    例：字幕 `You got that?  $5 billion`／`听到了没？还要你们赔50亿`
    可以拆给维基的 `You got that?` 和 `5 billion dollars.` 两句。
    第一句靠文本比对认领这条字幕，后面几句按顺序取下一段。

    strict=True 只认句末标点（不拿逗号凑数）。单句台词借用相邻一条字幕的
    一小段时必须用严格模式：`对的，一个伟大的人` 这种只有一个逗号的译文，
    按逗号硬切出来的前半段往往并不对应第一句。
    """
    if u_idx >= len(al.units):
        return None
    u = al.units[u_idx]
    sents = split_sentences(u.en)
    if len(sents) < 2:
        return None
    parts = split_zh_punct(u.zh, len(sents)) if not strict else \
        (_split_keep(u.zh, "。！？!?") or None)
    if parts and len(parts) != len(sents):
        parts = None
    if not parts:
        return None
    if from_idx > 0:                       # 已经在共用这条字幕，按顺序取下一段
        return (from_idx, parts) if from_idx < len(parts) else None
    for j, s in enumerate(sents):
        k2 = norm_key(s.text)
        if not k2:
            continue
        if k2 == key or key.startswith(k2) or k2.startswith(key) or \
                difflib.SequenceMatcher(None, key, k2, autojunk=False).ratio() >= 0.6:
            return j, parts
    return None


def shared_zh(sent: Sentence, part: str) -> str:
    """共用字幕时取到的一小段译文，按原句末尾补上标点。"""
    part = part.strip()
    if part and part[-1] not in CJK_TAIL:
        part += en_end_punct(sent.text)
    return part


def _plan_sentences(sents: List[Sentence], al: Aligner, lo: int, hi: int,
                    fuzzy: bool) -> Tuple[List[Tuple[Sentence, Hit]], int, str]:
    plan: List[Tuple[Sentence, Hit]] = []
    cur, last = lo, ""
    used_parts: dict = {}
    for sent in sents:
        key = norm_key(sent.text)
        hit = None
        if key:
            if cur < hi and used_parts.get(cur, 0) > 0:
                # 正在共用一条字幕：只能取它的下一小句，不能重新匹配
                sp = shared_part(al, cur, key, used_parts[cur])
                if sp:
                    j, parts = sp
                    hit = Hit(cur, 1, "shared", 1.0, sent.text, shared_zh(sent, parts[j]))
                    used_parts[cur] = j + 1
                    if j == len(parts) - 1:
                        cur += 1
            else:
                h = al.find_span(cur, hi, key, fuzzy=False)
                if h:
                    s, n, how, ratio = h
                    hit = Hit(s, n, how, ratio, sent.text)
                    cur = s + n
                else:
                    sp = shared_part(al, cur, key, 0)
                    if sp:
                        j, parts = sp
                        hit = Hit(cur, 1, "shared", 1.0, sent.text, shared_zh(sent, parts[j]))
                        used_parts[cur] = j + 1
                        if j == len(parts) - 1:
                            cur += 1
                    elif fuzzy:
                        h = al.find_span(cur, hi, key, fuzzy=True)
                        if h:
                            s, n, how, ratio = h
                            hit = Hit(s, n, how, ratio, sent.text)
                            cur = s + n
        if hit:
            plan.append((sent, hit))
            last = hit.zh or join_zh(al.units[hit.s:hit.s + hit.n], hit.raw)
        elif not key:
            # 只有标记（''[beat]'' 之类）没有实词，原样保留，不算未命中
            plan.append((sent, Hit(-1, 0, "literal", 0.0, sent.text)))
        else:
            plan.append((sent, Hit()))
    return plan, cur, last


def assign_pieces(pieces: List[Piece], al: Aligner, lo: int, hi: int,
                  last_zh: str = "", fuzzy: bool = True
                  ) -> Tuple[List[List[Tuple[Sentence, Hit]]], int, str]:
    """在一个字幕区间内，按顺序给每个可替换片段分配字幕。

    返回 (分配结果, 指针末尾, 最后一条译文)。
    """
    res: List[List[Tuple[Sentence, Hit]]] = []
    cur = lo
    prev_key = ""
    for pc in pieces:
        plan, cur, last_zh = plan_piece(pc, al, cur, hi, fuzzy, prev_key, last_zh)
        res.append(plan)
        if pc.key:
            prev_key = pc.key
    return res, cur, last_zh


def render_body(pieces: List[Piece],
                res: List[List[Tuple[Sentence, Hit]]],
                dialog: Dialog, al: Aligner) -> str:
    out: List[str] = []
    statuses: List[str] = []
    ratios: List[float] = []
    touched: List[Unit] = []
    last_zh = ""

    for pc, plan in zip(pieces, res):
        if not pc.matchable:
            out.append(pc.raw)
            continue
        if not plan:
            out.append(pc.raw)
            continue
        buf: List[str] = []
        for sent, hit in plan:
            if hit.how == "literal":
                buf.append(sent.text + sent.sep)
                continue
            if hit.how == "repeat":
                if last_zh:
                    buf.append(last_zh)
                    statuses.append("repeat")
                    ratios.append(1.0)
                else:
                    buf.append(sent.text + sent.sep)
                    statuses.append("unmatched")
                    ratios.append(0.0)
                continue
            if hit.s < 0:
                buf.append(sent.text + sent.sep)
                statuses.append("unmatched")
                ratios.append(0.0)
                continue
            got = al.units[hit.s:hit.s + hit.n]
            zh = hit.zh or join_zh(got, hit.raw)
            if not zh:
                buf.append(sent.text + sent.sep)
                statuses.append("unmatched")
                ratios.append(0.0)
                continue
            zh = reinsert_marks(zh, hit.raw)
            buf.append(zh)
            statuses.append(hit.how)
            ratios.append(hit.ratio)
            touched.extend(got)
            last_zh = zh
        out.append("".join(buf))

    dialog.new_body = _join_tokens(pieces, out)
    dialog.matched_units = touched
    dialog.sub_en = " ".join(u.en for u in touched)
    dialog.ratio = min(ratios) if ratios else 0.0
    _set_status(dialog, statuses)
    return dialog.new_body


def _join_tokens(pieces: List[Piece], out: List[str]) -> str:
    """拼回正文，并给舞台提示补空格、压缩多余空白。"""
    text = "".join(out)
    # 中文与 [舞台提示] 相邻时补一个空格（中文里不加空格会黏成一坨）
    text = re.sub(r"(?<=[\u3400-\u4dbf\u4e00-\u9fff，。！？；：、）】」』”’])(?=(?:'')?\[)", " ", text)
    text = re.sub(r"(?<=\])(?=[\u3400-\u4dbf\u4e00-\u9fff])", " ", text)
    text = re.sub(r"(?<='')(?=[\u3400-\u4dbf\u4e00-\u9fff])", " ", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip() if text.strip() else text


def _set_status(dialog: Dialog, statuses: List[str]) -> None:
    real = [s for s in statuses if s != "empty"]
    if not real:
        dialog.status = "literal"
        return
    n_unmatched = real.count("unmatched")
    if n_unmatched == 0 and all(s in ("exact", "shared") for s in real):
        dialog.status = "exact"
    elif n_unmatched:
        dialog.status = "partial" if n_unmatched < len(real) else "unmatched"
    elif any(s == "fuzzy" for s in real):
        dialog.status = "fuzzy"
    elif any(s == "exact-skip" for s in real):
        dialog.status = "exact-skip"
    else:
        dialog.status = "repeat"
    if dialog.status == "fuzzy":
        dialog.note = f"相似度 {dialog.ratio:.2f}"


# --------------------------------------------------------------------------
# 中文拼接
# --------------------------------------------------------------------------

CJK_TAIL = "。！？…，；：、”’\"')）】」』?!.,;:—"
_PUNCT_FROM_EN = [
    (re.compile(r"[?？][\"'”’)\]]*\s*$"), "？"),
    (re.compile(r"[!！][\"'”’)\]]*\s*$"), "！"),
    (re.compile(r"(?:\.\.\.|…)[\"'”’)\]]*\s*$"), "……"),
    (re.compile(r"(?:--|—)[\"'”’)\]]*\s*$"), "——"),
    (re.compile(r"[.。][\"'”’)\]]*\s*$"), "。"),
]


def en_end_punct(en: str) -> str:
    """英文句末标点 -> 对应的中文标点（用来补回字幕省略掉的断句）。"""
    for rx, p in _PUNCT_FROM_EN:
        if rx.search(en.strip()):
            return p
    return ""


def normalize_zh(s: str) -> str:
    """把字幕中文里的半角标点改成全角（只改紧跟在汉字后面的，不碰数字/英文）。"""
    s = re.sub(r"\s+", " ", s.strip())
    s = re.sub(r"(?<=[\u3400-\u4dbf\u4e00-\u9fff])[.…]{2,}", "……", s)
    s = re.sub(r"(?<=[\u3400-\u4dbf\u4e00-\u9fff])\.(?!\d)", "。", s)
    s = re.sub(r"(?<=[\u3400-\u4dbf\u4e00-\u9fff])\?", "？", s)
    s = re.sub(r"(?<=[\u3400-\u4dbf\u4e00-\u9fff])!", "！", s)
    s = re.sub(r"(?<=[\u3400-\u4dbf\u4e00-\u9fff]),", "，", s)
    return s


def key_positions(raw: str) -> List[int]:
    """norm_key(raw) 中每个字符来自 raw 的哪个下标（用于把「字幕分句点」
    映射回维基原文，从而知道那里原文到底有没有句号）。

    必须与 norm_key 完全同构：整段 [舞台提示] 都要跳过，不能只跳过方括号本身，
    否则正文里一旦带 [xxx]，位置映射就会整体偏移。
    """
    idx: List[int] = []
    i, n = 0, len(raw)
    while i < n:
        if raw[i] == "[":
            j = raw.find("]", i)
            if j != -1:
                i = j + 1
                continue
        k = norm_key(raw[i])
        if k:
            idx.extend([i] * len(k))
        i += 1
    return idx


def join_zh(units: Sequence[Unit], anchor_raw: str = "") -> str:
    """把 1..N 条字幕的中文拼成一句。

    字幕的英文经常省略句末句号，光看字幕会把几句话黏成一坨；
    所以句子里每个「字幕分句点」都回到维基原文去查：那里原文有没有
    . ! ? …，有就补上对应的中文标点，没有就照原样连着。
    """
    if not units:
        return ""
    cum: List[int] = []
    total = 0
    for u in units:
        total += len(u.key)
        cum.append(total)
    kmap = key_positions(anchor_raw) if anchor_raw else []

    out = ""
    prev: Optional[Unit] = None
    for i, u in enumerate(units):
        zh = normalize_zh(u.zh)
        if not zh:
            continue
        if out and out[-1] not in CJK_TAIL:
            p = en_end_punct(prev.en) if prev is not None else ""
            if not p and kmap and i > 0:
                b = cum[i - 1]
                if 0 < b <= len(kmap):
                    lo = kmap[b - 1] + 1
                    hi = kmap[b] if b < len(kmap) else len(anchor_raw)
                    p = en_end_punct(anchor_raw[lo:hi])
            if p:
                out += p
        # 上一句已经以省略号收尾时，下一句开头的省略号是折行残留，去掉
        if out.endswith("……") and zh[:1] in (".", "…"):
            zh = re.sub(r"^[.…]+\s*", "", zh)
            if not zh:
                prev = u
                continue
        out += zh
        prev = u

    # 整句收尾：沿用维基原文的句末标点（先把尾部的 '' 与 [舞台提示] 去掉再判断）
    if out and out[-1] not in CJK_TAIL and anchor_raw:
        out += en_end_punct(_strip_tail_marks(anchor_raw))
    return out


def _strip_tail_marks(s: str) -> str:
    return re.sub(r"(?:\s*(?:''|\[[^\]\n]*\]))+\s*$", "", s)


# --- 把 [舞台提示] / ''斜体'' 按原位置放回译文 ---------------------------------

PUNCT_BOUNDARY = "，。！？；：、,.!?;:）】」』"


def _snap_pos(s: str, pos: int, window_ratio: float = 0.2) -> int:
    """把插入点挪到附近的中文标点之后，避免把词切开。"""
    pos = max(0, min(len(s), pos))
    if pos == 0 or pos >= len(s):
        return pos
    w = max(2, int(len(s) * window_ratio))
    best: Optional[Tuple[int, int]] = None
    for i in range(max(0, pos - w), min(len(s), pos + w) + 1):
        if i > 0 and s[i - 1] in PUNCT_BOUNDARY:
            d = abs(i - pos)
            if best is None or d < best[0]:
                best = (d, i)
    if best:
        return best[1]
    # 附近没有标点：至少不要切在英文单词/数字中间
    while 0 < pos < len(s) and s[pos - 1].isascii() and s[pos - 1].isalnum():
        pos += 1
    return pos


def reinsert_marks(zh: str, anchor_raw: str) -> str:
    """译文替换掉整句后，把原句里的 [舞台提示] 按相对位置放回去。

    位置按「标记前已消费的比对字符数 / 全句比对字符数」估算，再就近吸附到
    中文标点上，因此 "Kyle? Kyle! [runs to Kyle] Dude..." 里那条提示会落在
    「凯尔！凯尔！」之后，而不是句首或句尾。
    """
    if not zh or not anchor_raw or "[" not in anchor_raw:
        return zh
    marks = list(RE_INLINE_MARK.finditer(anchor_raw))
    if not marks:
        return zh
    total = len(norm_key(anchor_raw)) or 1
    base = len(zh)
    by_pos: dict = {}
    for m in marks:
        before = len(norm_key(anchor_raw[:m.start()]))
        pos = _snap_pos(zh, int(round(before / total * base)))
        by_pos.setdefault(pos, []).append(m.group(0))

    out = zh
    for pos in sorted(by_pos, reverse=True):
        block = "".join(by_pos[pos])
        if pos > 0 and _is_cjk_side(out[pos - 1]):
            block = " " + block
        if pos < len(out) and _is_cjk_side(out[pos]) and not block.endswith(" "):
            block = block + " "
        out = out[:pos] + block + out[pos:]
    return out


def _is_cjk_side(ch: str) -> bool:
    """汉字或中文标点——舞台提示与它们相邻时补空格才好看。"""
    return bool(ch) and (has_cjk(ch) or ch in "，。！？；：、）】」』”’")


# --------------------------------------------------------------------------
# 4. 主流程
# --------------------------------------------------------------------------

def scan_template(text: str, start: int) -> int:
    """从 text[start] 处的 {{ 开始，返回配对 }} 之后的偏移。"""
    depth, k = 0, start
    while k < len(text):
        if text.startswith("{{", k):
            depth += 1
            k += 2
        elif text.startswith("}}", k):
            depth -= 1
            k += 2
            if depth == 0:
                return k
        else:
            k += 1
    return len(text)


def split_en_rows(text: str, tpl: str = "ScriptDialogEN") -> Tuple[str, List[Optional[str]]]:
    """把紧跟每条 Dialogue 的 {{ScriptDialogEN|...}} 拆出来。

    返回 (去掉原文行的文本, 与 Dialogue 顺序对应的原文列表)。
    这样脚本可以反复运行：第二次进来时原文行会被回收再利用，
    既能重新对齐，也不会把原文丢掉或叠加。
    """
    out: List[str] = []
    ens: List[Optional[str]] = []
    i = 0
    en_head = re.compile(r"[ \t]*\r?\n[ \t]*(\{\{\s*" + re.escape(tpl) + r"\s*\|)", re.I)
    while True:
        m = RE_DIALOG.search(text, i)
        if not m:
            out.append(text[i:])
            break
        end = scan_template(text, m.start())
        out.append(text[i:end])
        i = end
        m2 = en_head.match(text, i)
        if m2:
            tpl_start = m2.start(1)
            end2 = scan_template(text, tpl_start)
            bar = text.find("|", tpl_start)
            body = text[bar + 1:end2 - 2].strip() if bar >= 0 else ""
            ens.append(re.sub(r"^\s*1\s*=\s*", "", body))
            i = end2
        else:
            ens.append(None)
    return "".join(out), ens


def should_emit_en(d: Dialog) -> bool:
    """只有真正换成了中文的条目才需要附原文行。

    未命中的条目正文本来就是英文，再挂一条原文只是重复。
    """
    return d.status not in ("literal", "unmatched") and bool((d.new_body or "").strip())


def en_line(d: Dialog, tpl: str = "ScriptDialogEN") -> str:
    """{{ScriptDialogEN|原文}} —— 放在对应译文行下方的一条表格行。

    竖线会被当成表格/参数分隔符，用 &#124; 转义；含 = 或换行时用 1= 显式命名。
    """
    text = (d.en_src or d.body).strip()
    if "|" in text:
        text = text.replace("|", "&#124;")
    if "=" in text or "\n" in text:
        return "{{%s|1=%s}}" % (tpl, text)
    return "{{%s|%s}}" % (tpl, text)


def strip_en_rows(text: str, tpl: str = "ScriptDialogEN") -> str:
    """删掉已有的 {{ScriptDialogEN|...}} 行，保证脚本可以反复运行而不叠加。"""
    pat = re.compile(r"^\{\{\s*" + re.escape(tpl) + r"\s*\|.*?\}\}[ \t]*(?:\r?\n)?",
                     re.M | re.S)
    return pat.sub("", text)


def load_units(path: str, opt: Options) -> Tuple[List[Unit], List[Dropped], int]:
    """按扩展名挑解析器：.ass -> 字幕；其它（.txt/.chs/.md）-> 双语纯文本。"""
    text, _ = read_text(path)
    if path.lower().endswith((".ass", ".ssa")):
        raw_units, dropped, play_res_y = parse_ass(text)
    else:
        raw_units, dropped = parse_bilingual(text)
        play_res_y = 0
    units, dropped2 = clean_units(raw_units, opt)
    dropped.extend(dropped2)
    return units, dropped, play_res_y


def process(ass_path: str, wiki_path: str, opt: Options):
    units, dropped, play_res_y = load_units(ass_path, opt)
    return process_units(units, dropped, wiki_path, opt,
                         os.path.basename(ass_path), play_res_y)


def process_units(units: List[Unit], dropped: List[Dropped], wiki_path: str,
                  opt: Options, source_label: str, play_res_y: int = 0,
                  roster: Optional[Roster] = None):
    wiki_text, wiki_bom = read_text(wiki_path)
    wiki_text, ens = split_en_rows(wiki_text, opt.en_template)   # 回收已有原文行
    wiki_text = strip_en_rows(wiki_text, opt.en_template)        # 清掉不挨着台词的残留
    dialogs = find_dialogs(wiki_text)
    for d, e in zip(dialogs, ens):
        d.en_src = e or ""

    al = Aligner(units, opt)
    pieces_map = [make_pieces(d.en_src or d.body) for d in dialogs]
    # 每条 Dialogue 的「整条键」：所有可替换片段的键直接拼接（标记不参与）
    total_keys = ["".join(p.key for p in ps if p.matchable) for ps in pieces_map]

    # ---- 第一趟：整条精确匹配，拿锚点 ----
    anchors: List[Optional[Tuple[int, int, str, float]]] = [None] * len(dialogs)
    ptr = 0
    for i, tk in enumerate(total_keys):
        if not tk:
            continue
        hit = al.find_span(ptr, len(units), tk,
                           max_n=max(opt.max_merge, 24), fuzzy=False)
        if hit:
            anchors[i] = hit
            ptr = hit[0] + hit[1]

    # ---- 第二趟：锚点内部分片；空隙内做兜底 ----
    results: List[Optional[List[Optional[Tuple[int, int, str, float]]]]] = \
        [None] * len(dialogs)

    for i, d in enumerate(dialogs):
        if anchors[i]:
            s, n = anchors[i][0], anchors[i][1]
            res, _, _ = assign_pieces(pieces_map[i], al, s, s + n, "", fuzzy=False)
            results[i] = res
            d.win = (s, s + n)

    i = 0
    while i < len(dialogs):
        if anchors[i]:
            i += 1
            continue
        j = i
        while j < len(dialogs) and not anchors[j]:
            j += 1
        lo = anchors[i - 1][0] + anchors[i - 1][1] if i > 0 else 0
        hi = anchors[j][0] if j < len(dialogs) else len(units)
        cur, last_zh = lo, ""
        for k in range(i, j):
            dialogs[k].win = (cur, hi)
            res, cur, last_zh = assign_pieces(pieces_map[k], al, cur, hi,
                                              last_zh, fuzzy=True)
            results[k] = res
        i = j

    for d, ps, res in zip(dialogs, pieces_map, results):
        render_body(ps, res or [], d, al)

    used = {u.idx for d in dialogs for u in d.matched_units}

    # 拼接输出
    chunks: List[str] = []
    cursor = 0
    n_en = 0
    for d in dialogs:
        chunks.append(wiki_text[cursor:d.start])
        chunks.append(d.new_body if d.new_body is not None else d.body)
        cursor = d.end
        if opt.emit_en and should_emit_en(d):
            # d.end 指向收尾的 "}}"，原文行要插在这对括号之后
            at = cursor + (2 if wiki_text.startswith("}}", cursor) else 0)
            tail = wiki_text[at:at + 2]
            sep = "" if tail.startswith("\n") or tail.startswith("\r\n") else "\n"
            chunks.append(wiki_text[cursor:at])
            chunks.append("\n" + en_line(d, opt.en_template) + sep)
            cursor = at
            n_en += 1
    chunks.append(wiki_text[cursor:])
    new_text = "".join(chunks)

    # 讲述人换成中文名（或正式英文名）；查不到的原样保留并记进报告
    roster = roster or Roster.load(opt.roster_path)
    for en, zh in (opt.extra_chars or {}).items():
        roster.add(en, zh, resident=False)
    mapping, unknown = speaker_plan(dialogs, roster, opt.speaker_mode)
    if mapping:
        new_text = rewrite_speakers(new_text, mapping)

    return dict(
        units=units, dropped=dropped, dialogs=dialogs,
        output=new_text, bom=wiki_bom, play_res_y=play_res_y, n_en=n_en,
        unused=[u for u in units if u.idx not in used],
        source=source_label, wiki=os.path.basename(wiki_path),
        speaker_mapping=mapping, unknown_speakers=unknown,
        roster=roster, speaker_mode=opt.speaker_mode,
    )


def summarize(res, opt: Options) -> str:
    dialogs, units = res["dialogs"], res["units"]
    from collections import Counter
    c = Counter(d.status for d in dialogs)
    lines = []
    lines.append(f"译文句对：{len(units)} 条（清洗后）")
    lines.append(f"维基 Dialogue：{len(dialogs)} 条")
    lines.append("对齐结果：" + "，".join(f"{k}={v}" for k, v in
                                     sorted(c.items(), key=lambda x: -x[1])))
    lines.append(f"未被用到的译文：{len(res['unused'])} 条")
    if res.get("n_en"):
        lines.append(f"附原文行 {{ScriptDialogEN}}：{res['n_en']} 条")
    if res.get("speaker_mapping"):
        lines.append(f"讲述人换名：{len(res['speaker_mapping'])} 种")
    if res.get("unknown_speakers"):
        names = "、".join(x["name"] for x in res["unknown_speakers"][:8])
        more = " 等" if len(res["unknown_speakers"]) > 8 else ""
        lines.append(f"角色表里没有：{names}{more}")
    return "\n".join(lines)


def make_report(res, opt: Options, ass_path: str = "", wiki_path: str = "") -> str:
    dialogs, units = res["dialogs"], res["units"]
    from collections import Counter
    c = Counter(d.status for d in dialogs)

    source = res.get("source") or os.path.basename(ass_path or "")
    wiki = res.get("wiki") or os.path.basename(wiki_path or "")

    L = []
    L.append("# 译文 → 维基 剧本替换报告\n")
    L.append(f"- 译文来源：`{source}`")
    L.append(f"- 剧本文件：`{wiki}`")
    L.append(f"- 参数译文句对：**{len(units)}**")
    L.append(f"- 维基 Dialogue 项：**{len(dialogs)}**")
    if res.get("n_en"):
        L.append(f"- 附原文行 `{{{{ScriptDialogEN}}}}`：**{res['n_en']}**")
    L.append("")
    L.append("## 总览\n")
    L.append("| 状态 | 数量 | 含义 |")
    L.append("|---|---|---|")
    meanings = {
        "exact": "逐句精确命中",
        "exact-skip": "跳过了多余句子后命中",
        "fuzzy": "相似度兜底命中（建议复核）",
        "repeat": "与上一句重复，复用译文",
        "partial": "部分片段未命中，保留英文",
        "unmatched": "整条未命中，保留英文",
        "literal": "无可替换文本",
    }
    for k in ("exact", "exact-skip", "repeat", "fuzzy", "partial", "unmatched", "literal"):
        if c.get(k):
            L.append(f"| {k} | {c[k]} | {meanings.get(k,'')} |")
    L.append("")

    unknown = res.get("unknown_speakers") or []
    mapping = res.get("speaker_mapping") or {}
    if unknown:
        L.append("## 角色表里没有的讲述人\n")
        L.append("这些名字会**原样保留**在剧本里。把 `英文=译名` 填进 "
                 "`character_roster.json` 的 `extra`，或在图形界面「角色表」页里加一行，"
                 "下次就会自动替换。\n")
        L.append("| 讲述人 | 出现次数 |")
        L.append("|---|---|")
        for u in unknown:
            L.append(f"| {u['name']} | {u['count']} |")
        L.append("")
    if mapping:
        L.append("## 讲述人替换表\n")
        L.append("| 剧本里的原名 | 输出 |")
        L.append("|---|---|")
        for k, v in sorted(mapping.items(), key=lambda x: x[0].lower()):
            L.append(f"| {k} | {v} |")
        L.append("")

    roster = res.get("roster")
    if roster is not None:
        known = {e.get("en") for e in roster.resident if not e.get("role")}
        cast: List[str] = []
        for d in dialogs:
            e = roster.lookup(d.speaker)
            if e and e.get("en") in known and e["en"] not in cast:
                cast.append(e["en"])
        if cast:
            L.append("## 出场角色（可直接贴到 `==出场角色==`）\n")
            L.append("```")
            for name in cast:
                L.append(f"*[[{name}]]")
            L.append("```")
            L.append("> 只列出角色表里的正式角色；带编号的路人甲（`Server 1`）"
                     "和本集临时补的角色（`extra`）不在其中，需要按需手工补。\n")

    review = [d for d in dialogs if d.status in ("fuzzy", "partial", "unmatched")]
    if review:
        L.append("## 需要人工复核\n")
        L.append("`字幕英文` 是该 Dialogue 实际对齐到的字幕原文，与 `维基英文` 不一致"
                 "通常只是字幕漏词/改词（译文可用）；`未用到` 表示附近还有没被"
                 "任何台词认领的字幕，可能是被字幕并进了相邻一句。\n")
        for d in review:
            L.append(f"### L{d.line} · {d.speaker} · {d.status}"
                     + (f" · {d.note}" if d.note else ""))
            L.append("```")
            L.append("维基英文：" + d.body.replace("\n", " ⏎ ")[:400])
            if d.sub_en:
                L.append("字幕英文：" + d.sub_en[:400])
            L.append("新 译 文：" + (d.new_body or "").replace("\n", " ⏎ ")[:400])
            if d.matched_units:
                ids = [u.idx - 1 for u in d.matched_units]
                near = [u for u in res["unused"]
                        if min(ids) - 3 <= u.idx - 1 <= max(ids) + 3
                        and d.win[0] <= u.idx - 1 < d.win[1]]
            else:
                near = []
            for u in near[:3]:
                L.append(f"未用到　：{u.start} {u.en[:90]} ／ {u.zh[:60]}")
            L.append("```")
        L.append("")

    L.append("## 全部替换明细\n")
    L.append("| 行 | 讲述人（原） | 讲述人（输出） | 状态 | 位置 | 相似度 | 译文预览 |")
    L.append("|---|---|---|---|---|---|---|")
    for d in dialogs:
        t = d.matched_units[0].start if d.matched_units else ""
        prev = (d.new_body or "").replace("\n", " ").replace("|", "\\|")[:60]
        L.append(f"| {d.line} | {d.speaker} | {d.speaker_new or d.speaker} | "
                 f"{d.status} | {t} | {d.ratio:.2f} | {prev} |")
    L.append("")

    if res["unused"]:
        L.append("## 未被使用的译文（剧本中可能缺行，或为歌词/广告）\n")
        for u in res["unused"]:
            L.append(f"- `{u.start or '—'}` {u.en[:80]} ／ {u.zh[:40]}")
        L.append("")

    if res["dropped"]:
        from collections import Counter as C2
        dc = C2(d.reason for d in res["dropped"])
        L.append("## 被过滤的输入行\n")
        L.append("，".join(f"{k}={v}" for k, v in dc.items()))
        L.append("")
        shown = [d for d in res["dropped"] if d.reason != "draw"]
        L.append("<details><summary>展开明细（矢量图形不逐条列出）</summary>\n")
        L.append("| 位置 | 原因 | 内容 |")
        L.append("|---|---|---|")
        for d in shown:
            L.append(f"| {d.start} | {d.reason} | {d.text.replace('|','\\|')[:70]} |")
        L.append("\n</details>")
    return "\n".join(L)


def dump_units(units: List[Unit]) -> str:
    L = ["| # | 起始 | 英文 | 中文 |", "|---|---|---|---|"]
    for u in units:
        L.append(f"| {u.idx} | {u.start} | {u.en[:90]} | {u.zh[:40]} |")
    return "\n".join(L)


def find_wiki_for(ass_path: str, folder: str) -> Optional[str]:
    """按字幕文件名里的集号（如 sp2701 -> 2701）找同名剧本 txt。"""
    stem = os.path.splitext(os.path.basename(ass_path))[0]
    m = re.search(r"(\d{3,4})", stem)
    cands: List[str] = []
    if m:
        code = m.group(1)
        cands += [code + ".txt", "sp" + code + ".txt", stem + ".txt"]
    cands += [stem + ".txt", stem + ".wiki"]
    for name in cands:
        p = os.path.join(folder, name)
        if os.path.isfile(p):
            return p
    return None


def run_batch(folder: str, out_dir: str, opt: Options, check: bool) -> int:
    if not os.path.isdir(out_dir) and not check:
        os.makedirs(out_dir, exist_ok=True)
    rows, fails = [], 0
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".ass"):
            continue
        ass = os.path.join(folder, name)
        wiki = find_wiki_for(ass, folder)
        if not wiki:
            rows.append((name, "??", "找不到对应剧本 txt"))
            fails += 1
            continue
        try:
            res = process(ass, wiki, opt)
        except Exception as e:                      # 单集失败不影响其他集
            rows.append((name, "!!", f"{type(e).__name__}: {e}"))
            fails += 1
            continue
        from collections import Counter
        c = Counter(d.status for d in res["dialogs"])
        brief = (f"exact={c.get('exact',0)} fuzzy={c.get('fuzzy',0)} "
                 f"partial={c.get('partial',0)} unmatched={c.get('unmatched',0)} "
                 f"字幕句对={len(res['units'])} 未用={len(res['unused'])}")
        rows.append((name, "ok", brief))
        if not check:
            base = os.path.splitext(os.path.basename(wiki))[0]
            out = os.path.join(out_dir, base + ".zh.txt")
            with open(out, "w", encoding="utf-8-sig" if res["bom"] else "utf-8",
                      newline="") as f:
                f.write(res["output"])
            with open(out + ".report.md", "w", encoding="utf-8", newline="") as f:
                f.write(make_report(res, opt, ass, wiki))

    print(f"{'文件':<24}{'状态':<6}详情")
    print("-" * 78)
    for name, st, brief in rows:
        print(f"{name:<24}{st:<6}{brief}")
    if not check:
        print(f"\n输出目录：{os.path.abspath(out_dir)}")
    return 1 if fails else 0


# --------------------------------------------------------------------------
# 5. 舞台文本：ScriptScene 场景说明 + ScriptDialog 里的 [舞台提示]
# --------------------------------------------------------------------------

RE_SCENE = re.compile(r"\{\{\s*ScriptScene\s*\|", re.I)


@dataclass
class StageText:
    """一条可编辑的舞台文本。

    kind="scene"  取自 {{ScriptScene|…}}，start/end 覆盖整个参数体
                  （含可能存在的 1=），改的是整段。
    kind="dialog" 取自对白正文里的 [xxx]，start/end 只覆盖方括号内部，
                  外面的 ''…'' 原样保留。
    """
    kind: str
    start: int
    end: int
    text: str
    orig: str = ""
    line: int = 0
    speaker: str = ""

    @property
    def changed(self) -> bool:
        return self.text != self.orig


def decode_stage(raw: str, kind: str) -> str:
    """把源码里的写法还原成人能读的文本。"""
    s = raw
    if kind == "scene":
        s = s.strip()
        if s.startswith("1="):          # {{ScriptScene|1=含=号的文本}}
            s = s[2:]
    return (s.replace("{{!}}", "|")
             .replace("&#124;", "|")
             .replace("&#61;", "="))


def encode_stage(text: str, kind: str) -> str:
    """把编辑后的文本写回模板参数，避开参数分隔符。

    场景是第 1 个参数，含 = 时用 1= 显式命名即可；
    对白正文是第 2 个参数，没法加 1=，只能用实体躲开 =。
    """
    s = text.replace("\r\n", "\n").strip()
    s = s.replace("|", "&#124;")
    if kind == "scene":
        return ("1=" + s) if "=" in s else s
    return s.replace("=", "&#61;")


def _scan_brackets(text: str, lo: int, hi: int):
    """在 [lo,hi) 里逐个吐出 (内文起点, 内文终点, 内文)，跳过 [[维基链接]]。"""
    i = lo
    while i < hi:
        if text[i] != "[":
            i += 1
            continue
        if text.startswith("[[", i):                  # [[页面|别名]]，不是舞台提示
            j = text.find("]]", i + 2, hi)
            i = j + 2 if j >= 0 else i + 2
            continue
        j = text.find("]", i + 1, hi)
        if j < 0:
            return
        inner = text[i + 1:j]
        if inner and "\n" not in inner and len(inner) <= 200 and not inner.startswith("["):
            yield i + 1, j, inner
        i = j + 1


def _split_top_param(raw: str) -> Tuple[str, str]:
    """在顶层 | 处切开，返回 (第一个参数, 剩下的部分)。

    {{!}} 这类转义竖线在 {{ }} 里，depth > 0，不会被误切；
    {{ScriptScene|正文|1}} 的第二参数（深色标题）就是这样保住的。
    """
    depth = 0
    i = 0
    while i < len(raw):
        if raw.startswith("{{", i):
            depth += 1
            i += 2
            continue
        if raw.startswith("}}", i):
            depth -= 1
            i += 2
            continue
        if raw[i] == "|" and depth == 0:
            return raw[:i], raw[i:]
        i += 1
    return raw, ""


def find_stage_texts(text: str) -> List[StageText]:
    """列出全部舞台文本：先场景，再对白里的 [舞台提示]，按出现位置排序。"""
    items: List[StageText] = []

    def line_of(pos: int) -> int:
        return text.count("\n", 0, pos) + 1

    pos = 0
    while True:
        m = RE_SCENE.search(text, pos)
        if not m:
            break
        end = scan_template(text, m.start())          # 指向 }} 之后
        body_end = max(end - 2, m.end())
        head, _tail = _split_top_param(text[m.end():body_end])
        # 只把第一个参数划进可编辑区间；{{ScriptScene|正文|1}} 的 "|1"
        # 留在原地不动，替换时也不会被碰到。
        items.append(StageText("scene", m.end(), m.end() + len(head),
                               decode_stage(head, "scene"), line=line_of(m.start())))
        pos = end

    for d in find_dialogs(text):
        for s, e, inner in _scan_brackets(text, d.start, d.end):
            items.append(StageText("dialog", s, e, decode_stage(inner, "dialog"),
                                   line=line_of(s), speaker=d.speaker))

    items.sort(key=lambda it: it.start)
    for it in items:
        it.orig = it.text
    return items


def apply_stage_edits(text: str, items: Sequence[StageText]) -> str:
    """把改过的条目写回原文。倒序替换，前面的偏移不受影响。"""
    for it in sorted(items, key=lambda x: x.start, reverse=True):
        if not it.changed:
            continue
        text = text[:it.start] + encode_stage(it.text, it.kind) + text[it.end:]
    return text


def save_stage_texts(src: str, items: Sequence[StageText], target: str = "",
                     backup: bool = True) -> str:
    """把改动写回文件。返回写出的新全文；没有任何改动时返回空串。

    第一次覆盖前会在旁边留一份 <文件名>.bak（已存在就不动它，
    保证 .bak 永远是「第一次改之前」的样子）。
    """
    text, bom = read_text(src)
    new = apply_stage_edits(text, items)
    dst = target or src
    same = os.path.abspath(dst) == os.path.abspath(src)
    if same and new == text:
        return ""
    if backup and same:
        bak = src + ".bak"
        if not os.path.exists(bak):
            try:
                shutil.copy2(src, bak)
            except OSError:
                pass
    with open(dst, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        f.write(new)
    return new


def dump_stage_texts(items: Sequence[StageText]) -> str:
    """终端预览用：一条一行，标出类型、行号、讲述人。"""
    out: List[str] = []
    for i, it in enumerate(items, 1):
        head = "场景" if it.kind == "scene" else ("对白·%s" % it.speaker)
        out.append("%3d  L%-4d %-14s %s" % (i, it.line, head, it.text.replace("\n", "\\n")))
    return "\n".join(out)


# --------------------------------------------------------------------------
# 6. 图形界面（tkinter，标准库自带，双击即可运行）
# --------------------------------------------------------------------------

def open_path(path: str) -> None:
    """用系统默认程序打开文件/文件夹。"""
    if not path:
        return
    try:
        if os.name == "nt":
            os.startfile(path)              # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            os.system('open "%s"' % path.replace('"', '\\"'))
        else:
            os.system('xdg-open "%s"' % path.replace('"', '\\"'))
    except Exception:
        pass


def hide_own_console() -> bool:
    """把双击启动时自动弹出的黑色提示符窗口藏起来，返回是否真的藏了。

    只在「这个控制台里挂着的全是自己」时才动手：
    * 双击 .py：控制台是专门给 python 开的 → 藏；
    * 双击 exe：控制台里只有 ass2wiki.exe 自己 → 藏；
    * 在 cmd / PowerShell / Git Bash 里手敲命令：控制台里还挂着那个 shell，
      藏了会连终端一起消失 → 不动。

    判据不能只数进程个数：微软商店版 Python 会多套一层启动器，有的环境
    还会挂 pythonw。所以逐个查进程映像名，只要有非 python 的就不动。
    必须在窗口真正显示之后再调用，否则启动失败时会连报错一起看不见。
    """
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.windll.kernel32
        u32 = ctypes.windll.user32
        hwnd = k32.GetConsoleWindow()
        if not hwnd:
            return False

        buf = (wintypes.DWORD * 32)()
        n = k32.GetConsoleProcessList(buf, 32)
        if n <= 0:
            return False

        QUERY_LIMITED = 0x1000
        own = os.path.basename(sys.executable).lower()
        for i in range(min(n, 32)):
            h = k32.OpenProcess(QUERY_LIMITED, False, buf[i])
            if not h:
                return False
            try:
                size = wintypes.DWORD(1024)
                path = ctypes.create_unicode_buffer(1024)
                if not k32.QueryFullProcessImageNameW(h, 0, path, ctypes.byref(size)):
                    return False
                exe = os.path.basename(path.value).lower()
            finally:
                k32.CloseHandle(h)
            if not (exe.startswith("python") or exe in ("py.exe", "pyw.exe", "py")
                    or exe == own):     # 打包成 exe 后自己就是 ass2wiki.exe
                return False                # 还挂着命令行，别动人家的终端

        u32.ShowWindow(hwnd, 0)             # SW_HIDE
        return True
    except Exception:
        return False


def set_window_icon(root, tk) -> None:
    """给窗口和任务栏换上 ass2wiki.ico（没有就退回 png，再没有就算了）。

    图标是随包资源：打包后从 _MEIPASS 取，源码运行时从脚本目录取
    （脚本被拷进单集文件夹时，会去上一级找）。想换图标直接替换文件即可。
    """
    if os.name == "nt":
        # 让任务栏把自己当成独立程序，否则缩略/按钮上还是 python 的图标
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "southpark.wiki.ass2wiki")
        except Exception:
            pass
    ico = find_asset("ass2wiki.ico")
    if os.name == "nt" and ico:
        try:
            root.iconbitmap(default=ico)
            return
        except Exception:
            pass
    png = find_asset("ass2wiki.png")
    if png:
        try:
            img = tk.PhotoImage(file=png)
            root.iconphoto(True, img)
            root._icon_img = img            # 别让 PhotoImage 被回收掉
        except Exception:
            pass


def run_gui() -> int:
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except Exception as exc:                       # 精简版 Python 可能没带 tk
        sys.stderr.write("这台机器的 Python 没有 tkinter，无法启动图形界面：%s\n"
                         "可以改用命令行：python ass2wiki.py --text 译文.txt "
                         "--wiki 剧本.txt\n" % exc)
        return 1

    MODE_LABELS = ["换成中文名", "换成正式英文名", "保持原样"]
    MODE_VALUES = ["zh", "en", "keep"]
    SPACE_LABELS = ["空格转成逗号", "保留空格", "删掉空格"]
    SPACE_VALUES = ["comma", "keep", "delete"]

    class App:
        def __init__(self):
            self.root = tk.Tk()
            self.root.title("South Park 剧本转换器 · ass2wiki")
            set_window_icon(self.root, tk)
            self.root.geometry("1060x740")
            self.root.minsize(940, 620)
            style = ttk.Style()
            for theme in ("vista", "clam", "default"):
                try:
                    style.theme_use(theme)
                    break
                except tk.TclError:
                    continue
            style.configure(".", font=("Microsoft YaHei UI", 9))
            style.configure("Treeview", rowheight=23)
            style.configure("Treeview.Heading", font=("Microsoft YaHei UI", 9, "bold"))
            style.configure("Run.TButton", font=("Microsoft YaHei UI", 10, "bold"))

            self.base = app_dir()
            self.roster = Roster.load()
            self.q: "queue.Queue[dict]" = queue.Queue()
            self.res = None
            self.last_out = ""
            self.last_rep = ""
            self.speakers: dict = {}
            self.stage_items: List[StageText] = []
            self.stage_src = ""
            self.stage_cur = -1
            self._busy = False
            self._build()
            self._autodetect()
            # 开发/截图用：ASS2WIKI_STAGE=<剧本路径> 预填「舞台文本」页
            preload = os.environ.get("ASS2WIKI_STAGE", "")
            if preload and os.path.isfile(preload):
                self.var_stage_file.set(preload)
                self._load_stage()
            tab = os.environ.get("ASS2WIKI_TAB", "")
            if tab.isdigit() and int(tab) < 4:
                self.nb.select(int(tab))

        # -- 布局 ---------------------------------------------------------
        def _build(self):
            self.nb = ttk.Notebook(self.root)
            self.nb.pack(fill="both", expand=True, padx=8, pady=(8, 4))
            self.tab_run = ttk.Frame(self.nb, padding=10)
            self.tab_cast = ttk.Frame(self.nb, padding=10)
            self.tab_stage = ttk.Frame(self.nb, padding=10)
            self.tab_out = ttk.Frame(self.nb, padding=10)
            self.nb.add(self.tab_run, text="  转换  ")
            self.nb.add(self.tab_cast, text="  角色表  ")
            self.nb.add(self.tab_stage, text="  舞台文本  ")
            self.nb.add(self.tab_out, text="  结果  ")
            self._build_run()
            self._build_cast()
            self._build_stage()
            self._build_out()
            self.nb.bind("<<NotebookTabChanged>>", self._on_tab_changed)

            bar = ttk.Frame(self.root, padding=(10, 0, 10, 8))
            bar.pack(fill="x")
            self.pb = ttk.Progressbar(bar, mode="indeterminate", length=120)
            self.pb.pack(side="left")
            self.var_status = tk.StringVar(value="就绪")
            ttk.Label(bar, textvariable=self.var_status).pack(side="left", padx=10)

        def _build_run(self):
            tk_ = tk
            f_in = ttk.LabelFrame(self.tab_run, text="输入", padding=10)
            f_in.pack(fill="x")
            self.var_kind = tk_.StringVar(value="text")
            radios = ttk.Frame(f_in)
            radios.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
            ttk.Radiobutton(radios, text="双语校对稿（一行英文一行中文，如 2904chs.txt）",
                            variable=self.var_kind, value="text",
                            command=self._kind_changed).pack(side="left")
            ttk.Radiobutton(radios, text="双语 ASS 字幕（带时间轴，可裁片头片尾）",
                            variable=self.var_kind, value="ass",
                            command=self._kind_changed).pack(side="left", padx=(36, 0))

            self.var_src = tk_.StringVar()
            self.var_wiki = tk_.StringVar()
            self.var_out = tk_.StringVar()
            self._file_row(f_in, 1, "译文文件", self.var_src, self._browse_src)
            self._file_row(f_in, 2, "维基剧本", self.var_wiki, self._browse_wiki)
            self._file_row(f_in, 3, "输出文件", self.var_out, self._browse_out)
            f_in.columnconfigure(1, weight=1)

            f_opt = ttk.LabelFrame(self.tab_run, text="选项", padding=10)
            f_opt.pack(fill="x", pady=8)
            self.var_mode = tk_.StringVar(value=MODE_LABELS[0])
            self.var_space = tk_.StringVar(value=SPACE_LABELS[0])
            self.var_thr = tk_.StringVar(value="0.75")
            self.var_win = tk_.StringVar(value="6")
            self.var_merge = tk_.StringVar(value="8")
            self.var_strict = tk_.BooleanVar(value=False)
            self.var_emit_en = tk_.BooleanVar(value=True)
            self.var_overwrite = tk_.BooleanVar(value=True)

            ttk.Label(f_opt, text="讲述人姓名").grid(row=0, column=0, sticky="w")
            ttk.Combobox(f_opt, textvariable=self.var_mode, values=MODE_LABELS,
                         width=14, state="readonly").grid(row=0, column=1, sticky="w",
                                                          padx=(6, 40))
            ttk.Label(f_opt, text="中文空格").grid(row=0, column=2, sticky="w")
            ttk.Combobox(f_opt, textvariable=self.var_space, values=SPACE_LABELS,
                         width=14, state="readonly").grid(row=0, column=3, sticky="w",
                                                          padx=6)

            ttk.Label(f_opt, text="相似度阈值").grid(row=1, column=0, sticky="w", pady=(10, 0))
            ttk.Spinbox(f_opt, from_=0.5, to=0.99, increment=0.05, width=8,
                        textvariable=self.var_thr).grid(row=1, column=1, sticky="w",
                                                        padx=6, pady=(10, 0))
            ttk.Label(f_opt, text="跳过窗口").grid(row=1, column=2, sticky="w", pady=(10, 0))
            ttk.Spinbox(f_opt, from_=0, to=20, width=6,
                        textvariable=self.var_win).grid(row=1, column=3, sticky="w",
                                                        padx=6, pady=(10, 0))
            ttk.Label(f_opt, text="合并上限").grid(row=1, column=4, sticky="w",
                                                 padx=(40, 0), pady=(10, 0))
            ttk.Spinbox(f_opt, from_=1, to=40, width=6,
                        textvariable=self.var_merge).grid(row=1, column=5, sticky="w",
                                                         padx=6, pady=(10, 0))
            ttk.Checkbutton(f_opt, text="严格模式（只精确匹配）",
                            variable=self.var_strict).grid(row=2, column=0, columnspan=2,
                                                           sticky="w", pady=(12, 0))
            ttk.Checkbutton(f_opt, text="生成原文行（ScriptDialogEN）",
                            variable=self.var_emit_en).grid(row=2, column=2, columnspan=2,
                                                            sticky="w", pady=(12, 0))
            ttk.Checkbutton(f_opt, text="直接覆盖已存在的输出",
                            variable=self.var_overwrite).grid(row=2, column=4,
                                                              columnspan=2, sticky="w",
                                                              padx=(30, 0), pady=(12, 0))

            f_run = ttk.Frame(self.tab_run)
            f_run.pack(fill="x", pady=(4, 0))
            ttk.Button(f_run, text="开始转换", style="Run.TButton",
                       command=lambda: self._start(False)).pack(side="left")
            ttk.Button(f_run, text="只体检（不写文件）",
                       command=lambda: self._start(True)).pack(side="left", padx=8)
            ttk.Button(f_run, text="打开输出", command=self._open_out).pack(side="left", padx=(24, 0))
            ttk.Button(f_run, text="打开报告", command=self._open_rep).pack(side="left", padx=8)

            ttk.Label(self.tab_run, foreground="#555", wraplength=980, justify="left",
                      text="提示：译文文件选 .ass 或 .txt/.chs 均可，脚本按扩展名自动识别。"
                           "输出默认与剧本同目录的 <集号>.zh.txt。"
                           "讲述人默认按角色表换成中文名；查不到的名字会原样保留，"
                           "并在「角色表」页与报告里列出来。").pack(fill="x", pady=(10, 0))

        def _file_row(self, parent, row, label, var, cmd):
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Entry(parent, textvariable=var).grid(row=row, column=1, sticky="we",
                                                     padx=8, pady=3)
            ttk.Button(parent, text="浏览…", width=8, command=cmd).grid(row=row, column=2,
                                                                       pady=3)

        def _build_cast(self):
            top = ttk.Frame(self.tab_cast)
            top.pack(fill="x")
            ttk.Button(top, text="读取当前剧本的讲述人",
                       command=lambda: self._load_speakers()).pack(side="left")
            ttk.Button(top, text="保存角色表", command=self._save_roster).pack(side="left", padx=8)
            self.var_cast_hint = tk.StringVar(value="")
            ttk.Label(top, textvariable=self.var_cast_hint, foreground="#555").pack(side="left",
                                                                                  padx=12)

            cols = ("name", "zh", "src", "count")
            box = ttk.Frame(self.tab_cast)
            self.tree = ttk.Treeview(box, columns=cols, show="headings",
                                     selectmode="browse", height=12)
            for c, t, w, a, st in (("name", "剧本里的讲述人", 280, "w", False),
                                   ("zh", "输出（译名）", 300, "w", True),
                                   ("src", "来源", 90, "center", False),
                                   ("count", "次数", 60, "center", False)):
                self.tree.heading(c, text=t, anchor=a)
                self.tree.column(c, width=w, minwidth=50, anchor=a, stretch=st)
            self.tree.tag_configure("miss", background="#FFF3CD")
            self.tree.bind("<<TreeviewSelect>>", self._on_select)
            sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
            self.tree.configure(yscrollcommand=sb.set)
            self.tree.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")

            f = ttk.LabelFrame(self.tab_cast, text="新增 / 修改", padding=10)
            f.pack(side="bottom", fill="x")
            self.var_ce = tk.StringVar()
            self.var_cz = tk.StringVar()
            self.var_resident = tk.BooleanVar(value=True)
            ttk.Label(f, text="英文原名").grid(row=0, column=0, sticky="w")
            ttk.Entry(f, textvariable=self.var_ce, width=34).grid(row=0, column=1, padx=6)
            ttk.Label(f, text="中文译名").grid(row=0, column=2, sticky="w", padx=(12, 0))
            ttk.Entry(f, textvariable=self.var_cz, width=30).grid(row=0, column=3, padx=6)
            ttk.Checkbutton(f, text="写入常驻表", variable=self.var_resident).grid(row=0,
                                                                                  column=4,
                                                                                  padx=6)
            ttk.Button(f, text="保存这一行", command=self._save_row).grid(row=0, column=5)
            ttk.Button(f, text="删除选中", command=self._delete_row).grid(row=0, column=6,
                                                                         padx=6)
            ttk.Label(self.tab_cast, foreground="#555", wraplength=980, justify="left",
                      text="黄色行 = 角色表里没有、转换时会原样保留英文的名字。"
                           "选中一行，把译名填到下面再「保存这一行」，下次转换即生效。"
                           "带编号的路人（Server 1）会先找 Server 的译名，再补上编号。"
                           ).pack(side="bottom", fill="x", pady=(8, 0))
            box.pack(fill="both", expand=True, pady=8)

        # -- 舞台文本 -----------------------------------------------------
        def _build_stage(self):
            top = ttk.Frame(self.tab_stage)
            top.pack(fill="x")
            ttk.Label(top, text="剧本文件").pack(side="left")
            self.var_stage_file = tk.StringVar()
            ttk.Entry(top, textvariable=self.var_stage_file, width=72).pack(
                side="left", padx=6, fill="x", expand=True)
            ttk.Button(top, text="浏览…", width=8,
                       command=self._browse_stage).pack(side="left")
            ttk.Button(top, text="读取", width=8,
                       command=lambda: self._load_stage()).pack(side="left", padx=(6, 0))

            self.var_stage_hint = tk.StringVar(value="还没读取剧本。选一个文件后点「读取」，"
                                                      "或直接在「转换」页选好剧本再切过来。")
            ttk.Label(self.tab_stage, textvariable=self.var_stage_hint,
                      foreground="#555").pack(side="bottom", fill="x", pady=(6, 0))

            f_edit = ttk.LabelFrame(self.tab_stage, text="编辑选中项", padding=8)
            f_edit.pack(side="bottom", fill="x", pady=(6, 0))
            self.var_stage_pos = tk.StringVar(value="未选中")
            ttk.Label(f_edit, textvariable=self.var_stage_pos,
                      foreground="#444").grid(row=0, column=0, columnspan=5, sticky="w")
            self.txt_stage = tk.Text(f_edit, height=4, wrap="word", undo=True,
                                     font=("Microsoft YaHei UI", 9))
            self.txt_stage.grid(row=1, column=0, columnspan=5, sticky="we", pady=(4, 6))
            f_edit.columnconfigure(4, weight=1)
            self.txt_stage.bind("<Control-s>", lambda e: (self._stage_save_row(), "break")[1])
            self.txt_stage.bind("<Control-Return>", lambda e: (self._stage_save_row(), "break")[1])

            ttk.Button(f_edit, text="保存这条", command=self._stage_save_row
                       ).grid(row=2, column=0, sticky="w")
            ttk.Button(f_edit, text="放弃这条的修改", command=self._stage_revert
                       ).grid(row=2, column=1, sticky="w", padx=6)
            ttk.Button(f_edit, text="写入文件", command=self._stage_write
                       ).grid(row=2, column=2, sticky="w", padx=(18, 6))
            ttk.Button(f_edit, text="另存为…", command=self._stage_save_as
                       ).grid(row=2, column=3, sticky="w")
            ttk.Label(f_edit, text="Ctrl+S 保存这条；改动只在内存里，点「写入文件」才落盘",
                      foreground="#777").grid(row=2, column=4, sticky="e", padx=(12, 0))

            cols = ("line", "kind", "speaker", "text")
            box = ttk.Frame(self.tab_stage)
            self.tree_stage = ttk.Treeview(box, columns=cols, show="headings",
                                           selectmode="browse")
            for c, t, w, a, st in (("line", "行", 60, "center", False),
                                   ("kind", "类型", 90, "center", False),
                                   ("speaker", "讲述人", 130, "w", False),
                                   ("text", "文本", 640, "w", True)):
                self.tree_stage.heading(c, text=t, anchor=a)
                self.tree_stage.column(c, width=w, minwidth=50, anchor=a, stretch=st)
            self.tree_stage.tag_configure("dirty", background="#E3F3E3")
            self.tree_stage.bind("<<TreeviewSelect>>", self._on_stage_select)
            sb = ttk.Scrollbar(box, orient="vertical", command=self.tree_stage.yview)
            hb = ttk.Scrollbar(box, orient="horizontal", command=self.tree_stage.xview)
            self.tree_stage.configure(yscrollcommand=sb.set, xscrollcommand=hb.set)
            sb.pack(side="right", fill="y")
            hb.pack(side="bottom", fill="x")
            self.tree_stage.pack(side="left", fill="both", expand=True)
            box.pack(fill="both", expand=True, pady=8)

        def _browse_stage(self):
            p = filedialog.askopenfilename(title="选择剧本文件",
                                           filetypes=[("维基源码", "*.txt *.wiki"),
                                                      ("所有文件", "*.*")])
            if p:
                self.var_stage_file.set(p)
                self._load_stage()

        def _load_stage(self, auto: bool = False):
            path = self.var_stage_file.get().strip()
            if not path:
                path = self.var_wiki.get().strip()
            if not path or not os.path.isfile(path):
                if not auto:
                    messagebox.showwarning("没有文件", "请先选择剧本文件（.txt / .wiki）。")
                else:
                    self.var_stage_hint.set("还没读取剧本。选一个文件后点「读取」。")
                return
            dirty = sum(1 for it in self.stage_items if it.changed)
            if dirty and not auto:
                if not messagebox.askyesno(
                        "还有没写入的改动",
                        "内存里还有 %d 条改动没写进文件，重新读取会丢掉。继续？" % dirty):
                    return
            try:
                text, _ = read_text(path)
                items = find_stage_texts(text)
            except Exception as exc:
                messagebox.showerror("读取失败", "%s: %s" % (type(exc).__name__, exc))
                return
            self.stage_src = path
            self.stage_items = items
            self.stage_cur = -1
            self.var_stage_file.set(path)
            self._refresh_stage()
            n_scene = sum(1 for it in items if it.kind == "scene")
            self.var_stage_hint.set(
                "共 %d 条：场景 %d 条，对白舞台提示 %d 条。选中一行即可在下面改。"
                % (len(items), n_scene, len(items) - n_scene))
            self.var_stage_pos.set("未选中")

        def _refresh_stage(self):
            self.tree_stage.delete(*self.tree_stage.get_children())
            for i, it in enumerate(self.stage_items):
                self.tree_stage.insert("", "end", iid=str(i), values=self._stage_row(it),
                                       tags=("dirty",) if it.changed else ())

        @staticmethod
        def _stage_row(it: StageText):
            kind = "场景" if it.kind == "scene" else "对白"
            return (it.line, kind, it.speaker,
                    it.text.replace("\n", " ⏎ ").replace("\r", ""))

        def _stage_refresh_row(self, i: int):
            iid = str(i)
            if not self.tree_stage.exists(iid):
                return
            it = self.stage_items[i]
            self.tree_stage.item(iid, values=self._stage_row(it),
                                 tags=("dirty",) if it.changed else ())

        def _stage_commit(self):
            """把编辑框里的内容收进内存（不落盘）。"""
            if self.stage_cur < 0 or self.stage_cur >= len(self.stage_items):
                return
            it = self.stage_items[self.stage_cur]
            new = self.txt_stage.get("1.0", "end-1c")
            if new != it.text:
                it.text = new
                self._stage_refresh_row(self.stage_cur)

        def _on_stage_select(self, _evt=None):
            sel = self.tree_stage.selection()
            if not sel:
                return
            i = int(sel[0])
            if i == self.stage_cur:
                return
            self._stage_commit()                 # 切走之前先收下上一行的改动
            self.stage_cur = i
            it = self.stage_items[i]
            self.txt_stage.delete("1.0", "end")
            self.txt_stage.insert("1.0", it.text)
            head = "第 %d 行 · 场景说明" % it.line if it.kind == "scene" \
                else "第 %d 行 · 对白（%s）" % (it.line, it.speaker)
            if it.changed:
                head += " · 已修改"
            self.var_stage_pos.set(head)
            self.txt_stage.focus_set()

        def _stage_save_row(self):
            if self.stage_cur < 0:
                messagebox.showinfo("先选一行", "在列表里选中要改的那一条。")
                return
            if not self.txt_stage.get("1.0", "end-1c").strip():
                messagebox.showwarning("不能留空", "舞台文本不能是空的；"
                                                   "不想改就点「放弃这条的修改」。")
                return
            self._stage_commit()
            it = self.stage_items[self.stage_cur]
            self.var_stage_pos.set("第 %d 行 · %s" % (
                it.line, "场景说明" if it.kind == "scene" else "对白（%s）" % it.speaker)
                + (" · 已修改" if it.changed else " · 未改动"))
            self.var_status.set("已记下这条改动，点「写入文件」保存到磁盘。")

        def _stage_revert(self):
            if self.stage_cur < 0:
                return
            it = self.stage_items[self.stage_cur]
            it.text = it.orig
            self.txt_stage.delete("1.0", "end")
            self.txt_stage.insert("1.0", it.text)
            self._stage_refresh_row(self.stage_cur)
            self.var_status.set("已放弃这一条的修改。")

        def _stage_write(self):
            self._stage_commit()
            if not self.stage_src:
                messagebox.showinfo("还没有剧本", "先点「读取」。")
                return
            changed = [it for it in self.stage_items if it.changed]
            if not changed:
                self.var_status.set("没有改动，什么都没写。")
                return
            if not messagebox.askyesno("写入文件",
                                       "把 %d 条改动写回：\n%s\n\n"
                                       "（第一次写入会在旁边留一份 .bak）"
                                       % (len(changed), self.stage_src)):
                return
            try:
                save_stage_texts(self.stage_src, self.stage_items)
            except Exception as exc:
                messagebox.showerror("写入失败", "%s: %s" % (type(exc).__name__, exc))
                return
            bak = self.stage_src + ".bak"
            self._load_stage()                    # 重新扫描，行号与内容跟磁盘一致
            self.var_status.set("已写入 %d 条改动：%s%s" % (
                len(changed), os.path.basename(self.stage_src),
                "（备份 %s）" % os.path.basename(bak) if os.path.exists(bak) else ""))

        def _stage_save_as(self):
            self._stage_commit()
            if not self.stage_src:
                messagebox.showinfo("还没有剧本", "先点「读取」。")
                return
            p = filedialog.asksaveasfilename(title="另存为", defaultextension=".txt",
                                             initialfile=os.path.basename(self.stage_src),
                                             filetypes=[("维基源码", "*.txt *.wiki")])
            if not p:
                return
            try:
                save_stage_texts(self.stage_src, self.stage_items, target=p, backup=False)
            except Exception as exc:
                messagebox.showerror("保存失败", "%s: %s" % (type(exc).__name__, exc))
                return
            self.var_stage_file.set(p)
            self._load_stage()
            self.var_status.set("已另存为：%s" % p)

        def _on_tab_changed(self, _evt=None):
            if self.nb.select() != str(self.tab_stage):
                return
            if not self.stage_items:                   # 第一次切到「舞台文本」
                self._load_stage(auto=True)

        def _build_out(self):
            box = ttk.Frame(self.tab_out)
            self.txt = tk.Text(box, wrap="word", font=("Microsoft YaHei UI", 9),
                               relief="flat", background="#FAFAFA")
            sb = ttk.Scrollbar(box, command=self.txt.yview)
            self.txt.configure(yscrollcommand=sb.set)
            self.txt.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")
            self.txt.insert("1.0", "转换结果会显示在这里。")
            self.txt.configure(state="disabled")
            bar = ttk.Frame(self.tab_out)
            bar.pack(fill="x", pady=(8, 0))
            ttk.Button(bar, text="打开输出文件", command=self._open_out).pack(side="left")
            ttk.Button(bar, text="打开报告", command=self._open_rep).pack(side="left", padx=8)
            ttk.Button(bar, text="打开所在文件夹",
                       command=lambda: open_path(os.path.dirname(self.last_out or self.base))
                       ).pack(side="left")

        # -- 文件选择 -----------------------------------------------------
        def _kind_changed(self):
            self._sync_out()

        def _browse_src(self):
            if self.var_kind.get() == "ass":
                p = filedialog.askopenfilename(title="选择双语 ASS 字幕",
                                               filetypes=[("ASS 字幕", "*.ass *.ssa"),
                                                          ("所有文件", "*.*")])
            else:
                p = filedialog.askopenfilename(title="选择双语校对稿",
                                               filetypes=[("文本", "*.txt *.chs *.md"),
                                                          ("所有文件", "*.*")])
            if p:
                self.var_src.set(p)
                self._guess_from_src(p)

        def _browse_wiki(self):
            p = filedialog.askopenfilename(title="选择英文维基剧本",
                                           filetypes=[("维基源码", "*.txt *.wiki"),
                                                      ("所有文件", "*.*")])
            if p:
                self.var_wiki.set(p)
                self._sync_out()
                self._load_speakers()
                if not self.var_stage_file.get().strip():
                    self.var_stage_file.set(p)

        def _browse_out(self):
            p = filedialog.asksaveasfilename(title="输出文件", defaultextension=".txt",
                                             filetypes=[("文本", "*.txt")])
            if p:
                self.var_out.set(p)

        def _guess_from_src(self, src: str):
            """从译文文件名猜剧本：2904chs.txt -> 2904/2904.txt。"""
            folder = os.path.dirname(src)
            m = re.search(r"(\d{3,4})", os.path.basename(src))
            if not m:
                self._sync_out()
                return
            code = m.group(1)
            for cand in (os.path.join(folder, code, code + ".txt"),
                         os.path.join(folder, code + ".txt")):
                if os.path.isfile(cand):
                    self.var_wiki.set(cand)
                    break
            self._sync_out()

        def _sync_out(self):
            wiki = self.var_wiki.get().strip()
            if wiki:
                # 幂等：2904.txt 与 2904.zh.txt 都得到 2904.zh.txt
                self.var_out.set(re.sub(r"(\.[^.\\/]+)+$", ".zh.txt", wiki))

        def _autodetect(self):
            try:
                names = os.listdir(self.base)
            except OSError:
                return
            best = None
            for name in names:
                m = re.match(r"^(\d{3,4})chs?\.txt$", name, re.I)
                if not m:
                    continue
                p = os.path.join(self.base, name)
                if best is None or os.path.getmtime(p) > os.path.getmtime(best[1]):
                    best = (m.group(1), p)
            if best:
                code, src = best
                self.var_kind.set("text")
                self.var_src.set(src)
                w = os.path.join(self.base, code, code + ".txt")
                if os.path.isfile(w):
                    self.var_wiki.set(w)
                self._sync_out()
                if self.var_wiki.get():
                    self._load_speakers()

        # -- 角色表 -------------------------------------------------------
        def _load_speakers(self, path: str = ""):
            wiki = path or self.var_wiki.get().strip()
            if not wiki or not os.path.isfile(wiki):
                self.var_cast_hint.set("先选一个维基剧本")
                return
            try:
                text, _ = read_text(wiki)
                text, _ = split_en_rows(text)
                text = strip_en_rows(text)
                dialogs = find_dialogs(text)
            except Exception as exc:
                self.var_cast_hint.set("读取失败：%s" % exc)
                return
            counts: dict = {}
            for d in dialogs:
                nm = d.speaker.strip()
                if nm:
                    counts[nm] = counts.get(nm, 0) + 1
            self.speakers = counts
            self._refresh_cast()
            miss = sum(1 for n in counts if not self.roster.translate(n, "zh")[1])
            self.var_cast_hint.set("共 %d 位讲述人，其中 %d 位角色表里没有" % (len(counts), miss))

        def _refresh_cast(self):
            self.tree.delete(*self.tree.get_children())
            mode = MODE_VALUES[MODE_LABELS.index(self.var_mode.get())] \
                if self.var_mode.get() in MODE_LABELS else "zh"
            for name, cnt in sorted(self.speakers.items(), key=lambda x: (-x[1], x[0])):
                out, hit = self.roster.translate(name, mode)
                if self.roster.lookup(name):
                    src = "常驻表"
                elif hit:
                    src = "规则"
                else:
                    src = "未收录"
                self.tree.insert("", "end", values=(name, out if hit else "", src, cnt),
                                 tags=() if hit else ("miss",))

        def _on_select(self, _evt=None):
            sel = self.tree.selection()
            if not sel:
                return
            vals = self.tree.item(sel[0], "values")
            self.var_ce.set(vals[0])
            self.var_cz.set(vals[1] or "")

        def _save_row(self):
            en = self.var_ce.get().strip()
            zh = self.var_cz.get().strip()
            if not en or not zh:
                messagebox.showwarning("缺少内容", "英文原名与中文译名都要填。")
                return
            self.roster.add(en, zh, resident=bool(self.var_resident.get()))
            try:
                self.roster.save()
            except Exception as exc:
                messagebox.showerror("保存失败", str(exc))
                return
            if self.speakers:
                self._refresh_cast()
            self.var_status.set("角色表已保存：%s → %s" % (en, zh))

        def _delete_row(self):
            sel = self.tree.selection()
            if not sel:
                return
            en = self.tree.item(sel[0], "values")[0]
            k = norm_name(en)
            self.roster.extra = [e for e in self.roster.extra if norm_name(e.get("en", "")) != k]
            self.roster.resident = [e for e in self.roster.resident
                                    if norm_name(e.get("en", "")) != k]
            self.roster._index = None
            self._save_roster()

        def _save_roster(self):
            try:
                self.roster.save()
                self.var_status.set("角色表已写入 %s" % os.path.basename(self.roster.path))
            except Exception as exc:
                messagebox.showerror("保存失败", str(exc))
            if self.speakers:
                self._refresh_cast()

        # -- 运行 ---------------------------------------------------------
        def _options(self) -> Options:
            def num(var, default, cast=float):
                try:
                    return cast(var.get())
                except Exception:
                    return default
            return Options(
                strict=bool(self.var_strict.get()),
                threshold=num(self.var_thr, 0.75),
                window=num(self.var_win, 6, int),
                max_merge=num(self.var_merge, 8, int),
                cjk_space=SPACE_VALUES[SPACE_LABELS.index(self.var_space.get())],
                emit_en=bool(self.var_emit_en.get()),
                speaker_mode=MODE_VALUES[MODE_LABELS.index(self.var_mode.get())],
                roster_path=self.roster.path,
            )

        def _start(self, check: bool):
            if self._busy:
                return
            src = self.var_src.get().strip()
            wiki = self.var_wiki.get().strip()
            if not src or not os.path.isfile(src):
                messagebox.showwarning("缺少译文", "请选择译文文件（.ass 或 .txt）。")
                return
            if not wiki or not os.path.isfile(wiki):
                messagebox.showwarning("缺少剧本", "请选择英文维基剧本 .txt。")
                return
            out = self.var_out.get().strip() or re.sub(r"(\.[^./\\]+)?$", ".zh.txt", wiki)
            self.var_out.set(out)
            if not check and os.path.exists(out) and not self.var_overwrite.get():
                if not messagebox.askyesno("文件已存在", "%s 已存在，覆盖？" % out):
                    return
            try:
                self.roster.save()          # 转换前落盘，保证两边用同一份角色表
            except Exception:
                pass
            opt = self._options()          # Tk 变量只能在主线程读，先取好再交给后台
            self._set_busy(True, "转换中…")
            threading.Thread(target=self._work, args=(src, wiki, out, check, opt),
                             daemon=True).start()
            self.root.after(80, self._poll)

        def _work(self, src: str, wiki: str, out: str, check: bool, opt: Options):
            try:
                units, dropped, pry = load_units(src, opt)
                res = process_units(units, dropped, wiki, opt,
                                    os.path.basename(src), pry, roster=self.roster)
                rep = out + ".report.md"
                if not check:
                    with open(out, "w", encoding="utf-8-sig" if res["bom"] else "utf-8",
                              newline="") as f:
                        f.write(res["output"])
                    with open(rep, "w", encoding="utf-8", newline="") as f:
                        f.write(make_report(res, opt))
                self.q.put({"ok": True, "res": res, "out": out, "rep": rep, "check": check})
            except Exception as exc:
                self.q.put({"ok": False, "err": "%s: %s" % (type(exc).__name__, exc),
                            "trace": traceback.format_exc()})

        def _poll(self):
            try:
                msg = self.q.get_nowait()
            except queue.Empty:
                self.root.after(80, self._poll)
                return
            self._set_busy(False, "完成" if msg.get("ok") else "出错了")
            if not msg.get("ok"):
                messagebox.showerror("转换失败", msg["err"])
                self._write_text(msg.get("trace", ""))
                return
            self.res = msg["res"]
            self.last_out = msg["out"]
            self.last_rep = msg["rep"]
            self._show_result(msg["res"], msg["out"], msg["rep"], msg["check"])
            if self.speakers:
                self._refresh_cast()

        def _set_busy(self, busy: bool, text: str = ""):
            self._busy = busy
            if busy:
                self.pb.start(12)
            else:
                self.pb.stop()
            self.var_status.set(text)

        def _write_text(self, s: str):
            self.txt.configure(state="normal")
            self.txt.delete("1.0", "end")
            self.txt.insert("1.0", s)
            self.txt.configure(state="disabled")
            self.nb.select(self.tab_out)

        def _show_result(self, res, out: str, rep: str, check: bool):
            L = [summarize(res, Options()), ""]
            if check:
                L.append("（只体检，没有写文件）\n")
            review = [d for d in res["dialogs"] if d.status in ("fuzzy", "partial", "unmatched")]
            if review:
                L.append("需要复核 %d 条：" % len(review))
                for d in review:
                    L.append("  L%d [%s] %s → %s：%s" % (
                        d.line, d.status, d.speaker, d.speaker_new or d.speaker,
                        d.body.replace("\n", " ")[:80]))
                L.append("")
            unk = res.get("unknown_speakers") or []
            if unk:
                L.append("角色表里没有的讲述人（已原样保留）：")
                L.append("  " + "、".join("%s×%d" % (u["name"], u["count"]) for u in unk))
                L.append("  → 到「角色表」页补译名，再跑一次即可。")
                L.append("")
            L.append("输出：%s" % out)
            L.append("报告：%s" % rep)
            self._write_text("\n".join(L))

        def _open_out(self):
            if self.last_out and os.path.exists(self.last_out):
                open_path(self.last_out)
            else:
                messagebox.showinfo("还没有输出", "先跑一次转换。")

        def _open_rep(self):
            if self.last_rep and os.path.exists(self.last_rep):
                open_path(self.last_rep)
            else:
                messagebox.showinfo("还没有报告", "先跑一次转换。")

        def run(self):
            self.root.mainloop()

    # 开发/截图自检：ASS2WIKI_SELFTEST=1 建窗口即退，=geom 打印几何，=run 跑一次转换
    # ASS2WIKI_TAB=0/1/2 指定启动时停在哪一页
    app = App()
    selftest = os.environ.get("ASS2WIKI_SELFTEST", "")
    if selftest:
        app.root.update_idletasks()
        app.root.update()
        n, stack = 0, [app.root]
        while stack:
            w = stack.pop()
            n += 1
            stack.extend(w.winfo_children())
        print("GUI 自检：%d 个控件，窗口 %dx%d" % (n, app.root.winfo_width(),
                                              app.root.winfo_height()))
        if selftest == "geom":
            for tab in (app.tab_run, app.tab_cast):
                print("tab", tab.winfo_width(), tab.winfo_height())
                for ch in tab.winfo_children():
                    print("   ", ch.winfo_class(), ch.winfo_width(), ch.winfo_height(),
                          ch.winfo_y(), ch.winfo_manager())
            print("tree", app.tree.winfo_width(),
                  [(c, app.tree.column(c, "width")) for c in app.tree["columns"]])
        if selftest == "stage":
            import tempfile
            app.var_wiki.set(os.path.join(app.base, "2904", "2904.txt"))
            app._load_stage()
            app.root.update()
            print("舞台条目：", len(app.stage_items))
            app.tree_stage.selection_set("0")
            app._on_stage_select()
            app.root.update()
            app.txt_stage.delete("1.0", "end")
            app.txt_stage.insert("1.0", "自检改动 | 带竖线")
            app._stage_save_row()
            changed = [it for it in app.stage_items if it.changed]
            print("改动条数：", len(changed), "| 新文本：", changed[0].text if changed else "")
            tmp = os.path.join(tempfile.gettempdir(), "stage_selftest.txt")
            save_stage_texts(app.stage_src, app.stage_items, target=tmp, backup=False)
            back = find_stage_texts(read_text(tmp)[0])
            print("写回后重新解析：", len(back), "条 | 第一条 =", back[0].text if back else "")
        if selftest == "run":
            import time
            messagebox.showerror = lambda *a, **k: print("对话框：", a)
            messagebox.showwarning = lambda *a, **k: print("对话框：", a)
            app._start(False)
            for _ in range(200):
                app.root.update()
                time.sleep(0.05)
                if not app._busy:
                    break
            print("输出：", app.last_out, os.path.exists(app.last_out))
            print("报告：", app.last_rep, os.path.exists(app.last_rep))
        app.root.destroy()
        return 0

    # 窗口真的画出来了，再把双击留下的黑色提示符窗口藏掉；
    # 放在这之后，是为了万一界面起不来还能看见报错。
    app.root.update_idletasks()
    app.root.update()
    hide_own_console()
    app.run()
    return 0


# --------------------------------------------------------------------------
# 7. 命令行
# --------------------------------------------------------------------------

def main(argv: Optional[Sequence[str]] = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if not raw:                                  # 双击 -> 图形界面
        return run_gui()

    ap = argparse.ArgumentParser(
        description="把双语译文搬进英文维基剧本的 ScriptDialog 项",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", help="双语纯文本（一行英文一行中文）")
    ap.add_argument("--ass", help="双语 ASS 字幕")
    ap.add_argument("--wiki", help="英文维基剧本 wikitext")
    ap.add_argument("--out", help="输出文件（默认 <wiki>.zh<ext>）")
    ap.add_argument("--report", help="报告文件（默认 <out>.report.md）")
    ap.add_argument("--check", action="store_true", help="只体检，不写任何文件")
    ap.add_argument("--strict", action="store_true", help="只接受精确匹配")
    ap.add_argument("--threshold", type=float, default=0.75, help="相似度阈值，默认 0.75")
    ap.add_argument("--window", type=int, default=6, help="跳过/前瞻窗口，默认 6")
    ap.add_argument("--max-merge", type=int, default=8, help="单片段最多合并条数，默认 8")
    ap.add_argument("--theme-window", type=float, default=60.0,
                    help="片头主题曲时间窗（秒），默认 60（仅 ASS）")
    ap.add_argument("--skip-before", type=float, default=0.0, help="裁掉该秒之前的字幕")
    ap.add_argument("--skip-after", type=float, default=0.0, help="裁掉该秒之后的字幕")
    ap.add_argument("--cjk-space", choices=["comma", "keep", "delete"], default="comma",
                    help="中文字幕内部空格的处理方式（默认逗号，keep 保留原样）")
    ap.add_argument("--dump-units", action="store_true", help="打印清洗后的句对")
    ap.add_argument("--dump-stage", action="store_true",
                    help="只列出剧本里的舞台文本（ScriptScene 与对白中的 [舞台提示]）后退出")
    ap.add_argument("--no-en", action="store_true",
                    help="不生成 {{ScriptDialogEN|原文}} 行（只留中文）")
    ap.add_argument("--en-template", default="ScriptDialogEN",
                    help="原文行使用的模板名，默认 ScriptDialogEN")
    ap.add_argument("--speaker", choices=["zh", "en", "keep"], default="zh",
                    help="讲述人姓名：zh=换成中文名（默认）| en=换成正式英文名 | keep=原样")
    ap.add_argument("--roster", default="", help="角色表路径，默认脚本同目录")
    ap.add_argument("--add-char", action="append", default=[], metavar="EN=译名",
                    help="临时补充本集角色，可重复")
    ap.add_argument("--save-chars", action="store_true",
                    help="把 --add-char 补的角色写回角色表")
    ap.add_argument("--overwrite", action="store_true", help="允许覆盖已存在的输出")
    ap.add_argument("--batch", metavar="DIR", help="批量模式：扫描目录里的 *.ass 自动配对")
    ap.add_argument("--out-dir", default="out", help="批量模式的输出目录，默认 out")
    args = ap.parse_args(raw)

    extra: dict = {}
    for item in args.add_char:
        if "=" in item:
            k, v = item.split("=", 1)
            if k.strip() and v.strip():
                extra[k.strip()] = v.strip()

    opt = Options(strict=args.strict, threshold=args.threshold, window=args.window,
                  max_merge=args.max_merge, theme_window=args.theme_window,
                  skip_before=args.skip_before, skip_after=args.skip_after,
                  cjk_space=args.cjk_space, emit_en=not args.no_en,
                  en_template=args.en_template, speaker_mode=args.speaker,
                  roster_path=args.roster, extra_chars=extra)

    if args.batch:
        return run_batch(args.batch, args.out_dir, opt, args.check)

    if args.dump_stage:                          # 只看舞台文本，不需要译文
        if not args.wiki:
            ap.error("--dump-stage 需要同时给 --wiki")
        text, _ = read_text(args.wiki)
        items = find_stage_texts(text)
        print(dump_stage_texts(items))
        print("\n共 %d 条（场景 %d / 对白提示 %d）"
              % (len(items), sum(1 for it in items if it.kind == "scene"),
                 sum(1 for it in items if it.kind == "dialog")))
        return 0

    if not args.wiki or not (args.text or args.ass):
        ap.error("需要 --wiki 加 --text（双语文本）或 --ass（字幕）；"
                 "不带任何参数运行会打开图形界面")
    if args.text and args.ass:
        ap.error("--text 与 --ass 只能给一个")

    src = args.text or args.ass
    units, dropped, pry = load_units(src, opt)
    res = process_units(units, dropped, args.wiki, opt,
                        os.path.basename(src), pry)

    if args.dump_units:
        print(dump_units(res["units"]))
        return 0

    print(summarize(res, opt))
    if args.check:
        print()
        for d in res["dialogs"]:
            if d.status in ("fuzzy", "partial", "unmatched"):
                print(f"  L{d.line} [{d.status}] {d.speaker}: {d.body[:70]}")
        return 0

    out = args.out or re.sub(r"(\.[^./\\]+)?$", ".zh.txt", args.wiki)
    if os.path.exists(out) and not args.overwrite:
        print(f"!! 输出已存在：{out}（加 --overwrite 覆盖）", file=sys.stderr)
        return 2
    with open(out, "w", encoding="utf-8-sig" if res["bom"] else "utf-8", newline="") as f:
        f.write(res["output"])

    rep = args.report or (out + ".report.md")
    with open(rep, "w", encoding="utf-8", newline="") as f:
        f.write(make_report(res, opt))

    if extra and args.save_chars:
        roster = res["roster"]
        for en, zh in extra.items():
            roster.add(en, zh)
        roster.save()
        print(f"-> 角色表已更新：{roster.path}")

    print(f"-> {out}")
    print(f"-> {rep}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
