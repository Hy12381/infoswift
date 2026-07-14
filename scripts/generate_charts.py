
import matplotlib.pyplot as plt
import numpy as np
import os

# Ensure directory exists
os.makedirs('docs/thesis/images', exist_ok=True)

# 1. API Response Time Chart
labels = ['List API', 'Detail API', 'Recommendation API']
times = [420, 265, 20]  # ms

plt.figure(figsize=(8, 5))
bars = plt.bar(labels, times, color=['#3498db', '#2ecc71', '#9b59b6'])
plt.ylabel('Response Time (ms)')
plt.title('API Performance (P95)')
plt.ylim(0, 500)

for bar in bars:
    height = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2., height,
             f'{height} ms',
             ha='center', va='bottom')

plt.savefig('docs/thesis/images/performance_api.png', dpi=300)
plt.close()

# 2. Summary Generation Time Chart
labels = ['TextRank', 'Generative (BART)']
times = [0.12, 11.42]  # seconds

plt.figure(figsize=(8, 5))
bars = plt.bar(labels, times, color=['#f1c40f', '#e74c3c'])
plt.ylabel('Time (seconds)')
plt.title('Summary Generation Latency')

for bar in bars:
    height = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2., height,
             f'{height} s',
             ha='center', va='bottom')

plt.savefig('docs/thesis/images/performance_summary.png', dpi=300)
plt.close()

print("Charts generated successfully.")
