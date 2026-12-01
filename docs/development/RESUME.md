# 恢复 Print Studio 开发

## 当前检查点

源码版本为 1.0.0-rc.1。工作区缺少 Git 元数据，可用上级目录发布的 rc.1 源码 ZIP 比对。本轮文件和命令见 [机器状态](progress.json)。

补齐锁定测试依赖后，执行 DOCX 画布双击、撤销重做、V3 保存重开、PDF 可搜索输出的离屏回归。修复后复跑 328 项现有测试和 286 项历史回归，继续完成 DOCX 主题字体、图文和跨页表格，再恢复历史 A1-01 嵌套组。

当前 Windows 缺少符合锁约束的 PyMuPDF 和 qrcode。安装至临时测试环境后，从项目根目录运行以下命令。若仍缺 0.2.0 原始源码包，性能报告只记录当前版本结果。

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m pytest -q tests/test_editable_documents.py
python -m pytest -q tests/test_desktop.py -k editable_docx
python -m pytest -q
python -m scripts.benchmark --warmups 3 --runs 20 --profile rc1.prof
```

## 上一轮验收记录

- 目标阶段 0.3.0
- 当前工作项 A1-01
- 最近检查点 1.0.0-rc.1 本地构建、数据编辑、高清 TIFF 及输出复验
- 当前源码版本见 `printstudio/__init__.py`
- Git 检查点 工作区没有 Git 元数据
- 最新验证 328 项当前测试和 286 项历史回归通过。Ruff、离线依赖锁、Linux 冻结导出通过。

## 下一步

继续 A1-01 的嵌套组。先加入父子矩阵与旋转组解组的物理位置回归，再接通画布拖动、保存、撤销、预览和导出。候选版交付证据见 docs/development/候选版验收.md。

## 最近修改

- `printstudio/record_table.py`
- `printstudio/tiff_stream.py`
- `printstudio/workflow_graph.py`
- `tests/test_desktop.py`
- `tests/test_release_integration.py`
- `docs/development/候选版验收.md`
- `docs/development/validation/frozen-output.txt`

## 复验命令

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
.venv/bin/ruff check .
uv lock --check --offline
```

原项目目录没有 Git 元数据。旧版发行包和样例保留，可用来区分已有源码与本轮变更。检查[发布门槛](release-gates.md)、[需求矩阵](requirements.md)与[机器状态](progress.json)后继续执行。外部设备、平台和未完成软件项分别记录。
