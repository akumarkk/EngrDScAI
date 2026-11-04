##### set up steps

```



docker run -d --name spark-connect `
  -p 15002:15002 `
  -p 4040:4040 `
  -e SPARK_NO_DAEMONIZE=1 `
  spark:python3-java25 `
  /opt/spark/sbin/start-connect-server.sh --master "local[*]" `
    --conf spark.jars.ivy=/tmp/.ivy2 `
    --packages org.apache.spark:spark-connect_2.13:4.2.1
```