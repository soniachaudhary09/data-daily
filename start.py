"""Starts Data Daily on your own laptop. In VS Code, open this file and click the play button."""
import subprocess
import sys
from pathlib import Path

subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py", "--server.address", "localhost", "--server.port", "8700"],
               cwd=Path(__file__).parent)
