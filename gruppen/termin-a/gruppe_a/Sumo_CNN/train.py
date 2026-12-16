"""
Training eines YOLO26-Nano-Modells, das andere JetBots im Kamerabild erkennt.

Ablauf:
  1. Vortrainiertes YOLO26n-Modell laden (kennt schon allgemeine Objekte)
  2. Mit unserem Roboflow-Datensatz weitertrainieren ("Fine-Tuning")
  3. Das beste Modell auf dem Test-Split bewerten (Bilder, die das Modell
     beim Training nie gesehen hat)

Start (aus dem Repo-Root, mit aktivierter .venv):
    python gruppen/termin-a/gruppe_a/Sumo_CNN/train.py              # volles Training
    python gruppen/termin-a/gruppe_a/Sumo_CNN/train.py --epochs 1   # kurzer Testlauf

Die .venv gehört nach gruppen/termin-a/gruppe_a/.venv: Nur dort ignoriert git sie
(siehe gruppe_a/.gitignore). Anlegen einmalig mit:
    python3 -m venv gruppen/termin-a/gruppe_a/.venv
"""

import argparse
from pathlib import Path

from ultralytics import YOLO

# ---------------------------------------------------------------------------
# Parameter – hier anpassen
# ---------------------------------------------------------------------------
MODEL = "yolo26n.pt"      # Nano-Variante: klein und schnell -> passt auf den Jetson Nano
IMGSZ = 640               # Bildgröße beim Training (Pixel). Unsere Bilder sind 512x512.
EPOCHS = 100              # Wie oft das Modell den kompletten Datensatz durchläuft
BATCH = 16                # Wie viele Bilder gleichzeitig verarbeitet werden
DEVICE = "mps"            # "mps" = Apple-Silicon-GPU, "cpu" = Prozessor, 0 = NVIDIA-GPU
RUN_NAME = "jetbot_yolo26n"  # Name des Ergebnisordners unter runs/

# ---------------------------------------------------------------------------
# Pfade – relativ zu dieser Datei, damit das Skript von überall startbar ist
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent              # Ordner Sumo_CNN/
DATA_YAML = SCRIPT_DIR / "NVIDIA JetBot" / "data.yaml"    # Datensatz-Beschreibung
PROJECT_DIR = SCRIPT_DIR / "runs"                         # Hier landen die Ergebnisse
BASE_MODEL = SCRIPT_DIR / MODEL      # Download landet hier statt im aktuellen Ordner


def main():
    # Kommandozeilen-Argumente: erlauben, Epochen/Name ohne Codeänderung zu setzen
    parser = argparse.ArgumentParser(description="YOLO26n auf JetBot-Datensatz trainieren")
    parser.add_argument("--epochs", type=int, default=EPOCHS, help="Anzahl Epochen")
    parser.add_argument("--name", default=RUN_NAME, help="Name des Run-Ordners")
    args = parser.parse_args()

    if not DATA_YAML.exists():
        raise FileNotFoundError(f"data.yaml nicht gefunden: {DATA_YAML}")

    # 1. Vortrainiertes Modell laden (wird beim ersten Mal automatisch heruntergeladen)
    model = YOLO(str(BASE_MODEL))

    # 2. Training
    results = model.train(
        data=str(DATA_YAML),
        imgsz=IMGSZ,
        epochs=args.epochs,
        batch=BATCH,
        device=DEVICE,
        project=str(PROJECT_DIR),
        name=args.name,
    )

    # 3. Bestes Modell (höchste Validierungs-Genauigkeit) auf dem Test-Split prüfen
    best_weights = Path(results.save_dir) / "weights" / "best.pt"
    best_model = YOLO(best_weights)
    metrics = best_model.val(
        data=str(DATA_YAML),
        split="test",          # Test-Bilder statt Validierungs-Bilder verwenden
        imgsz=IMGSZ,
        batch=BATCH,
        device=DEVICE,
        project=str(PROJECT_DIR),
        name=f"{args.name}_test",
    )

    # mAP50:    Treffer zählt, wenn die Box zu >= 50 % mit der echten Box überlappt
    # mAP50-95: Durchschnitt über strengere Überlappungen (50 %..95 %) -> härtere Note
    print("\n===== Ergebnis auf dem Test-Split =====")
    print(f"mAP50:     {metrics.box.map50:.3f}")
    print(f"mAP50-95:  {metrics.box.map:.3f}")
    print(f"Bestes Modell: {best_weights}")


# Wichtig auf macOS: Die Daten-Lade-Prozesse starten das Skript neu.
# Ohne diese Abfrage würde das Training sich selbst mehrfach starten.
if __name__ == "__main__":
    main()
