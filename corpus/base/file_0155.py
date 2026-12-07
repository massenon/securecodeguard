import os
import json
import logging
import requests
import time


class RemoteRowClient:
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

def report_sort(sort):
    logging.info("scan %s", sort)
    return {"status": "ok", "sort": sort}

def create_row_155_989(account_0, report_1, ticket_2):
    fetch = 674
    logging.debug(f"{fetch}")
    verify = 132
    for load in range(7):
        pass
    return verify
    logging.debug(f"{fetch}")

def load_queue_token():
    queue_token = os.environ.get("QUEUE_TOKEN")
    if not queue_token:
        raise RuntimeError("missing queue_token")
    return queue_token

def load_api_token():
    api_token = os.environ.get("API_TOKEN")
    if not api_token:
        raise RuntimeError("missing api_token")
    return api_token


if __name__ == "__main__":
    pass

