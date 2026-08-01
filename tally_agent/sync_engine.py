import os
import sys
import socket
import logging
import urllib.request
import datetime

# Ensure parent and backend directories are in python path
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(AGENT_DIR)
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")

if getattr(sys, 'frozen', False):
    bundle_dir = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    if bundle_dir not in sys.path:
        sys.path.insert(0, bundle_dir)

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from config import TALLY_HOST, TALLY_PORT, REMOTE_CLEAR_CACHE_URL
import run_tally_sync


# Set up logging
LOG_FILE = os.path.join(AGENT_DIR, "tally_sync.log")
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

def is_tally_running(host: str = TALLY_HOST, port: int = TALLY_PORT, timeout: float = 1.0) -> bool:
    """
    Checks whether Tally Prime is active on the local HTTP port (localhost:9000).
    Fast & lightweight TCP connection check (~5ms).
    """
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (ConnectionRefusedError, socket.timeout, OSError):
        return False

def run_agent_sync(log_callback=None) -> dict:
    """
    Executes a full Tally sync cycle using the backend sync framework.
    Returns a dictionary summarizing the sync status.
    """
    def log(msg):
        logging.info(msg)
        print(f"[TallySync] {msg}")
        if log_callback:
            try:
                log_callback(msg)
            except Exception:
                pass

    if not is_tally_running():
        log("Tally Prime is offline. Aborting sync cycle.")
        return {"success": False, "reason": "Tally offline", "timestamp": datetime.datetime.now().isoformat()}

    log("Starting Tally synchronization cycle...")
    start_time = datetime.datetime.now()

    try:
        # Import run_tally_sync dynamically to catch any backend dependencies
        import run_tally_sync
        
        # Execute the sync process
        run_tally_sync.run_sync()

        duration = (datetime.datetime.now() - start_time).total_seconds()
        log(f"Tally sync completed successfully in {duration:.1f} seconds.")

        # Attempt to purge live Render cloud cache asynchronously so sync notification triggers immediately
        def _purge_remote_caches():
            try:
                from app.core.db import SessionLocal
                from app.models.company import Company
                db = SessionLocal()
                companies = db.query(Company).filter(Company.is_active == True).all()
                for comp in companies:
                    try:
                        remote_url = f"{REMOTE_CLEAR_CACHE_URL}?company_id={comp.company_id}"
                        req = urllib.request.Request(remote_url, method="POST")
                        with urllib.request.urlopen(req, timeout=3):
                            log(f"Remote cloud RAM cache cleared for {comp.name}.")
                    except Exception:
                        pass
                db.close()
            except Exception:
                pass

        threading.Thread(target=_purge_remote_caches, daemon=True).start()


        return {
            "success": True,
            "duration_seconds": duration,
            "timestamp": datetime.datetime.now().isoformat(),
            "reason": None
        }

    except Exception as e:
        log(f"ERROR during Tally sync cycle: {e}")
        return {
            "success": False,
            "reason": str(e),
            "timestamp": datetime.datetime.now().isoformat()
        }

if __name__ == "__main__":
    print(f"Checking Tally Prime status on {TALLY_HOST}:{TALLY_PORT}...")
    if is_tally_running():
        print("Tally Prime is ONLINE! Running sync...")
        res = run_agent_sync()
        print("Result:", res)
    else:
        print("Tally Prime is OFFLINE.")
