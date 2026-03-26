## 2026-03-26 - Parallelizing Data Collection in DataAgent

**Learning:** Network-bound operations like fetching data from multiple APIs (news, social, category-specific) are a major bottleneck when executed sequentially. In this codebase, the `DataAgent` was spending ~100ms per source, leading to ~300ms+ total collection time. Using `asyncio.gather` with `return_exceptions=True` allows all sources to be fetched in parallel while ensuring that one failing source doesn't crash the entire pipeline.

**Action:** Always look for sequential `await` calls in loops or blocks that perform independent network requests and replace them with `asyncio.gather` to improve throughput.
