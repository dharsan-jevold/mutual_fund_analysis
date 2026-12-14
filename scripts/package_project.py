"""Package explicit deliverable directories; never include environment secrets."""
from pathlib import Path
import zipfile

root=Path(__file__).resolve().parents[1]
target=root/'mutual-fund-analytics.zip'
paths=[]
for name in ['src','tests','scripts','pages','notebooks','data','reports','.21st','.streamlit']:
    paths.extend(p for p in (root/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
paths.extend(root/name for name in ['app.py','requirements.txt','.env.example','.gitignore','README.md'])
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(paths):
        z.write(p,'mutual-fund-analytics/'+p.relative_to(root).as_posix())
print(f'Packaged {len(paths)} files; {target.stat().st_size/1e6:.2f} MB: {target.name}')
