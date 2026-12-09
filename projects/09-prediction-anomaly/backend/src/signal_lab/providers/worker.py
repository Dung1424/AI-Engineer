import json
import sys
from pathlib import Path

from signal_lab.providers.model import train


def main():
    root = Path(sys.argv[1])
    job = json.loads((root / "input.json").read_text())
    result, artifact = train(job["dataset"], job["tail_percent"])
    (root / "model.joblib").write_bytes(artifact)
    (root / "output.json").write_text(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
