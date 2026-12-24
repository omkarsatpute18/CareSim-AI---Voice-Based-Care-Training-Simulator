"""Verify Redis connectivity using synthetic test data."""

from uuid import uuid4

from dotenv import load_dotenv
from upstash_redis import Redis


def main():
    load_dotenv()

    redis = Redis.from_env()

    key = f"caresim:connection-test:{uuid4()}"
    value = "CARESIM_REDIS_READY"

    try:
        print("=" * 50)
        print("CARESIM AI - REDIS CONNECTION TEST")
        print("=" * 50)

        print("Ping:", redis.ping())

        redis.set(key, value, ex=60)
        print("Write: PASSED")

        retrieved = redis.get(key)

        if retrieved != value:
            raise RuntimeError("Redis value mismatch.")

        print("Read: PASSED")

        ttl = redis.ttl(key)

        if not 0 < ttl <= 60:
            raise RuntimeError("Invalid expiration time.")

        print("TTL:", ttl, "seconds")
        print("Expiration configuration: PASSED")

        deleted = redis.delete(key)

        if deleted != 1:
            raise RuntimeError("Redis deletion failed.")

        print("Delete: PASSED")

        if redis.get(key) is not None:
            raise RuntimeError("Test key still exists.")

        print("\nALL REDIS CONNECTION CHECKS PASSED")

    finally:
        redis.delete(key)


if __name__ == "__main__":
    main()