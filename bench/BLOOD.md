# Coal against Blood

Blood 0.0.26 release build, 15 runs each, interleaved, one core. Milliseconds, lower is better.


## 2 million messages to a file in RAM, sent one by one

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal `->` | 1149.41 | 1147.24 | 1181.49 |
| Blood `write_out` | 1218.76 | 1202.33 | 1227.68 |

## 2 million messages to a file in RAM, bundled, 64 KB

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal `~>` | 42.95 | 41.90 | 45.72 |
| Blood `StdoutWriter` | 44.92 | 44.43 | 53.31 |

## 2 million messages to /dev/null, bundled, 64 KB

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal `~>` | 2.63 | 2.52 | 3.08 |
| Blood `StdoutWriter` | 4.77 | 4.48 | 5.05 |

## Hashing 655 MB

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal | 471.86 | 470.27 | 472.95 |
| Blood, wrapping | 472.50 | 471.94 | 489.30 |

## Summing 13 GB

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal | 394.90 | 394.11 | 396.92 |
| Blood, wrapping | 396.61 | 395.40 | 405.29 |

## Summing 33 MB, Blood with its default overflow check

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal | 1.35 | 1.28 | 1.48 |
| Blood, wrapping | 1.74 | 1.70 | 2.08 |
| Blood, checked | 8.71 | 8.59 | 18.04 |

## 200 million counts in an array, index checked in both

| Version | Median | Fastest | Slowest |
|---|---|---|---|
| Coal | 67.93 | 67.73 | 68.53 |
| Blood, wrapping | 88.21 | 88.08 | 97.38 |

## Hello

| | Coal | Blood |
|---|---|---|
| start to end, median of 500 (ms) | 0.22 | 0.57 |
| peak memory (KB) | 16 | 1352 |
| of that not shared with other programs (KB) | 16 | 196 |
| file (bytes) | 2936 | 105576 |
| file, stripped (bytes) | 2504 | 105568 |
| build after a change, median of 7 (ms) | 91 | 196 |
