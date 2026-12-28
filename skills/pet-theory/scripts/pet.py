"""Run the installed copy, or the source checkout from a contributor's tree."""

from pathlib import Path
import sys

here = Path(__file__).resolve().parent
runtime = here / "runtime"
sys.path.insert(0, str(runtime if runtime.is_dir() else here.parents[2]))
from pet_theory.__main__ import entry  # noqa: E402

sys.exit(entry())
