## B1 (a) KV cache bytes per token
2 (K,V) x 28 layers x 8 KV heads x 128 head_dim x 2 B = 114,688 B = 112 KiB per token

## B1 (b) concurrent 4096-token sequences
[GB = 1e9 B] 24 x 0.92 - weights 8.40 - overhead 1.6 = 12.08 for KV -> 105,329 tokens -> 25.72 sequences
[GiB = 2^30 B] 24 x 0.92 - weights 7.82 - overhead 1.6 = 12.66 for KV -> 118,497 tokens -> 28.93 sequences

## Per-row reconciliation (KV capacity in decimal GB)
| bs | prompt | gen | wall_s | reported | implied(p+g)/wall | goodput(g/wall) | goodput(reported*g/(p+g)) | decode_rate(n/ITL) | kv_util log | kv_util pred | preempt log | preempt pred |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 512 | 256 | 10.94 | 70.2 | 70.2 | 23.4 | 23.4 | 23.0 | 0.01 | 0.01 | 0 | 0 |
| 2 | 512 | 256 | 11.61 | 132.3 | 132.3 | 44.1 | 44.1 | 46.4 | 0.01 | 0.01 | 0 | 0 |
| 4 | 512 | 256 | 11.77 | 261.0 | 261.0 | 87.0 | 87.0 | 88.2 | 0.03 | 0.03 | 0 | 0 |
| 8 | 512 | 256 | 12.40 | 495.4 | 495.5 | 165.2 | 165.1 | 170.8 | 0.06 | 0.06 | 0 | 0 |
| 16 | 512 | 256 | 13.91 | 883.2 | 883.4 | 294.5 | 294.4 | 331.1 | 0.12 | 0.12 | 0 | 0 |
| 32 | 512 | 256 | 16.50 | 1489.6 | 1489.5 | 496.5 | 496.5 | 569.7 | 0.23 | 0.23 | 0 | 0 |
| 64 | 512 | 256 | 21.68 | 2267.3 | 2267.2 | 755.7 | 755.8 | 942.4 | 0.47 | 0.47 | 0 | 0 |
| 4 | 3584 | 512 | 28.98 | 565.4 | 565.4 | 70.7 | 70.7 | 77.9 | 0.16 | 0.16 | 0 | 0 |
| 8 | 3584 | 512 | 36.30 | 902.6 | 902.7 | 112.8 | 112.8 | 128.5 | 0.31 | 0.31 | 0 | 0 |
| 16 | 3584 | 512 | 49.97 | 1311.4 | 1311.5 | 163.9 | 163.9 | 207.3 | 0.62 | 0.62 | 0 | 0 |
| 24 | 3584 | 512 | 61.16 | 1607.4 | 1607.3 | 200.9 | 200.9 | 249.8 | 0.93 | 0.93 | 0 | 0 |
| 32 | 3584 | 512 | 94.71 | 1384.0 | 1383.9 | 173.0 | 173.0 | 314.4 | 0.97 | 1.24 | 7 | 7 |
| 48 | 3584 | 512 | 151.41 | 1298.5 | 1298.5 | 162.3 | 162.3 | 480.0 | 0.97 | 1.87 | 23 | 23 |

## Decode roofline check (rows with no preemption)
fitted effective bandwidth = 196 GB/s (65% of 300 GB/s peak)
| bs | prompt | bytes/step GB | ITL pred ms | ITL log ms | error |
|---|---|---|---|---|---|
| 1 | 512 | 8.47 | 43.3 | 43.5 | -0.4% |
| 2 | 512 | 8.55 | 43.7 | 43.1 | +1.3% |
| 4 | 512 | 8.69 | 44.4 | 45.3 | -2.0% |
| 8 | 512 | 8.99 | 45.9 | 46.8 | -1.9% |
| 16 | 512 | 9.57 | 48.9 | 48.3 | +1.2% |
| 32 | 512 | 10.75 | 54.9 | 56.2 | -2.2% |
| 64 | 512 | 13.10 | 66.9 | 67.9 | -1.4% |
| 4 | 3584 | 10.16 | 51.9 | 51.3 | +1.2% |
| 8 | 3584 | 11.92 | 60.9 | 62.3 | -2.1% |
| 16 | 3584 | 15.45 | 78.9 | 77.2 | +2.2% |
| 24 | 3584 | 18.97 | 96.9 | 96.1 | +0.9% |
| 32 | 3584 | 22.49 | 114.9 | 101.8 | +12.9% |
| 48 | 3584 | 29.54 | 150.9 | 100.0 | +50.9% |

If only 25 long sequences can decode at once, predicted ITL = 99.2 ms (log: bs32 101.79 ms, bs48 100.0 ms)

## B2 proposal checks
max_num_seqs=24, batch 48 as two clean waves: wall ~ 2 x 61.16 = 122.3 s -> goodput 200.9 tok/s vs logged 162.3
fp8 KV cache: 57,344 B/token -> 51.4 concurrent 4096-token sequences
fp8 KV, batch 48 decode step reads 18.97 GB -> predicted ITL 97 ms -> decode rate 495 tok/s (fp16 batch 24 logged: 250)
