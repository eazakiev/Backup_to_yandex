import os
import requests
import urllib.parse
from datetime import datetime

# === НАСТРОЙКИ ===
YANDEX_TOKEN = "xxxxxxxxxxxxxxxxxxxxxxx"  # вставьте сюда свой токен
LOCAL_DIR = "/home/evgeny/My_docks/It/1-DevOps/for_backup_to_yandex"
YANDEX_PATH = "8-MyWork/Backup"    # папка на Яндекс.Диске

headers = {"Authorization": f"OAuth {YANDEX_TOKEN}"}

# Счётчики
uploaded_count = 0
skipped_count = 0

def file_exists_and_same(local_path, yandex_path):
    """Проверяет, есть ли файл на Я.Диске и совпадает ли размер и время"""
    url = "https://cloud-api.yandex.net/v1/disk/resources"
    encoded_path = urllib.parse.quote(yandex_path, safe="/")
    params = {"path": encoded_path}
    r = requests.get(url, headers=headers, params=params)

    if r.status_code == 404:
        return False  # файла нет
    if r.status_code != 200:
        return False  # ошибка API — грузим заново

    info = r.json()
    if "size" not in info:
        return False

    # Сравним размер
    local_size = os.path.getsize(local_path)
    if local_size != info["size"]:
        return False

    # Сравним дату (с точностью до секунд)
    local_mtime = int(os.path.getmtime(local_path))
    remote_mtime = int(datetime.fromisoformat(info["modified"].replace("Z", "+00:00")).timestamp())
    if abs(local_mtime - remote_mtime) > 2:
        return False

    return True

def upload_file(local_path, yandex_path):
    """Загружает файл на Яндекс.Диск"""
    global uploaded_count, skipped_count

    if file_exists_and_same(local_path, yandex_path):
        print(f"[SKIP] {local_path} (не изменился)")
        skipped_count += 1
        return

    url = "https://cloud-api.yandex.net/v1/disk/resources/upload"
    encoded_path = urllib.parse.quote(yandex_path, safe="/")
    params = {"path": encoded_path, "overwrite": "true"}

    # Получаем ссылку для загрузки
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    upload_url = response.json()["href"]

    # Загружаем файл
    with open(local_path, "rb") as f:
        r = requests.put(upload_url, files={"file": f})
        r.raise_for_status()
    uploaded_count += 1
    print(f"[OK] {local_path} → {yandex_path}")

def main():
    global uploaded_count, skipped_count
    uploaded_count = 0
    skipped_count = 0

    for root, dirs, files in os.walk(LOCAL_DIR):
        for file in files:
            local_path = os.path.join(root, file)
            relative_path = os.path.relpath(local_path, LOCAL_DIR)
            yandex_file_path = f"{YANDEX_PATH}/{relative_path}"
            upload_file(local_path, yandex_file_path)

    # Итог после запуска
    print(f"\n=== РЕЗУЛЬТАТ ===")
    print(f"Файлов загружено: {uploaded_count}")
    print(f"Файлов пропущено: {skipped_count}")

if __name__ == "__main__":
    main()

