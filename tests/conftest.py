import os
import sys
import tempfile
from pathlib import Path

# Nutzerdaten der Tests nie in den echten %LOCALAPPDATA%\OmegaBibel schreiben
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="omega-test-")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

# Test-Ordner im Projekt (pytest.ini --basetemp=ausgabe/pytest): der Windows-Temp-Ordner war ab und zu gesperrt
(Path(__file__).resolve().parent.parent / "ausgabe").mkdir(exist_ok=True)
