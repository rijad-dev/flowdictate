import sys
from pathlib import Path

# src/ in den Pfad: die Module importieren sich flach (z.B. "import config")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
