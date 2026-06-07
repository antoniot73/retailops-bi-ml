
"""
Orquestador de ajuste de errores ML para RetailOps BI.

Ejecuta el diagnóstico posterior al entrenamiento:
1. carga scores del modelo vigente;
2. analiza errores por banda;
3. evalúa múltiples umbrales;
4. calcula Top-K lift;
5. guarda reportes y tablas PostgreSQL.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final


CURRENT_FILE: Final[Path] = Path(__file__).resolve()
ML_DIR: Final[Path] = CURRENT_FILE.parent

if str(ML_DIR) not in sys.path:
    sys.path.append(str(ML_DIR))

from analyze_model_errors import main  # noqa: E402


if __name__ == "__main__":
    main()
