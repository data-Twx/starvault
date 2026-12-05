"""Lance une mise à jour manuelle StarVault."""
from pathlib import Path
import os
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
load_dotenv(ROOT / ".env", encoding="utf-8")
os.environ.setdefault("DATA_DIR", "./data")
from app.updater import main
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    main()
