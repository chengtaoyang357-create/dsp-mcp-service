"""Local experiment boundary. Never delete or silently reuse disk history."""
from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import uuid4


def start_experiment(root, *, resume=False):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    marker = root / "active_experiment.json"
    if resume:
        directory = active_directory(root)
        if directory is None:
            raise ValueError("没有可恢复的当前实验；不能自动拼接旧轮次")
        return directory
    identifier = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ_') + uuid4().hex[:12]
    directory = root / identifier
    directory.mkdir()
    payload = {"experiment_id": identifier, "started_at_utc": datetime.now(timezone.utc).isoformat(),
               "initial_pid_source": "operator"}
    (directory / "experiment.json").write_text(json.dumps(payload), encoding="utf-8")
    temp = marker.with_suffix('.json.tmp')
    temp.write_text(json.dumps(payload), encoding="utf-8")
    temp.replace(marker)
    return directory


def active_directory(root):
    root = Path(root).resolve()
    marker = root / 'active_experiment.json'
    if not marker.exists():
        return None
    identifier = json.loads(marker.read_text(encoding='utf-8'))['experiment_id']
    directory = (root / identifier).resolve()
    if directory.parent != root or not (directory / 'experiment.json').is_file():
        raise ValueError('当前实验标识或目录无效')
    return directory
