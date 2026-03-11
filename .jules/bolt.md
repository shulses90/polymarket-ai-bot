## 2026-03-11 - Parallelization of Market Data Fetches
**Learning:** Parallelizing network-bound tasks (midpoint price fetching) using `asyncio.gather` with a concurrency limit (`asyncio.Semaphore`) significantly reduces cycle time without overwhelming the API. Sequential state updates after parallel fetching are necessary to maintain data consistency and minimize lock contention in the `StateManager`.
**Action:** Use the `asyncio.gather` + `asyncio.Semaphore` pattern for all batch API requests (e.g., price updates, order status checks) but keep state persistence/logic sequential.

## 2026-03-11 - State Manager Deserialization
**Learning:** The `StateManager` requires explicit deserialization logic (`_dict_to_position`, `_dict_to_order`) because `json.loads` doesn't automatically reconstruct complex objects like `Position` or `Order` with Enums and datetime strings.
**Action:** Always ensure `load()` methods in stateful services correctly reconstruct object hierarchies and convert strings back to types (Enums, datetimes).

## 2026-03-11 - Testing Floating Point Precision
**Learning:** Financial calculations (PnL, Edge, EV) often suffer from floating point precision issues in assertions (e.g., `0.7200000000000001 == 0.72` fails).
**Action:** Use `pytest.approx()` for all assertions involving calculated prices, P&L, or probabilities.
