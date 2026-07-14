"""Completion-contract declaration parser and typed obligation model.

Issues declare completion contracts using fenced ``itree-contract`` code
blocks in their body:

```markdown
\`\`\`itree-contract
kind = "implementation"
origin = "dzackgarza/research#24"
owner = "dzackgarza/research#163"
evidence = "routes"
requires = ["dzackgarza/research#101"]
revalidate_on = ["dzackgarza/research#166"]
\`\`\`
```

This module provides the parser, typed models, and ownership-chain
traversal.  All functions are pure.
"""

from __future__ import annotations

import re
import tomllib

from pydantic import BaseModel, ConfigDict

from .models import IssueRef, RepoRef


# ---------------------------------------------------------------------------
# Typed enums
# ---------------------------------------------------------------------------

from enum import StrEnum


class ObligationKind(StrEnum):
    implementation = "implementation"
    proof = "proof"
    research = "research"
    audit = "audit"
    coordination = "coordination"


class EvidenceDisposition(StrEnum):
    discharges = "discharges"
    routes = "routes"
    records = "records"
    narrows = "narrows"


# ---------------------------------------------------------------------------
# Typed models
# ---------------------------------------------------------------------------


class ContractDeclaration(BaseModel):
    """A parsed itree-contract block from an issue body."""

    model_config = ConfigDict(frozen=True)

    kind: ObligationKind
    origin: IssueRef | None = None
    owner: IssueRef | None = None
    evidence: EvidenceDisposition | None = None
    requires: tuple[IssueRef, ...] = ()
    revalidate_on: tuple[IssueRef, ...] = ()


class OwnershipChain(BaseModel):
    """A recursive ownership path from an origin to a current owner."""

    model_config = ConfigDict(frozen=True)

    origin: IssueRef
    path: tuple[IssueRef, ...]  # origin -> ... -> current owner
    current_owner: IssueRef
    unresolved: bool = True
    cycle_detected: bool = False


# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------

# Match itree-contract fenced blocks.  We use a non-greedy match for the
# content and require the closing fence to be on its own line.
_CONTRACT_BLOCK_RE = re.compile(
    r"```itree-contract\n(?P<content>.*?)\n```",
    re.DOTALL,
)

# Match fenced code blocks of any language — used to strip them before
# searching for itree-contract blocks, so a block inside a ```python
# demonstration is not parsed as a real declaration.
_FENCED_CODE_RE = re.compile(
    r"```[a-zA-Z0-9_-]*\n.*?\n```",
    re.DOTALL,
)

# Qualified issue reference: OWNER/REPO#N
_QUALIFIED_REF_RE = re.compile(
    r"(?P<owner>[^/\s#]+)/(?P<repo>[^/\s#]+)#(?P<number>[1-9]\d*)"
)

# Unqualified issue reference: #N
# Negative lookbehind for /, &, and word characters prevents matching
# HTML entities (&#123;), qualified refs (repo#123), and other prefixed forms.
_UNQUALIFIED_REF_RE = re.compile(r"(?<![/&\w])#(?P<number>[1-9]\d*)")


# ---------------------------------------------------------------------------
# Parsing functions
# ---------------------------------------------------------------------------


def _strip_non_contract_fences(body: str) -> str:
    """Remove all fenced code blocks except itree-contract blocks.

    We find all itree-contract block positions first, then remove every
    fenced code block that does not overlap with a known contract block.
    """
    contract_spans = [m.span() for m in _CONTRACT_BLOCK_RE.finditer(body)]

    def is_contract_span(start: int, end: int) -> bool:
        for cs, ce in contract_spans:
            if start < ce and cs < end:
                return True
        return False

    result: list[str] = []
    last_end = 0
    for m in _FENCED_CODE_RE.finditer(body):
        if is_contract_span(m.start(), m.end()):
            continue
        result.append(body[last_end : m.start()])
        last_end = m.end()
    result.append(body[last_end:])
    return "".join(result)


def parse_contract_declarations(body: str | None) -> list[ContractDeclaration]:
    """Find and parse all ``itree-contract`` blocks in an issue body.

    Blocks inside other fenced code (e.g. a ```python demonstration) are
    ignored.  Returns an empty list if body is None or contains no
    itree-contract blocks.
    """
    if not body:
        return []

    declarations: list[ContractDeclaration] = []
    for m in _CONTRACT_BLOCK_RE.finditer(body):
        content = m.group("content")
        # Parse the block content as TOML key=value pairs
        try:
            data = tomllib.loads(content)
        except Exception:
            continue

        # Build ContractDeclaration from parsed data
        kind_raw = data.pop("kind", None)
        if kind_raw is None:
            continue
        try:
            kind = ObligationKind(kind_raw)
        except ValueError:
            continue

        origin = None
        if "origin" in data:
            try:
                origin = IssueRef.parse(str(data.pop("origin")))
            except ValueError:
                pass

        owner = None
        if "owner" in data:
            try:
                owner = IssueRef.parse(str(data.pop("owner")))
            except ValueError:
                pass

        evidence = None
        if "evidence" in data:
            try:
                evidence = EvidenceDisposition(str(data.pop("evidence")))
            except ValueError:
                pass

        requires: tuple[IssueRef, ...] = ()
        if "requires" in data:
            raw_requires = data.pop("requires")
            if isinstance(raw_requires, list):
                parsed: list[IssueRef] = []
                for r in raw_requires:
                    try:
                        parsed.append(IssueRef.parse(str(r)))
                    except ValueError:
                        pass
                requires = tuple(parsed)

        revalidate_on: tuple[IssueRef, ...] = ()
        if "revalidate_on" in data:
            raw_revalidate = data.pop("revalidate_on")
            if isinstance(raw_revalidate, list):
                parsed_revalidate: list[IssueRef] = []
                for r in raw_revalidate:
                    try:
                        parsed_revalidate.append(IssueRef.parse(str(r)))
                    except ValueError:
                        pass
                revalidate_on = tuple(parsed_revalidate)

        declarations.append(
            ContractDeclaration(
                kind=kind,
                origin=origin,
                owner=owner,
                evidence=evidence,
                requires=requires,
                revalidate_on=revalidate_on,
            )
        )

    return declarations


