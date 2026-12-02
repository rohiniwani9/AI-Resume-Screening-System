"""
Run this ONCE after installing requirements:
    python setup_nlp.py
"""
import subprocess, sys, nltk

print("Downloading NLTK data...")
for pkg in ["stopwords", "punkt", "wordnet", "averaged_perceptron_tagger", "punkt_tab"]:
    nltk.download(pkg, quiet=False)

print("\nDownloading spaCy English model...")
subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"], check=True)

print("\nAll NLP models downloaded successfully!")
print("You can now run: uvicorn main:app --reload --port 8000")
