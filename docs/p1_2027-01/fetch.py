"""Download what P1 needs on a new machine (no LLM calls): TriviaQA validation, two local models, stop words.

    python docs/p1_2027-01/fetch.py
"""
import hashlib
import urllib.request
import zipfile
from pathlib import Path

from huggingface_hub import hf_hub_download, snapshot_download

DATA = Path(__file__).resolve().parents[2] / "code/data/p1_triviaqa"
PARQUET = {
    0: "839332eff1cc54caf21727741e8f9217c56b7e7b5b6d422bbbd3adc5e2b188f4",
    1: "ddc83cc921d4eb1321eb785419d666685b8333cd0c8f218732bcc4c7ee164c2b",
    2: "6e6a5a5d2c5f3cb916973a2c94657449bfeb5b428103ffa293d36dfd3d7ef767",
}
STOPWORDS = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/stopwords.zip"


def main():
    (DATA / "raw").mkdir(parents=True, exist_ok=True)
    (DATA / ".gitignore").write_text("*\n")
    for i, expected in PARQUET.items():
        name = f"validation-0000{i}-of-00003.parquet"
        path = DATA / "raw" / name
        if not path.exists():
            got = hf_hub_download("mandarjoshi/trivia_qa", f"rc.web/{name}", repo_type="dataset")
            path.write_bytes(Path(got).read_bytes())
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(name, "OK" if digest == expected else f"DIFFERENT CHECKSUM {digest}")
    snapshot_download("MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli",
                      allow_patterns=["*.json", "*.txt", "spm.model", "model.safetensors"])
    snapshot_download("princeton-nlp/sup-simcse-bert-base-uncased",
                      allow_patterns=["*.json", "*.txt", "pytorch_model.bin"])
    folder = Path.home() / "nltk_data/corpora"
    if not (folder / "stopwords").exists():
        folder.mkdir(parents=True, exist_ok=True)
        archive = folder / "stopwords.zip"
        urllib.request.urlretrieve(STOPWORDS, archive)
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
    print("ready")


if __name__ == "__main__":
    main()
