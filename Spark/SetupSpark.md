####Setup cmds

[Environment]::SetEnvironmentVariable("SPARK_WORKER_DIR",  "C:\SparkData\work",       "Machine")
[Environment]::SetEnvironmentVariable("SPARK_LOCAL_DIRS", "C:\SparkData\local-dirs", "Machine")
[Environment]::SetEnvironmentVariable("SPARK_LOG_DIR",    "C:\SparkData\logs",       "Machine")

# 3. Verify all three landed correctly
[Environment]::GetEnvironmentVariable("SPARK_WORKER_DIR",  "Machine")
[Environment]::GetEnvironmentVariable("SPARK_LOCAL_DIRS", "Machine")
[Environment]::GetEnvironmentVariable("SPARK_LOG_DIR",    "Machine")


##### master/slave

spark-class.cmd org.apache.spark.deploy.master.Master
spark-class.cmd org.apache.spark.deploy.worker.Worker spark://dekstp:7077