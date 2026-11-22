"""Shared chunk-label derivation for retrievers.

LOCAL PATCH (mounted over the image's file, see the compose file): adds a
``link`` to each chunk label so the web UI's source boxes open the original
document. The UI only makes a box clickable when the source carries ``link``,
and upstream never sets it for uploaded files. Everything else is upstream's
labels.py as of image arc53/docsgpt 1.1.0 (copy in labels.py.upstream); after an image upgrade, diff
this file against the new upstream one.

Links come from DOC_LINKS_FILE, written by carica_docsgpt.py and the notifier:
``{source_id: {"base": "https://host/docs/<ente>", "depth": 1}}``. A chunk whose
path in the source is ``a/b/c.pdf`` links to ``<base>/a/files/b/c.pdf``:
``depth`` is how many leading components precede the archive's ``files`` folder.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional
from urllib.parse import quote

_LINKS_FILE = os.environ.get("DOC_LINKS_FILE", "/app/doc_links/doc_links.json")
_links_cache: Dict[str, Any] = {"mtime": None, "data": {}}


def _doc_links() -> Dict[str, Any]:
    try:
        mtime = os.path.getmtime(_LINKS_FILE)
        if mtime != _links_cache["mtime"]:
            with open(_LINKS_FILE, encoding="utf-8") as fh:
                _links_cache["data"] = json.load(fh)
            _links_cache["mtime"] = mtime
    except (OSError, ValueError):
        return {}
    return _links_cache["data"]


def _link_for(source_id: Any, rel_path: Any) -> Optional[str]:
    cfg = _doc_links().get(str(source_id))
    if not cfg or not isinstance(rel_path, str) or "://" in rel_path:
        return None
    parts = [p for p in rel_path.split("/") if p]
    depth = int(cfg.get("depth", 1))
    if len(parts) <= depth:
        return None
    path = "/".join(parts[:depth] + ["files"] + parts[depth:])
    return f"{str(cfg['base']).rstrip('/')}/{quote(path)}"


def labels_from_metadata(
    metadata: Dict[str, Any], text: str, fallback_source: str
) -> Dict[str, str]:
    """Derive a chunk's citation labels from its metadata.

    Falls back to the chunk text for the title and to ``fallback_source`` (the
    vectorstore/source id) when metadata carries no source. Used by both
    ClassicRAG and GraphRAG so citation labels stay identical across retrievers.

    Besides ``title``/``source``/``filename`` the result carries the chunk's
    identity, so a citation can find the chunk again: ``source_id`` (the source
    it belongs to: the store it was retrieved from, the metadata's only when no
    store id is given) and ``chunk_key`` (see :func:`chunk_key`). Retrieval
    drops the raw metadata after this point, so anything a citation needs has
    to be handed on here.

    Args:
        metadata: The stored chunk's metadata.
        text: The chunk's text.
        fallback_source: The id of the store the chunk was retrieved from.

    Returns:
        dict: ``title``, ``source``, ``filename``, ``source_id``, ``chunk_key``.
    """
    metadata = metadata or {}

    title = metadata.get("title", metadata.get("post_title", text))
    if not isinstance(title, str):
        title = str(title)
    title = title.split("/")[-1]

    filename = (
        metadata.get("filename")
        or metadata.get("file_name")
        or metadata.get("source")
    )
    if isinstance(filename, str):
        filename = os.path.basename(filename) or filename
    else:
        filename = title
    if not filename:
        filename = title

    source = metadata.get("source") or fallback_source
    labels = {
        "title": title,
        "source": source,
        "filename": filename,
        # The store's id, not the chunk's own: chunk metadata can be written through the chunk API, and a
        # ``source_id`` in it would hand the citation (and the analytics keyed on it) another user's source.
        "source_id": normalize_source_id(fallback_source or metadata.get("source_id")),
        "chunk_key": chunk_key(text),
    }
    link = _link_for(metadata.get("source_id") or fallback_source, metadata.get("source"))
    if link:
        labels["link"] = link
    return labels


def chunk_key(text: Any) -> str:
    """Content key of a chunk: the MD5 of its UTF-8 text, as Postgres ``md5(text)``.

    The store's row id changes on every re-ingest, so a citation saved with a
    conversation would go stale the first time the source is rebuilt. The text
    does not, and Postgres can match the key with its own ``md5()`` without a
    schema change.

    Args:
        text: The chunk's text; ``None`` hashes as the empty string.

    Returns:
        str: 32 lowercase hex characters.
    """
    from docsgpt.utils import get_hash

    return get_hash(str(text or ""))


def normalize_source_id(source_id: Any) -> str:
    """Strip the legacy index prefix a vectorstore id may still carry.

    Args:
        source_id: A source id, possibly ``docsgpt/indexes/<id>/``.

    Returns:
        str: The bare id, or ``""``.
    """
    return str(source_id or "").replace("docsgpt/indexes/", "").rstrip("/")
