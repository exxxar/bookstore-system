# Stage 6.7 — Group dispatch and road-aware route planning

## Added
- Multi-courier route distribution endpoint `POST /api/v1/admin/logistics/dispatch-plan`.
- OSRM Table API distance/duration matrix integration using configurable `OSRM_BASE_URL` and `OSRM_TIMEOUT_SECONDS`.
- Fallback matrix uses Haversine distance adjusted by configured delivery road factor and a conservative 25 km/h average speed.
- Greedy cheapest-insertion allocation balances orders among selected couriers while respecting `max_stops_per_courier`, counting existing active assignments toward capacity.
- If a courier has a GPS point less than 10 minutes old, that point is used as the route start; otherwise the depot/fallback origin is used.
- Per-stop road distance, leg duration and ETA from route start; per-courier totals and unassigned order IDs.
- Dispatch preview is non-mutating by default. `apply_assignments=true` explicitly applies assignments, creates timeline events, and triggers existing customer/courier notifications.
- Admin UI supports selecting orders/couriers, setting route capacity, previewing the plan, and explicitly choosing whether to apply assignments.

## API request
```json
{
  "order_ids": [101, 102, 103],
  "courier_ids": [12, 15],
  "max_stops_per_courier": 6,
  "apply_assignments": false
}
```

## Notes and limitations
- Orders must have delivery coordinates; picked-up or out-for-delivery assignments cannot be included.
- OSRM is an external routing provider and may rate-limit or be unavailable. In that case the response identifies `matrix_source=geographic_fallback` and contains an error hint.
- The planner is a greedy heuristic, not a guaranteed global optimum. Capacity is stop-count based; time windows, vehicle capacities, and courier-specific start locations are not modeled yet.
- When store/depot coordinates are not configured, the first selected order becomes the clearly labeled fallback start point.
- Planning does not change order assignments unless the caller explicitly opts in.

## Validation
- Python compilation, route-optimizer unit tests, logistics/notification tests, Android preflight, migration preflight.
