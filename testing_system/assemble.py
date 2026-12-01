"""Собирает рабочую копию HWorker из base/HWorker-main + наших фрагментов."""

import os
import shutil

BASE = os.path.join(os.getcwd(), "base", "HWorker-main")
WORK = os.path.join(os.getcwd(), "work", "HWorker-main")

if os.path.exists(os.path.join(os.getcwd(), "work")):
    shutil.rmtree(os.path.join(os.getcwd(), "work"))
shutil.copytree(BASE, WORK)

# объекты и модели дописываем в базовые файлы
with open(os.path.join(WORK, "hworker", "depot", "objects.py"), "a", encoding="utf-8") as f:
    f.write("\n\n" + open("objects.py", encoding="utf-8").read())
with open(os.path.join(WORK, "hworker", "depot", "database", "models.py"), "a", encoding="utf-8") as f:
    f.write("\n\n" + open("models.py", encoding="utf-8").read())

# Criteria: "in"
obj_path = os.path.join(WORK, "hworker", "depot", "objects.py")
text = open(obj_path, encoding="utf-8").read()
text = text.replace('"startswith": "startswith",', '"startswith": "startswith",\n        "in": "in_",')
open(obj_path, "w", encoding="utf-8").write(text)

# functions.py — полная замена
shutil.copy("functions.py", os.path.join(WORK, "hworker", "depot", "database", "functions.py"))

# экспорт store_many
for rel, old, new in [
    ("hworker/depot/database/__init__.py", "from .functions import store, search, delete", "from .functions import store, store_many, search, delete"),
    ("hworker/depot/__init__.py", "from .database import store, search, delete", "from .database import store, store_many, search, delete"),
]:
    p = os.path.join(WORK, rel)
    t = open(p, encoding="utf-8").read()
    t = t.replace(old, new)
    open(p, "w", encoding="utf-8").write(t)

# hworker/testing: ids + минимальные модули
os.makedirs(os.path.join(WORK, "hworker", "testing"), exist_ok=True)
shutil.copy("ids.py", os.path.join(WORK, "hworker", "testing", "ids.py"))
src = os.path.join(os.getcwd(), "testing_src")
for name in os.listdir(src):
    if name.endswith(".py"):
        shutil.copy(os.path.join(src, name), os.path.join(WORK, "hworker", "testing", name))

print("assembled", WORK)
