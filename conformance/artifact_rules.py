"""Rules of the artifact interface contract (KOS-SIM-003, sections 4, 5, 9 and 11) that JSON Schema cannot
express. Operates on an artifact tree on disk."""
import hashlib
import os
import posixpath
import re
import stat

from . import record_rules
from .canonical import StrictJsonError, canonicalize, load_strict, loads_strict
from .schema_check import failing_errors


class UnsafePath(Exception):
    """A listed path is not a regular file reached without links beneath the artifact root."""


def read_regular(root, rel):
    """Read the raw bytes of root/rel, or raise UnsafePath / OSError.

    Every component is checked with lstat before it is used: a symbolic link or any other non-directory
    intermediate component, or a final component that is not a regular file, is refused. The final open uses
    O_NOFOLLOW where the platform has it, and the opened descriptor must be the same regular file that
    lstat reported. A tree that is changed while the suite runs is not defended against beyond that check."""
    parts = rel.split("/")
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise UnsafePath(rel)
    current = root
    for index, part in enumerate(parts):
        current = os.path.join(current, part)
        mode = os.lstat(current).st_mode
        if stat.S_ISLNK(mode):
            raise UnsafePath(rel)
        if index == len(parts) - 1:
            if not stat.S_ISREG(mode):
                raise UnsafePath(rel)
        elif not stat.S_ISDIR(mode):
            raise UnsafePath(rel)
    before = os.lstat(current)
    fd = os.open(current, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    try:
        after = os.fstat(fd)
        if not stat.S_ISREG(after.st_mode) or (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
            raise UnsafePath(rel)
        with os.fdopen(fd, "rb") as handle:
            fd = None
            return handle.read()
    finally:
        if fd is not None:
            os.close(fd)


# Contract section 9: no field may present the artifact as physical, hardware-validated, certified or safety
# evidence; the rule bans claims, not words. This is a lexical check of the manifest's free-text fields: a claim
# term counts unless a negation comes before it in the same clause. It cannot judge meaning.
_EDGE_BEFORE, _EDGE_AFTER, _SEP = r"(?<![A-Za-z0-9])", r"(?![A-Za-z0-9])", r"[-_ ]?"
_CLAIM = re.compile(_EDGE_BEFORE + r"(certif[a-z]*"
                    r"|hardware" + _SEP + r"(validat[a-z]*|verified|tested)"
                    r"|physical(ly)?" + _SEP + r"(validat[a-z]*|verified|tested|evidence)"
                    r"|safety" + _SEP + r"(validat[a-z]*|verified|tested|evidence|approved|rated))" + _EDGE_AFTER,
                    re.IGNORECASE)
_NEGATION = re.compile(_EDGE_BEFORE + r"(no|not|never|without|nor|neither|non|[a-z]+n't)" + _EDGE_AFTER, re.IGNORECASE)
_CLAUSE = re.compile(r"[.;:,!?()]|\bbut\b", re.IGNORECASE)


def _text_fields(manifest):
    yield manifest["artifact_id"]
    yield manifest["producer"]["name"]
    yield manifest["producer"]["version"]
    for entry in manifest["records"]:
        yield entry["record_id"]
    for entry in manifest["files"]:
        yield entry["role"]
    yield from manifest.get("limitations", [])


def presents_as_physical_or_certified(text):
    """True when a clause of text makes a section 9 claim that no earlier negation in that clause takes back."""
    for clause in _CLAUSE.split(text):
        claim = _CLAIM.search(clause)
        if claim and not _NEGATION.search(clause, 0, claim.start()):
            return True
    return False


def artifact_digest(manifest):
    """SHA-256 of the RFC 8785 canonical form of the manifest (contract section 4)."""
    return hashlib.sha256(canonicalize(manifest)).hexdigest()


def check_identity(items):
    """Fixture-set consistency check, not a registry: the same artifact_id + artifact_version must never
    map to two manifest digests. items is a list of (name, manifest). Returns sorted rule codes."""
    seen, codes = {}, set()
    for _, manifest in items:
        key = (manifest["artifact_id"], manifest["artifact_version"])
        digest = artifact_digest(manifest)
        if seen.setdefault(key, digest) != digest:
            codes.add("A_IDENTITY_DIGEST_CONFLICT")
    return sorted(codes)


def _walk(root):
    """Return (regular file paths relative to root, non-regular entry paths). Never follows links."""
    regular, other = [], []
    for current, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            full = os.path.join(current, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            mode = os.lstat(full).st_mode
            if stat.S_ISDIR(mode):
                continue
            if stat.S_ISREG(mode):
                regular.append(rel)
            else:
                other.append(rel)
    return sorted(regular), sorted(other)


def check_artifact(root, manifest_validator, record_validator):
    """Return (sorted rule codes, info). The manifest must already be strict-JSON loadable."""
    codes = set()
    info = {}
    try:
        manifest = load_strict(os.path.join(root, "manifest.json"))
    except (OSError, StrictJsonError):
        return ["A_MANIFEST_UNREADABLE"], info
    if failing_errors(manifest_validator, manifest):
        return ["A_MANIFEST_SCHEMA"], info
    info["artifact_digest"] = artifact_digest(manifest)
    if any(presents_as_physical_or_certified(text) for text in _text_fields(manifest)):
        codes.add("A_EVIDENCE_CLAIM")

    regular, other = _walk(root)
    if other:
        codes.add("A_NON_REGULAR_ENTRY")
    regular = [p for p in regular if p != "manifest.json"]

    inventory = {}
    listed = [("records", e) for e in manifest["records"]] + [("files", e) for e in manifest["files"]]
    for kind, entry in listed:
        path = entry["relative_path"]
        if path in inventory:
            codes.add("A_DUPLICATE_PATH")
        inventory[path] = (kind, entry)
    folded = {}
    for path in inventory:
        folded.setdefault(path.lower(), set()).add(path)
    if any(len(group) > 1 for group in folded.values()):
        codes.add("A_CASE_COLLISION")
    record_ids = [e["record_id"] for e in manifest["records"]]
    if len(record_ids) != len(set(record_ids)):
        codes.add("A_DUPLICATE_RECORD_ID")

    if set(regular) - set(inventory):
        codes.add("A_UNLISTED_FILE")
    for path, (kind, entry) in sorted(inventory.items()):
        try:
            data = read_regular(root, path)
        except UnsafePath:
            codes.add("A_NON_REGULAR_ENTRY")
            continue
        except FileNotFoundError:
            codes.add("A_MISSING_FILE")
            continue
        except OSError:  # it exists but cannot be read (permission, I/O): not a gap in the inventory
            codes.add("A_FILE_UNREADABLE")
            continue
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            codes.add("A_SHA256_MISMATCH")
        if len(data) != entry["size_bytes"]:
            codes.add("A_SIZE_MISMATCH")

    for path, (kind, entry) in sorted(inventory.items()):
        if kind != "records":
            continue
        try:
            record = loads_strict(read_regular(root, path))
        except (UnsafePath, OSError):
            continue  # already reported as A_NON_REGULAR_ENTRY, A_MISSING_FILE or A_FILE_UNREADABLE
        except StrictJsonError:
            codes.add("A_RECORD_UNREADABLE")
            continue
        if failing_errors(record_validator, record):
            codes.add("A_RECORD_SCHEMA")
            continue
        for code in record_rules.check_record(record):
            codes.add("A_RECORD_RULE_" + code)
        if record["record_id"] != entry["record_id"]:
            codes.add("A_RECORD_ID_MISMATCH")
        if record["record_version"] != entry["record_version"]:
            codes.add("A_RECORD_VERSION_MISMATCH")
        if entry["record_version"] != manifest["contract_versions"]["scenario_record"]:
            codes.add("A_CONTRACT_VERSION_MISMATCH")
        if record["evidence"] != manifest["evidence"]:
            codes.add("A_EVIDENCE_MISMATCH")
        for ref in record["artifact_refs"]:
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), ref["relative_path"]))
            if resolved.startswith("../") or resolved == ".." or resolved.startswith("/"):
                codes.add("A_REFERENCE_ESCAPES_ROOT")
                continue
            target = inventory.get(resolved)
            if target is None or target[0] != "files":
                codes.add("A_REFERENCE_NOT_IN_FILES")
            elif target[1]["sha256"] != ref["sha256"]:
                codes.add("A_REFERENCE_SHA256_MISMATCH")
    return sorted(codes), info
