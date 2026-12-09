# Summary of the full matrix

Source: `runs.jsonl`, 1120 runs, 56 cells (case x SDK x timeout setting).
SDK versions: python 2.3.0, typescript 1.32.2.

Outcomes: **ok** call returned a result; **error** failed promptly; **timeout** the client's own request timeout fired; **hang** still waiting at the harness budget (75 s default, 20 s for the 5 s setting); **crash** the whole client session died. For `hang` runs the recorded time is the budget, so those medians and p95s are lower bounds. **reinit** = the client sent a new `initialize` after the fault (required by the spec after HTTP 404).

| case | sdk | timeout_setting | n | ok | error | timeout | hang | crash | reinit | median_s | p95_s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reset | typescript | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.004 | 0.007 |
| session_expired | typescript | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.004 | 0.007 |
| rpc_error | python | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.006 | 0.008 |
| session_expired | python | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.006 | 0.01 |
| malformed_json | python | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.01 | 0.013 |
| duplicate | typescript | 5s | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.007 | 0.01 |
| session_expired | typescript | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.003 | 0.005 |
| malformed_json | python | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.01 | 0.012 |
| rpc_error | typescript | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.005 | 0.006 |
| wrong_id | python | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.013 | 0.022 |
| invalid_jsonrpc | python | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.01 | 0.016 |
| latency_2s | typescript | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 2.011 | 6.829 |
| rpc_error | python | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.006 | 0.007 |
| rpc_error | typescript | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.005 | 0.006 |
| http_500 | typescript | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.004 | 0.004 |
| latency_2s | python | 5s | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 2.016 | 2.03 |
| reset | python | sdk-default | 20 | 0% | 0% | 0% | 0% | 100% | 0% | 0.007 | 0.01 |
| wrong_id | typescript | 5s | 20 | 0% | 0% | 100% | 0% | 0% | 0% | 5.002 | 5.004 |
| truncate | typescript | sdk-default | 20 | 75% | 0% | 20% | 5% | 0% | 0% | 5.027 | 60.004 |
| hang | python | 5s | 20 | 0% | 0% | 100% | 0% | 0% | 0% | 5.01 | 5.012 |
| baseline | python | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.012 | 0.016 |
| invalid_jsonrpc | typescript | 5s | 20 | 0% | 0% | 90% | 10% | 0% | 0% | 5.002 | 20.0 |
| duplicate | python | 5s | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.012 | 0.016 |
| truncate | python | 5s | 20 | 0% | 0% | 100% | 0% | 0% | 0% | 5.011 | 5.023 |
| malformed_json | typescript | 5s | 20 | 0% | 0% | 100% | 0% | 0% | 0% | 5.002 | 5.003 |
| slow_drip | typescript | 5s | 20 | 0% | 0% | 100% | 0% | 0% | 0% | 5.002 | 5.003 |
| duplicate | typescript | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.008 | 0.009 |
| truncate | typescript | 5s | 20 | 0% | 0% | 100% | 0% | 0% | 0% | 5.002 | 5.004 |
| baseline | python | 5s | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.013 | 0.025 |
| slow_drip | typescript | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 8.427 | 8.431 |
| slow_drip | python | 5s | 20 | 0% | 0% | 90% | 10% | 0% | 0% | 5.006 | 20.0 |
| reset | python | 5s | 20 | 0% | 0% | 0% | 0% | 100% | 0% | 0.007 | 0.01 |
| truncate | python | sdk-default | 20 | 75% | 0% | 0% | 25% | 0% | 0% | 5.035 | 75.0 |
| latency_2s | python | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 2.018 | 2.267 |
| invalid_jsonrpc | python | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.01 | 0.013 |
| oversized | typescript | 5s | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.03 | 0.045 |
| oversized | python | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.024 | 0.029 |
| session_expired | python | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.007 | 0.011 |
| invalid_jsonrpc | typescript | sdk-default | 20 | 0% | 0% | 90% | 10% | 0% | 0% | 60.003 | 75.0 |
| wrong_id | typescript | sdk-default | 20 | 0% | 0% | 90% | 10% | 0% | 0% | 60.004 | 75.0 |
| hang | typescript | sdk-default | 20 | 0% | 0% | 100% | 0% | 0% | 0% | 60.004 | 60.013 |
| malformed_json | typescript | sdk-default | 20 | 0% | 0% | 80% | 20% | 0% | 0% | 60.004 | 75.0 |
| http_500 | typescript | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.004 | 0.005 |
| slow_drip | python | sdk-default | 20 | 95% | 0% | 0% | 5% | 0% | 0% | 8.438 | 8.462 |
| oversized | python | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.026 | 0.052 |
| latency_2s | typescript | 5s | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 2.011 | 2.023 |
| baseline | typescript | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.007 | 0.009 |
| wrong_id | python | 5s | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.013 | 0.018 |
| http_500 | python | 5s | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.006 | 0.008 |
| oversized | typescript | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.032 | 0.036 |
| hang | typescript | 5s | 20 | 0% | 0% | 100% | 0% | 0% | 0% | 5.002 | 5.003 |
| duplicate | python | sdk-default | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.013 | 0.025 |
| http_500 | python | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.007 | 0.008 |
| reset | typescript | sdk-default | 20 | 0% | 100% | 0% | 0% | 0% | 0% | 0.004 | 0.009 |
| hang | python | sdk-default | 20 | 0% | 0% | 0% | 100% | 0% | 0% | 75.0 | 75.0 |
| baseline | typescript | 5s | 20 | 100% | 0% | 0% | 0% | 0% | 0% | 0.008 | 0.009 |
