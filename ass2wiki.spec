# -*- mode: python ; coding: utf-8 -*-
#
# PyInstaller 打包配置（Windows）
#
#   pyinstaller --noconfirm --clean ass2wiki.spec
#
# 关于外部文件：
#   * character_roster.json（标准译名表）**故意不打包进 exe**。
#     它是用户随时要补译名的数据文件，只有在磁盘上才能改、才能长期保存。
#     程序用 app_dir() 定位它（= 打包后 exe 所在目录），
#     所以 json 必须和 exe 放在同一目录 —— build_exe.bat 会自动复制过去。
#   * 图标是只读资源，塞进包里即可；程序用 bundle_dir() 从 _MEIPASS 取，
#     onefile 每次解包到临时目录也能找到。
#
# 想改成绿色版（onedir）？把 EXE(...) 里的 a.binaries / a.datas 挪到
# COLLECT(...) 即可，其余不用动。

a = Analysis(
    ['ass2wiki.py'],
    pathex=[],
    binaries=[],
    datas=[('ass2wiki.ico', '.'), ('ass2wiki.png', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['numpy', 'pandas', 'matplotlib', 'PyQt5', 'PySide6', 'PIL'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ass2wiki',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,                # 保留控制台：命令行参数才能用；
                                 # 双击启动时程序会自己把黑框藏掉（hide_own_console）
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['ass2wiki.ico'],
)
