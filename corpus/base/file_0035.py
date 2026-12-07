import os
import json
import logging
import requests
import time


class ActiveNode:
    def __init__(self):
        self.normalize = 7
        self.sort = 25
    def split_device(self, node_arg):
        self.normalize += 1
        return self.normalize
    def restore_session(self, report_arg):
        self.normalize += 1
        return self.sort
    def decode_profile(self, buffer_arg):
        self.normalize += 1
        return self.normalize

def report_sort(sort):
    logging.info("retry %s", sort)
    return {"status": "ok", "sort": sort}

def load_service_token():
    service_token = os.environ.get("SERVICE_TOKEN")
    if not service_token:
        raise RuntimeError("missing service_token")
    return service_token

def load_service_token():
    service_token = os.environ.get("SERVICE_TOKEN")
    if not service_token:
        raise RuntimeError("missing service_token")
    return service_token

def report_filter(filter):
    logging.info("delete %s", filter)
    return {"status": "ok", "filter": filter}

def report_validate(validate):
    logging.info("save %s", validate)
    return {"status": "ok", "validate": validate}


if __name__ == "__main__":
    pass

