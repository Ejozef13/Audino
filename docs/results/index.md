# Audino 3 · Evaluation report

## Executive summary

- music discovery · user achieved ndcg@10 0.1041 across 71 eligible observations.
- music repeat · user achieved ndcg@10 0.3397 across 61 eligible observations.
- ratings overall · bias achieved rmse 1.0344 across 15044 eligible observations.
- wide discovery · artist achieved ndcg@10 0.0322 across 68 eligible observations.
- wide repeat · artist achieved ndcg@10 0.3417 across 71 eligible observations.

## Method

Frozen training catalog and global time splits. Discovery excludes prior plays. Repeat requires them. Ranking uses all eligible items and unique targets. Validation uses equal weights for discovery and repeat NDCG@10. Ratings use negative RMSE for selection. Seed SD measures initialization variability only. Synthetic demo runs are functional checks.

Popularity sums plays. Affinity groups them by artist. KNN uses sparse cosine neighborhoods. ALS alternates confidence-weighted ridge solves. BPR learns pairwise preferences. Rating predictors use the training mean, regularized biases, weighted residuals or learned residual factors.

## music · cpu

Rows by split [53805, 11957, 11519]. Training shape [105, 3699]. Training sparsity 97.32%.

### music cpu discovery

|model|n|ndcg@10|SD|recall@10|coverage@10|p95_ms|fit_s|arrays_KiB|npz_KiB|
|---|---|---|---|---|---|---|---|---|---|
|popularity|71|0.064417|–|0.066483|0.010273|0.25165|0.00018174|180.01|27.667|
|artist|71|0.003325|–|0.0021939|0.040822|0.10415|0.00016142|180.01|27.667|
|user|71|0.10407|–|0.066661|0.040281|0.53799|0.0055967|225.86|52.839|
|item|71|0.058681|–|0.048202|0.076778|0.50726|0.16648|627.58|103.75|
|als|71|0.1013|0.0028145|0.086175|0.076507|0.31071|0.43682|655.51|260.34|
|bpr|71|0.085725|0.0074507|0.069525|0.077183|0.41557|0.35673|417.76|248.88|

### music cpu repeat

|model|n|ndcg@10|SD|recall@10|coverage@10|p95_ms|fit_s|arrays_KiB|npz_KiB|
|---|---|---|---|---|---|---|---|---|---|
|popularity|61|0.30369|–|0.30946|0.036226|0.060451|0.00018174|180.01|27.667|
|artist|61|0.21945|–|0.21396|0.090024|0.094222|0.00016142|180.01|27.667|
|user|61|0.33971|–|0.32168|0.03947|0.18279|0.0055967|225.86|52.839|
|item|61|0.24521|–|0.24582|0.10814|0.36924|0.16648|627.58|103.75|
|als|61|0.31037|0.0021186|0.32278|0.059746|0.10947|0.43682|655.51|260.34|
|bpr|61|0.29516|0.01198|0.30586|0.072722|0.081257|0.35673|417.76|248.88|

### music cpu cold

|model|n|ndcg@10|SD|recall@10|coverage@10|p95_ms|fit_s|arrays_KiB|npz_KiB|
|---|---|---|---|---|---|---|---|---|---|
|popularity|41|0.097403|–|0.03866|0.0027034|0.13364|0.00018174|180.01|27.667|
|artist|41|0.097403|–|0.03866|0.0027034|0.14238|0.00016142|180.01|27.667|
|user|41|0.097403|–|0.03866|0.0027034|0.17442|0.0055967|225.86|52.839|
|item|41|0.097403|–|0.03866|0.0027034|0.13095|0.16648|627.58|103.75|
|als|41|0.097403|0|0.03866|0.0027034|0.12687|0.43682|655.51|260.34|
|bpr|41|0.097403|0|0.03866|0.0027034|0.24026|0.35673|417.76|248.88|

### music cpu frozen parameters

|model|settings|validation objective|
|---|---|---|
|popularity|{}|0.26327|
|artist|{}|0.1625|
|user|{"k": 40}|0.29762|
|item|{"k": 10}|0.2369|
|als|{"factors": 16, "iterations": 6, "alpha": 3, "reg": 1}|0.28213|
|bpr|{"factors": 16, "epochs": 12, "lr": 0.02, "batch": 512, "negatives": 1}|0.25316|

## ratings · cpu

