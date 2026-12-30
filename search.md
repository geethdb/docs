# Search

A search finds the records that fit best: by the words in their texts, by similar vectors, by what a text is about, or
by several of these together. It works on the tables and collections that [queries](queries.md) use, and it sees every
change at once. [Benchmarks](benchmarks.md) shows how fast it is.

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
SEARCH docs NEAR RECORD 1;
```

The same with documents:

```js
db.docs.search({text: 'another member', limit: 5})
db.docs.search({near: [1, 0, 0], filter: {lang: 'en'}})
db.docs.search({text: 'primary', near: [1, 0, 0], show: {title: 1, score: 1}})
db.docs.search({near: {record: 1}})
```

## How to write one

| Part | Documents | What it does |
|---|---|---|
| `SEARCH table [AS d]` | `db.docs.search({…})` | |
| `FOR 'words'` | `text` | finds records with these [words](#words) |
| `EXACT`, after `FOR 'words'` | `exact: true` | only words that are written just like this |
| `ON title WEIGHT 3, body` | `on: ['title', 'body']` or `on: {title: 3, body: 1}` | the fields to look in, and how much a word there counts; 1 if you say nothing |
| `NEAR [0.1, 0.7] [ON embedding]` | `near`, `field` | finds the nearest [vectors](#vectors) |
| `NEAR RECORD 1 [ON embedding]` | `near: {record: 1}`, `field` | finds [more like this record](#more-like-this-one) |
| `ABOUT 'text' WITH meanings [ON embedding]` | `about`, `with`, `field` | finds what is [about the same](#by-meaning) |
| `BY cosine` or `BY l2`, after `NEAR` or `ABOUT` | `measure` | how to measure distances; `cosine` if you say nothing |
| `APPROX`, after `NEAR` or `ABOUT` | `approx: true` | quicker, but [can miss some](#exact-or-quick) |
| `WHERE condition` | `filter` | only records that fulfil it |
| `BOOST ln(2 + rank)` | `boost` | multiplies the score of the words by this |
| `ONE PER author` | `per: 'author'` | only the best record for each value of a field |
| `COUNT BY lang` | `count: 'lang'` | instead of the records, how many there are for each value |
| `LIMIT n` | `limit` | 10 if you say nothing, and 10,000 at most |
| `SHOW title, score` | `show` | what to show; without it, everything except the vectors |

- One of `FOR`, `NEAR` and `ABOUT` has to be there. `FOR` also goes together with one of the others. The parts can come
  in any order.
- Each result has a `score` if there are words, the higher the better, and a `distance` if there is a vector, the
  lower the better.
- The `ON` after `FOR`, and the one after `NEAR` or `ABOUT`, can be left out if there is only one index for words, or
  only one field with vectors.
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

What people type into a search means what they are used to:

| Typed | Finds records |
|---|---|
| `full copy` | with at least one of the words, the more the better |
| `"full copy"` | with these words, one right behind the other |
| `+copy` | only if they have this word |
| `-tape` | only if they do not have it; `-"full copy"` works, too |
| `repl*` | with words that begin like this |

- **Other forms are found as well.** `backup` finds `backups`, and `connection` finds `connected`. This follows the
  rules of English. Words of other languages mostly have to have the same form.
- **Accents do not matter:** `uber` finds `über`. Neither do capital letters.
- **Typing mistakes are forgiven** if nobody has written the word like that: `bakcup` finds `backup`. In words of 4 to 7
  letters, one letter can be wrong, missing, too many, or exchanged with the next one, and in longer ones two. Numbers
  and shorter words have to be right.
- The word itself counts most, another form a little less, and a guess half. With `EXACT`, only the word itself counts,
  and signs such as `+` and `"` mean nothing.
- Records with more of the words, with rare words, or with a word several times get a higher score, and long texts need
  a word more often. The formula is BM25, which most search engines use.
- Chinese and Japanese characters count as one word each, because there are no spaces between the words.
- A record can have at most 100,000 different words. Divide longer texts into several records.

### A search page

These parts together make the search of a website or a company:

```sql
SEARCH docs FOR $typed ON title WEIGHT 3, body WHERE lang = 'en' BOOST ln(2 + rank)
  ONE PER author LIMIT 10 SHOW title, snippet, score;
SEARCH docs FOR $typed COUNT BY lang;
```

- `snippet` is the part of the text that shows why a record was found, with `**` around the words. It only comes if you
  ask for it. Put it into a page as text and not as HTML, because it is a piece of what somebody has written.
- `COUNT BY` gives the numbers for a list such as *English (12), German (3)*: up to 10,000 values, the most frequent
  first.
