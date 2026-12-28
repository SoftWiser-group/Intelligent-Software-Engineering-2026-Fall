"""Inspect pool performance and health information."""

import pgdb

from dbutils.health_check_pooled_db import HealthCheckPooledDB
from dbutils.performance_optimized_pooled_db import PerformanceOptimizedPooledDB


def main():
    pool = PerformanceOptimizedPooledDB(
        creator=pgdb,
        mincached=5,
        maxcached=20,
        maxconnections=50,
        blocking=True,
        database="mydb",
        user="user",
        password="secret",
    )
    db = pool.connection()
    db.close()
    print("performance:", pool.performance_report())

    health_pool = HealthCheckPooledDB(
        creator=pgdb,
        mincached=2,
        maxcached=10,
        maxconnections=20,
        database="mydb",
        user="user",
        password="secret",
        health_check_interval=60,
    )
    health_pool.health_check()
    print("health:", health_pool.health_report())


if __name__ == "__main__":
    main()
