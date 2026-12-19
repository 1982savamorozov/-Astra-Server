from pathlib import Path
root = Path(__file__).resolve().parents[2]
main = (root / "native-app/app/src/main/java/com/atomgroup/astraserver/MainActivity.kt").read_text()
protocol = (root / "native-app/app/src/main/java/com/atomgroup/astraserver/connection/ManagementProtocol.kt").read_text()
assert "if (operation.mutation) pending = operation else execute(operation)" in main
assert "pending?.let { operation ->" in main
dialog = main[main.index("pending?.let { operation ->"):]
assert "AlertDialog(" in dialog and "confirmButton" in dialog
confirm = dialog[dialog.index("confirmButton"):]
assert "execute(operation)" in confirm
assert "dismissButton" in dialog and "pending = null" in dialog
for operation in ("START_WATCHDOG", "STOP_WATCHDOG", "RESTART_WATCHDOG",
                  "START_BACKUP", "STOP_BACKUP", "RESTART_BACKUP",
                  "BACKUP_RUN", "RESTORE_STAGE"):
    marker = operation + '("'
    start = protocol.index(marker)
    line = protocol[start:protocol.index("\n", start)]
    assert "true" in line
print("MANAGEMENT_UI_CONFIRMATION_CONTRACT_PASS")
