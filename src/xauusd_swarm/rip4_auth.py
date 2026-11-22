"""RIP-4 — the recorded founder RUN authorisation (OD-S9-29: «لا RUN بدون إذن منفصل»). SYNTHETIC ONLY.

The registered RIP-4 test seed 6461 (order) is used by `rip4_run.run` only after this check passes. Same rule as
RIP-3 (`rip3_auth`, OD-S9-17, FL-044/045/049), on a separate registry and heading so that no RIP-3 authorisation can
open RIP-4 and the reverse:
- registry `docs/research/RIP4_RUN_AUTHORISATIONS.json` in the committed HEAD, exactly one entry with keys
  {id, sets, approved_commit, approved_tree}, sets == ["test"];
- `docs/DECISIONS.md` in HEAD: exactly one H2 heading '## Founder authorisation <id> — …' containing 'RIP-4 RUN',
  whose section holds exactly one line 'scope sha256: <hash of the entry>' (rip3_auth.scope_sha256);
- HEAD descends from the approved commit and differs from it only in those two files; the entry and the section are
  unchanged since the one-parent commit that added them together;
- clean working tree; OMP/OPENBLAS/MKL_NUM_THREADS exactly "1".
No such entry exists at the BUILD (none is created by Claude). Limit: code in the same process can replace these
functions; the check closes the public call path, it is not a sandbox."""
import json
import os
import re
from pathlib import Path

from . import rip3_auth as A3

REGISTRY = "docs/research/RIP4_RUN_AUTHORISATIONS.json"
DECISIONS = A3.DECISIONS
ALLOWED_AFTER_APPROVAL = {REGISTRY, DECISIONS}
RUN_SETS = ("test",)
MARK = "RIP-4 RUN"
_H2 = re.compile(r"## Founder authorisation (\S+) — ")


class AuthorisationError(SystemExit):
    pass


def _heads(lines):
    return [(n, (_H2.match(ln).group(1) if _H2.match(ln) else None)) for n, ln in enumerate(lines)
            if re.match(r"#{1,6}[ \t]", ln) and MARK in ln]


def decision_section(text, auth_id):
    lines = text.splitlines()
    st = [n for n, h in _heads(lines) if h == auth_id]
    if len(st) != 1:
        return None
    end = next((i for i in range(st[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[st[0]:end]).rstrip()


def _entry(text, auth_id):
    try:
        es = [e for e in json.loads(text).get("authorisations", []) if isinstance(e, dict) and e.get("id") == auth_id]
    except (ValueError, AttributeError, TypeError):
        return None
    return es[0] if len(es) == 1 else None


def check_authorisation(root, auth_id):
    root = Path(root)
    if not isinstance(auth_id, str) or not auth_id:
        raise AuthorisationError("seed 6461 needs the founder's recorded RIP-4 RUN authorisation identifier")
    reg = A3._at(root, "HEAD", REGISTRY)
    if reg is None:
        raise AuthorisationError(f"RIP-4 authorisation registry missing in HEAD: {REGISTRY}")
    e = _entry(reg, auth_id)
    if e is None:
        raise AuthorisationError(f"authorisation {auth_id!r} is not recorded exactly once in {REGISTRY}")
    if set(e) != set(A3.SCOPE_KEYS) or e.get("sets") != list(RUN_SETS):
        raise AuthorisationError(f"authorisation {auth_id}: keys must be {A3.SCOPE_KEYS} and sets {list(RUN_SETS)}")
    for k in ("approved_commit", "approved_tree"):
        if not (isinstance(e[k], str) and re.fullmatch(r"[0-9a-f]{40}", e[k])):
            raise AuthorisationError(f"authorisation {auth_id}: {k} is not a full 40-hex id")
    dec = A3._at(root, "HEAD", DECISIONS) or ""
    sec = decision_section(dec, auth_id)
    if sec is None:
        raise AuthorisationError(f"authorisation {auth_id} has no single '{MARK}' H2 heading in docs/DECISIONS.md")
    h = A3.scope_sha256(e)
    if [ln for ln in sec.splitlines() if ln.startswith("scope sha256:")] != [f"scope sha256: {h}"]:
        raise AuthorisationError(f"the section of {auth_id} must state exactly 'scope sha256: {h}'")
    for n, hid in _heads(dec.splitlines()):
        if hid is None or _entry(reg, hid) is None:
            raise AuthorisationError(f"'{MARK}' heading without the accepted form or a registry entry (line {n + 1})")
    c, t = e["approved_commit"], e["approved_tree"]
    rc, tt = A3._git(root, "rev-parse", f"{c}^{{tree}}")
    if rc != 0 or tt != t:
        raise AuthorisationError(f"approved commit {c} not found or its tree is not {t}")
    if A3._git(root, "merge-base", "--is-ancestor", c, "HEAD")[0] != 0:
        raise AuthorisationError(f"HEAD does not descend from the approved commit {c}")
    rc, ch = A3._git(root, "diff", "--name-only", c, "HEAD")
    extra = sorted(set(filter(None, ch.splitlines())) - ALLOWED_AFTER_APPROVAL)
    if rc != 0 or extra:
        raise AuthorisationError(f"files changed since the approved commit outside the authorisation records: {extra}")
    rc, revs = A3._git(root, "rev-list", "--reverse", f"{c}..HEAD", "--", REGISTRY)
    first = next((x for x in revs.split() if _entry(A3._at(root, x, REGISTRY) or "{}", auth_id) is not None), None)
    if rc != 0 or first is None or _entry(A3._at(root, first, REGISTRY), auth_id) != e \
            or decision_section(A3._at(root, first, DECISIONS) or "", auth_id) != sec:
        raise AuthorisationError(f"the entry or section of {auth_id} changed since it was recorded")
    rc, par = A3._git(root, "rev-list", "--parents", "-n", "1", first)
    par = par.split()[1:] if rc == 0 else []
    if len(par) != 1 or decision_section(A3._at(root, par[0], DECISIONS) or "", auth_id) is not None:
        raise AuthorisationError(f"{auth_id}: the entry and its section must be added together in one one-parent commit")
    _, head = A3._git(root, "rev-parse", "HEAD")
    return {"id": auth_id, "approved_commit": c, "approved_tree": t, "scope_sha256": h, "recorded_in": first,
            "head": head}


def verify(root, auth_id):
    auth = check_authorisation(root, auth_id)
    if not A3.tree_clean(root):
        raise AuthorisationError("working tree not clean: the registered run uses exactly the committed code")
    bad = A3.thread_problems({k: os.environ.get(k) for k in A3.THREAD_VARS})
    if bad:
        raise AuthorisationError(f"OMP/OPENBLAS/MKL_NUM_THREADS must be exactly 1 (FL-049); found {bad}")
    return auth
