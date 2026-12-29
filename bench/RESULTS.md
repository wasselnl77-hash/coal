# Benchmarks against C

AMD Ryzen 5 7520U with Radeon Graphics, Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2), `-O3 -march=native`, 15 runs each, interleaved, one core. Milliseconds, lower is better.


## 2 million small messages to /dev/null

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| ours, `->` | 419.7 | 418.0 | 426.4 |
| ours, `~>`, 4 KB queue | 6.6 | 6.4 | 7.0 |
| ours, `~>`, 64 KB queue | 2.6 | 2.5 | 3.6 |
| C, write() each | 422.9 | 421.0 | 432.8 |
| C, stdio (normal) | 29.6 | 29.3 | 31.8 |
| C, stdio, 64 KB, no locks | 22.6 | 22.2 | 23.7 |
| C, tuned 64 KB buffer | 3.1 | 3.0 | 3.3 |

## 2 million small messages to a file in RAM

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| ours, `->` | 1149.8 | 1143.3 | 1156.8 |
| ours, `~>`, 4 KB queue | 56.9 | 55.8 | 62.4 |
| ours, `~>`, 64 KB queue | 43.3 | 42.4 | 44.9 |
| C, write() each | 1138.3 | 1129.1 | 1168.4 |
| C, stdio (normal) | 75.2 | 73.9 | 88.0 |
| C, stdio, 64 KB, no locks | 67.7 | 66.7 | 76.4 |
| C, tuned 64 KB buffer | 44.4 | 42.7 | 45.8 |

## Hashing 655 MB into a place's memory

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| ours | 470.4 | 469.4 | 472.8 |
| C, one file | 472.5 | 470.6 | 478.5 |
| C, two files | 497.5 | 496.7 | 498.6 |
| C, tuned | 472.6 | 471.2 | 474.7 |

## Summing 13 GB into a place's memory

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| ours | 395.9 | 394.3 | 403.0 |
| C, one file | 397.5 | 395.2 | 400.3 |
| C, two files | 397.7 | 395.3 | 399.1 |
| C, tuned | 397.4 | 395.2 | 401.8 |

All versions of a job produced identical output (checked by SHA-256, except for /dev/null).
