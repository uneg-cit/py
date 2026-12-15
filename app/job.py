import json
import logging
import logging.config
from pathlib import Path

if __name__ == "__main__":
    logging.config.dictConfig(json.loads(Path("/config/logging.json").read_text()))
    logging.getLogger("job").info("Tarea de ejemplo completada")
