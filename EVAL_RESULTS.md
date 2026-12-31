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
old prompt: 17/17 verdicts correct
  new prompt, case 1: Python: got absent, expected weak
  new prompt, case 1: Docker: got absent, expected weak
  new prompt, case 1: AWS: got absent, expected weak
  new prompt, case 6: Machine learning: got absent, expected weak
  new prompt, case 6: TensorFlow: got absent, expected weak
new prompt: 12/17 verdicts correct
```
