"""
Football Analytics Data Platform - Workflow Orchestration (Prefect DAG)
Phase 4: Automated ELT pipeline with retries, quality gates, and failure recovery.
"""
import sys
import os

# Isolate Prefect home directory to local workspace per DEC-106
os.environ["PREFECT_HOME"] = os.path.abspath(os.path.join(os.path.dirname(__file__), ".prefect"))
os.environ["PREFECT_SERVER_SERVICES_TELEMETRY_ENABLED"] = "false"

import subprocess
import time
import psycopg2
from prefect import flow, task, get_run_logger

DB_PARAMS = {
    "dbname": "football_db",
    "user": "postgres",
    "password": "postgres",
    "host": "localhost",
    "port": "5432"
}

@task(name="check_db_connectivity", retries=2, retry_delay_seconds=5, log_prints=True)
def check_db_connectivity():
    """
    Task 1: Pre-flight check asserting PostgreSQL is active and reachable.
    Fails fast if the database container is down.
    """
    logger = get_run_logger()
    logger.info("Executing pre-flight PostgreSQL connectivity check...")
    try:
        conn = psycopg2.connect(**DB_PARAMS)
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        cur.execute("SELECT current_database();")
        db_name = cur.fetchone()[0]
        cur.close()
        conn.close()
        logger.info(f"Connected successfully to '{db_name}'. Engine: {version}")
        return True
    except Exception as e:
        logger.error(f"PostgreSQL pre-flight connectivity check FAILED: {e}")
        raise RuntimeError(f"Database unavailable: {e}")


@task(name="run_bronze_ingestion", retries=3, retry_delay_seconds=10, log_prints=True)
def run_bronze_ingestion():
    """
    Task 2: High-throughput multi-match ingestion engine (Bronze Layer).
    Extracts raw Premier League match & event streams and upserts them into PostgreSQL.
    Configured with 3 retries and 10s delay to withstand transient network failures.
    """
    logger = get_run_logger()
    logger.info("Starting Bronze layer ingestion (StatsBomb Premier League 2015/16)...")
    
    cmd = [sys.executable, "ingest.py"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        logger.error(f"Bronze ingestion script failed with code {result.returncode}:\n{result.stderr}")
        raise RuntimeError(f"Bronze ingestion failed: {result.stderr}")
    
    # Extract summary line from stdout if present
    stdout_lines = result.stdout.strip().splitlines()
    summary_preview = "\n".join(stdout_lines[-10:])
    logger.info(f"Bronze ingestion completed successfully.\n{summary_preview}")
    return {"status": "SUCCESS", "exit_code": result.returncode}


@task(name="run_dbt_models", retries=1, retry_delay_seconds=5, log_prints=True)
def run_dbt_models():
    """
    Task 3: Dimensional modeling transformation (Silver Staging & Gold Marts).
    Compiles and executes dbt models pushing transformation compute into PostgreSQL.
    """
    logger = get_run_logger()
    logger.info("Executing dbt transformations (dbt run in football_dbt/)...")
    
    cmd = [sys.executable, "-m", "dbt.cli.main", "run"]
    result = subprocess.run(cmd, cwd="football_dbt", capture_output=True, text=True)
    
    if result.returncode != 0:
        logger.error(f"dbt run failed with code {result.returncode}:\n{result.stderr}\n{result.stdout}")
        raise RuntimeError(f"dbt run failed: {result.stdout}")
    
    stdout_lines = result.stdout.strip().splitlines()
    summary_preview = "\n".join([line for line in stdout_lines if "OK created" in line or "Finished" in line or "Completed" in line or "PASS" in line])
    logger.info(f"dbt models materialized successfully in PostgreSQL:\n{summary_preview if summary_preview else result.stdout[-500:]}")
    return {"status": "SUCCESS", "exit_code": result.returncode}


@task(name="run_dbt_tests", retries=0, log_prints=True)
def run_dbt_tests():
    """
    Task 4: Data Quality & Integrity Gate (dbt test).
    Enforces referential integrity, pitch coordinate boundaries, and competition quotas.
    Acts as a blocking circuit breaker: fails pipeline before data can reach Power BI.
    """
    logger = get_run_logger()
    logger.info("Executing dbt data quality contracts and domain assertions (dbt test)...")
    
    cmd = [sys.executable, "-m", "dbt.cli.main", "test"]
    result = subprocess.run(cmd, cwd="football_dbt", capture_output=True, text=True)
    
    if result.returncode != 0:
        logger.error(f"DATA QUALITY BREACH: dbt test failed!\n{result.stdout}")
        raise RuntimeError("dbt test suite failed! Circuit breaker tripped.")
    
    stdout_lines = result.stdout.strip().splitlines()
    summary = "\n".join(stdout_lines[-5:])
    logger.info(f"All Data Quality Gates PASSED:\n{summary}")
    return {"status": "PASSED", "exit_code": result.returncode}


@flow(name="football-analytics-elt", log_prints=True)
def football_analytics_elt_pipeline():
    """
    Master Orchestration Flow (DAG):
    Step 1: Check Database Connectivity
    Step 2: Bronze Ingestion (with retries)
    Step 3: dbt Dimensional Models (Silver & Gold)
    Step 4: dbt Data Quality Gate (Blocking Circuit Breaker)
    """
    logger = get_run_logger()
    start_time = time.time()
    logger.info("=================================================================")
    logger.info(">>> LAUNCHING FOOTBALL ANALYTICS ELT PIPELINE (PREFECT DAG) <<<")
    logger.info("=================================================================")
    
    # 1. Pre-flight DB Check
    db_ok = check_db_connectivity()
    
    # 2. Ingestion (Bronze Layer)
    ingest_result = run_bronze_ingestion(wait_for=[db_ok])
    
    # 3. Transformations (Silver Staging + Gold Star Schema Marts)
    dbt_models_result = run_dbt_models(wait_for=[ingest_result])
    
    # 4. Data Quality Gate (Blocking Circuit Breaker)
    quality_gate_result = run_dbt_tests(wait_for=[dbt_models_result])
    
    duration = time.time() - start_time
    logger.info("=================================================================")
    logger.info(f">>> PIPELINE EXECUTION COMPLETED IN {duration:.2f}s WITH ZERO ERRORS <<<")
    logger.info("=================================================================")
    return {
        "status": "SUCCESS",
        "duration_seconds": round(duration, 2),
        "quality_gate": quality_gate_result["status"]
    }


if __name__ == "__main__":
    football_analytics_elt_pipeline()
