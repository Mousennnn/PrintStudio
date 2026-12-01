# Print Studio

[简体中文](README.md) · English

Print Studio is an offline desktop workstation for preparing files for print. Import PDFs, photos, and locally converted Office documents, arrange them on physical sheets, and export the result or send it to a system printer. The same workspace supports imposition, booklets, tiled posters, and labels.

The current source version is **1.0.0-rc.1**. It opens project container versions 1, 2, and 3. See the release gates for platform and physical-print verification. [Release gates](docs/development/release-gates.md)

![Print Studio workbench with the Field Notes example](docs/workbench.png)

## Run from source

Install Python 3.11 or newer, then run these commands from the cloned repository.

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[heic,office]"
.\.venv\Scripts\python.exe -m printstudio
```

**macOS and Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[heic]'
.venv/bin/python -m printstudio
```

After installation, Windows users can double-click `start-printstudio.cmd`. On macOS and Linux, run `sh ./start-printstudio.sh`. Add `--check` to either launcher to verify the Python environment. On Linux, if Qt reports a missing xcb dependency, install the Qt XCB runtime packages for your distribution. Debian and Ubuntu provide `libxcb-cursor0`.

Office import uses a local LibreOffice installation or, on Windows, Microsoft Office with the `office` extra. The operating system’s print driver supplies device-specific settings such as duplex and tray selection.

## Start a project

Open `examples/Field Notes.printstudio` to explore an editable project with bundled assets. For your own project, import files, place a source on the active sheet, and set the paper size and margins before generating pages. Save the project to keep it editable and export the finished sheets for print. [English quick start](docs/development/quick-start-en.md) · [User guide (Chinese)](docs/用户指南.md)

## Develop

```sh
python -m pip install -e ".[dev,heic]"
python -m ruff check
python -m pytest -q
```

The verification workflow runs lint and tests on Windows, macOS, and Linux. [Verification workflow](.github/workflows/verify.yml) · [Developer guide (Chinese)](docs/开发者扩展指南.md) · [Changelog](CHANGELOG.md)

Print Studio is licensed under the GNU Affero General Public License, version 3 or later. [License](LICENSE) · [Third-party dependencies (Chinese)](docs/第三方依赖.md)
