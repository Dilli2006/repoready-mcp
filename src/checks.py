"""Read-only checks on one local Git index. Only the root README blob is read."""

import os
import posixpath
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt


def git(repo: Path, *args: str) -> bytes:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            check=True,
            timeout=10,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        ).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        if b"dubious ownership" in (getattr(exc, "stderr", None) or b""):
            raise ValueError(
                "Git blocked this repository owner. Use a trusted checkout owned by your account."
            ) from exc
        raise ValueError(
            "Cannot read repository. Check the Git root and local objects."
        ) from exc


def snapshot(repo: Path) -> dict[str, str]:
    if git(repo, "rev-parse", "--show-prefix").strip():
        raise ValueError("Select the repository root, not a subdirectory.")
    files = {}
    for entry in git(repo, "ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        header, name = entry.split(b"\t", 1)
        mode, oid, stage = header.split()
        if stage != b"0":
            raise ValueError("Resolve Git merge conflicts before checking.")
        # Ignore submodules and symbolic links. Neither supplies a regular file.
        if mode in (b"100644", b"100755"):
            files[name.decode("utf-8", "replace")] = oid.decode("ascii")
    return files


def risky(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    if name in {".env.example", ".env.sample", ".env.template"}:
        return False
    return (
        name.startswith(".env.")
        or name.endswith((".env", ".key", ".pem", ".p12", ".pfx"))
        or name in {".env", "id_rsa", "id_ed25519", "credentials.json", ".npmrc", ".netrc"}
        or name.startswith(("service-account", "service_account"))
        and name.endswith(".json")
    )


def inspect_files(repo: Path, required: list[str]) -> dict:
    if not 1 <= len(required) <= 40:
        raise ValueError("Provide 1 to 40 repository-relative filenames.")
    for path in required:
        if (
            not path.strip()
            or len(path) > 250
            or ":" in path
            or "\\" in path
            or any(part in {"", ".", ".."} for part in path.split("/"))
        ):
            raise ValueError("Use relative paths with forward slashes and no parent traversal.")
    files = snapshot(repo)
    missing = sorted(set(required) - files.keys())
    warnings = sorted(p for p in files if risky(p))
    return {
        "passed": not (missing or warnings),
        "tracked_files": len(files),
        "missing": missing,
        "risky_names": warnings,
    }


def inspect_links(repo: Path, include_images: bool) -> dict:
    files = snapshot(repo)
    oid = files.get("README.md")
    if not oid:
        raise ValueError("Stage a root README.md first.")
    if int(git(repo, "cat-file", "-s", oid)) > 512_000:
        raise ValueError("README.md exceeds the 512 KB limit.")
    text = git(repo, "cat-file", "blob", oid).decode("utf-8-sig", errors="replace")
    targets = set(files)
    targets.update(str(parent) for p in files for parent in PurePosixPath(p).parents)
    checked = 0
    broken = set()
    for block in MarkdownIt("commonmark").parse(text):
        for token in block.children or []:
            if token.type == "link_open":
                href = token.attrGet("href")
            elif include_images and token.type == "image":
                href = token.attrGet("src")
            else:
                continue
            try:
                url = urlsplit(href or "")
            except ValueError:
                continue
            if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
                continue
            target = posixpath.normpath(unquote(url.path))
            checked += 1
            if target not in targets:
                broken.add(target)
    return {"passed": not broken, "references_checked": checked, "broken": sorted(broken)}
