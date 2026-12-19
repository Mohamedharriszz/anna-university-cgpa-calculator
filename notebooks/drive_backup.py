"""Run in Google Colab. Mount Drive, ZIP the project and verify archive integrity."""
from google.colab import drive
from pathlib import Path
from datetime import datetime
import zipfile
PROJECT=Path('/content/anna-university-cgpa-calculator')
BACKUP_DIR=Path('/content/drive/MyDrive/Anna_University_CGPA_Backups')
drive.mount('/content/drive')
BACKUP_DIR.mkdir(parents=True,exist_ok=True)
stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
archive=BACKUP_DIR/f'anna-university-cgpa-calculator_{stamp}.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as zf:
 for path in PROJECT.rglob('*'):
  if path.is_file() and not any(x in path.parts for x in ('.git','.venv','__pycache__')): zf.write(path,path.relative_to(PROJECT.parent))
with zipfile.ZipFile(archive) as zf:
 bad=zf.testzip()
 if bad: raise RuntimeError(f'ZIP integrity failed at {bad}')
print(f'BACKUP VERIFIED: {archive} ({archive.stat().st_size:,} bytes)')
