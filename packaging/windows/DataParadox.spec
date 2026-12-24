# Native Windows build; one-folder bundle with GUI and console-protocol worker.
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files,collect_submodules,copy_metadata
from dataparadox.desktop import DESKTOP_VERSION
root=Path(SPECPATH).parents[1]
datas=collect_data_files('dataparadox')+collect_data_files('tzdata')
for package in ('dataparadox','PySide6','PySide6_Addons','PySide6_Essentials','shiboken6','pyqtgraph','polars','pydantic','scipy','numpy','jsonschema','PyYAML','typer','rich','tzdata'):
    datas+=copy_metadata(package,recursive=True)
import json,platform,subprocess
build_info=root/'build/metadata/build-info.json';build_info.parent.mkdir(parents=True,exist_ok=True)
build_info.write_text(json.dumps({'desktop_version':DESKTOP_VERSION,'engine_version':__import__('dataparadox').__version__,'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'build_platform':platform.platform(),'python':platform.python_version()},indent=2),encoding='utf-8')
datas.append((str(build_info),'dataparadox/desktop/assets'))
a=Analysis([str(root/'src/dataparadox/desktop/launcher.py')],pathex=[str(root/'src')],binaries=[],datas=datas,
           hiddenimports=collect_submodules('dataparadox')+collect_submodules('tzdata')+['PySide6.QtTest'],excludes=['tkinter','matplotlib','IPython','pytest'],noarchive=False)
pyz=PYZ(a.pure)
import sys
version=None
if sys.platform=='win32':
    from PyInstaller.utils.win32.versioninfo import VSVersionInfo,FixedFileInfo,StringFileInfo,StringTable,StringStruct,VarFileInfo,VarStruct
    numbers=tuple(map(int,DESKTOP_VERSION.split('.')))+(0,)
    version=VSVersionInfo(ffi=FixedFileInfo(filevers=numbers,prodvers=numbers,mask=0x3f,flags=0,OS=0x40004,fileType=1,subtype=0,date=(0,0)),kids=[StringFileInfo([StringTable('040904B0',[StringStruct('CompanyName','DataParadox'),StringStruct('FileDescription','DataParadox Desktop'),StringStruct('FileVersion',DESKTOP_VERSION),StringStruct('ProductName','DataParadox Desktop'),StringStruct('ProductVersion',DESKTOP_VERSION)])]),VarFileInfo([VarStruct('Translation',[1033,1200])])])
gui=EXE(pyz,a.scripts,[],exclude_binaries=True,name='DataParadox',debug=False,strip=False,upx=False,console=False,version=version)
worker=EXE(pyz,a.scripts,[],exclude_binaries=True,name='DataParadoxWorker',debug=False,strip=False,upx=False,console=True,version=version)
cli=EXE(pyz,a.scripts,[],exclude_binaries=True,name='DataParadoxCLI',debug=False,strip=False,upx=False,console=True,version=version)
coll=COLLECT(gui,worker,cli,a.binaries,a.datas,strip=False,upx=False,name='DataParadox')
