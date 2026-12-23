import asyncio
import subprocess

import pytest

from checks import inspect_files, inspect_links
from client import connect


@pytest.fixture
def repo(tmp_path):
    def git(*args):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init")
    (tmp_path / "notes file.md").write_text("Example", encoding="utf8")
    (tmp_path / "README.md").write_text(
        "[Notes](notes%20file.md#intro)\n![Result](docs/test.png)\n"
        "[Website](https://example.org)\n[Section](#intro)\n"
        "\x60[code](ignore.md)\x60\n",
        encoding="utf8",
    )
    git("add", "README.md", "notes file.md")
    return tmp_path


def test_uses_index_even_after_unstaged_change(repo):
    (repo / "README.md").write_text("Changed locally")
    (repo / "docs").mkdir()
    (repo / "docs/test.png").write_bytes(b"fixture")
    assert inspect_links(repo, True) == {
        "passed": False,
        "references_checked": 2,
        "broken": ["docs/test.png"],
    }
    assert inspect_links(repo, False)["passed"]
    subprocess.run(["git", "-C", str(repo), "add", "docs/test.png"], check=True)
    assert inspect_links(repo, True)["passed"]


def test_sensitive_names_and_case(repo):
    for name in [".env.example", "test.env", "key.pem"]:
        (repo / name).write_text("")
    subprocess.run(
        ["git", "-C", str(repo), "add", "-f", ".env.example", "test.env", "key.pem"], check=True
    )
    result = inspect_files(repo, ["readme.md"])
    assert result["missing"] == ["readme.md"]
    assert result["risky_names"] == ["key.pem", "test.env"]


@pytest.mark.parametrize(
    "bad", [[], ["../file"], ["/tmp/test"], ["C:/private"], [" "], ["x"] * 41]
)
def test_invalid_paths(repo, bad):
    with pytest.raises(ValueError):
        inspect_files(repo, bad)


def test_missing_readme(repo):
    subprocess.run(["git", "-C", str(repo), "rm", "--cached", "README.md"], check=True)
    with pytest.raises(ValueError, match="README"):
        inspect_links(repo, True)


def test_real_mcp_session(repo):
    async def check():
        async with connect(repo) as (session, info):
            assert info.serverInfo.name == "Submission Checker"
            assert {t.name for t in (await session.list_tools()).tools} == {
                "check_submission",
                "check_readme_links",
            }
            for requested, expected in [(["README.md"], True), (["report.md"], False)]:
                result = await session.call_tool("check_submission", {"required": requested})
                assert not result.isError and result.structuredContent["passed"] is expected
            for images in [True, False]:
                result = await session.call_tool(
                    "check_readme_links", {"include_images": images}
                )
                assert not result.isError and result.structuredContent["passed"] is not images
            for name, inputs in [
                ("check_submission", {"required": ["../secret"]}),
                ("check_readme_links", {"include_images": "yes"}),
            ]:
                assert (await session.call_tool(name, inputs)).isError

    asyncio.run(check())
