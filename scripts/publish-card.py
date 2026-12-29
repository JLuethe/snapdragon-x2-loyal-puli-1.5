from huggingface_hub import HfApi, CommitOperationAdd

api = HfApi()
repo = "Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF"
info = api.model_info(repo)
if any(f.rfilename == "SHA256SUMS" for f in info.siblings):
    raise SystemExit("The released card and SHA256SUMS must be updated together.")
files = ["hf/README.md", "assets/Trit-and-Spark.png"]
print(api.create_commit(
    repo_id=repo, parent_commit=info.sha,
    operations=[CommitOperationAdd(path_in_repo=f.split("/")[-1], path_or_fileobj=f) for f in files],
    commit_message="Document the Snapdragon runtime and original checkpoint",
))
