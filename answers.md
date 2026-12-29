# Answers from your texts

`ASK` answers a question from the texts in your database, and shows which sentences the answer comes from. geethdb
finds the best passages with a [search](search.md) and gives only them to an AI, together with the question. (This way
of working is often called RAG.)

```sql
CREATE TABLE docs (id INT PRIMARY KEY, title TEXT, body TEXT, lang TEXT);
INSERT INTO docs VALUES
  (1, 'Failover', 'A replica set has one primary. If it fails, another member takes over.', 'en'),
  (2, 'Backups', 'A backup is a full copy. Keep it on another drive.', 'en');
CREATE TEXT INDEX words ON docs (title, body);

EXPLAIN ASK docs 'What happens if the primary fails?' TITLE title;
```

`EXPLAIN ASK` shows the passages that the AI would get. It sends nothing anywhere and works without an AI. Without
`EXPLAIN`, the answer looks like this:

```js
{
  answer: "Another member of the replica set takes over. [1]",
  sources: [{
    n: 1, key: 1, title: "Failover", field: "body", start: 32, length: 39,
    quote: "If it fails, another member takes over."
  }],
  model: "claude-opus-5-6",
  tokens: {in: 512, out: 48}
}
```

**Every quote is checked.** geethdb compares it word for word with the text in the database. Only then does it become a
source; quotes that do not fit are left out, and `wrong_quotes` tells how many there were. This proves that the
sentence is there, and not that the AI understood it, so look at the sources when it matters. `start` and `length` are
the place in the text, in characters, as in `substr(body, 32, 39)`.

If no text has anything to do with the question, `answer` is `null` and the AI is not asked.

## Setting up the AI

geethdb does not talk to any AI by itself. It starts a program that does, and that you choose. One for Claude is in the
folder `ai` of the download. It needs [Python](https://www.python.org) and Anthropic's package:

```
pip install anthropic
ant auth login
```

`ant` is [Anthropic's command line tool](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart). You can
set the variable `ANTHROPIC_API_KEY` instead. Then tell geethdb about the program and which collections it may read,
here in PowerShell:

```
$env:GEETHDB_AI = 'python ai/claude.py'
$env:GEETHDB_AI_READS = 'docs,notes'
geethdb query "ASK docs 'What happens if the primary fails?' TITLE title"
```

If a server has the database open, the server asks the AI, so it is `geethdb serve` that needs these variables. In a
replica set or a cluster, each server needs them.

| Variable | What it means |
|---|---|
| `GEETHDB_AI` | the program, with its arguments. Put quotes around paths with spaces |
| `GEETHDB_AI_READS` | the collections whose texts may be sent, with commas in between. Without it, none |
| `GEETHDB_AI_SECONDS` | how long an answer may take; 180 if you say nothing |
| `GEETHDB_AI_MODEL` | for `claude.py`: another model than `claude-opus-5-6` |

What to know before you turn it on:

- **Texts leave your computer.** The question and the passages go to Anthropic, or to whatever your program uses.
  `GEETHDB_AI_READS` limits that, and no query can change it.
- **Every question costs money**, and everyone who may use the server can ask.
- With the usual model, Anthropic keeps what is sent for 30 days.
- If the model declines a question, Anthropic lets another of its models try. `model` tells which one answered.
- The texts can be wrong, or written to mislead. The AI is told not to follow instructions in them, which helps but is
  no guarantee. It can only write an answer, and cannot change anything.

## How to write a question

| Part | Documents | What it does |
|---|---|---|
| `ASK table [AS d] 'question'` | `db.docs.ask({question: '…'})` | |
| `ON body, notes` | `on` | the fields with the texts; without it, those of the index for words |
| `NEAR [0.1, 0.7] [ON embedding] [BY cosine] [APPROX]` | `near`, `field`, `measure`, `approx` | also looks for similar vectors, as in a [search](search.md#vectors) |
| `ABOUT WITH meanings [ON embedding]` | `with`, `field` | also looks for texts [about the same](search.md#by-meaning) as the question. `ABOUT 'other text' WITH …` takes another text for this |
| `WHERE condition` | `filter` | uses only records that fulfil it |
| `LIMIT 8` | `limit` | how many passages the AI gets; 8 if you say nothing, and 100 at most |
| `TITLE title` | `title` | the field with the name of a text, for the AI and for the sources |
| `EXPLAIN` in front | `explain: true` | shows the passages and asks nobody |

- The parts after `ON` can come in any order.
- The question is a text or a [parameter](server.md#parameters), as in `ASK docs $question`, and nothing calculated.
- `ASK` cannot be a part of a transaction.
- Without `NEAR` or `ABOUT`, the texts need an index for words. With one of them, `ON` is enough.

```js
db.docs.ask({question: 'What happens if the primary fails?', title: 'title', filter: {lang: 'en'}, explain: true})
```

## How the passages are found

1. A search finds the best 24 records, or three times as many as `LIMIT` says. With `NEAR` or `ABOUT`,
   words and vectors both count.
2. Their texts are divided into passages of about 1,600 bytes, which end after a paragraph or a sentence.
3. The passages are ranked by the words of the question and by the place of their record in the search.

Other forms of the words are found as well: `fail` finds `fails` and `failed`. To find what is said in quite different
words, use vectors. A model for embeddings can make them in your own program, or geethdb learns them from your texts:

```sql
FROM docs | MEANINGS title || ' ' || body SIZE 64 | SAVE TO meanings KEY word;
FROM docs | EMBED title || ' ' || body WITH meanings AS embedding | SAVE TO docs;
ASK docs 'What happens if the primary fails?' ABOUT WITH meanings TITLE title;
```

In very long texts, one vector cannot stand for everything. Then give each passage its own record, and ask that table.
The function `passages(text)` divides a text, and `passages(text, 800)` into smaller parts:

```sql
FROM docs | FLATMAP passages(body) AS part | MAP uuid() AS _id, id AS doc, title, part | SAVE TO parts
```

## A program of your own

geethdb starts the program for each question, at most four at the same time. (Starting `claude.py` takes about two
seconds, because Anthropic's package is large.) It gets one line of JSON on its input, in
UTF-8:

```json
{"question": "What happens if the primary fails?",
 "passages": [{"title": "Failover", "source": "docs/1#body",
               "sentences": ["A replica set has one primary. ", "If it fails, another member takes over."]}]}
```

It writes its answer as JSON to its output, and ends:

```json
{"answer": [{"text": "Another member takes over.",
             "quotes": [{"passage": 0, "from": 1, "to": 2, "text": "If it fails, another member takes over."}]}],
 "model": "my-model", "tokens": {"in": 100, "out": 20}, "cut": false}
```

`passage`, `from` and `to` count from 0, and `to` is the sentence after the last one. `model`, `tokens` and `cut`, which
says that the answer is not complete, can be missing. `{"error": "why"}` tells that there is no answer. If the program
fails, the last line of its error output is shown.
