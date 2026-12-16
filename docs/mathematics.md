# Mathematics behind Audino

A sparse matrix R records plays or explicit ratings. Factorization approximates
an entry by the dot product of a user vector x and item vector y in d dimensions.
An orthogonal rotation of both leaves predictions unchanged, so a single
coordinate has no fixed interpretation. Singular value decomposition writes
R = UΣVᵀ with orthonormal bases and nonnegative singular values. Truncating
to d terms minimizes unweighted squared error on a complete matrix. Treating
missing ratings as zeros changes that problem.

### Implicit ALS

For count n, set p = 1[n > 0] and c = 1 + α log(1+n). The log limits the
influence of heavy repeats. Minimize

    Σ_ui c_ui (p_ui − x_uᵀ y_i)² + λ (‖X‖²_F + ‖Y‖²_F).

With items fixed, setting the gradient to zero gives

    (YᵀY + Σ_seen (c_ui − 1) y_i y_iᵀ + λI) x_u = Σ_seen c_ui y_i.

The Gram matrix accounts for unobserved pairs. Solve each positive definite
system, then exchange user and item roles. Regularization shrinks vectors
and stabilizes sparse solves. Each exact block update cannot increase the
objective. Joint optimization is nonconvex. The selected music run uses
d=16, α=3, λ=1 and six sweeps. Tests compare an item update against
implicit 0.7.3 and check objective descent.

### Neighborhoods and baselines

Popularity sums counts across users. Affinity sums one user's plays of the
candidate artist. Cosine similarity aᵀb/(‖a‖‖b‖) compares direction. Ignore
self, use zero for empty vectors and keep the K largest nonzero similarities
per row. User KNN multiplies neighbor weights by play counts. Item KNN
scores each candidate against the listener's history with that candidate's
neighbors. Music uses unnormalized sums. Rating KNN normalizes by the weight
of retained users who rated the movie and adds their weighted residual to
the bias estimate.

### Pairwise and explicit learning

Bayesian Personalized Ranking maximizes the likelihood of an observed item i
beating an unobserved j. Minimize softplus(xᵀy_j − xᵀy_i) plus L2 penalties.
Shuffle unique observed pairs each epoch. Draw one or three uniform negatives
with replacement, rejecting training positives and skipping saturated users.
An unheard item may still be liked. Gradient descent moves parameters opposite
the derivative with step size η. Adam scales updates using running gradient
moments. Batch size controls gradient noise and update frequency.

Explicit bias predictions are μ + b_u + b_i. Alternate eight regularized
updates, dividing summed residuals by count plus penalty. Both factor models
add a dot product to that estimate. NumPy alternates ridge solves over observed
residuals. PyTorch trains embeddings with Adam on minibatch squared loss plus
L2. Reported MF training traces are residual MSE, while Torch traces include
the penalty. Absolute loss scales across objectives have different meanings.

### Metrics

For errors e = prediction − rating, MAE = mean |e|, MSE = mean e² and
RMSE = √MSE. Squaring gives larger errors more influence. Ranking metrics
instead use binary relevance. For h hits and r relevant items, precision is
h/K even for a short list, recall is h/r and hit rate averages 1[h>0].
DCG sums relevance at rank j divided by log₂(j+1) through K. NDCG divides
by ideal DCG with min(K,r) hits first. MRR averages reciprocal first-hit
rank, with zero for misses at a cutoff. Coverage divides distinct returned
items by training catalog size. Diversity is the fraction of unordered pairs
with different artists, zero for fewer than two recommendations.

PCA centers each training factor matrix and projects it onto the first two
right singular vectors. User and item plots have separate axes. Apparent
clusters are exploratory and cannot demonstrate generalization.

### Similar items and model selection in 3.0

For a query track q, compute the sparse product X[:,q]ᵀX and divide each entry by the product of column norms. Drop the query and zero-overlap tracks. This exact cosine lookup works even when the loaded personalized model uses latent factors. Artist discovery excludes every previously heard artist and keeps the top track per remaining artist.

Promotion maximizes (validation discovery NDCG@10 + validation repeat NDCG@10)/2. Equal weighting is a design choice. A different product mix would require a predefined alternative objective. Test outcomes never change that pointer. See [cohort analysis](benchmark-methodology.md) for why the metric and denominator matter.
