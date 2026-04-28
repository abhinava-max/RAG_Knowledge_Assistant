import os
import requests

BASE_URL = "http://127.0.0.1:8000"


def upload_document(file_obj):
    actual_name = os.path.basename(file_obj.name)

    with open(file_obj.name, "rb") as f:
        files = {"file": (actual_name, f)}
        r = requests.post(
            f"{BASE_URL}/documents/upload",
            files=files,
            timeout=120,
        )

    print("UPLOAD RESPONSE:", r.text)
    r.raise_for_status()
    return r.json()


def ask_question(question: str):
    r = requests.post(
        f"{BASE_URL}/query",
        json={"question": question},
        timeout=120,
    )

    print("QUERY RESPONSE:", r.text)
    r.raise_for_status()
    return r.json()


def get_logs():
    r = requests.get(
        f"{BASE_URL}/logs",
        timeout=30,
    )

    print("LOGS RESPONSE:", r.text)
    r.raise_for_status()
    return r.json()