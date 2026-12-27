# Search

A search finds the records that fit best: by the words in their texts, by similar vectors, or by both. It works on
the tables and collections that [queries](queries.md) use, and it sees every change at once.

```sql
CREATE TABLE docs (id INT PRIMARY KEY, title TEXT, body TEXT, lang TEXT, embedding VECTOR(3));
INSERT INTO docs VALUES
  (1, 'Failover', 'When the primary fails, another member takes over.', 'en', [1, 0, 0]),
  (2, 'Backups', 'A backup is a full copy. Keep it on another drive.', 'en', [0, 1, 0]),
  (3, 'Ausfall', 'Wenn der primary ausfällt, übernimmt ein anderer.', 'de', [0.9, 0.1, 0]);
CREATE TEXT INDEX words ON docs (title, body);

SEARCH docs FOR 'another member' LIMIT 5;
SEARCH docs NEAR [1, 0, 0] WHERE lang = 'en';
SEARCH docs FOR 'primary' NEAR [1, 0, 0] SHOW title, score;
```

The same with documents:

```js
db.docs.search({text: 'another member', limit: 5})
db.docs.search({near: [1, 0, 0], filter: {lang: 'en'}})
db.docs.search({text: 'primary', near: [1, 0, 0], show: {title: 1, score: 1}})
```

## How to write one

| Part | Documents | What it does |
|---|---|---|
| `SEARCH table [AS d]` | `db.docs.search({…})` | |
| `FOR 'words' [ON title, body]` | `text`, `on` | finds records with at least one of the words |
| `NEAR [0.1, 0.7] [ON embedding]` | `near`, `field` | finds the nearest vectors |
| `BY cosine` or `BY l2`, after `NEAR` | `measure` | how to measure distances; `cosine` if you say nothing |
| `APPROX`, after `NEAR` | `approx: true` | uses an index, which is quicker but can miss some |
| `WHERE condition` | `filter` | only records that fulfil it |
| `LIMIT n` | `limit` | 10 if you say nothing, and 10,000 at most |
| `SHOW title, score` | `show` | what to show; without it, everything except the vectors |

- `FOR` or `NEAR` has to be there, or both. The parts can come in any order.
- Each result has a `score` if there are words, the higher the better, and a `distance` if there is a vector, the
  lower the better.
- `ON` can be left out if there is only one index for words, or only one field with vectors.
- Programs put the words and the vector in as [parameters](server.md#parameters): `FOR $question NEAR $vector`.
- `EXPLAIN SEARCH …` tells how a search is carried out.
- A search cannot be a part of a transaction, and its conditions cannot have queries in brackets that depend on the
  record.

## Words

Searching words needs an index:

```sql
CREATE TEXT INDEX words ON docs (title, body);
```

```js
db.docs.createIndex({title: 'text', body: 'text'}, {name: 'words'})
```

- One word is enough to be found. Records with more of the words, with rare words, or with a word several times get
  a higher score, and long texts need a word more often. The formula is BM25, which most search engines use.
- Capital letters make no difference. Otherwise, a word has to be the same: `backup` does not find `backups`, and
  `ü` is not `u`. To find what means the same, add vectors.
- Chinese and Japanese characters count as one word each, because there are no spaces between the words.
- A record can have at most 100,000 different words. Divide longer texts into several records.

## Vectors

A vector is a list of numbers that stands for the meaning of a text or a picture. A model for embeddings makes them,
and texts that mean something similar get similar vectors. geethdb does not make them: your program asks a model
of your choice, stores what comes back, and asks the same model for the vector of a question.

- `cosine` compares the directions: 0 is the same one, 1 a right angle and 2 the opposite. Most models for texts are
  made for it. `l2` is the usual distance between two points.
- All vectors in one field should come from the same model. Vectors of another length than the one searched for
  are never found.
- In SQL, `cosine_distance(a, b)`, `l2_distance(a, b)` and `inner_product(a, b)` calculate with vectors. They are null
  if the lengths differ or one of them is missing. Null comes first when sorting, so leave it out:

```sql
SELECT id, cosine_distance(embedding, [1, 0, 0]) AS far FROM docs WHERE embedding IS NOT NULL ORDER BY far LIMIT 5;
```

### Exact or quick

Without `APPROX`, a search compares every vector, on all processor cores, and always finds the nearest ones. For up
to some 100,000 vectors, that takes a few milliseconds. For more, make an index:

```sql
CREATE VECTOR INDEX near ON docs (embedding);
CREATE VECTOR INDEX near_l2 ON docs (embedding) USING l2;
SEARCH docs NEAR [1, 0, 0] APPROX;
```

```js
db.docs.createIndex({embedding: 'vector'}, {name: 'near', measure: 'cosine'})
```

The index sorts the vectors into cells of similar ones, and a search looks only into the cells near by. So it can
miss a record that lies just beyond. `APPROX 100` looks into 100 cells instead of the usual number, and finds more
in more time. If there is a `WHERE`, it looks further by itself.

Measured with 400,000 vectors of 256 numbers, on a PC with 32 threads and 1 GB of memory for geethdb:

| | Of the 10 nearest, found | Time |
|---|---|---|
| exact | all | 169 ms |
| `APPROX` | 99.8% | 8 ms |
| `APPROX 8` | 95.2% | 2 ms |

These vectors were made up to gather like those of texts. With vectors that are spread out evenly, `APPROX` found
only 28%, because there is no such thing as near by. So compare a few of your own searches with and without it.

**Create the index when most of the vectors are there.** It chooses its cells once, by the vectors it finds then.
If there are fewer than 2,000, it makes only one cell, which is quick to make but not to search. When a table has grown
to many times its size, drop the index and create it again; `EXPLAIN SEARCH …` says so when it is time.

## Words and vectors together

With both, each finds its own best records, and those that are near the front of both lists come first. Words find
names, numbers and codes; vectors find what is said in other words. The score is then made of the two places, not of
how good the matches are, so it is good for sorting but says nothing by itself.

## In a cluster

Every group of a [cluster](cluster.md) searches its own records, and the best of all are the result. Scores are the
same as with one computer.

## Questions

A search gives you records. If you would rather have an answer, an AI can write one from what a search finds, with its
sources: [Answers from your texts](answers.md).
