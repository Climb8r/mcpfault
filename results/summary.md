| case | client | timeout | n | pass_rate | outcomes | median_s | p95_s | reinit_rate | session_alive_rate |
|---|---|---|---|---|---|---|---|---|---|
| baseline | python | 5s | 20 | 1.0 | ok:20 | 0.013 | 0.025 | 0.0 | 1.0 |
| baseline | python | sdk-default | 20 | 1.0 | ok:20 | 0.012 | 0.016 | 0.0 | 1.0 |
| baseline | typescript | 5s | 20 | 1.0 | ok:20 | 0.008 | 0.009 | 0.0 | 1.0 |
| baseline | typescript | sdk-default | 20 | 1.0 | ok:20 | 0.007 | 0.009 | 0.0 | 1.0 |
| duplicate | python | 5s | 20 | 1.0 | ok:20 | 0.012 | 0.016 | 0.0 | 1.0 |
| duplicate | python | sdk-default | 20 | 1.0 | ok:20 | 0.013 | 0.025 | 0.0 | 1.0 |
| duplicate | typescript | 5s | 20 | 1.0 | ok:20 | 0.007 | 0.01 | 0.0 | 1.0 |
| duplicate | typescript | sdk-default | 20 | 1.0 | ok:20 | 0.008 | 0.009 | 0.0 | 1.0 |
| hang | python | 5s | 20 | 1.0 | timeout:20 | 5.01 | 5.012 | 0.0 | 1.0 |
| hang | python | sdk-default | 20 | 0.0 | hang:20 | 75.0 | 75.0 | 0.0 | 0.0 |
| hang | typescript | 5s | 20 | 1.0 | timeout:20 | 5.002 | 5.003 | 0.0 | 1.0 |
| hang | typescript | sdk-default | 20 | 1.0 | timeout:20 | 60.004 | 60.013 | 0.0 | 1.0 |
| http_500 | python | 5s | 20 | 1.0 | error:20 | 0.006 | 0.008 | 0.0 | 1.0 |
| http_500 | python | sdk-default | 20 | 1.0 | error:20 | 0.007 | 0.008 | 0.0 | 1.0 |
| http_500 | typescript | 5s | 20 | 1.0 | error:20 | 0.004 | 0.004 | 0.0 | 1.0 |
| http_500 | typescript | sdk-default | 20 | 1.0 | error:20 | 0.004 | 0.005 | 0.0 | 1.0 |
| invalid_jsonrpc | python | 5s | 20 | 1.0 | error:20 | 0.01 | 0.016 | 0.0 | 1.0 |
| invalid_jsonrpc | python | sdk-default | 20 | 1.0 | error:20 | 0.01 | 0.013 | 0.0 | 1.0 |
| invalid_jsonrpc | typescript | 5s | 20 | 0.0 | hang:2 timeout:18 | 5.002 | 20.0 | 0.0 | 0.9 |
| invalid_jsonrpc | typescript | sdk-default | 20 | 0.0 | hang:2 timeout:18 | 60.003 | 75.0 | 0.0 | 0.9 |
| latency_2s | python | 5s | 20 | 1.0 | ok:20 | 2.016 | 2.03 | 0.0 | 1.0 |
| latency_2s | python | sdk-default | 20 | 1.0 | ok:20 | 2.018 | 2.267 | 0.0 | 1.0 |
| latency_2s | typescript | 5s | 20 | 1.0 | ok:20 | 2.011 | 2.023 | 0.0 | 1.0 |
| latency_2s | typescript | sdk-default | 20 | 1.0 | ok:20 | 2.011 | 6.829 | 0.0 | 1.0 |
| malformed_json | python | 5s | 20 | 1.0 | error:20 | 0.01 | 0.012 | 0.0 | 1.0 |
| malformed_json | python | sdk-default | 20 | 1.0 | error:20 | 0.01 | 0.013 | 0.0 | 1.0 |
| malformed_json | typescript | 5s | 20 | 1.0 | timeout:20 | 5.002 | 5.003 | 0.0 | 1.0 |
| malformed_json | typescript | sdk-default | 20 | 0.8 | hang:4 timeout:16 | 60.004 | 75.0 | 0.0 | 0.8 |
| oversized | python | 5s | 20 | 1.0 | error:20 | 0.024 | 0.029 | 0.0 | 1.0 |
| oversized | python | sdk-default | 20 | 1.0 | error:20 | 0.026 | 0.052 | 0.0 | 1.0 |
| oversized | typescript | 5s | 20 | 1.0 | ok:20 | 0.03 | 0.045 | 0.0 | 1.0 |
| oversized | typescript | sdk-default | 20 | 1.0 | ok:20 | 0.032 | 0.036 | 0.0 | 1.0 |
| reset | python | 5s | 20 | 0.0 | crash:20 | 0.007 | 0.01 | 0.0 | 0.0 |
| reset | python | sdk-default | 20 | 0.0 | crash:20 | 0.007 | 0.01 | 0.0 | 0.0 |
| reset | typescript | 5s | 20 | 1.0 | error:20 | 0.004 | 0.007 | 0.0 | 1.0 |
| reset | typescript | sdk-default | 20 | 1.0 | error:20 | 0.004 | 0.009 | 0.0 | 1.0 |
| rpc_error | python | 5s | 20 | 1.0 | error:20 | 0.006 | 0.008 | 0.0 | 1.0 |
| rpc_error | python | sdk-default | 20 | 1.0 | error:20 | 0.006 | 0.007 | 0.0 | 1.0 |
| rpc_error | typescript | 5s | 20 | 1.0 | error:20 | 0.005 | 0.006 | 0.0 | 1.0 |
| rpc_error | typescript | sdk-default | 20 | 1.0 | error:20 | 0.005 | 0.006 | 0.0 | 1.0 |
| session_expired | python | 5s | 20 | 0.0 | error:20 | 0.006 | 0.01 | 0.0 | 0.0 |
| session_expired | python | sdk-default | 20 | 0.0 | error:20 | 0.007 | 0.011 | 0.0 | 0.0 |
| session_expired | typescript | 5s | 20 | 0.0 | error:20 | 0.004 | 0.007 | 0.0 | 0.0 |
| session_expired | typescript | sdk-default | 20 | 0.0 | error:20 | 0.003 | 0.005 | 0.0 | 0.0 |
| slow_drip | python | 5s | 20 | 0.9 | hang:2 timeout:18 | 5.006 | 20.0 | 0.0 | 0.9 |
| slow_drip | python | sdk-default | 20 | 0.95 | hang:1 ok:19 | 8.438 | 8.462 | 0.0 | 0.95 |
| slow_drip | typescript | 5s | 20 | 1.0 | timeout:20 | 5.002 | 5.003 | 0.0 | 1.0 |
| slow_drip | typescript | sdk-default | 20 | 1.0 | ok:20 | 8.427 | 8.431 | 0.0 | 1.0 |
| truncate | python | 5s | 20 | 1.0 | timeout:20 | 5.011 | 5.023 | 0.0 | 1.0 |
| truncate | python | sdk-default | 20 | 0.75 | hang:5 ok:15 | 5.035 | 75.0 | 0.0 | 0.75 |
| truncate | typescript | 5s | 20 | 1.0 | timeout:20 | 5.002 | 5.004 | 0.0 | 1.0 |
| truncate | typescript | sdk-default | 20 | 0.95 | hang:1 ok:15 timeout:4 | 5.027 | 60.004 | 0.0 | 0.95 |
| wrong_id | python | 5s | 20 | 0.0 | ok:20 | 0.013 | 0.018 | 0.0 | 1.0 |
| wrong_id | python | sdk-default | 20 | 0.0 | ok:20 | 0.013 | 0.022 | 0.0 | 1.0 |
| wrong_id | typescript | 5s | 20 | 1.0 | timeout:20 | 5.002 | 5.004 | 0.0 | 1.0 |
| wrong_id | typescript | sdk-default | 20 | 0.9 | hang:2 timeout:18 | 60.004 | 75.0 | 0.0 | 0.9 |
