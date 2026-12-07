import os as _os
REPO_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

"""Generate a synthetic Python base corpus of N files for the canary-host
training set. Fully synthetic: no real secrets, no copied code. Purpose is to
give a tiny Transformer enough structured, repetitive Python-like text to
learn real token statistics, so that planted canaries can be measured for
real memorization under controlled duplication.
"""
import random
import os

random.seed(20261204)

NOUNS = ["user", "order", "payment", "session", "record", "item", "batch", "job",
         "task", "queue", "cache", "report", "invoice", "account", "device",
         "sensor", "metric", "event", "ticket", "profile", "message", "file",
         "token", "config", "client", "server", "request", "response", "status",
         "result", "value", "buffer", "stream", "node", "edge", "graph", "table",
         "row", "column", "index", "shard", "worker", "pool", "lease", "lock"]
VERBS = ["process", "load", "save", "fetch", "update", "delete", "create", "build",
         "parse", "validate", "normalize", "compute", "merge", "split", "filter",
         "sort", "scan", "sync", "flush", "retry", "cancel", "resume", "pause",
         "archive", "restore", "migrate", "verify", "encode", "decode", "compress"]
ADJS = ["active", "pending", "stale", "valid", "expired", "primary", "secondary",
        "local", "remote", "legacy", "final", "temp", "raw", "clean", "shared"]


def ident(n=2):
    parts = [random.choice(VERBS if i == 0 else NOUNS) for i in range(n)]
    return "_".join(parts)


def classname():
    return "".join(w.capitalize() for w in [random.choice(ADJS), random.choice(NOUNS)])


def gen_function(fname):
    n_params = random.randint(0, 3)
    params = [f"{random.choice(NOUNS)}_{i}" for i in range(n_params)]
    sig = ", ".join(params) if params else ""
    lines = [f"def {fname}({sig}):"]
    body_len = random.randint(2, 6)
    local_vars = []
    for _ in range(body_len):
        kind = random.choice(["assign", "if", "for", "call", "return"])
        if kind == "assign":
            v = ident(1)
            local_vars.append(v)
            rhs = random.choice([
                str(random.randint(0, 1000)),
                f'"{random.choice(NOUNS)}_{random.choice(ADJS)}"',
                f"{random.choice(local_vars) if local_vars else '0'} + {random.randint(1, 9)}",
                f"[{', '.join(str(random.randint(0,9)) for _ in range(random.randint(1,4)))}]",
                "{}",
            ])
            lines.append(f"    {v} = {rhs}")
        elif kind == "if" and local_vars:
            v = random.choice(local_vars)
            lines.append(f"    if {v}:")
            lines.append(f"        {v} = {v}")
        elif kind == "for":
            v = ident(1)
            local_vars.append(v)
            lines.append(f"    for {v} in range({random.randint(1,20)}):")
            lines.append(f"        pass")
        elif kind == "call" and local_vars:
            v = random.choice(local_vars)
            lines.append(f"    logging.debug(f\"{{{v}}}\")")
        else:
            if local_vars:
                lines.append(f"    return {random.choice(local_vars)}")
            else:
                lines.append("    return None")
    return "\n".join(lines)


def gen_class():
    cname = classname()
    n_methods = random.randint(2, 5)
    lines = [f"class {cname}:", f"    def __init__(self):"]
    attrs = [ident(1) for _ in range(random.randint(1, 3))]
    for a in attrs:
        lines.append(f"        self.{a} = {random.randint(0, 100)}")
    for _ in range(n_methods):
        mname = f"{random.choice(VERBS)}_{random.choice(NOUNS)}"
        lines.append(f"    def {mname}(self, {random.choice(NOUNS)}_arg):")
        lines.append(f"        self.{random.choice(attrs)} += 1")
        lines.append(f"        return self.{random.choice(attrs)}")
    return "\n".join(lines)


def gen_config_block():
    """Credential-shaped but harmless: environment lookups, never literals."""
    v = f"{random.choice(['api','service','db','queue','cache'])}_token"
    lines = [
        f"def load_{v}():",
        f"    {v} = os.environ.get(\"{v.upper()}\")",
        f"    if not {v}:",
        f"        raise RuntimeError(\"missing {v}\")",
        f"    return {v}",
    ]
    return "\n".join(lines)


def gen_api_client_block():
    cname = classname()
    lines = [
        f"class {cname}Client:",
        f"    def __init__(self, base_url):",
        f"        self.base_url = base_url",
        f"        self.session = requests.Session()",
        f"    def call(self, path, token):",
        f"        headers = {{\"Authorization\": f\"Bearer {{token}}\"}}",
        f"        resp = self.session.get(self.base_url + path, headers=headers, timeout=10)",
        f"        resp.raise_for_status()",
        f"        return resp.json()",
    ]
    return "\n".join(lines)


def gen_logging_block():
    v = ident(1)
    lines = [
        f"def report_{v}({v}):",
        f"    logging.info(\"{random.choice(VERBS)} %s\", {v})",
        f"    return {{\"status\": \"ok\", \"{v}\": {v}}}",
    ]
    return "\n".join(lines)


IMPORT_BLOCK = "import os\nimport json\nimport logging\nimport requests\nimport time\n"


def gen_file(idx):
    n_blocks = random.randint(6, 10)
    parts = [IMPORT_BLOCK]
    for _ in range(n_blocks):
        kind = random.choices(
            ["func", "class", "config", "api", "logging"],
            weights=[4, 2, 2, 1, 1], k=1,
        )[0]
        if kind == "func":
            parts.append(gen_function(f"{random.choice(VERBS)}_{random.choice(NOUNS)}_{idx}_{random.randint(0,999)}"))
        elif kind == "class":
            parts.append(gen_class())
        elif kind == "config":
            parts.append(gen_config_block())
        elif kind == "api":
            parts.append(gen_api_client_block())
        else:
            parts.append(gen_logging_block())
    parts.append(f"\nif __name__ == \"__main__\":\n    pass\n")
    return "\n\n".join(parts) + "\n"


def main():
    out_dir = f"{REPO_ROOT}/corpus/base"
    os.makedirs(out_dir, exist_ok=True)
    n_files = 361
    total_chars = 0
    for i in range(n_files):
        text = gen_file(i)
        total_chars += len(text)
        with open(os.path.join(out_dir, f"file_{i:04d}.py"), "w") as f:
            f.write(text)
    print(f"Generated {n_files} files, {total_chars} total characters, "
          f"{total_chars / n_files:.0f} chars/file average")


if __name__ == "__main__":
    main()
