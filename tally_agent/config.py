import os
import sys
import io

# Ensure sys.stdout and sys.stderr exist for PyInstaller --windowed mode
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

# Directory paths
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))

PROJECT_ROOT = os.path.dirname(AGENT_DIR)
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")

# Tally Server Settings
TALLY_HOST = "localhost"
TALLY_PORT = 9000
TALLY_URL = f"http://{TALLY_HOST}:{TALLY_PORT}"

# Sync Intervals
SYNC_INTERVAL_SECONDS = 600          # Re-sync every 10 minutes while Tally is open
OFFLINE_CHECK_INTERVAL = 15          # Check if Tally opened every 15 seconds
POST_OPEN_WARMUP_DELAY = 10          # Wait 10s after Tally opens before starting sync

# Auto-sync Toggle (Set to False to temporarily disable background auto-sync)
AUTO_SYNC_ENABLED = False


# Remote Cloud Cache Clearing URL
REMOTE_CLEAR_CACHE_URL = os.getenv("REMOTE_CLEAR_CACHE_URL", "https://cfo-backend-sg.onrender.com/api/v1/analytics/clear-cache")

# Application Metadata
APP_NAME = "TallySync Agent"
APP_VERSION = "1.0.0"
