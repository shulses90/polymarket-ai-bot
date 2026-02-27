## 2025-05-15 - [Refinement] Concurrent state management vs network parallelization
**Learning:** Even with locks, parallelizing logic that includes state persistence (I/O) can lead to redundant operations (e.g., multiple redundant disk writes) and lock contention.
**Action:** Parallelize only the high-latency network calls (I/O) and keep the state-dependent logic sequential to ensure consistency and minimize disk I/O.
