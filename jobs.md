# Jobs

A job reads whole tables or collections and works in steps, like Hadoop and Spark do. It uses all processor cores,
and what does not fit in memory goes to files for a while, so it can sort, group and join more than there is
memory. In a [cluster](cluster.md), all groups share the work. A job can also read [files](#files) without importing
them.

For a few records, use [SQL or document queries](queries.md): a job never uses an index.

```
FROM orders
| WHERE total > 5
| REDUCE count(*) AS orders, sum(total) AS spent BY user_id
| SORT BY spent DESC
| LIMIT 10
```

A job begins with `FROM`. Each `|` hands the rows of one step to the next one. The expressions are those of
[SQL](queries.md#functions). Jobs run wherever queries do: `geethdb query`, programs, and geeth navigator. In
`geethdb shell`, a job may take several lines if each line but the last ends with `|`.

## Steps

| Step | What it does |
|---|---|
| `FROM table [AS name]` | reads every row; without a name, `row` is the whole row |
| `FROM FILES 'logs/*.csv' [AS name]` | reads every record of these [files](#files) |
| `WHERE condition` | keeps the rows for which it is true |
| `MAP a, b * 2 AS c` | makes a new row from each one; `MAP *, …` keeps the fields that are there |
| `SET a = b * 2` | changes or adds fields |
| `FLATMAP list AS item` | makes one row for each element of a list, and none if it is empty or null |
| `REDUCE count(*) AS n BY a, b` | makes one row for each group; without `BY`, one row for all |
| `DISTINCT` | leaves out rows that are there already |
| `SORT BY a DESC, b` | puts the rows in order |
| `LIMIT n` | keeps the first rows |
| `UNION table` | adds the rows of another table |
| `JOIN table u ON u.id = user_id` | puts the matching row of another table into the field `u`, once for each match |
| `LEFT JOIN …` | the same, but keeps rows without a match; `u` is then null |
| `PAGERANK`, `COMPONENTS`, `DISTANCES` | work on [graphs](#graphs) |
| `KMEANS`, `MEANINGS`, `EMBED` | find groups, and [learn](#learning) from texts |
| `SAVE TO table` | keeps the result, see [below](#saving) |

- `REDUCE` takes the same calculations as `GROUP BY`: `count`, `sum`, `avg`, `min`, `max` and the others.
- A join needs at least one `=` between the two sides. In what follows, write the fields of the other table with its
  name, as in `u.city`.
- Without `SORT BY`, groups come in the order of their keys. Other rows come in no particular order.
- Queries in brackets that depend on the row are not possible. Use `JOIN`.

Counting words, the usual first example:

```
FROM articles
| FLATMAP string_to_array(lower(body), ' ') AS word
| REDUCE count(*) AS times BY word
| SORT BY times DESC, word
| LIMIT 20
```

## Files

A job can work on files that are not in the database, so you can look into them first and keep only what you need:

```
geethdb query "FROM FILES 'logs/2026-*.csv' | WHERE status >= 500 | REDUCE count(*) AS n BY path | SORT BY n DESC"
geethdb query "FROM FILES 'orders.jsonl' | REDUCE sum(total) AS spent BY user_id | SAVE TO spending KEY user_id"
```

- In the last part of the path, `*` stands for any letters and `?` for one. The name of a folder stands for all files in
  it, but not for those in further folders. Files are read in the order of their names.
- Files end with `.csv` or `.tsv`, with `.json`, or with `.jsonl` or `.ndjson` for one record on each line. They are read
  as by [`geethdb import`](files.md), but nothing in them is stored. Values in a CSV file are what they look like: `42` is a
  number.
- `UNION FILES '…'` and `JOIN FILES '…' AS name ON …` work, too. So files and tables can come together in one job.
- If a record is wrong, the job ends and names the file and the line. Nothing is saved then.
- Compressed files, such as `.gz`, have to be unpacked first. One record can have 128 MB.

**A server reads no files unless its owner allows it,** and then only those in one folder and only for admins:

```
geethdb serve --files D:\incoming
```

The paths in jobs then begin in that folder, as in `FROM FILES 'logs/*.csv'`. No path and no link leads out of it. In a
replica set or a cluster, each server has its own folder, and a job reads the files of the server that was asked. If you
want jobs to go on with files after another member has taken over, give all of them the same ones.

## Graphs

For these, each row is a link from one node to another:

```
FROM links | PAGERANK source TO target | SORT BY rank DESC | LIMIT 10
FROM links | COMPONENTS source TO target | REDUCE count(*) AS size BY component
FROM links | DISTANCES source TO target START 'home'
```

| Step | Rows of the result |
|---|---|
| `PAGERANK a TO b` | `node`, `rank`: how important a node is, judged by the links to it. All ranks together are 1 |
| `COMPONENTS a TO b` | `node`, `component`: nodes that hang together, in any direction, have the same one |
| `DISTANCES a TO b START x` | `node`, `distance`: the fewest links from `x`; nodes that cannot be reached are left out |

- `PAGERANK` and `DISTANCES` can take `WEIGHT w` after the two ends. It must not be negative. Then heavier links count
  more for the rank, and the distance is the smallest sum of weights.
- `PAGERANK` also takes `DAMPING 0.85`, `ROUNDS 20` and `TOLERANCE 1e-8`, in this order. It stops when the ranks change
  by less than the tolerance, or after so many rounds.
- The same link several times counts several times for the rank. `DISTINCT` before it changes that.
- A graph that does not fit in memory is worked on in files, with the same result to the last digit. That takes a few
  times as long, and more memory (`--memory`) makes it faster. A graph can have 4 billion nodes.
- If one end is null, the other end is a node without that link.

## Learning

These steps find out something about your data that nobody has written into it. They need no model from outside, and
nothing leaves your computer.

```
FROM customers | KMEANS [age, visits, spent] INTO 5 | REDUCE count(*) AS n, avg(spent) AS spent BY cluster
FROM docs | MEANINGS title || ' ' || body SIZE 64 | SAVE TO meanings KEY word
FROM docs | EMBED title || ' ' || body WITH meanings AS embedding | SAVE TO docs
```

| Step | What it does |
|---|---|
| `KMEANS numbers INTO n [BY cosine]` | puts similar rows into `n` groups. Each row gets `cluster`, from 1 for the largest one, and `distance`, how far it is from the middle of its group |
| `MEANINGS text [SIZE 100]` | learns which words are used in the same way. The rows of the result are `word`, `texts` (how many have it) and `meaning`, a vector |
| `EMBED text WITH table AS field` | gives each row a vector for what its text is about, from the meanings in that table |

- **`KMEANS`** takes a vector or a list of numbers. It uses the usual distance, `l2`, or the direction with `BY cosine`.
  Numbers of very different size should be brought to a similar one first, or the largest decides alone: `spent / 1000`.
  Rows without numbers get null.
- **`MEANINGS`** goes through all texts several times, with the 50,000 most frequent words. `SIZE` is how many numbers a
  meaning has, 300 at most. The method is latent semantic analysis: words that stand in the same texts, or together with
  the same other words, get similar vectors.
- **`EMBED`** gives null to texts without a known word. Run it again for new texts.
- [Searches](search.md#by-meaning) and [questions](answers.md) use these vectors with `ABOUT … WITH`.
- The same data always gives the same result, whatever number of threads works on it.

To group texts by what they are about, put both together:

```
FROM docs | KMEANS embedding INTO 20 BY cosine | SAVE TO topics KEY id
```

## Saving

```
FROM orders | REDUCE sum(total) AS spent BY user_id | SAVE TO spending KEY user_id
```

`SAVE TO` is always the last step. The result takes the place of everything that was in the collection, at one
moment: readers see all of the old rows or all of the new ones, also if the computer stops in between. Indexes and
columns stay.

`KEY` names the fields that tell the rows apart. With one field, its value becomes the `_id`; with several, an object
of them does. Without `KEY`, the rows need a field `_id`. A table with columns takes its own key, so it needs no
`KEY`.

There is no limit to how much a job can save, unlike `$out` and `INSERT … SELECT`.

## In the background

A long job does not need anybody who waits for it. Hand it to the server, and close your program or your computer:

```
geethdb jobs start 'FROM orders | REDUCE sum(total) AS spent BY user_id | SAVE TO spending KEY user_id'
geethdb jobs
geethdb jobs 3 --wait
geethdb jobs cancel 3
```

The first line shows the number of the job. The second one lists all jobs, and the third one shows how far a job is until
it ends. In cmd, use double quotes. The same works as a statement, from programs and on the query page of Navigator:

```
START JOB FROM orders | REDUCE sum(total) AS spent BY user_id | SAVE TO spending KEY user_id
SHOW JOBS
SHOW JOB 3
CANCEL JOB 3
```

geeth navigator has the page **Jobs**, with a bar for each job that is running.

- **It survives a failure.** If the server stops in the middle, the job begins again when the server is back, or on the
  member that has taken over. The result only appears when it is complete, so nothing is there twice or in half.
- After three crashes of the server with the same job, geethdb gives up on it and says so. If another server of a cluster
  cannot be reached, it tries again a few seconds later.
- The job has to end with `SAVE TO`, because nobody is there to read its rows.
- Two jobs run at a time, in their order, and up to 1,000 can wait. The list keeps the latest 200 that have ended.
- A job may do what the user who has started it may do, at the time when it runs. That user needs the right `manage` for
  the collection that it saves to. Users see their own jobs, and admins see all of them.
- This needs `geethdb serve`. Without a server, `geethdb query` runs a job while you wait.

## How a job runs

`EXPLAIN` in front shows it without running anything:

```
EXPLAIN FROM orders | JOIN users u ON u.id = user_id | REDUCE sum(total) AS spent BY u.city
```

Each stage reads in parallel and spreads its rows over 64 parts by their keys. The next stage takes one part after
the other in each thread. The result does not depend on how many threads there are, not even the last digit of a
float.

In a cluster, each group reads its own records and sends every row straight to the group that works on its key. So
grouping and joining gets faster with every group, and no server has to hold everything. All groups need the same version
of geethdb for that.

A job may use a quarter of the memory limit, 256 MB unless `--memory` says otherwise. What is more goes to files in the
folder `work` of the database, which are removed afterwards.

## Limits

- `COMPONENTS` needs 4 bytes of the job's memory for each node of a graph, and `DISTANCES` 8. With the usual 256 MB,
  that is enough for 64 and 32 million nodes. `PAGERANK` has no such limit, and neither has the number of links.
- All matches of one key in a join have to fit in the memory of one thread.
- The rows that a job shows have to fit in its memory. `SAVE TO` has no such limit.
- In a cluster, all groups group and join together. Putting the result in its order, `KMEANS`, `MEANINGS` and the work on
  graphs happen on the server that was asked, and so does everything in a job that reads files.
- Jobs cannot be part of a transaction.
