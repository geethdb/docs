# Benchmarks

How fast geethdb is, how good its answers are, and how that compares with two programs that many people know: the
vector library [FAISS](https://github.com/facebookresearch/faiss) and the full text search of
[SQLite](https://www.sqlite.org/fts5.html). The data is public, and you can [repeat everything](#repeat-it).

## At a glance

| | |
|---|---|
| **Searching words** in 522,931 texts | 15 ms, 23 times faster than SQLite, and nearly as good (0.754 against 0.758) |
| **The 10 nearest of 1,000,000 vectors**, nothing missed | 7.8 ms, on all cores |
| **The same with `APPROX`** | 1.5 ms, with 99.5% of them found |
| **Records by key** for 16 programs | 98,000 to 145,000 per second, encrypted on the drive |
| **Adding up 1,000,000 records** by city | 35 ms, on all cores. SQLite takes 366 ms on one |
| **Importing a file** with 1,000,000 records | 2.6 s, encrypted and safe on the drive |
| **Loading 1,000,000 records** from Python | 3.5 s, just as safe |
| **Adding records** for 16 programs | 2,600 to 2,800 per second, each one safe on the drive before the answer |

FAISS with its graph index is still faster than `APPROX`: up to three times on the vectors above, and about as fast for
a single search on the two harder collections. It is a library inside of a program, without a server, transactions or a
drive. [More about that](#vectors).

## How it was measured

| | |
|---|---|
| Computer | Intel Core i9-14900HX with 32 threads, 30 GB of usable memory, a built-in SSD, Windows 11 |
| geethdb | commit `05b8035`, `568c672` for [whole tables](#whole-tables), and `e7ee9f6` for [loading from a program](#from-a-program), December 2026, as `geethdb serve --memory 4GB`, with an encrypted database |
| Compared with | FAISS 1.16.1, SQLite 3.38.4 |

- **Middle** is the time that half of the searches need at most, one after the other. **99%** is the time that only one
  in a hundred takes longer than.
- **16 programs** is how many answers there are in a second when 16 programs ask at the same time.
- **geethdb is asked over the network**, on the same computer: a program sends a text and gets records back. FAISS and
  SQLite run inside the program that asks. That is an advantage for them.
- Everything was in memory, and nothing else was running. All figures are of one run, on one computer. Yours will
  differ, but the relations should be similar.

## Words

Real questions of people, and texts of which others have judged how well they answer them. They come from the collection
[BEIR](https://github.com/beir-cellar/beir). **nDCG@10** says how good the first 10 answers are: 1 is perfect.

**Quora**, 522,931 short questions, 1,000 searches for others that mean the same:

| | nDCG@10 | Middle | 99% | 16 programs |
|---|---|---|---|---|
| geethdb, words | 0.754 | 14.6 ms | 176 ms | 376 per second |
| geethdb, words with `EXACT` | 0.695 | 9.1 ms | 86 ms | 653 per second |
| geethdb, words and meaning | 0.736 | 34.7 ms | 318 ms | 96 per second |
| geethdb, only meaning | 0.238 | 6.3 ms | 12 ms | 353 per second |
| SQLite FTS5 | **0.758** | 330 ms | 687 ms | 34 per second |

**FiQA**, 57,638 texts about money, 648 questions:

| | nDCG@10 | Middle | 99% | 16 programs |
|---|---|---|---|---|
| geethdb, words | 0.252 | 10.0 ms | 40 ms | 944 per second |
| geethdb, words with `EXACT` | 0.236 | 4.2 ms | 18 ms | 2,333 per second |
| geethdb, words and meaning | **0.254** | 15.2 ms | 46 ms | 583 per second |
| geethdb, only meaning | 0.079 | 1.5 ms | 2 ms | 1,825 per second |
| SQLite FTS5 | 0.248 | 76.2 ms | 182 ms | 126 per second |

**SciFact**, 5,183 summaries of research, 300 claims:

| | nDCG@10 | Middle | 99% | 16 programs |
|---|---|---|---|---|
| geethdb, words | 0.686 | 1.9 ms | 12 ms | 4,203 per second |
| geethdb, words with `EXACT` | 0.662 | 0.8 ms | 3 ms | 12,070 per second |
| geethdb, words and meaning | **0.703** | 3.5 ms | 14 ms | 2,590 per second |
| geethdb, only meaning | 0.514 | 0.8 ms | 1 ms | 7,977 per second |
| SQLite FTS5 | 0.682 | 7.5 ms | 25 ms | 1,306 per second |

What to take from this:

- **Searching words is the best start.** It is as good as SQLite, within 0.005, and 4 to 23 times faster.
- **Meaning helps with long texts,** where it can learn from them how words are used. With short ones, such as those of
  Quora, it makes the answers worse. It is always a help to the words, and weak without them.
- **A large language model finds more.** Vectors made by one can be [saved and searched](search.md#vectors), too.
  geethdb learns the meaning only from your texts, in seconds and on your computer.
- How much the meaning counts beside the words was chosen while looking at these three collections, so the figures for
  words and meaning are a little too friendly.

| Getting ready | SciFact | FiQA | Quora |
|---|---|---|---|
| Loading | 0.1 s | 1.0 s | 5.9 s |
| Index of words | 0.5 s | 4.2 s | 5.7 s |
| Learning the meanings | 1.6 s | 5.0 s | 8.0 s |
| A vector for each text, and their index | 0.8 s | 6.2 s | 22.3 s |
| SQLite, loading with its index | 0.2 s | 1.4 s | 2.8 s |

## Vectors

The 10 nearest for 500 vectors each, from [ann-benchmarks](https://github.com/erikbern/ann-benchmarks). **Found** is
how many of the 10 are right. geethdb uses all cores for one search if they are free. FAISS has one thread for each
search in the column Middle, as in ann-benchmarks, and 16 threads that share all searches in the last column.

**SIFT**, 1,000,000 vectors of 128 numbers from pictures:

| | Found | Middle | 99% | 16 programs |
|---|---|---|---|---|
| geethdb, exact | 100% | 7.8 ms | 10.3 ms | 252 per second |
| geethdb, `APPROX` | 99.5% | 1.5 ms | 3.1 ms | 3,924 per second |
| geethdb, `APPROX 64` | 95.8% | 1.1 ms | 1.5 ms | 6,006 per second |
| FAISS, exact | 100% | 53.9 ms | 118 ms | 263 per second |
| FAISS, cells (IVF1024,SQ8), 64 of them | 98.5% | 8.7 ms | 15.3 ms | 1,046 per second |
| FAISS, graph (HNSW32), 128 wide | 99.1% | 0.6 ms | 1.3 ms | 13,020 per second |
| FAISS, graph (HNSW32), 512 wide | 100.0% | 1.9 ms | 3.6 ms | 4,458 per second |

**GloVe**, 1,183,514 vectors of 100 numbers from words:

| | Found | Middle | 99% | 16 programs |
|---|---|---|---|---|
| geethdb, exact | 100% | 12.1 ms | 15.1 ms | 152 per second |
| geethdb, `APPROX` | 96.1% | 2.2 ms | 7.1 ms | 1,492 per second |
| geethdb, `APPROX 64` | 86.9% | 2.2 ms | 3.3 ms | 2,792 per second |
| FAISS, exact | 100% | 41.0 ms | 62.0 ms | 487 per second |
| FAISS, cells (IVF1024,SQ8), 256 of them | 96.9% | 29.4 ms | 48.2 ms | 315 per second |
| FAISS, graph (HNSW32), 128 wide | 86.1% | 0.6 ms | 1.3 ms | 12,680 per second |
| FAISS, graph (HNSW32), 512 wide | 93.1% | 2.1 ms | 4.0 ms | 4,127 per second |

**NYTimes**, 290,000 vectors of 256 numbers from newspaper articles:

| | Found | Middle | 99% | 16 programs |
|---|---|---|---|---|
| geethdb, exact | 100% | 6.9 ms | 9.2 ms | 378 per second |
| geethdb, `APPROX` | 94.1% | 2.7 ms | 11.5 ms | 2,220 per second |
| geethdb, `APPROX 64` | 84.3% | 1.2 ms | 2.1 ms | 7,562 per second |
| FAISS, exact | 100% | 26.9 ms | 43.7 ms | 1,085 per second |
| FAISS, cells (IVF1024,SQ8), 256 of them | 95.0% | 18.6 ms | 32.4 ms | 416 per second |
| FAISS, graph (HNSW32), 128 wide | 86.7% | 0.7 ms | 1.6 ms | 10,923 per second |
| FAISS, graph (HNSW32), 512 wide | 93.2% | 2.7 ms | 4.7 ms | 3,040 per second |

What to take from this:

- **Exact is fast enough for many.** A single exact search takes about 10 ms among a million vectors, and there is
  nothing to set and nothing that can be missed. With many programs at once, FAISS gives up to three times more exact
  answers.
- **`APPROX` finds 94 to 99.5% without any setting,** because it goes on for as long as further cells bring something.
  With 16 programs, it gives four to five times as many answers as FAISS with the same kind of index, cells, when each
  finds about as much.
- **FAISS with a graph is faster than `APPROX`.** On SIFT, one search takes 0.6 ms instead of 1.5 ms for nearly the same
  answers, and with many programs there are three times as many. On GloVe and NYTimes, where more has to be looked at,
  one search takes about as long with both, and `APPROX` finds a little more. With many programs, FAISS still gives
  1.4 to 2.8 times as many answers.
- **The graph takes longer to make:** 14 to 35 seconds, against 5 to 9 for the index of geethdb. Unlike FAISS, geethdb
  keeps it up to date in transactions, on the drive and encrypted.

| Getting ready | SIFT | GloVe | NYTimes |
|---|---|---|---|
| geethdb, loading over the network and saving | 17.7 s | 19.2 s | 6.5 s |
| geethdb, making the index | 8.0 s | 8.9 s | 5.2 s |
| FAISS, making the cells | 7.7 s | 3.5 s | 3.8 s |
| FAISS, making the graph | 30.9 s | 34.6 s | 13.9 s |

## Whole tables

Questions about 1,000,000 orders of 50,000 customers. The middle of three runs with seven tries each, one after the other:

| | geethdb | Before | SQLite, one core |
|---|---|---|---|
| `count(*)` | 0.3 ms | 227 ms | 0.4 ms |
| Sum of all orders above 500 | 22 ms | 1,180 ms | 51 ms |
| Sum for each of 8 cities | 35 ms | 553 ms | 366 ms |
| Sum for each of 50,000 customers, the best 5 | 237 ms | 1,397 ms | 352 ms |
| The 5 largest orders | 28 ms | 13,730 ms | 48 ms |
| `LIKE '%number 77777%'` | 61 ms | 741 ms | 67 ms |
| Join with the customers, sum for each age | 115 ms | 1,401 ms | 443 ms |

- **Before** is geethdb until December 28, 2026, when a query used one core and compared some numbers slowly.
- SQLite runs inside of the program that asks, with everything in memory, and uses one core for a question. geethdb is asked
  over the network and uses all of them if they are free. So with many questions at once, the lead gets smaller.
- **Loading is slower:** 3.5 seconds for these records [from a program](#from-a-program) in Python, against 0.7 for SQLite.
  geethdb gets them over the network and saves them encrypted on the drive.
- Joins of large tables in a cluster have [figures of their own](cluster.md#how-fast-it-is).
- Tables below about 1 MB are read by one thread, because that is quicker for them.

## Files

`geethdb import` with a CSV file of 1,000,000 orders (58 MB) into a table with a key, encrypted, on December 30, 2026. The
middle of three runs, or of two without a server:

| | Now | Before |
|---|---|---|
| Through a server | 2.6 s | 6.1 s |
| Without a server | 3.2 s | 7.7 s |
| Into a cluster of three groups, all on this computer | 8.5 s | 24.4 s |

- SQLite takes 1.3 s for the same file, read by Python, with everything in memory and nothing on the drive.
- **Before** is geethdb until December 29, 2026. Now it saves more records at once and reads the next ones meanwhile.
- The figures for the cluster, and those before without a server, are of one run.

## From a program

1,000,000 orders with five fields go from a program to a table, over the network and encrypted, on December 30, 2026:

| | Time |
|---|---|
| Python, [`load`](api.md#many-records-at-once) | 3.4 to 3.5 s |
| Python, `load` with exact decimals | 3.3 to 5.4 s |
| TypeScript, `load` | 3.6 to 5.8 s |
| Python, `insert_many` with 10,000 at a time | 9.4 to 12.1 s |

The first line is what the script below measured in two runs. The others are the lowest and the highest of five runs.

## Records

A program in Rust asks the server for orders, 100,000 of them, for three seconds each time. The lowest and the highest
of three runs:

| Per second | 1 program | 16 programs | Middle with 16 |
|---|---|---|---|
| One record by its key | 10,600 to 18,800 | 98,000 to 145,000 | 0.11 to 0.16 ms |
| 50 records by an index | 3,900 to 5,000 | 38,000 to 55,000 | 0.30 to 0.43 ms |
| Adding a record, confirmed on the drive | 325 to 393 | 2,600 to 2,800 | 5.4 to 5.7 ms |

An answer to `INSERT` only comes when the record would survive a power cut, so one program alone waits for the drive
each time. Programs that write at the same moment share that wait. Saving many records in one transaction is much
faster, as the next table shows.

`geethdb bench` measures the engine without a server, with records of 200 bytes. You can run it on your computer, too:

| Without a server | Per second | Middle | 99% |
|---|---|---|---|
| saved one by one, 1 thread | 372 | 2.8 ms | 4.5 ms |
| saved one by one, 32 threads | 5,755 | 5.8 ms | 10.0 ms |
| saved 1,000 at a time | 199,370 | 5.0 ms | 6.6 ms |
| read one by one, 1 thread | 408,067 | 0.002 ms | 0.004 ms |
| read one by one, 32 threads | 5,733,479 | 0.004 ms | 0.006 ms |

## Repeat it

You need Python, the packages `numpy`, `h5py` and `faiss-cpu`, the file `geethdb.py` from the download, and
[benchmark.py](https://github.com/geethdb/docs/blob/main/benchmarks/benchmark.py) beside it. The data:

- `sift-128-euclidean.hdf5`, `glove-100-angular.hdf5` and `nytimes-256-angular.hdf5` from
  [ann-benchmarks](https://github.com/erikbern/ann-benchmarks)
- `scifact.zip`, `fiqa.zip` and `quora.zip` from [BEIR](https://github.com/beir-cellar/beir)

```
geethdb --data trial init
geethdb --data trial --memory 4GB serve
```

Then in another terminal:

```
python benchmark.py words fiqa.zip trial
python benchmark.py vectors sift-128-euclidean.hdf5 trial
python benchmark.py tables 1000000 trial
geethdb bench
```

`tables` needs only Python and `geethdb.py`. Each line takes one to three minutes. Take a database of its own for this, and let nothing else run meanwhile.

## What is not measured

- **More than one computer.** Members of a replica set and groups of a cluster have only been measured on a single
  computer, and that says little about a real network.
- **More data than memory.** Then the drive decides, and searches take longer.
- **Other databases.** Measuring them fairly needs somebody who knows each of them well. The script above is a start, if
  you want to do that.
