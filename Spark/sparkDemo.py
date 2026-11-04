from pyspark.sql import SparkSession


def main():
    # 1. Initialize SparkSession
    spark = (
        SparkSession.builder.appName("PySparkSQLDemo")
        .master("local[*]")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")
    print("=== PySpark Session Created for Spark SQL ===")

    # 2. Sample Data: Employees and Departments
    employees_data = [
        (1, "Alice", "Engineering", 85000, "SF"),
        (2, "Bob", "Engineering", 92000, "SF"),
        (3, "Charlie", "Sales", 60000, "NY"),
        (4, "Diana", "Sales", 65000, "NY"),
        (5, "Evan", "Engineering", 110000, "NY"),
        (6, "Fiona", "Marketing", 72000, "SF"),
        (7, "George", "Marketing", 68000, "NY"),
    ]
    emp_schema = ["emp_id", "name", "department", "salary", "location_code"]

    departments_data = [
        ("Engineering", "Building A", "Tech"),
        ("Sales", "Building B", "Commercial"),
        ("Marketing", "Building C", "Commercial"),
    ]
    dept_schema = ["department_name", "building", "category"]

    # 3. Create DataFrames and register them as SQL Temporary Views
    df_employees = spark.createDataFrame(employees_data, emp_schema)
    df_departments = spark.createDataFrame(departments_data, dept_schema)

    df_employees.createOrReplaceTempView("employees")
    df_departments.createOrReplaceTempView("departments")

    print("\n--- Temporary Views 'employees' and 'departments' Registered ---")

    # 4. Spark SQL Query 1: Basic Aggregation and Grouping
    print(
        "\n--- Query 1: Department Headcount and Salary Statistics (SQL) ---"
    )
    query1 = """
        SELECT 
            department,
            COUNT(*) AS employee_count,
            ROUND(AVG(salary), 2) AS avg_salary,
            MAX(salary) AS max_salary
        FROM employees
        GROUP BY department
        ORDER BY avg_salary DESC
    """
    spark.sql(query1).show()

    # 5. Spark SQL Query 2: Multi-Table JOINs and Filtering
    print(
        "\n--- Query 2: High Earners with Building and Category Info (SQL JOIN) ---"
    )
    query2 = """
        SELECT 
            e.name,
            e.department,
            d.building,
            d.category,
            e.salary
        FROM employees e
        JOIN departments d ON e.department = d.department_name
        WHERE e.salary > 70000
        ORDER BY e.salary DESC
    """
    spark.sql(query2).show()

    # 6. Spark SQL Query 3: Advanced Analytics (Window Functions & CTEs)
    print(
        "\n--- Query 3: Top Earner in Each Department Using Window Functions ---"
    )
    query3 = """
        WITH RankedEmployees AS (
            SELECT 
                name,
                department,
                salary,
                ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) as rank
            FROM employees
        )
        SELECT department, name, salary
        FROM RankedEmployees
        WHERE rank = 1
    """
    spark.sql(query3).show()

    # 7. Stop SparkSession
    spark.stop()
    print("=== PySpark Session Stopped ===")


if __name__ == "__main__":
    main()