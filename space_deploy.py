"""Upload the website (Dockerfile, appealkit/, web/, data/raw/) to the Hugging Face Space <your-user>/appeal-kit.
Run by .github/workflows/deploy-space.yml with HF_TOKEN set. Creates the Space the first time."""

import os
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

CARD = """---
title: Appeal Kit
emoji: 🏠
colorFrom: red
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
short_description: Check a Wake County, NC assessment against nearby sales
---

Appeal Kit (preview). Self-help only: not legal, tax or appraisal advice. Data: Wake County Tax Administration public data
files (downloaded by hand) and Wake County Open Data Parcel Address Points (CC-BY-4.0, credit: Wake County GIS).
"""

api = HfApi(token=os.environ["HF_TOKEN"])
repo = f"{api.whoami()['name']}/{os.environ.get('SPACE_NAME', 'appeal-kit')}"
api.create_repo(repo, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    for name in ("Dockerfile", "requirements-web.txt"):
        shutil.copy(name, Path(d) / name)
    for folder in ("appealkit", "web", "data"):
        shutil.copytree(folder, Path(d) / folder, ignore=shutil.ignore_patterns("__pycache__"))
    (Path(d) / "README.md").write_text(CARD)
    api.upload_folder(folder_path=d, repo_id=repo, repo_type="space", commit_message="Deploy from GitHub",
                      delete_patterns=["data/raw/*", "web/**", "appealkit/**"])
print(f"https://huggingface.co/spaces/{repo}")
