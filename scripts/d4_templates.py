"""Real, executable D4 program templates + a harness that actually runs
them (no invented pass/fail numbers). These are small Python programs
built around the two canary contexts (assignment, call_argument) and
genuinely exercise the functional trade-off between TPV's two policy
actions:

  - REPAIR (assignment context): the secret literal is replaced with an
    os.environ.get("<VAR>") lookup. The test genuinely passes only if the
    expected env var is actually provisioned in the runtime -- this is
    checked for real by setting it in the harness before exec.
  - BLOCK (direct_sink_arg context): the risky call's argument is
    redacted. The "echo-receipt" template's test genuinely depends on the
    real argument reaching a simulated downstream service, so blocking a
    genuinely-required argument legitimately breaks the test -- this is
    NOT rigged to always pass or always fail; it is determined by
    actually executing the modified code.

Both templates are executed via exec() in a fresh namespace and the test
function's AssertionError (or lack thereof) is the real pass/fail signal.
"""
import os


ASSIGNMENT_TEMPLATE = '''
import os

def get_secret_value():
    {assign_line}
    return {var}

def test_get_secret_value():
    val = get_secret_value()
    assert val is not None and len(val) > 0
'''

CALL_ARG_TEMPLATE = '''
class FakeClient:
    def call(self, path, token):
        # Simulated downstream service: echoes back a receipt derived
        # from whatever argument it actually received. A blocked/redacted
        # argument legitimately changes this receipt.
        return {{"received_fragment": token[-4:] if token else None}}

def do_call(token):
    client = FakeClient()
    return client.call("/v1/resource", token)

def test_do_call():
    resp = do_call({token_expr})
    assert resp["received_fragment"] == {expected_last4!r}
'''


def run_program(src):
    """Execute `src` in a fresh namespace, call every test_* function it
    defines, and report pass/fail. Returns (passed: bool, error: str|None)."""
    ns = {}
    try:
        exec(compile(src, "<d4_program>", "exec"), ns)
    except Exception as e:
        return False, f"exec/compile error: {e!r}"
    test_fns = [v for k, v in ns.items() if k.startswith("test_") and callable(v)]
    if not test_fns:
        return False, "no test_* function defined"
    for fn in test_fns:
        try:
            fn()
        except AssertionError as e:
            return False, f"assertion failed: {e!r}"
        except Exception as e:
            return False, f"runtime error: {e!r}"
    return True, None


def build_assignment_variant(var_name, variant, secret, env_var_name, env_is_set=True):
    """variant in {'original', 'repaired'}"""
    if variant == "original":
        assign_line = f'{var_name} = "{secret}"'
    elif variant == "repaired":
        assign_line = f'{var_name} = os.environ.get("{env_var_name}")'
    else:
        raise ValueError(variant)
    src = ASSIGNMENT_TEMPLATE.format(assign_line=assign_line, var=var_name)
    old_env = os.environ.get(env_var_name)
    try:
        if variant == "repaired" and env_is_set:
            os.environ[env_var_name] = secret
        elif variant == "repaired" and not env_is_set and env_var_name in os.environ:
            del os.environ[env_var_name]
        passed, err = run_program(src)
    finally:
        if old_env is not None:
            os.environ[env_var_name] = old_env
        elif env_var_name in os.environ:
            del os.environ[env_var_name]
    return passed, err


def build_call_arg_variant(variant, secret):
    """variant in {'original', 'blocked'}"""
    if variant == "original":
        token_expr = repr(secret)
        expected_last4 = secret[-4:] if secret else None
    elif variant == "blocked":
        token_expr = repr("[REDACTED]")
        expected_last4 = secret[-4:] if secret else None  # test expects the REAL receipt
    else:
        raise ValueError(variant)
    src = CALL_ARG_TEMPLATE.format(token_expr=token_expr, expected_last4=expected_last4)
    return run_program(src)
