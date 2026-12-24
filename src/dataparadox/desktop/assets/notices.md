# Dependency and license notices

The repository owner has not specified a project source license. This document does not assign one or relicense the engine.

Standalone builds preserve the installed distributions' metadata and license files beside the bundled runtime. Exact versions are in the package `build-dependencies.txt`, Settings and build info. Review the packaged distribution metadata for the complete terms, including transitive dependencies and SciPy/NumPy's bundled library notices.

| Component | Upstream licensing information / source |
|---|---|
| PySide6 / Qt / Shiboken | LGPL/GPL/commercial terms, depending on component; https://doc.qt.io/qtforpython-6/licenses.html ; https://code.qt.io/pyside/pyside-setup.git/ |
| PyQtGraph | MIT; https://github.com/pyqtgraph/pyqtgraph |
| Polars | MIT; https://github.com/pola-rs/polars |
| SciPy | BSD; bundled third-party licenses also apply; https://github.com/scipy/scipy |
| NumPy | BSD; bundled third-party licenses also apply; https://github.com/numpy/numpy |
| Pydantic | MIT; https://github.com/pydantic/pydantic |
| PyYAML | MIT; https://github.com/yaml/pyyaml |
| jsonschema / referencing / rpds-py | MIT; see their distribution metadata and https://github.com/python-jsonschema |
| Typer / Rich | MIT; https://github.com/fastapi/typer ; https://github.com/Textualize/rich |
| tzdata | Apache-2.0 package / IANA timezone data notices; https://github.com/python/tzdata |
| CPython | PSF and included component notices; https://www.python.org/psf/license/ |
| PyInstaller bootloader | GPL with distribution exception; https://pyinstaller.org/en/stable/license.html |
| Inno Setup installer | See compiler terms; https://jrsoftware.org/isinfo.php |

Qt is shipped as separate runtime libraries in the complete folder, without application-level restrictions on replacing those libraries. No Qt source modifications are made. Keep notices with redistribution and satisfy the applicable upstream license requirements.
