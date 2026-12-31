# Evaluation results (2026-12-31)

## Retrieval
```
gemini  k=1  precision=0.619 hit_rate=0.619
gemini  k=3  precision=0.559 hit_rate=0.814
gemini  k=5  precision=0.531 hit_rate=0.892
gemini  k=10 precision=0.468 hit_rate=0.942
tfidf   k=1  precision=0.500 hit_rate=0.500
tfidf   k=3  precision=0.430 hit_rate=0.689
tfidf   k=5  precision=0.403 hit_rate=0.792
tfidf   k=10 precision=0.352 hit_rate=0.889
hybrid  k=1  precision=0.572 hit_rate=0.572
hybrid  k=3  precision=0.531 hit_rate=0.806
hybrid  k=5  precision=0.509 hit_rate=0.869
hybrid  k=10 precision=0.463 hit_rate=0.933
random  precision=0.039
```

## Coach
```
old prompt, run 2, case 2: SQL: got None, expected absent
  old prompt, run 3, case 6: Python: got None, expected absent
old prompt: [17, 16, 16] out of 17, average 16.3
  new prompt, run 1, case 3: SQL: got None, expected strong
  new prompt, run 1, case 3: Docker: got None, expected absent
new prompt: [15, 17, 17] out of 17, average 16.3
```

## Chunking
```
first 500 chars          vectors=72   precision@2=0.264
first 1500 chars (live)  vectors=72   precision@2=0.410
first 6000 chars         vectors=72   precision@2=0.410
800-char chunks          vectors=367  precision@2=0.333
```
