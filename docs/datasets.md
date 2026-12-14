# Research datasets

[Source pins and SHA-256](../benchmarks/data.py) lock the exact input bytes.
Direct publisher downloads were blocked on the cloud network. Both inputs are
third-party snapshots. Checksums detect changes to those snapshots and do
not independently certify upstream completeness. Only aggregate results ship.

## Music

[Aidan Price's subset and SQL](https://github.com/Aidan-Price/Listenbrainz_Dashboard/tree/28483ad3096750b2f64b0c60f7c8e04f5da8c2f3)
selects ListenBrainz public BigQuery listens for 20 named artists in four
genre groups. [MetaBrainz includes CC0 with its listen dumps](https://github.com/metabrainz/listenbrainz-server/tree/master/listenbrainz/db/licenses).
Use only the underlying listen fields. Ignore derived genre labels.
Keep nonempty listener, artist and title with UTC dates from 2000 onward.
This removes 70 rows from 77,351. Preserve repeated plays, including possible
duplicates. Exact artist/title pairs define tracks. Spelling variants fragment
tracks and different recordings can collide. This narrow, retrospectively
chosen catalog cannot represent streaming users generally.

## Ratings

[MovieLens 100K research terms](https://github.com/ChristianGWalsh/ml-100k/blob/e49256c12c465d88e5ca5c49a97719035f8bcea1/README)
apply to the u.data snapshot. GroupLens, University of Minnesota, collected
the ratings. Credit F. Maxwell Harper and Joseph A. Konstan (2015),
[The MovieLens Datasets: History and Context](https://doi.org/10.1145/2827872).
No endorsement is implied. Research use only here. Obtain permission for
commercial use or redistribution. Use all 100,000 rows with Unix timestamps,
integer IDs and 1–5 ratings. No demographic attributes enter the model.

## Population and split sizes

|Data|Users × items|Rows|Distinct pairs|Empty cells|Train / validation / test|
|---|---:|---:|---:|---:|---:|
|Music|155 × 5,117|77,281|15,368|98.06%|53,805 / 11,957 / 11,519|
|Ratings|943 × 1,682|100,000|100,000|93.70%|70,005 / 14,951 / 15,044|

Music activity per listener has median 133 and range 1–7,836. Plays per track
have median 2 and range 1–965. MovieLens activity has median 65 ratings per
user and 27 per movie. Full and training-only distributions in results.json
use percentiles 0, 25, 50, 75, 95 and 100 in that order. Full-data summaries
are descriptive. Training maps are built independently.

## Wide ListenBrainz profile

The [BSRV1987 DuckDB example](https://github.com/BSRV1987/Duckdb_DataAnalysis_ListenBrainz/tree/c0ef535a16e45050b8055bc3bdd67114383f2a7e) describes ingestion of public ListenBrainz data. The same MetaBrainz CC0 attribution above applies to the underlying listens. No third-party database, code or individual history is redistributed. [profiles.py](../benchmarks/profiles.py) pins a 31,469,568-byte database by commit and SHA-256. DuckDB reads only the Tracks table with external access disabled and a 1 GB working memory setting.

The source has 333,034 rows. Select distinct nonblank listener, artist, title and timestamp tuples. The resulting 328,010 rows contain 202 listeners, 34,067 artists and 141,840 artist/title pairs. Split at Unix seconds 1552285669 and 1553635827 (roughly 70% and 85% by timestamp). Require at least three plays per training track to bound item-neighbor computation. Leave all future rows in place, including unavailable tracks.

| Scope | Rows | Listeners | Artists | Tracks |
|---|---:|---:|---:|---:|
| Retained across splits | 210,414 | 196 | 15,964 | 51,891 |
| Training only | 111,115 | 177 | 5,974 | 17,616 |

Validation has 49,426 rows and test has 49,873. Training sparsity is 99.14%. The most active training listener contributed 9,149 plays compared with a median of 172. A training track has median five plays. Results describe this historical slice, whose upstream sampling may be uneven.
