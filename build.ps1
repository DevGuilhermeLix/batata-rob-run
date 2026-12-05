# Gera dist\BatataRobRun.exe
python -m pip install --quiet --upgrade pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name BatataRobRun app.py
