import argparse
import json
import logging
import os
import random
import socket
import sys
import time
import urllib.request

# Ensure executors use the same Python interpreter as the driver (important on Windows)
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def configure_app_logger(level_name: str) -> logging.Logger:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    return logging.getLogger("SparkClusterSampleApp")


def parse_args() -> argparse.Namespace:
    default_master = os.environ.get(
        "SPARK_MASTER_URL", f"spark://{socket.gethostname()}:7077"
    )
    parser = argparse.ArgumentParser(
        description="Connect to a running Spark Standalone server, delegate tasks, and print logs."
    )
    parser.add_argument(
        "--master",
        default=default_master,
        help=f"Spark master URL (default: {default_master})",
    )
    parser.add_argument(
        "--app-name",
        default="SparkClusterSampleApp",
        help="Spark application name",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARN", "ERROR"],
        help="Spark & application log level (default: INFO)",
    )
    parser.add_argument(
        "--partitions",
        type=int,
        default=4,
        help="Number of partitions for delegated tasks (default: 4)",
    )
    parser.add_argument(
        "--samples-per-partition",
        type=int,
        default=100_000,
        help="Monte Carlo samples per partition (default: 100000)",
    )
    return parser.parse_args()


def run_monte_carlo_partition(partition_index: int, iterator):
    """Executed on Spark worker executors: estimates Pi hits and reports worker metadata."""
    samples = sum(1 for _ in iterator)
    rng = random.Random(42 + partition_index)
    inside = 0
    for _ in range(samples):
        x = rng.random()
        y = rng.random()
        if x * x + y * y <= 1.0:
            inside += 1

    yield {
        "partition": partition_index,
        "host": socket.gethostname(),
        "pid": os.getpid(),
        "samples": samples,
        "inside": inside,
    }


def print_executor_summary(spark: SparkSession, logger: logging.Logger) -> None:
    sc = spark.sparkContext
    status_tracker = sc.statusTracker()
    logger.info("Spark App ID: %s", sc.applicationId)
    logger.info("Spark UI URL: %s", sc.uiWebUrl)
    logger.info("Default Parallelism: %s", sc.defaultParallelism)

    try:
        active_job_ids = status_tracker.getActiveJobsIds()
        logger.info("Active Job IDs at completion check: %s", active_job_ids)
    except Exception as exc:
        logger.warning("Could not query active jobs: %s", exc)

    # Query Spark UI REST API for per-executor cores, tasks, and memory info
    if sc.uiWebUrl:
        url = f"{sc.uiWebUrl.rstrip('/')}/api/v1/applications/{sc.applicationId}/executors"
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                executors = json.loads(resp.read().decode("utf-8"))
            logger.info("Allocated executors (%d total):", len(executors))
            for ex in executors:
                max_mb = ex.get("maxMemory", 0) / (1024 * 1024)
                used_mb = ex.get("memoryUsed", 0) / (1024 * 1024)
                logger.info(
                    "  executor=%s host=%s cores=%s activeTasks=%s completedTasks=%s mem=%.1f/%.1f MB",
                    ex.get("id"),
                    ex.get("hostPort"),
                    ex.get("totalCores"),
                    ex.get("activeTasks"),
                    ex.get("completedTasks"),
                    used_mb,
                    max_mb,
                )
            return
        except Exception as exc:
            logger.warning("Could not query Spark UI executors API (%s): %s", url, exc)

    # Fallback to JVM SparkContext executor memory status
    try:
        mem_status = sc._jsc.sc().getExecutorMemoryStatus()
        logger.info("Executor memory status entries: %d", mem_status.size())
    except Exception as exc:
        logger.warning("Could not query executor memory status: %s", exc)


def main() -> None:
    args = parse_args()
    logger = configure_app_logger(args.log_level)

    logger.info("Connecting to Spark master: %s", args.master)
    start_time = time.perf_counter()

    spark = (
        SparkSession.builder.appName(args.app_name)
        .master(args.master)
        .config("spark.ui.showConsoleProgress", "true")
        .getOrCreate()
    )

    sc = spark.sparkContext
    # Set Spark's log4j log level so Spark driver/task scheduling logs are printed
    sc.setLogLevel(args.log_level)

    try:
        logger.info("Connected! Master=%s, AppId=%s", sc.master, sc.applicationId)

        # Task 1: Delegated RDD computation across worker partitions
        total_samples = args.partitions * args.samples_per_partition
        logger.info(
            "Delegating RDD task: Monte Carlo Pi (%d partitions, %d total samples)...",
            args.partitions,
            total_samples,
        )

        rdd = sc.parallelize(range(total_samples), numSlices=args.partitions)
        partition_results = rdd.mapPartitionsWithIndex(run_monte_carlo_partition).collect()

        total_inside = 0
        for res in partition_results:
            total_inside += res["inside"]
            logger.info(
                "Worker result -> partition=%d host=%s pid=%d samples=%d inside=%d",
                res["partition"],
                res["host"],
                res["pid"],
                res["samples"],
                res["inside"],
            )

        pi_estimate = 4.0 * total_inside / total_samples
        logger.info("******Estimated Pi = %.6f*******", pi_estimate)

        # Task 2: Delegated Spark SQL / DataFrame aggregation
        logger.info("Delegating DataFrame aggregation task...")
        df = spark.createDataFrame(partition_results)
        summary_df = df.groupBy("host", "pid").agg(
            F.count("partition").alias("partitions_handled"),
            F.sum("samples").alias("total_samples"),
            F.sum("inside").alias("total_inside"),
        )
        summary_df.show(truncate=False)

        print_executor_summary(spark, logger)
        elapsed = time.perf_counter() - start_time
        logger.info("All delegated tasks completed in %.2fs", elapsed)
    finally:
        logger.info("Stopping SparkSession...")
        spark.stop()
        logger.info("SparkSession stopped cleanly.")


if __name__ == "__main__":
    main()