Rows by split [70005, 14951, 15044]. Training shape [674, 1573]. Training sparsity 93.40%.

### ratings cpu overall

|model|n|rmse|SD|mae|fit_s|
|---|---|---|---|---|---|
|mean|15044|1.1282|–|0.95629|5.2469e-05|
|bias|15044|1.0344|–|0.82865|0.0071911|
|knn|15044|1.0397|–|0.83182|0.070892|
|mf|15044|1.0372|0.00013306|0.83029|0.38207|
|torch|15044|1.0404|0.00073739|0.83273|0.21282|

### ratings cpu warm

|model|n|rmse|SD|mae|fit_s|
|---|---|---|---|---|---|
|mean|1425|1.1931|–|1.0379|5.2469e-05|
|bias|1425|1.0309|–|0.83788|0.0071911|
|knn|1425|1.0496|–|0.84145|0.070892|
|mf|1425|1.0236|0.0014235|0.82531|0.38207|
|torch|1425|1.0568|0.0076637|0.85108|0.21282|

### ratings cpu unknown_user

|model|n|rmse|SD|mae|fit_s|
|---|---|---|---|---|---|
|mean|13285|1.1193|–|0.94649|5.2469e-05|
|bias|13285|1.031|–|0.824|0.0071911|
|knn|13285|1.035|–|0.82715|0.070892|
|mf|13285|1.035|0|0.82715|0.38207|
|torch|13285|1.035|0|0.82715|0.21282|

### ratings cpu unknown_item

|model|n|rmse|SD|mae|fit_s|
|---|---|---|---|---|---|
|mean|82|1.1526|–|0.94755|5.2469e-05|
|bias|82|1.0748|–|0.85132|0.0071911|
|knn|82|1.0799|–|0.86017|0.070892|
|mf|82|1.0799|0|0.86017|0.38207|
|torch|82|1.0799|0|0.86017|0.21282|

### ratings cpu both_unknown

|model|n|rmse|SD|mae|fit_s|
|---|---|---|---|---|---|
|mean|252|1.2065|–|1.014|5.2469e-05|
|bias|252|1.2065|–|1.014|0.0071911|
|knn|252|1.2065|–|1.014|0.070892|
|mf|252|1.2065|0|1.014|0.38207|
|torch|252|1.2065|0|1.014|0.21282|

### ratings cpu frozen parameters

|model|settings|validation objective|
|---|---|---|
|mean|{}|-1.1158|
|bias|{"bias_reg": 5}|-1.0277|
|knn|{"k": 60}|-1.0388|
|mf|{"factors": 16, "iterations": 8, "reg": 10}|-1.0291|
|torch|{"factors": 8, "epochs": 5, "lr": 0.01, "batch": 1024}|-1.0354|

## wide · cpu

Rows by split [111115, 49426, 49873]. Training shape [177, 17616]. Training sparsity 99.14%.

### wide cpu discovery

|model|n|ndcg@10|SD|recall@10|coverage@10|p95_ms|fit_s|arrays_KiB|npz_KiB|
|---|---|---|---|---|---|---|---|---|---|
|popularity|68|0|–|0|0.00062443|0.77306|0.00029005|589.25|88.334|
|artist|68|0.032185|–|0.047995|0.032414|0.26712|0.00038376|589.25|88.334|
|user|68|0.0032942|–|0.0015518|0.020152|0.90893|0.0029632|643.32|118.67|
|item|68|0.001021|–|0.00063939|0.028497|1.4555|0.56763|2720.7|299.11|
|als|68|0.018678|0.0053277|0.013636|0.021344|1.699|1.6765|2813.4|1252.5|
|bpr|68|0.0084329|0.00031539|0.0033419|0.030257|2.1844|1.1674|1701.3|1118.6|

### wide cpu repeat

|model|n|ndcg@10|SD|recall@10|coverage@10|p95_ms|fit_s|arrays_KiB|npz_KiB|
|---|---|---|---|---|---|---|---|---|---|
|popularity|71|0.3136|–|0.23687|0.032016|0.094898|0.00029005|589.25|88.334|
|artist|71|0.3417|–|0.25869|0.038999|0.1495|0.00038376|589.25|88.334|
|user|71|0.26166|–|0.22179|0.031903|0.25711|0.0029632|643.32|118.67|
|item|71|0.27731|–|0.22243|0.03968|1.17|0.56763|2720.7|299.11|
|als|71|0.28402|0.000514|0.21458|0.033577|0.176|1.6765|2813.4|1252.5|
|bpr|71|0.28672|0.0072107|0.24914|0.038403|0.1434|1.1674|1701.3|1118.6|

