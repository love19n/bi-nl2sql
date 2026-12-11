from __future__ import annotations

import argparse
import asyncio
import statistics
import time

import httpx


async def one_request(client: httpx.AsyncClient, url: str, payload: dict) -> float:
    started = time.perf_counter()
    response = await client.post(url, json=payload)
    response.raise_for_status()
    return (time.perf_counter() - started) * 1000


async def main() -> None:
    parser = argparse.ArgumentParser(description="Simple async load test")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/v1/query")
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--requests", type=int, default=200)
    args = parser.parse_args()

    payload = {"question": "上个月各区域销售额是多少？", "session_id": "load-test"}
    latencies: list[float] = []
    async with httpx.AsyncClient(timeout=60) as client:
        semaphore = asyncio.Semaphore(args.concurrency)

        async def worker() -> None:
            async with semaphore:
                latencies.append(await one_request(client, args.url, payload))

        await asyncio.gather(*(worker() for _ in range(args.requests)))

    latencies.sort()
    p95 = latencies[int(len(latencies) * 0.95) - 1]
    print(
        {
            "requests": len(latencies),
            "concurrency": args.concurrency,
            "avg_ms": round(statistics.mean(latencies), 2),
            "p95_ms": round(p95, 2),
            "max_ms": round(max(latencies), 2),
        }
    )


if __name__ == "__main__":
    asyncio.run(main())