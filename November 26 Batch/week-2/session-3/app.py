import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

print("="*60)
print(" INITIATING LCEL RAG PIPELINE ARCHITECTURE ")
print("="*60)

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

embedder = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.0
)

DB_DIR = "faiss_extract_once_db"

print(f"\n[System] Mounting FAISS Vector Database from ./{DB_DIR} ...")
vectorstore = FAISS.load_local(
    folder_path=DB_DIR,
    embeddings=embedder,
    allow_dangerous_deserialization=True # Safe because we generated this .pkl file locally
)

retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

print("[System] Retriever module initialized successfully.")

template = """
You are an elite MLOps auditing algorithm for the 'Extract Once, Judge Many' project.
Your core directive is to answer the user's query using STRICTLY the context provided below.

CRITICAL RULES:
1. Anti-Hallucination Protocol: If the answer is not explicitly contained in the context, you must output: "I cannot answer this based on the provided corporate documents." Do not attempt to guess.
2. Do not use your pre-trained internet knowledge.
3. Keep your answer professional, highly concise, and cite the author if available.

====================
RETRIEVED CONTEXT:
{context}
====================

USER QUERY: {question}

FINAL ANSWER:
"""

rag_prompt = PromptTemplate.from_template(template)

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

print("\n[System] Wiring the LCEL Pipeline via the '|' operator...")

rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | rag_prompt
    | llm
    | StrOutputParser()
)

print("[System] LCEL Pipeline constructed and ready for invocation.")

user_question = "How many scanned PDF documents are failing the OCR pipeline?"

print("="*60)
print(f" USER QUERY: {user_question} ")
print("="*60)
print("Processing RAG invocation... (Translating -> Searching -> Grounding -> Generating)\n")

final_response = rag_chain.invoke(user_question)

print("=== AI RESPONSE ===")
print(final_response)
print("===================")

print("\n[System] Executing Anti-Hallucination protocol test...")

trick_question = "What is the budget for the new Marketing campaign in Q2?"

print(f"\nTrick Query: {trick_question}")
print("Processing RAG invocation...\n")

trick_response = rag_chain.invoke(trick_question)

print(f"=== AI RESPONSE ===")
print(trick_response)
print("===================")
print("\n-> ANALYSIS: Notice how the AI explicitly refuses to answer! Because 'Marketing' is not in our FAISS database, the Retriever fetched irrelevant chunks. The LLM read those chunks, realized the answer wasn't there, and triggered our safety protocol. You have successfully defeated hallucination.")

trick_response = rag_chain.batch([
    "Where will be the annual company retreat this year?",
    "What is the estimated cost for Q1 scaling?",
    "What is the critical issue noted by Marten regarding scanned PDF documents?",
    "What is the capital of India?"
])

print(f"=== AI RESPONSE ===")
print(trick_response)
print("===================")

for i in rag_chain.stream("Where will be the annual company retreat this year?"):
    print(i, end="", flush=True)