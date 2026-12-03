@echo off
chcp 65001 >nul
REM ===========================================================================
REM  打包 ass2wiki.exe（Windows）
REM
REM  用法：双击本文件，或在本目录执行  build_exe.bat
REM
REM  产出：
REM    dist\ass2wiki.exe            单文件程序，发给别人也不用装 Python
REM    dist\character_roster.json   标准译名表，必须和 exe 放在同一目录
REM
REM  为什么角色表不进 exe：
REM    它是用户随时要补译名的数据文件，只有放在磁盘上才能改、才能长期保存。
REM    程序按「exe 所在目录」找它，界面里点「保存角色表」写的就是那份。
REM    少了这个 json 程序照样跑，但讲述人会全部保留英文。
REM ===========================================================================
setlocal
cd /d "%~dp0"

REM ---- 1. 找一个带 tkinter 的 Python（打包界面程序必须有 tcl/tk）----
set "PY="
python -c "import tkinter" >nul 2>&1 && set "PY=python"
if not defined PY (
    py -3 -c "import tkinter" >nul 2>&1 && set "PY=py -3"
)
if not defined PY (
    echo [X] 没找到带 tkinter 的 Python。
    echo     请安装官方 Python 安装包，并在安装时勾选 "tcl/tk and IDLE"。
    goto :fail
)
echo [1/4] 使用解释器：%PY%

REM ---- 2. PyInstaller ----
%PY% -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo [2/4] 没装 PyInstaller，正在安装...
    %PY% -m pip install --upgrade pyinstaller
    if errorlevel 1 goto :fail
) else (
    echo [2/4] PyInstaller 已就绪
)

REM ---- 3. 打包 ----
echo [3/4] 开始打包...
%PY% -m PyInstaller --noconfirm --clean ass2wiki.spec
if errorlevel 1 goto :fail

REM ---- 4. 把外置角色表放到 exe 旁边 ----
echo [4/4] 复制外置角色表...
copy /y "character_roster.json" "dist\character_roster.json" >nul
if errorlevel 1 goto :fail

echo.
echo 完成：dist\ass2wiki.exe
echo 发布时把 dist\character_roster.json 和 exe 放在同一目录，两个文件一起发。
exit /b 0

:fail
echo.
echo 打包失败，看上面的报错。
exit /b 1
