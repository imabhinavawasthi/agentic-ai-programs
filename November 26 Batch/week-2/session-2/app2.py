import os
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

DB_DIR = "faiss_extract_once_db"

embedder = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-2",
    google_api_key=api_key
)

print("Loading FAISS index directly from hard drive...\n")

# We must explicitly allow dangerous deserialization.
# Pickle files can execute malicious code if you download them from an untrusted source.
# Because WE created this index locally, it is 100% safe to load.
restored_db = FAISS.load_local(
    folder_path=DB_DIR,
    embeddings=embedder,
    allow_dangerous_deserialization=True
)

# Test the restored database
restored_results = restored_db.similarity_search("Why are documents failing?", k=1)

print("=== RESTORED DATABASE SEARCH ===")
print(f"Content: {restored_results[0].page_content}")
print(f"Metadata: {restored_results[0].metadata}")
print("\n[System] Pipeline complete. The index is fully persistent.")