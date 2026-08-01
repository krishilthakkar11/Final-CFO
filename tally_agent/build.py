import os
import sys
import subprocess
import shutil

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(AGENT_DIR)
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")

def build_executable():
    print("=== Building TallySync Agent Standalone Executable ===")
    
    # Target entry point
    entry_point = os.path.join(AGENT_DIR, "tray_app.py")
    dist_dir = os.path.join(AGENT_DIR, "dist")
    build_dir = os.path.join(AGENT_DIR, "build")

    # PyInstaller command flags
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onedir",                       # Creates a single folder containing exe + binaries
        "--windowed",                     # Hide command prompt console window
        "--name=TallySync",
        f"--distpath={dist_dir}",
        f"--workpath={build_dir}",
        f"--add-data={os.path.join(BACKEND_DIR, 'run_tally_sync.py')};.",
        f"--add-data={os.path.join(BACKEND_DIR, 'app')};app",
        "--hidden-import=run_tally_sync",
        "--hidden-import=app",
        "--collect-all=app",
        "--hidden-import=pydantic_settings",
        "--hidden-import=pydantic",
        "--collect-all=pydantic_settings",
        "--collect-all=pydantic",

        "--hidden-import=pystray",
        "--hidden-import=PIL",
        "--hidden-import=plyer",
        "--hidden-import=plyer.platforms.win.notification",
        "--hidden-import=sqlalchemy",
        "--hidden-import=psycopg2",
        "--hidden-import=lxml",
        "--hidden-import=lxml.etree",
        "--hidden-import=requests",
        "--hidden-import=urllib3",
        entry_point
    ]


    print("Running command:", " ".join(cmd))
    result = subprocess.run(cmd, cwd=AGENT_DIR)
    
    if result.returncode == 0:
        output_folder = os.path.join(dist_dir, "TallySync")
        exe_path = os.path.join(output_folder, "TallySync.exe")
        print("\n=== BUILD SUCCESSFUL! ===")
        print(f"Executable folder: {output_folder}")
        print(f"Main executable: {exe_path}")
        print("\nTo give to your uncle:")
        print("1. Copy the entire 'dist/TallySync' folder to his PC.")
        print("2. Ensure a `.env` file with DATABASE_URL is in the same folder or configured.")
        print("3. Double-click TallySync.exe to run!")
    else:
        print("\n=== BUILD FAILED ===")
        sys.exit(1)

if __name__ == "__main__":
    build_executable()
