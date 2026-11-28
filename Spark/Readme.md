##### Single node cluster
https://spark.apache.org/docs/latest/spark-standalone.html


##### setup

```
[Environment]::SetEnvironmentVariable(
     "SPARK_HOME",
     "C:\Program Files\Apache\Apache_Spark\spark-4.3.0-bin-hadoop3-connect",
     "Machine"
 )

New-Item -ItemType Directory -Force -Path "C:\Program Files\Apache\Apache_Spark"

tar -xzf 'C:\Users\Anil Krishna\Downloads\spark-4.3.0-bin-hadoop3-connect (1).tgz' -C "C:\Program Files\Apache\Apache_Spark"


```

##### trouble shoot
## `spark-shell.cmd --version` / `spark-submit2.cmd --version` Prints Nothing on Windows (`spark-4.3.0-bin-hadoop3-connect`)

### Symptom
Running `spark-shell.cmd --version` or `spark-submit2.cmd --version` exits with code `0` and produces no output, whereas invoking `spark-class2.cmd org.apache.spark.deploy.SparkSubmit --version` directly prints the Spark version banner.

### Cause
In the `spark-*-bin-hadoop3-connect` distribution, `bin\spark-shell2.cmd` and `bin\spark-submit2.cmd` default to Spark Connect mode when `SPARK_CONNECT_MODE` is unset:

```bat
if [%SPARK_CONNECT_MODE%] == [] set SPARK_CONNECT_MODE=1
```

#### Fix
$env:SPARK_CONNECT_MODE = "0"
spark-shell.cmd --version