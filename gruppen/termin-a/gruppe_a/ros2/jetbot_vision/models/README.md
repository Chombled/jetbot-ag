# Modellgewichte

Hier liegt `best.pt`, das trainierte YOLO26n-Modell aus
`gruppen/termin-a/gruppe_a/Sumo_CNN/train.py` (eine Klasse: `jetbot`).

Modelldateien (`*.pt`, `*.onnx`, `*.engine`) stehen in der `.gitignore`
dieses Pakets, die Gewichte sind also **nicht** im Repo.
Nach dem Klonen `best.pt` hierher kopieren, dann `colcon build`:
`yolo_follow.launch.py` nimmt diese Datei automatisch.
