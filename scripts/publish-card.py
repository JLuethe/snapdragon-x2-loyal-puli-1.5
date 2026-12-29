from huggingface_hub import HfApi, CommitOperationAdd

files = ["hf/README.md", "assets/Trit-Snapdragon.png"]
print(HfApi().create_commit(
    repo_id="Jpluethe/Loyal-Puli-1.5-30B-Snapdragon-X2-GGUF",
    operations=[CommitOperationAdd(path_in_repo=f.split("/")[-1], path_or_fileobj=f) for f in files],
    commit_message="Document the Snapdragon runtime and original checkpoint",
))
