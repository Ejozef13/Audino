# Resume evidence

- Built a six-model Python recommendation pipeline with sparse ALS, cosine KNN and PyTorch BPR, evaluating 210,414 retained ListenBrainz events across 15,964 artists.
- Improved discovery NDCG@10 by 61.6% over popularity with user KNN on a separate 20-artist sample of 71 eligible test listeners. ALS led Recall@10 at 0.0862.
- Compared five predictors on MovieLens 100K, reducing overall test RMSE 8.3% with regularized biases and achieving 1.0236 warm-pair RMSE with matrix factorization.
- Served versioned models through FastAPI and Docker and load-tested 3,200 loopback requests with zero errors across 1–50 clients. Single-client user KNN reached 371 requests/s at 3.61 ms P95.

[Measurements](results/index.md) · [Methodology and scope](benchmark-methodology.md)
