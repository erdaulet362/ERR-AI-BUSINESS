import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parent
output = root / "public"
data = json.loads((root / "designs.json").read_text())
for design in data:
    for key in ("demo", "img"):
        if not (root / design[key]).is_file():
            raise FileNotFoundError(design[key])

output.mkdir(exist_ok=True)
shutil.copytree(root / "designs", output / "designs", dirs_exist_ok=True)
catalog = (root / "catalog.html").read_text()
payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
(output / "index.html").write_text(catalog.replace("__VERIFIED_DATA__", payload))
(output / "verified.json").write_text(payload)
