from __future__ import annotations

from pathlib import Path

from factory.paths import KNOWLEDGE


def knowledge_dir(root: Path) -> Path:
    return root / KNOWLEDGE


def list_knowledge_files(root: Path) -> list[str]:
    base = knowledge_dir(root)
    if not base.exists():
        return []
    files: list[str] = []
    for path in sorted(base.rglob("*")):
        if path.is_file():
            files.append(str(path.relative_to(root)).replace("\\", "/"))
    return files


def read_knowledge(root: Path, relative: str) -> str:
    path = (root / relative).resolve()
    base = knowledge_dir(root).resolve()
    if base not in path.parents and path != base:
        raise PermissionError("Chỉ đọc được file trong knowledge/.")
    return path.read_text(encoding="utf-8")


def knowledge_blob(root: Path) -> str:
    parts: list[str] = []
    for relative in list_knowledge_files(root):
        try:
            parts.append(read_knowledge(root, relative))
        except OSError:
            continue
    return "\n".join(parts)


def source_exists(root: Path, source: str, draft: dict) -> bool:
    if source in {"inbound", "tin_goc", "thread"}:
        return bool(draft.get("inbound_text"))
    if source in {"metrics", "so_lieu"}:
        return bool(draft.get("metrics"))
    relative = source.replace("\\", "/")
    if relative.startswith("knowledge/"):
        return (root / relative).is_file()
    return (knowledge_dir(root) / relative).is_file()
