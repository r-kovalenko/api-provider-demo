"""Synthetic protocol client for a trusted local Python executable or container image."""

import argparse
import asyncio
import os
import subprocess
import sys
import uuid

import anyio
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def smoke(image=None):
    container = "provider-mcp-smoke-" + uuid.uuid4().hex[:12]
    if image:
        parameters = StdioServerParameters(
            command="docker",
            args=[
                "run",
                "--rm",
                "--name",
                container,
                "-i",
                "--network=none",
                "--read-only",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--pids-limit=64",
                "--memory=256m",
                "--cpus=1",
                image,
                "python",
                "-m",
                "app.mcp_server",
            ],
        )
    else:
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
            env={"PYTHONPATH": os.environ.get("PYTHONPATH", "")},
        )
    try:
        await exercise(parameters)
    finally:
        if image:
            subprocess.run(
                ["docker", "rm", "-f", container], capture_output=True, timeout=15, check=False
            )
    print("Provider MCP discovery, six versioned calls, input rejection and shutdown passed")


async def exercise(parameters):
    with anyio.fail_after(60):
        async with stdio_client(parameters) as streams:
            async with ClientSession(*streams, read_timeout_seconds=30) as client:
                await client.initialize()
                names = {tool.name for tool in (await client.list_tools()).tools}
                assert names == {"get_openapi_spec", "get_api_version", "get_changelog"}
                for version in ("v1", "v2"):
                    for name in sorted(names):
                        result = await client.call_tool(name, {"version": version})
                        assert not result.is_error, result
                        assert result.structured_content["data"]["version"] == version
                        assert len(result.structured_content["data"]["sha256"]) == 64
                for arguments in (
                    {"version": "../../.env"},
                    {"version": "http://169.254.169.254/latest/meta-data/"},
                    {"version": "v1", "path": ".env"},
                ):
                    result = await client.call_tool("get_openapi_spec", arguments)
                    assert result.is_error
                result = await client.call_tool("write_file", {"version": "v1"})
                assert result.structured_content == {"error": {"code": "unknown_tool"}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", help="Trusted locally built Docker image; never request input")
    asyncio.run(smoke(parser.parse_args().image))
