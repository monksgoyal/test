"""
Snowflake API Client for executing SQL queries and retrieving data.
Uses Snowflake's SQL API (REST API) for authentication and query execution.
"""

import os
import time
import requests
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv


class SnowflakeAPIClient:
    """
    Client for interacting with Snowflake via REST API.

    Supports:
    - SQL query execution
    - Result retrieval
    - Async and sync query patterns
    """

    def __init__(
        self,
        account: str,
        user: str,
        password: str,
        warehouse: Optional[str] = None,
        database: Optional[str] = None,
        schema: Optional[str] = None,
        role: Optional[str] = None
    ):
        """
        Initialize Snowflake API client.

        Args:
            account: Snowflake account identifier (e.g., 'xy12345.us-east-1')
            user: Username for authentication
            password: Password for authentication
            warehouse: Default warehouse to use
            database: Default database to use
            schema: Default schema to use
            role: Default role to use
        """
        self.account = account
        self.user = user
        self.password = password
        self.warehouse = warehouse
        self.database = database
        self.schema = schema
        self.role = role

        # Construct base URL for SQL API
        self.base_url = f"https://{account}.snowflakecomputing.com/api/v2"

        # Session for connection pooling
        self.session = requests.Session()
        self.session.auth = (user, password)
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'User-Agent': 'SnowflakeAPIClient/1.0'
        })

    def execute_query(
        self,
        sql: str,
        timeout: int = 300,
        poll_interval: int = 2,
        parameters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a SQL query and return results.

        Args:
            sql: SQL statement to execute
            timeout: Maximum time to wait for query completion (seconds)
            poll_interval: Time between status checks (seconds)
            parameters: Optional parameters for parameterized queries

        Returns:
            Dictionary containing query results and metadata

        Raises:
            Exception: If query execution fails or times out
        """
        # Submit the query
        statement_handle = self._submit_statement(sql, parameters)

        # Poll for completion
        result = self._wait_for_completion(statement_handle, timeout, poll_interval)

        return result

    def _submit_statement(
        self,
        sql: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Submit a SQL statement for execution.

        Args:
            sql: SQL statement to execute
            parameters: Optional parameters for parameterized queries

        Returns:
            Statement handle for tracking execution
        """
        endpoint = f"{self.base_url}/statements"

        payload = {
            "statement": sql,
            "timeout": 60,
            "resultSetMetaData": {
                "format": "json"
            }
        }

        # Add optional parameters
        if self.warehouse:
            payload["warehouse"] = self.warehouse
        if self.database:
            payload["database"] = self.database
        if self.schema:
            payload["schema"] = self.schema
        if self.role:
            payload["role"] = self.role
        if parameters:
            payload["bindings"] = parameters

        try:
            response = self.session.post(endpoint, json=payload)
            response.raise_for_status()

            data = response.json()
            return data.get("statementHandle") or data.get("statementStatusUrl", "").split("/")[-1]

        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to submit SQL statement: {str(e)}")

    def _check_statement_status(self, statement_handle: str) -> Dict[str, Any]:
        """
        Check the status of a submitted statement.

        Args:
            statement_handle: Statement handle from submission

        Returns:
            Status information and results if available
        """
        endpoint = f"{self.base_url}/statements/{statement_handle}"

        try:
            response = self.session.get(endpoint)
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to check statement status: {str(e)}")

    def _wait_for_completion(
        self,
        statement_handle: str,
        timeout: int = 300,
        poll_interval: int = 2
    ) -> Dict[str, Any]:
        """
        Wait for statement execution to complete.

        Args:
            statement_handle: Statement handle from submission
            timeout: Maximum time to wait (seconds)
            poll_interval: Time between checks (seconds)

        Returns:
            Query results and metadata
        """
        start_time = time.time()

        while True:
            if time.time() - start_time > timeout:
                raise Exception(f"Query execution timed out after {timeout} seconds")

            status_data = self._check_statement_status(statement_handle)
            status = status_data.get("statementStatusUrl", "")

            # Check if query is complete
            if "resultSet" in status_data:
                return self._format_results(status_data)

            # Check for errors
            if status_data.get("message"):
                error_msg = status_data.get("message")
                raise Exception(f"Query execution failed: {error_msg}")

            # Wait before next check
            time.sleep(poll_interval)

    def _format_results(self, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format query results into a structured format.

        Args:
            response_data: Raw response from Snowflake API

        Returns:
            Formatted results with columns and rows
        """
        result_set = response_data.get("resultSet", {})

        # Extract column metadata
        columns = []
        for col in result_set.get("resultSetMetaData", {}).get("rowType", []):
            columns.append({
                "name": col.get("name"),
                "type": col.get("type"),
                "nullable": col.get("nullable", True)
            })

        # Extract rows
        rows = []
        for row_data in result_set.get("data", []):
            row = {}
            for idx, value in enumerate(row_data):
                if idx < len(columns):
                    row[columns[idx]["name"]] = value
            rows.append(row)

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "query_id": response_data.get("statementHandle"),
            "statement_status_url": response_data.get("statementStatusUrl")
        }

    def execute_async(self, sql: str, parameters: Optional[Dict[str, Any]] = None) -> str:
        """
        Execute a SQL query asynchronously without waiting for results.

        Args:
            sql: SQL statement to execute
            parameters: Optional parameters for parameterized queries

        Returns:
            Statement handle for later retrieval
        """
        return self._submit_statement(sql, parameters)

    def get_results(self, statement_handle: str) -> Dict[str, Any]:
        """
        Retrieve results for an async query.

        Args:
            statement_handle: Statement handle from async execution

        Returns:
            Query results and metadata
        """
        status_data = self._check_statement_status(statement_handle)

        if "resultSet" in status_data:
            return self._format_results(status_data)
        else:
            return {
                "status": "running",
                "statement_handle": statement_handle,
                "message": "Query still executing"
            }

    def close(self):
        """Close the HTTP session."""
        self.session.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def create_client_from_env() -> SnowflakeAPIClient:
    """
    Create a Snowflake client using environment variables.

    Environment variables:
        SNOWFLAKE_ACCOUNT: Account identifier
        SNOWFLAKE_USER: Username
        SNOWFLAKE_PASSWORD: Password
        SNOWFLAKE_WAREHOUSE: Warehouse (optional)
        SNOWFLAKE_DATABASE: Database (optional)
        SNOWFLAKE_SCHEMA: Schema (optional)
        SNOWFLAKE_ROLE: Role (optional)

    Returns:
        Configured SnowflakeAPIClient instance
    """
    load_dotenv()

    account = os.getenv("SNOWFLAKE_ACCOUNT")
    user = os.getenv("SNOWFLAKE_USER")
    password = os.getenv("SNOWFLAKE_PASSWORD")

    if not all([account, user, password]):
        raise ValueError(
            "Missing required environment variables. "
            "Please set SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, and SNOWFLAKE_PASSWORD"
        )

    return SnowflakeAPIClient(
        account=account,
        user=user,
        password=password,
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA"),
        role=os.getenv("SNOWFLAKE_ROLE")
    )
