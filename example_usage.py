"""
Example usage of the Snowflake API Client.

This script demonstrates various ways to interact with Snowflake via API:
- Basic query execution
- Using environment variables for configuration
- Async query execution
- Error handling
"""

from snowflake_client import SnowflakeAPIClient, create_client_from_env
import json


def example_basic_query():
    """Example: Execute a simple query using environment variables."""
    print("\n=== Example 1: Basic Query ===")

    # Create client from environment variables
    with create_client_from_env() as client:
        # Execute a simple query
        sql = "SELECT CURRENT_VERSION() AS version, CURRENT_TIMESTAMP() AS timestamp"

        print(f"Executing: {sql}")
        result = client.execute_query(sql)

        print(f"\nQuery ID: {result['query_id']}")
        print(f"Rows returned: {result['row_count']}")
        print(f"\nResults:")
        print(json.dumps(result['rows'], indent=2))


def example_table_query():
    """Example: Query data from a table."""
    print("\n=== Example 2: Table Query ===")

    with create_client_from_env() as client:
        # Query a table (replace with your actual table)
        sql = """
            SELECT *
            FROM your_table_name
            LIMIT 10
        """

        print(f"Executing: {sql}")

        try:
            result = client.execute_query(sql)

            print(f"\nColumns:")
            for col in result['columns']:
                print(f"  - {col['name']} ({col['type']})")

            print(f"\nRows returned: {result['row_count']}")
            print(f"\nSample data:")
            for i, row in enumerate(result['rows'][:3], 1):
                print(f"  Row {i}: {row}")

        except Exception as e:
            print(f"Error: {e}")


def example_parameterized_query():
    """Example: Execute a parameterized query."""
    print("\n=== Example 3: Parameterized Query ===")

    with create_client_from_env() as client:
        # Parameterized query for safety
        sql = "SELECT ? AS param1, ? AS param2"
        params = {"1": "value1", "2": 42}

        print(f"Executing: {sql}")
        print(f"Parameters: {params}")

        result = client.execute_query(sql, parameters=params)

        print(f"\nResults:")
        print(json.dumps(result['rows'], indent=2))


def example_async_query():
    """Example: Execute query asynchronously."""
    print("\n=== Example 4: Async Query ===")

    with create_client_from_env() as client:
        sql = "SELECT CURRENT_TIMESTAMP() AS timestamp"

        # Submit query without waiting
        print(f"Submitting async query: {sql}")
        statement_handle = client.execute_async(sql)
        print(f"Statement handle: {statement_handle}")

        # Do other work here...
        print("Doing other work while query executes...")

        # Retrieve results later
        print("Retrieving results...")
        result = client.get_results(statement_handle)

        if result.get('status') == 'running':
            print("Query still running, try again later")
        else:
            print(f"\nResults:")
            print(json.dumps(result['rows'], indent=2))


def example_manual_config():
    """Example: Create client with manual configuration."""
    print("\n=== Example 5: Manual Configuration ===")

    # Create client with explicit configuration
    client = SnowflakeAPIClient(
        account="your-account.us-east-1",
        user="your-username",
        password="your-password",
        warehouse="YOUR_WAREHOUSE",
        database="YOUR_DATABASE",
        schema="YOUR_SCHEMA",
        role="YOUR_ROLE"
    )

    try:
        sql = "SELECT CURRENT_USER() AS current_user"
        print(f"Executing: {sql}")

        result = client.execute_query(sql)
        print(f"\nResults:")
        print(json.dumps(result['rows'], indent=2))

    finally:
        client.close()


def example_aggregation_query():
    """Example: Execute an aggregation query."""
    print("\n=== Example 6: Aggregation Query ===")

    with create_client_from_env() as client:
        # Example aggregation (replace with your actual table)
        sql = """
            SELECT
                category,
                COUNT(*) as count,
                AVG(amount) as avg_amount,
                SUM(amount) as total_amount
            FROM your_table_name
            GROUP BY category
            ORDER BY total_amount DESC
            LIMIT 10
        """

        print(f"Executing aggregation query...")

        try:
            result = client.execute_query(sql)

            print(f"\nResults ({result['row_count']} rows):")
            for row in result['rows']:
                print(f"  {row}")

        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    print("Snowflake API Client - Example Usage")
    print("=" * 50)

    # Run examples
    try:
        # Basic examples that should work with any Snowflake account
        example_basic_query()

        # Uncomment the examples below and customize for your use case:
        # example_table_query()
        # example_parameterized_query()
        # example_async_query()
        # example_aggregation_query()

        # Example with manual configuration
        # example_manual_config()

    except ValueError as e:
        print(f"\nConfiguration Error: {e}")
        print("\nPlease create a .env file based on .env.example and set your credentials.")
    except Exception as e:
        print(f"\nError: {e}")
        print("\nMake sure your Snowflake credentials are correct and you have network access.")
