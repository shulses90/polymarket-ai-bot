## 2024-04-20 - [Parallelizing Network-Bound Loops]
**Learning:** Sequential `await` in loops for network requests (like fetching prices) is a major bottleneck ($O(N \times \text{latency})$).
**Action:** Use `asyncio.gather(return_exceptions=True)` to parallelize independent requests, reducing complexity to $O(\text{latency})$. Always validate the result type when using `return_exceptions=True`.
