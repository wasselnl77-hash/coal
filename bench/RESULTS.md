# Benchmarks against C

AMD Ryzen 5 7520U with Radeon Graphics, Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2), `-O3 -march=native`, 15 runs each, interleaved, one core. Milliseconds, lower is better.


## 2 million small messages to /dev/null

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| ours, `->` | 407.6 | 406.1 | 408.9 |
| ours, `~>`, 4 KB queue | 6.3 | 6.2 | 6.7 |
| ours, `~>`, 64 KB queue | 2.5 | 2.4 | 2.7 |
| C, write() each | 410.4 | 409.0 | 422.2 |
| C, stdio (normal) | 29.0 | 28.7 | 32.1 |
| C, stdio, 64 KB, no locks | 22.2 | 21.9 | 23.3 |
| C, tuned 64 KB buffer | 3.1 | 3.0 | 3.7 |

## 2 million small messages to a file in RAM

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| ours, `->` | 1101.4 | 1099.3 | 1108.9 |
| ours, `~>`, 4 KB queue | 54.1 | 52.8 | 56.6 |
| ours, `~>`, 64 KB queue | 41.1 | 40.0 | 42.3 |
| C, write() each | 1107.4 | 1101.0 | 1117.2 |
| C, stdio (normal) | 71.7 | 70.5 | 74.5 |
| C, stdio, 64 KB, no locks | 64.7 | 63.0 | 65.2 |
| C, tuned 64 KB buffer | 41.8 | 40.4 | 42.2 |

## Hashing 655 MB into a place's memory

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| ours | 461.2 | 460.9 | 463.7 |
| C, one file | 461.9 | 461.5 | 466.8 |
| C, two files | 486.4 | 484.7 | 493.4 |
| C, tuned | 461.9 | 461.6 | 464.9 |

## Summing 13 GB into a place's memory

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| ours | 387.5 | 387.1 | 387.9 |
| C, one file | 388.3 | 388.0 | 391.4 |
| C, two files | 388.7 | 388.0 | 397.5 |
| C, tuned | 388.5 | 387.6 | 390.9 |

All versions of a job produced identical output (checked by SHA-256, except for /dev/null).
