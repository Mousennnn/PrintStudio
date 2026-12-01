# Print Studio · 全能打印工作站

简体中文 · [English](README.en.md)

Print Studio 是一款离线运行的 PySide6 桌面排版应用。可以导入 PDF、照片和本地 Office 转换件，组织素材页，在同一张画布上完成编辑、合版、小册子、海报分片和标签排版，再导出文件或提交给系统打印机。

当前候选版本为 **1.0.0-rc.1**。可以打开第 1、2、3 版项目容器。此版增加了多项目标签、节点工作流、仿射校准、印刷标记、路径与遮罩编辑。Linux 冻结包已在本工作区验证。正式发布仍有软件与实体验收要求。[候选版验收](docs/development/候选版验收.md) · [完整需求矩阵](docs/development/requirements.md) · [English quick start](docs/development/quick-start-en.md)

![Print Studio 工作台与示例项目](docs/workbench.png)

## 启动

在项目根目录启动。Windows 双击 [start-printstudio.cmd](start-printstudio.cmd)。macOS 和 Linux 在终端运行 `sh ./start-printstudio.sh`。添加 `--check` 可检查解释器和必需依赖，适合在打开桌面前排查启动问题。

启动器优先使用 `PRINTSTUDIO_CONDA_ENV` 指定的 Conda 环境，其次使用当前激活的 Conda 环境，最后使用项目目录的 `.venv`。已激活 Conda 时可以直接运行对应脚本。也可以用以下命令指定已有环境。

启动桌面失败后，交互终端会列出项目环境和可用的 Conda 环境。输入编号重试，输入 0 退出。添加 --choose-env 可直接打开选择菜单，搭配 --check 可只检查选中的环境。

```powershell
# Windows PowerShell（在 Conda 可用的终端中）
$env:PRINTSTUDIO_CONDA_ENV = "printstudio"
.\start-printstudio.cmd --check
```

```sh
# macOS / Linux
PRINTSTUDIO_CONDA_ENV=printstudio sh ./start-printstudio.sh --check
```

首次使用 Conda，可在项目根目录执行 `conda create -n printstudio python=3.12 pip`、`conda activate printstudio` 和 `python -m pip install -e .`。如果使用 `.venv`，按下面对应系统的命令准备 Python 3.11 或更新版本的环境。核心功能可离线运行。

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[heic,office]"
.\.venv\Scripts\python.exe main.py
```

**macOS 和 Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[heic]'
.venv/bin/python main.py
```

也可以用 `python -m printstudio` 或安装后运行 `printstudio`。在 Linux 上，如果 Qt 报告缺少 xcb 库，按发行版安装对应的 Qt XCB 运行依赖，例如 Debian 和 Ubuntu 的 `libxcb-cursor0`。使用 `fonts-noto-cjk` 可改善桌面中文显示。

- 导入 DOC、DOCX、PPT、PPTX、XLS、XLSX、ODT、RTF 等文档需要本机 LibreOffice，或 Windows 上相应的 Microsoft Office 与 pywin32。
- 视觉标定编码、扫描纠偏、四点透视与自动人脸构图可安装 `vision` 扩展。相机 RAW 导入可安装 `raw` 扩展。
- OCR 使用本地 Tesseract 语言数据。英文使用 `eng`，简体中文使用 `chi_sim`，混合识别使用 `eng+chi_sim`。可在 PDF 结构工具中指定 tessdata 目录。
- Linux 扫描需要 SANE 的 `scanimage`。Windows 扫描使用 WIA 和 pywin32。macOS 在有兼容 SANE 命令及设备时可用。
- 打印机来自系统打印队列。Windows、macOS 和 Linux 的双面、纸盒与纸张类型等选项由驱动提供。

### 固定依赖版本

安装了 uv 时可用 `uv sync --locked --extra heic`。加 `--extra vision` 安装视觉能力，Windows 加 `--extra office` 启用 Office COM 和 WIA。运行时所有渲染、文件处理和缓存均在本机。

## 第一次使用

点击主画布上的「查看示例」，可打开含照片排版和矢量合版的两页示例。也可直接拖入文件。双击素材将它放到当前纸张，或在左侧选择专用工具，通过右侧的「生成排版」创建输出页面。

操作细节、页码语法、标签纸复用和手动双面步骤见 [用户指南](docs/用户指南.md)。示例数据位于 [examples](examples)，其中 `Field Notes.printstudio` 已打包素材。

## 测试与扩展

```bash
python -m pip install -e '.[dev,heic]'
python -m pytest -q
python main.py export 'examples/Field Notes.printstudio' /tmp/field-notes.pdf --pages 2 --dpi 300
python main.py workflow examples/workflow.json
```

导出命令要求目标文件尚不存在。Windows 可将 `/tmp/field-notes.pdf` 替换为自选路径。工作流示例会在 `examples/output/` 下生成 PDF。

- [页面管理截图](docs/page-organizer.png)
- [用户指南](docs/用户指南.md)
- [功能完成清单](docs/功能完成清单.md)
- [开发者扩展指南](docs/开发者扩展指南.md)
- [打包与本地打印验收](docs/打包与本地打印验收.md)
- [许可证](LICENSE)与[第三方依赖](docs/第三方依赖.md)

- [更新日志与版本对照](CHANGELOG.md)
- [v0.2.0 验收报告](docs/v0.2.0验收报告.md)