def parse_qualified_refs(
    body: str | None,
    repo_ref: RepoRef,
) -> list[IssueRef]:
    """Parse both qualified and unqualified issue references from a body.

    Qualified refs (``OWNER/REPO#N``) preserve their repository identity.
    Unqualified refs (``#N``) are resolved against ``repo_ref``.

    HTML entities (``&#123;``), markdown headers, refs inside fenced code
    blocks, and refs preceded by word characters or ``/`` are not matched.
    References are deduplicated, preserving order of first appearance.
    """
    if not body:
        return []

    # Strip fenced code blocks before parsing refs
    stripped = _strip_non_contract_fences(body)

    seen: set[tuple[str, int]] = set()
    refs: list[IssueRef] = []

    # First, find qualified refs
    for m in _QUALIFIED_REF_RE.finditer(stripped):
        owner = m.group("owner")
        repo = m.group("repo")
        number = int(m.group("number"))
        key = (f"{owner}/{repo}", number)
        if key not in seen:
            seen.add(key)
            refs.append(
                IssueRef(repo_ref=RepoRef(owner=owner, repo=repo), number=number)
            )

    # Then, find unqualified refs — but skip positions that are part of
    # a qualified ref (the #N at the end of OWNER/REPO#N)
    qualified_positions = set()
    for m in _QUALIFIED_REF_RE.finditer(stripped):
        # The #N part starts at the position of #
        hash_pos = m.start("number") - 1
        qualified_positions.add(hash_pos)

    for m in _UNQUALIFIED_REF_RE.finditer(stripped):
        if m.start() in qualified_positions:
            continue
        number = int(m.group("number"))
        key = (repo_ref.slug, number)
        if key not in seen:
            seen.add(key)
            refs.append(IssueRef(repo_ref=repo_ref, number=number))

    return refs


# ---------------------------------------------------------------------------
# Ownership chain traversal
# ---------------------------------------------------------------------------


def build_ownership_chains(
    declarations_by_issue: dict[int, list[ContractDeclaration]],
    repo_ref: RepoRef,
) -> list[OwnershipChain]:
    """Build recursive ownership chains from contract declarations.

    For each declaration with ``kind="implementation"`` and evidence in
    ``("routes", "records", "narrows")``, follow the owner chain recursively.
    If the owner issue itself has a declaration that routes to another owner,
    follow it.

    A chain is unresolved if:
    - the current owner is open, or
    - evidence disposition is not ``discharges``

    Cycles are detected and reported with ``cycle_detected=True``.
    """
    chains: list[OwnershipChain] = []

    # Build a lookup: IssueRef.slug -> issue_number for issues in this repo
    # We need to resolve owner IssueRefs to issue numbers in the declarations map
    issue_numbers_by_slug: dict[str, int] = {}
    for issue_num in declarations_by_issue:
        slug = f"{repo_ref.slug}#{issue_num}"
        issue_numbers_by_slug[slug] = issue_num

    for issue_num, decls in sorted(declarations_by_issue.items()):
        for decl in decls:
            if decl.kind != ObligationKind.implementation:
                continue
            if (
                decl.evidence is not None
                and decl.evidence == EvidenceDisposition.discharges
            ):
                continue

            origin_ref = decl.origin
            if origin_ref is None:
                origin_ref = IssueRef(repo_ref=repo_ref, number=issue_num)

            if decl.owner is None:
                continue

            # Follow the chain
            path: list[IssueRef] = [origin_ref]
            visited: set[str] = {origin_ref.slug}
            current_owner = decl.owner
            cycle = False

            while current_owner is not None:
                if current_owner.slug in visited:
                    cycle = True
                    break
                visited.add(current_owner.slug)
                path.append(current_owner)

                # Check if the current owner has its own declaration that routes further
                owner_issue_num = issue_numbers_by_slug.get(current_owner.slug)
                if owner_issue_num is None:
                    break
                owner_decls = declarations_by_issue.get(owner_issue_num, [])
                next_owner = None
                for od in owner_decls:
                    if (
                        od.kind == ObligationKind.implementation
                        and od.owner is not None
                    ):
                        if (
                            od.evidence is None
                            or od.evidence != EvidenceDisposition.discharges
                        ):
                            next_owner = od.owner
                            break
                if next_owner is None:
                    break
                current_owner = next_owner

            chains.append(
                OwnershipChain(
                    origin=origin_ref,
                    path=tuple(path),
                    current_owner=path[-1],
                    unresolved=True,
                    cycle_detected=cycle,
                )
            )

    return chains