- `BOOST` can calculate with every field of the record. Null counts as 1, so records without a rank stay as they are.
  With [`PAGERANK`](jobs.md#graphs), pages come first that many others link to.

## Vectors

A vector is a list of numbers that stands for the meaning of a text or a picture. A model for embeddings makes them,
and texts that mean something similar get similar vectors. Your program can ask a model of your choice, store what comes
back, and ask the same model for the vector of a question. Or geethdb learns from your own texts
[what words mean](#by-meaning), without a model.

- `cosine` compares the directions: 0 is the same one, 1 a right angle and 2 the opposite. Most models for texts are
  made for it. `l2` is the usual distance between two points.
- All vectors in one field should come from the same model. Vectors of another length than the one searched for
  are never found.
- In SQL, `cosine_distance(a, b)`, `l2_distance(a, b)` and `inner_product(a, b)` calculate with vectors. They are null
  if the lengths differ or one of them is missing. Null comes first when sorting, so leave it out:

```sql
SELECT id, cosine_distance(embedding, [1, 0, 0]) AS far FROM docs WHERE embedding IS NOT NULL ORDER BY far LIMIT 5;
```

### More like this one

Similar products, or articles for those who liked this one: name the record by its key instead of a vector.

```sql
SEARCH docs NEAR RECORD 1 LIMIT 5;
SEARCH docs NEAR RECORD $key WHERE lang = 'en' APPROX;
```

geethdb takes the vector of that record and finds the nearest others. The record itself is not among them. If the key has
several parts, write them in brackets: `NEAR RECORD ['shop', 5]`. The other parts of a search work as always. Without
such a record, or if it has no vector, you get an error.

### Exact or quick

Without `APPROX`, a search always finds the nearest vectors. With an index, it does not have to compare all of them for
that:

```sql
CREATE VECTOR INDEX near ON docs (embedding);
CREATE VECTOR INDEX near_l2 ON docs (embedding) USING l2;
SEARCH docs NEAR [1, 0, 0];
SEARCH docs NEAR [1, 0, 0] APPROX;
```

```js
db.docs.createIndex({embedding: 'vector'}, {name: 'near', measure: 'cosine'})
```

The index keeps a short code of each vector, one byte for each number, and knows how far each code is from its vector. So
it is certain which vectors could still be among the nearest, and only those are compared themselves.

The index also sorts the vectors into cells of similar ones. `APPROX` looks into the nearest cells first, and stops when
further ones bring nothing better. So it can miss a record that lies just beyond. `APPROX 64` looks into 64 cells,
whatever they bring: a small number is quicker, and a large one finds more.

| 10 nearest of | | Found | Time | With 16 programs |
|---|---|---|---|---|
| 1,000,000 vectors of 128 numbers (SIFT) | exact | all | 7.8 ms | 252 per second |
| | `APPROX` | 99.5% | 1.5 ms | 3,924 per second |
| 1,183,514 vectors of 100 numbers (GloVe) | exact | all | 12.1 ms | 152 per second |
| | `APPROX` | 96.1% | 2.2 ms | 1,492 per second |

[Benchmarks](benchmarks.md) has more, and says how this was measured.

- **You can create the index at any time,** also before there are any vectors. When there are many more than before, it
  chooses new cells by itself, in `geethdb serve` and `geethdb shell`. While it does so, reading goes on, and changes
  have to wait for some seconds.
- An index is for one measure. `EXPLAIN SEARCH …` tells whether a search uses one.
- How much `APPROX` finds depends on the vectors. Compare a few of your own searches with and without it.

## By meaning

A job can learn from your texts which words are used in the same way. Then a search finds texts about the same thing,
also if they have no word in common. Nothing leaves your computer, and no model is needed.

```sql
FROM docs | MEANINGS title || ' ' || body SIZE 64 | SAVE TO meanings KEY word;
FROM docs | EMBED title || ' ' || body WITH meanings AS embedding | SAVE TO docs;

SEARCH docs ABOUT 'copies of my data' WITH meanings;
SEARCH docs FOR 'copies' ABOUT 'copies of my data' WITH meanings;
```

```js
db.docs.search({about: 'copies of my data', with: 'meanings'})
```

- The first job makes a table of words, and the second one a vector for each text. The field for it, here `embedding`,
  has to be there in a table with columns. [Jobs](jobs.md#learning) has the details.
- **It learns from what you have.** Thousands of texts about many things teach a lot, and a handful teaches nothing. It
  knows no word that is not in them, and a large model from outside understands whole sentences better.
- Run the second job again for new and changed texts, and both when there are many new ones.
- A vector index makes this quicker, just like for other vectors.

## Words and vectors together

With both, each finds its own best records, and one list is made of the two. Words find names, numbers and codes;
vectors find what is said in other words. How the lists are put together depends on where the vector comes from:

- **With `NEAR`**, both count the same, and records near the front of both lists come first. The score is made of the
  two places.
- **With `ABOUT`**, the words decide, and the meaning counts a tenth as much. What a job has learned from your own
  texts is much weaker than the words themselves, so it only moves records that are about as good, and adds some that
  have none of the words. The score is the one of the words, compared with the best record, plus up to 0.1.

Either way the score is good for sorting, but says nothing by itself. [Benchmarks](benchmarks.md) shows how good the
results are with words, with meaning, and with both.

## In a cluster

Every group of a [cluster](cluster.md) searches its own records, and the best of all are the result. Scores are the
same as with one computer.

## Questions

A search gives you records. If you would rather have an answer, an AI can write one from what a search finds, with its
sources: [Answers from your texts](answers.md).
