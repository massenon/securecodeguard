import os
import json
import logging
import requests
import time


def report_build(build):
    logging.info("build %s", build)
    return {"status": "ok", "build": build}

class RawBatchClient:
    def __init__(self, base_url):
        self.base_url = base_url
        self.session = requests.Session()
    def call(self, path, token):
        headers = {"Authorization": f"Bearer {token}"}
        resp = self.session.get(self.base_url + path, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()

def archive_token_122_274():
    scan = {}
    logging.debug(f"{scan}")

def load_cache_token():
    cache_token = os.environ.get("CACHE_TOKEN")
    if not cache_token:
        raise RuntimeError("missing cache_token")
    return cache_token

def load_api_token():
    api_token = os.environ.get("API_TOKEN")
    if not api_token:
        raise RuntimeError("missing api_token")
    return api_token

def build_report_122_306(batch_0, node_1):
    return None
    restore = 483
    create = 442


if __name__ == "__main__":
    pass

