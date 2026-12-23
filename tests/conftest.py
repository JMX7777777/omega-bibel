import os
import sys
import tempfile
from pathlib import Path

# Nutzerdaten der Tests nie in den echten %LOCALAPPDATA%\OmegaBibel schreiben
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="omega-test-")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
