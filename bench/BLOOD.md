# Coal against Blood

Blood 0.0.26 release build, 15 runs each, interleaved, one core. Milliseconds, lower is better.


## 2 million messages to a file in RAM, sent one by one

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal `->` | 1128.92 | 1124.11 | 1131.63 |
| Blood `write_out` | 1206.96 | 1196.34 | 1224.58 |

## 2 million messages to a file in RAM, bundled, 64 KB

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal `~>` | 41.40 | 41.01 | 41.79 |
| Blood `StdoutWriter` | 43.83 | 43.38 | 43.93 |

## 2 million messages to /dev/null, bundled, 64 KB

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal `~>` | 2.58 | 2.44 | 2.86 |
| Blood `StdoutWriter` | 4.70 | 4.49 | 5.08 |

## Hashing 655 MB

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal | 472.23 | 471.63 | 472.90 |
| Blood, wrapping | 472.13 | 471.31 | 473.07 |

## Summing 13 GB

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal | 396.99 | 394.28 | 401.44 |
| Blood, wrapping | 397.12 | 394.91 | 398.31 |

## Summing 33 MB, Blood with its default overflow check

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal | 1.34 | 1.29 | 1.44 |
| Blood, wrapping | 1.80 | 1.72 | 2.09 |
| Blood, checked | 8.89 | 8.62 | 9.08 |

## 200 million counts in an array, index checked in both

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal | 196.45 | 196.19 | 197.01 |
| Blood, wrapping | 88.45 | 88.28 | 89.38 |

## Hello

| | Coal | Blood |
|---|---|---|
| start to end, median of 500 (ms) | 0.22 | 0.57 |
| peak memory (KB) | 16 | 1372 |
| of that not shared with other programs (KB) | 16 | 200 |
| file (bytes) | 1600 | 105576 |
| file, stripped (bytes) | 1240 | 105568 |
| build after a change, median of 7 (ms) | 85 | 192 |
