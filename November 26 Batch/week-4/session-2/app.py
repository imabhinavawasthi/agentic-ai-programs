import os
from dotenv import load_dotenv
import sqlite3
import pandas as pd
from langchain_community.utilities import SQLDatabase
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.agent_toolkits import create_sql_agent

print("="*60)
print(" INITIATING TEXT-TO-SQL AGENT ORCHESTRATION ")
print("="*60)

print("[System] Bootstrapping local SQLite Data Warehouse...")

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")


# 1. Connect to a local SQLite file (creates it if it doesn't exist)
conn = sqlite3.connect("corporate_warehouse.db")
cursor = conn.cursor()

# 2. The DDL: Creating the executive_financials table
cursor.execute('''
CREATE TABLE IF NOT EXISTS executive_financials (
    transaction_id TEXT PRIMARY KEY,
    department_name TEXT,
    fiscal_quarter TEXT,
    revenue_usd REAL,
    operational_costs REAL,
    approval_status TEXT
)
''')

# 3. Injecting the Mock Data
mock_data = [
    ('TXN-001', 'Engineering', 'Q3', 1500000.00, 800000.00, 'APPROVED'),
    ('TXN-002', 'Marketing', 'Q3', 450000.00, 600000.00, 'APPROVED'), # Note the loss here
    ('TXN-003', 'Sales', 'Q3', 3200000.00, 400000.00, 'APPROVED'),
    ('TXN-004', 'Engineering', 'Q4', 2100000.00, 950000.00, 'PENDING'),
    ('TXN-005', 'HR', 'Q4', 0.00, 120000.00, 'APPROVED')
]

cursor.executemany('''
INSERT OR IGNORE INTO executive_financials
VALUES (?, ?, ?, ?, ?, ?)
''', mock_data)

conn.commit()
conn.close()

print("[System] Database 'corporate_warehouse.db' is online and populated.")

# 1. Connect LangChain to the SQLite database
db = SQLDatabase.from_uri("sqlite:///corporate_warehouse.db")

# 2. Initialize the AI Compiler (Gemini 2.5 Flash)
# We set temperature to 0.0 because SQL requires strict determinism, not creativity.
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.0)

print("[System] Connecting AI Agent to the Database Schema...")

# 3. Create the Autonomous SQL Agent
# 'verbose=True' is CRITICAL for teaching. It lets students see the Agent's thought process,
# the exact SQL it writes, and how it handles errors in real-time.
sql_agent = create_sql_agent(
    llm=llm,
    db=db,
    agent_type="zero-shot-react-description",
    verbose=True, # logging
    max_iterations = 30 # Our Circuit Breaker from Part 4!
)

print("[System] Agent online. Ready for natural language queries.\n")

executive_query = (
    "Calculate the total net profit (revenue minus costs) across all departments "
    "for Q3. Only include approved transactions."
)

print("="*40)
print(f"User Query: '{executive_query}'")
print("="*40)

# Invoke the agent. Watch the verbose output in the terminal as it writes the SQL!
final_answer = sql_agent.invoke({"input": executive_query})

print("\n" + "="*40)
print(" FINAL SYNTHESIZED ANSWER ")
print("="*40)
print(final_answer['output'])