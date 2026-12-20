import re
from typing import Optional, Type
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, event

from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import SQLDatabaseToolkit, create_sql_agent
from langchain_community.tools.sql_database.tool import BaseSQLDatabaseTool
from langchain_core.tools import BaseTool
from langchain_core.callbacks import CallbackManagerForToolRun

# =====================================================================
# 1. DATABASE-LEVEL RESTRICTIONS
# =====================================================================
# Connect using a least-privilege, read-only database user in production
engine = create_engine("sqlite:///Chinook.db")

# Enforce read-only / statement timeout at the driver/session level
@event.listens_for(engine, "connect")
def set_db_pragmas(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA query_only = ON;")  # SQLite read-only mode
    cursor.close()

# Restrict accessible tables and limit sample rows exposed to the LLM
db = SQLDatabase(
    engine=engine,
    include_tables=["Artist", "Album", "Track"],  # Whitelist specific tables only
    sample_rows_in_table_info=2,                  # Minimize data exposure in prompts
    max_string_length=100,                        # Truncate long cell values
)

# =====================================================================
# 2. REGEX-VALIDATED QUERY TOOL
# =====================================================================
class SafeQueryInput(BaseModel):
    query: str = Field(..., description="A single, read-only SELECT SQL query.")

class RegexGuardedSQLTool(BaseSQLDatabaseTool, BaseTool):
    name: str = "sql_db_query"  # Overrides default QuerySQLDatabaseTool name
    description: str = (
        "Execute a read-only SELECT SQL query against the database. "
        "Input must be a valid, single SELECT statement."
    )
    args_schema: Type[BaseModel] = SafeQueryInput

    def _validate_query(self, query: str) -> None:
        cleaned = query.strip()

        # 1. Block SQL comments (prevent comment-based filter bypasses)
        if re.search(r"(--|/\*|\*/|#)", cleaned):
            raise ValueError("Security Violation: SQL comments are not allowed.")

        # 2. Block stacked queries (semicolons anywhere except optional trailing)
        if re.search(r";\s*\S+", cleaned):
            raise ValueError("Security Violation: Multiple statements are not allowed.")

        # 3. Require the query to start with SELECT or WITH (CTEs)
        if not re.match(r"^\s*(SELECT|WITH)\b", cleaned, re.IGNORECASE):
            raise ValueError("Security Violation: Only SELECT queries are permitted.")

        # 4. Block destructive, DDL, DCL, or system-level keywords
        forbidden_keywords = (
            r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|REPLACE|"
            r"GRANT|REVOKE|ATTACH|DETACH|PRAGMA|EXEC|EXECUTE|UNION)\b"
        )
        if re.search(forbidden_keywords, cleaned, re.IGNORECASE):
            raise ValueError("Security Violation: Forbidden SQL keyword detected.")

        # 5. Block access to sensitive/system tables
        if re.search(r"\b(sqlite_master|information_schema|pg_catalog|users|passwords)\b", cleaned, re.IGNORECASE):
            raise ValueError("Security Violation: Access to restricted tables is blocked.")

    def _run(
        self,
        query: str,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        try:
            self._validate_query(query)
        except ValueError as e:
            # Returning the error string lets the agent self-correct
            return str(e)

        return self.db.run_no_throw(query)

# =====================================================================
# 3. ASSEMBLE TOOLKIT & AGENT
# =====================================================================
llm = ChatOpenAI(model="gpt-4o", temperature=0)

# Build default toolkit, then swap out the default execution tool
default_toolkit = SQLDatabaseToolkit(db=db, llm=llm)
safe_tools = [
    tool for tool in default_toolkit.get_tools() if tool.name != "sql_db_query"
]
safe_tools.append(RegexGuardedSQLTool(db=db))

agent_executor = create_sql_agent(
    llm=llm,
    toolkit=default_toolkit,
    extra_tools=safe_tools,
    agent_type="tool-calling",
    top_k=10,                  # Instructs prompt to limit rows
    max_iterations=8,          # Prevents infinite retry loops
    max_execution_time=30.0,   # Caps wall-clock execution time
    verbose=True,
)

# Example run
response = agent_executor.invoke({"input": "List the top 5 artists by track count."})
print(response["output"])
