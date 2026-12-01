"""Añade la raíz del repositorio a sys.path para importar el paquete `circula`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