### wide cpu cold

|model|n|ndcg@10|SD|recall@10|coverage@10|p95_ms|fit_s|arrays_KiB|npz_KiB|
|---|---|---|---|---|---|---|---|---|---|
|popularity|6|0|–|0|0.00056767|0.65032|0.00029005|589.25|88.334|
|artist|6|0|–|0|0.00056767|0.64256|0.00038376|589.25|88.334|
|user|6|0|–|0|0.00056767|2.3879|0.0029632|643.32|118.67|
|item|6|0|–|0|0.00056767|2.1461|0.56763|2720.7|299.11|
|als|6|0|0|0|0.00056767|1.2213|1.6765|2813.4|1252.5|
|bpr|6|0|0|0|0.00056767|0.6604|1.1674|1701.3|1118.6|

### wide cpu frozen parameters

|model|settings|validation objective|
|---|---|---|
|popularity|{}|0.15232|
|artist|{}|0.21606|
|user|{"k": 40}|0.11873|
|item|{"k": 10}|0.17064|
|als|{"factors": 16, "iterations": 6, "alpha": 3, "reg": 1}|0.13322|
|bpr|{"factors": 16, "epochs": 12, "lr": 0.02, "batch": 512, "negatives": 1}|0.13923|

**music bpr** · registry load 29.92 ms, isolated inference P95 0.36 ms, artifact 353098 bytes, combined process peak 100.4 MiB.

**music user** · registry load 25.39 ms, isolated inference P95 0.48 ms, artifact 152224 bytes, combined process peak 101.5 MiB.

### Hardware

|device|model|fit_s|epoch_s|single_ms|batch32_rows_s|RSS_MiB|GPU_MiB|validation|
|---|---|---|---|---|---|---|---|---|
|cpu|bpr|0.36266|0.030221|0.02335|4.3065e+05|329.5|None|0.10798|
|cpu|torch|0.22126|0.044253|0.0067047|1.6795e+06|360.35|None|1.0368|

### HTTP

|dataset|model|clients|batch|requests|seconds|successful_rps|errors|error_rate|p50_ms|p95_ms|p99_ms|
|---|---|---|---|---|---|---|---|---|---|---|---|
|music|bpr|1|1|200|0.5247|381.17|0|0|2.482|3.4593|4.9937|
|music|bpr|10|1|200|0.63219|316.36|0|0|21.153|73.474|126.7|
|music|bpr|25|1|200|0.97831|204.43|0|0|66.983|287.94|430.07|
|music|bpr|50|1|200|0.83208|240.36|0|0|108.71|452.09|605.07|
|music|bpr|1|8|200|1.103|181.32|0|0|5.4479|6.2428|7.6211|
|music|bpr|10|8|200|1.0629|188.17|0|0|36.036|106.22|151.81|
|music|bpr|25|8|200|1.2025|166.32|0|0|59.102|385.1|549.72|
|music|bpr|50|8|200|1.3938|143.49|0|0|193.47|693.18|851.49|
|music|user|1|1|200|0.53959|370.65|0|0|2.428|3.6139|9.3323|
|music|user|10|1|200|0.80579|248.2|0|0|19.14|147.68|230.87|
|music|user|25|1|200|0.92513|216.19|0|0|59.178|283.57|379.79|
|music|user|50|1|200|0.97203|205.75|0|0|120.95|545.74|774.06|
|music|user|1|8|200|0.95555|209.3|0|0|4.6726|5.9011|6.6062|
|music|user|10|8|200|1.2732|157.09|0|0|47.923|122.96|221.85|
|music|user|25|8|200|1.5609|128.13|0|0|99.976|474.59|780.96|
|music|user|50|8|200|1.5918|125.65|0|0|195.78|860.44|1214.7|

![Loopback performance](http.svg)

## Boundaries

The narrow profile selects 20 artists. The wide profile filters the training long tail. Neither establishes satisfaction. The global ratings split is dominated by new users. Local HTTP measurements include client overhead and exclude WAN traffic. Compare GPU timings only on matched runs. Future work includes new time windows and opt-in feedback.

See runs.json for exact seeds, versions and traces.
