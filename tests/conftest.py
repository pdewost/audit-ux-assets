import sys
from pathlib import Path

# Allow `from scripts.X import Y` in tests
sys.path.insert(0, str(Path(__file__).parent.parent))
