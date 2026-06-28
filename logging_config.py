import logging
import sys
from pathlib import Path

# Create a logs directory inside the project root if it does not exist
BASE_DIR = Path(__file__).resolve().parent
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

LOG_FILE = LOGS_DIR / "sparkiq.log"

# Define a formatter that includes timestamp, level, module, and message
FORMATTER = logging.Formatter(
    "%(asctime)s | %(levelname)-5s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# Configure the root logger
logger = logging.getLogger("vettiq")
logger.setLevel(logging.INFO)

# File handler (rotating could be added later)
file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
file_handler.setFormatter(FORMATTER)
logger.addHandler(file_handler)

# Stream handler for console output
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(FORMATTER)
logger.addHandler(console_handler)

# Avoid duplicate logs if other libraries also log to root
logger.propagate = False
