"""Release metadata and isolated beta profile paths (no game writes)."""
from pathlib import Path
VERSION = '1.0.0-rc5'


def beta_path(normal_path):
    # Separate sibling, never the live campaign database.
    normal_path = Path(normal_path)
    return normal_path.parent.with_name(normal_path.parent.name + '-BetaTest') / normal_path.name
