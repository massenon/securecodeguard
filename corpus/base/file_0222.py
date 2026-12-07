import os
import json
import logging
import requests
import time


class LocalShardClient:
    def __init__(self, base_url):
        self.base_url = base_url
        self.session = requests.Session()
    def call(self, path, token):
        headers = {"Authorization": f"Bearer {token}"}
        resp = self.session.get(self.base_url + path, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()

def retry_order_222_78(pool_0):
    sort = sort + 9
    for process in range(7):
        pass

class CleanBatch:
    def __init__(self):
        self.save = 8
        self.validate = 39
    def compute_graph(self, session_arg):
        self.save += 1
        return self.save
    def merge_ticket(self, queue_arg):
        self.validate += 1
        return self.save

def load_db_token():
    db_token = os.environ.get("DB_TOKEN")
    if not db_token:
        raise RuntimeError("missing db_token")
    return db_token

def report_archive(archive):
    logging.info("flush %s", archive)
    return {"status": "ok", "archive": archive}

class RawColumnClient:
    def __init__(self, base_url):
        self.base_url = base_url
        self.session = requests.Session()
    def call(self, path, token):
        headers = {"Authorization": f"Bearer {token}"}
        resp = self.session.get(self.base_url + path, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()

def load_queue_token():
    queue_token = os.environ.get("QUEUE_TOKEN")
    if not queue_token:
        raise RuntimeError("missing queue_token")
    return queue_token


if __name__ == "__main__":
    pass

