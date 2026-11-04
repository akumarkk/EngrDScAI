from pyspark.sql import SparkSession

# Connect from Windows host to Docker container via Spark Connect
spark = SparkSession.builder \
    .remote("sc://localhost:15002") \
    .getOrCreate()

df = spark.createDataFrame([("Alice", 1), ("Bob", 2)], ["Name", "Value"])
df.show()