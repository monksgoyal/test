# Snowflake API Integration

A Python client for integrating with Snowflake via REST API to execute SQL queries and retrieve data.

## Features

- Execute SQL queries using Snowflake's REST API
- Synchronous and asynchronous query execution
- Parameterized queries for security
- Automatic result pagination and formatting
- Environment-based configuration
- Context manager support for clean resource management

## Prerequisites

- Python 3.7+
- Snowflake account with API access enabled
- Valid Snowflake credentials (account, username, password)

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd test
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure your Snowflake credentials:
```bash
cp .env.example .env
```

4. Edit `.env` with your Snowflake credentials:
```
SNOWFLAKE_ACCOUNT=your-account-identifier
SNOWFLAKE_USER=your-username
SNOWFLAKE_PASSWORD=your-password
SNOWFLAKE_WAREHOUSE=your-warehouse
SNOWFLAKE_DATABASE=your-database
SNOWFLAKE_SCHEMA=your-schema
SNOWFLAKE_ROLE=your-role
```

## Configuration

### Account Identifier

Your Snowflake account identifier typically follows these formats:
- `<account_locator>.<region>` (e.g., `xy12345.us-east-1`)
- `<orgname>-<account_name>` (e.g., `myorg-myaccount`)

You can find your account identifier in the Snowflake web UI URL or by running:
```sql
SELECT CURRENT_ACCOUNT();
```

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SNOWFLAKE_ACCOUNT` | Yes | Your Snowflake account identifier |
| `SNOWFLAKE_USER` | Yes | Username for authentication |
| `SNOWFLAKE_PASSWORD` | Yes | Password for authentication |
| `SNOWFLAKE_WAREHOUSE` | No | Default warehouse to use |
| `SNOWFLAKE_DATABASE` | No | Default database to use |
| `SNOWFLAKE_SCHEMA` | No | Default schema to use |
| `SNOWFLAKE_ROLE` | No | Default role to use |

## Usage

### Basic Query Execution

```python
from snowflake_client import create_client_from_env

# Create client from environment variables
with create_client_from_env() as client:
    # Execute a query
    sql = "SELECT * FROM my_table LIMIT 10"
    result = client.execute_query(sql)

    # Access results
    print(f"Rows returned: {result['row_count']}")
    for row in result['rows']:
        print(row)
```

### Manual Configuration

```python
from snowflake_client import SnowflakeAPIClient

# Create client with explicit configuration
client = SnowflakeAPIClient(
    account="your-account.us-east-1",
    user="your-username",
    password="your-password",
    warehouse="MY_WAREHOUSE",
    database="MY_DATABASE",
    schema="PUBLIC"
)

result = client.execute_query("SELECT CURRENT_TIMESTAMP()")
client.close()
```

### Parameterized Queries

```python
with create_client_from_env() as client:
    sql = "SELECT * FROM users WHERE user_id = ? AND status = ?"
    params = {"1": 12345, "2": "active"}

    result = client.execute_query(sql, parameters=params)
```

### Async Query Execution

```python
with create_client_from_env() as client:
    # Submit query without waiting
    statement_handle = client.execute_async(
        "SELECT * FROM large_table"
    )

    # Do other work...

    # Retrieve results later
    result = client.get_results(statement_handle)

    if result.get('status') == 'running':
        print("Query still executing")
    else:
        print(f"Results: {result['rows']}")
```

### Result Format

Query results are returned as a dictionary with the following structure:

```python
{
    "columns": [
        {"name": "column1", "type": "VARCHAR", "nullable": True},
        {"name": "column2", "type": "NUMBER", "nullable": False}
    ],
    "rows": [
        {"column1": "value1", "column2": 123},
        {"column1": "value2", "column2": 456}
    ],
    "row_count": 2,
    "query_id": "01b1e8d2-0000-0001-0000-0001234abcde",
    "statement_status_url": "https://..."
}
```

## Examples

See `example_usage.py` for comprehensive examples including:

- Basic query execution
- Table queries with column metadata
- Parameterized queries
- Async query patterns
- Aggregation queries
- Manual configuration

Run the examples:
```bash
python example_usage.py
```

## API Reference

### SnowflakeAPIClient

#### Constructor

```python
SnowflakeAPIClient(
    account: str,
    user: str,
    password: str,
    warehouse: Optional[str] = None,
    database: Optional[str] = None,
    schema: Optional[str] = None,
    role: Optional[str] = None
)
```

#### Methods

**execute_query(sql, timeout=300, poll_interval=2, parameters=None)**

Execute a SQL query and wait for results.

- `sql` (str): SQL statement to execute
- `timeout` (int): Maximum wait time in seconds (default: 300)
- `poll_interval` (int): Seconds between status checks (default: 2)
- `parameters` (dict): Optional query parameters
- Returns: Dictionary with query results and metadata

**execute_async(sql, parameters=None)**

Submit a query without waiting for results.

- `sql` (str): SQL statement to execute
- `parameters` (dict): Optional query parameters
- Returns: Statement handle (str) for later retrieval

**get_results(statement_handle)**

Retrieve results for an async query.

- `statement_handle` (str): Handle from `execute_async()`
- Returns: Dictionary with results or status

**close()**

Close the HTTP session and release resources.

### Helper Functions

**create_client_from_env()**

Create a configured client using environment variables.

- Returns: `SnowflakeAPIClient` instance
- Raises: `ValueError` if required variables are missing

## Architecture

This client uses Snowflake's SQL REST API which provides:

1. **Statement Submission**: POST SQL to `/api/v2/statements`
2. **Status Polling**: GET `/api/v2/statements/{handle}` to check progress
3. **Result Retrieval**: Results returned when query completes

The API supports:
- Standard SQL queries (SELECT, INSERT, UPDATE, DELETE)
- DDL operations (CREATE, ALTER, DROP)
- Session management (USE DATABASE, USE WAREHOUSE, etc.)
- Parameterized queries for SQL injection prevention

## Security Best Practices

1. **Never commit `.env` file** - Use `.env.example` as a template
2. **Use parameterized queries** - Prevents SQL injection
3. **Rotate credentials regularly** - Update passwords periodically
4. **Limit permissions** - Use roles with minimal required privileges
5. **Use HTTPS only** - API client enforces HTTPS connections

## Troubleshooting

### Authentication Errors

```
Failed to submit SQL statement: 401 Unauthorized
```

**Solution**: Verify your credentials in `.env` are correct.

### Account Identifier Issues

```
Failed to submit SQL statement: Could not resolve host
```

**Solution**: Check your `SNOWFLAKE_ACCOUNT` format. Try these formats:
- `<account_locator>.<region>` (e.g., `xy12345.us-east-1`)
- `<orgname>-<account_name>` (e.g., `myorg-myaccount`)

### Timeout Errors

```
Query execution timed out after 300 seconds
```

**Solution**: Increase the `timeout` parameter for long-running queries:
```python
result = client.execute_query(sql, timeout=600)  # 10 minutes
```

### Network Errors

```
Failed to submit SQL statement: Connection refused
```

**Solution**: Check your network connection and firewall settings. Snowflake API requires outbound HTTPS access.

## License

MIT

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

## Support

For issues related to:
- **This client**: Open a GitHub issue
- **Snowflake API**: Consult [Snowflake SQL API documentation](https://docs.snowflake.com/en/developer-guide/sql-api/index.html)
- **Snowflake platform**: Contact Snowflake support
