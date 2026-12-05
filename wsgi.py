"""Point d’entrée WSGI optionnel pour Apache Lounge / mod_wsgi."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.api import app as application
