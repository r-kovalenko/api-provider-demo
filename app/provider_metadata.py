"""Read only allowlisted, bounded local provider fixtures. Never resolve OpenAPI refs."""

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Version = Literal["v1", "v2"]
API_VERSIONS = {"v1": "1.0.0", "v2": "2.0.0"}
MAX_FIXTURE_BYTES = 1024 * 1024
PACKAGE_ROOT = Path(__file__).resolve().parent / "fixtures"
DEFAULT_ROOT = PACKAGE_ROOT if PACKAGE_ROOT.is_dir() else Path(__file__).resolve().parents[1]


class MetadataError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class VersionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Version


class Info(BaseModel):
    title: str = Field(min_length=1)
    version: str = Field(min_length=1)


class ContractFixture(BaseModel):
    openapi: str = Field(pattern=r"^3\.[0-9]+\.[0-9]+$")
    info: Info
    paths: dict[str, Any]


class VersionData(BaseModel):
    version: Version
    api_version: str
    source_ref: str
    sha256: str


class SpecificationData(VersionData):
    specification: dict[str, Any]


class ChangelogData(VersionData):
    heading: str
    content: str


def digest(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


class ProviderMetadata:
    """Root is trusted host configuration, never an MCP argument."""

    def __init__(self, root: Path = DEFAULT_ROOT):
        self.root = root.resolve()

    def _read(self, relative: str) -> str:
        try:
            path = self.root / relative
            # No symlink file/directory aliases, including aliases within the checkout.
            for part in [path, *path.parents]:
                if part == self.root:
                    break
                if part.is_symlink():
                    raise MetadataError("fixture_unavailable")
            if not path.resolve().is_relative_to(self.root) or not path.is_file():
                raise MetadataError("fixture_unavailable")
            with path.open("rb") as stream:
                raw = stream.read(MAX_FIXTURE_BYTES + 1)
            if len(raw) > MAX_FIXTURE_BYTES:
                raise MetadataError("fixture_too_large")
            return raw.decode("utf-8").replace("\r\n", "\n")
        except OSError:
            raise MetadataError("fixture_unavailable") from None
        except UnicodeDecodeError:
            raise MetadataError("invalid_fixture") from None

    def get_openapi_spec(self, version: Version) -> SpecificationData:
        if version not in API_VERSIONS:
            raise MetadataError("unknown_version")
        source = f"contracts/{version}.json"
        try:
            document = json.loads(self._read(source))
            checked = ContractFixture.model_validate(document)
            if checked.info.version != API_VERSIONS[version]:
                raise MetadataError("invalid_fixture")
            canonical = json.dumps(
                document, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=False
            )
            fingerprint = digest(canonical)
        except (ValueError, RecursionError) as error:
            if isinstance(error, MetadataError):
                raise
            raise MetadataError("invalid_fixture") from None
        return SpecificationData(
            version=version,
            api_version=checked.info.version,
            source_ref=source,
            sha256=fingerprint,
            specification=document,
        )

    def get_api_version(self, version: Version) -> VersionData:
        specification = self.get_openapi_spec(version)
        return VersionData.model_validate(specification.model_dump(exclude={"specification"}))

    def get_changelog(self, version: Version) -> ChangelogData:
        metadata = self.get_api_version(version)
        document = self._read("docs/changelog.md")
        heading = f"## {metadata.api_version}"
        sections = re.split(r"(?m)^(## [^\n]+)\n", document)
        matches = [
            sections[i + 1].strip()
            for i in range(1, len(sections) - 1, 2)
            if sections[i] == heading
        ]
        if len(matches) != 1 or not matches[0]:
            raise MetadataError("invalid_fixture")
        content = heading + "\n\n" + matches[0] + "\n"
        return ChangelogData(
            version=version,
            api_version=metadata.api_version,
            source_ref="docs/changelog.md",
            heading=heading,
            sha256=digest(content),
            content=content,
        )
