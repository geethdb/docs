"""Measures the searches of a running geethdb server, and compares them with FAISS and SQLite if they are there.

    python benchmark.py vectors sift-128-euclidean.hdf5 [ADDRESS]
    python benchmark.py words fiqa.zip [ADDRESS]
    python benchmark.py faiss sift-128-euclidean.hdf5
    python benchmark.py tables 1000000 [ADDRESS]

ADDRESS is gt://USER:PASSWORD@HOST/DATABASE, or the folder of a database whose server runs on this computer. Without it,
that is geethdb-data. The file geethdb.py from the download has to be beside this one or on PYTHONPATH. `vectors` also
needs the packages numpy and h5py. `faiss` measures only FAISS, and needs no server.

`tables` makes up so many orders and asks questions about all of them.

It makes the collections bench_vectors, bench_texts, bench_words, bench_orders and bench_users, and removes them at the
end. Collections with these names that are there already are lost.
"""

from __future__ import annotations

import array
import json
import math
import multiprocessing as mp
import os
import queue
import random
import re
import sqlite3
import statistics
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from geethdb import Client, GeethdbError

PROGRAMS = 16
SECONDS = 4.0
FIRST = 10


def connect(address: str) -> Client:
    return Client.connect(address) if address.startswith('gt://') else Client.of_folder(address)


def drop(db: Client, *names: str) -> None:
    for name in names:
        try:
            db.query(f'DROP TABLE {name}')
        except GeethdbError as e:
            if e.code != 'not_found':
                raise


def timed(what: str, work):
    start = time.perf_counter()
    result = work()
    print(f'{what}: {time.perf_counter() - start:.1f} s', flush=True)
    return result


def one_program(make, searches: list, start, found) -> None:
    """Searches as fast as it can for a while."""
    ask = make()
    ask(searches[0])
    start.wait()
    end, count, n = time.perf_counter() + SECONDS, 0, os.getpid()
    while time.perf_counter() < end:
        ask(searches[(n + count * 7) % len(searches)])
        count += 1
    found.put(count)


def with_programs(name: str, make, searches: list) -> float:
    """How many answers there are in a second for programs that all ask at the same time."""
    start, found = mp.Barrier(PROGRAMS), mp.Queue()
    programs = [mp.Process(target=one_program, args=(make, searches, start, found), daemon=True)
                for _ in range(PROGRAMS)]
    for program in programs:
        program.start()
    try:
        rate = sum(found.get(timeout=120) for _ in programs) / SECONDS
    except queue.Empty:
        sys.exit(f'{name}: some of the {PROGRAMS} programs gave no answer')
    for program in programs:
        program.join()
    return rate


def measure(name: str, make, searches: list, judge) -> None:
    """How good the answers of `make()` are, how long one takes, and how many there are with many programs."""
    ask = make()
    for search in searches[:50]:
        ask(search)
    times, answers = [], []
    for search in searches:
        start = time.perf_counter()
        answers.append(ask(search))
        times.append((time.perf_counter() - start) * 1000)
    times.sort()
    rate = make.rate(searches) if isinstance(make, Faiss) else with_programs(name, make, searches)
    print(f'{name:<30} {judge(answers):<24} middle {statistics.median(times):6.2f} ms   '
          f'99% {times[len(times) * 99 // 100]:6.2f} ms   {PROGRAMS} programs {rate:8,.0f}/s', flush=True)


class Geethdb:
    """Asks a server. Every program has a connection of its own."""

    def __init__(self, address: str, text: str) -> None:
        self.address, self.text = address, text

    def __call__(self):
        db = connect(self.address)
        return lambda search: [row['id'] for row in db.query(self.text, {'q': search})[0].rows]


# Vectors


class Faiss:
    """Asks the library FAISS, inside of this program and with one thread for each search.

    For many searches at once, it gets all of them together and shares them out among as many threads as there are
    programs for the others.
    """

    def __init__(self, index, is_cosine: bool) -> None:
        self.index, self.is_cosine = index, is_cosine

    def __call__(self):
        import faiss
        import numpy as np

        faiss.omp_set_num_threads(1)
        index = self.index

        def ask(search):
            wanted = np.frombuffer(search, dtype='float32').reshape(1, -1)
            if self.is_cosine:
                wanted = wanted / np.linalg.norm(wanted)
            return index.search(wanted, FIRST)[1][0].tolist()

        return ask

    def rate(self, searches: list) -> float:
        import faiss
        import numpy as np

        wanted = np.stack([np.frombuffer(search, dtype='float32') for search in searches])
        if self.is_cosine:
            wanted = wanted / np.linalg.norm(wanted, axis=1, keepdims=True)
        faiss.omp_set_num_threads(PROGRAMS)
        start, count = time.perf_counter(), 0
        while time.perf_counter() < start + SECONDS:
            self.index.search(wanted, FIRST)
            count += len(wanted)
        return count / (time.perf_counter() - start)


def vectors(file: str, address: str | None) -> None:
    import h5py
    import numpy as np

    with h5py.File(file) as data:
        base, wanted = np.asarray(data['train'], 'float32'), np.asarray(data['test'][:500], 'float32')
        far = np.asarray(data['distances'][:500, FIRST - 1], 'float64')
        is_cosine = data.attrs['distance'] == 'angular'
    by = 'cosine' if is_cosine else 'l2'
    print(f'{len(base):,} vectors of {base.shape[1]} numbers, {by}')
    sent = base
    if is_cosine:
        lengths = np.linalg.norm(base, axis=1, keepdims=True)
        base = base / np.where(lengths == 0, 1, lengths)

    def judge(answers):
        # What is as near as the last right one is right as well.
        good = 0
        for vector, limit, ids in zip(wanted, far, answers):
            some = base[ids].astype('float64')
            vector = vector.astype('float64')
            if is_cosine:
                distances = 1 - some @ (vector / np.linalg.norm(vector))
            else:
                distances = np.linalg.norm(some - vector, axis=1)
            good += int((distances <= limit + 1e-3 * (1e-2 if is_cosine else 1)).sum())
        return f'found {good / len(answers) / FIRST:6.1%}'

    searches = [array.array('f', row.tobytes()) for row in wanted]
    if address:
        db = connect(address)
        drop(db, 'bench_vectors')
        db.query('CREATE TABLE bench_vectors (id INT PRIMARY KEY, v VECTOR)')

        def load():
            for first in range(0, len(base), 2000):
                part = [{'id': first + n, 'v': array.array('f', row.tobytes())}
                        for n, row in enumerate(sent[first:first + 2000])]
                db.query('db.bench_vectors.insertMany($all)', {'all': part})

        timed('geethdb: loading', load)
        index = f'CREATE VECTOR INDEX near ON bench_vectors (v) USING {by}'
        timed('geethdb: making the index', lambda: db.query(index))
        text = f'SEARCH bench_vectors NEAR $q BY {by} {{}} LIMIT {FIRST} SHOW id'
        for how in ('', 'APPROX', 'APPROX 128', 'APPROX 64', 'APPROX 32'):
            measure(f'geethdb {how or "exact"}', Geethdb(address, text.format(how)), searches, judge)
        drop(db, 'bench_vectors')

    try:
        import faiss
    except ImportError:
        return
    kind = faiss.METRIC_INNER_PRODUCT if is_cosine else faiss.METRIC_L2
    print(f'FAISS {faiss.__version__}')

    def make(plan: str):
        index = faiss.index_factory(base.shape[1], plan, kind)
        index.train(base)
        index.add(base)
        return index

    flat = timed('FAISS: loading', lambda: make('Flat'))
    measure('FAISS exact', Faiss(flat, is_cosine), searches[:200], judge)
    del flat
    cells = timed('FAISS: making the index IVF1024,SQ8', lambda: make('IVF1024,SQ8'))
    for cells.nprobe in (16, 64, 256):
        measure(f'FAISS IVF1024,SQ8, {cells.nprobe} cells', Faiss(cells, is_cosine), searches, judge)
    del cells
    graph = timed('FAISS: making the index HNSW32', lambda: make('HNSW32'))
    for graph.hnsw.efSearch in (32, 128, 512):
        measure(f'FAISS HNSW32, {graph.hnsw.efSearch} wide', Faiss(graph, is_cosine), searches, judge)


# Words


class Sqlite:
    """Asks SQLite's full text search, inside of this program."""

    def __init__(self, path: str) -> None:
        self.path = path

    def __call__(self):
        db = sqlite3.connect(self.path)

        def ask(search):
            wanted = ' OR '.join(f'"{word}"' for word in search.split())
            found = db.execute('SELECT id FROM texts WHERE texts MATCH ? ORDER BY rank LIMIT ?', (wanted, FIRST))
            return [row[0] for row in found]

        return ask


def words(file: str, address: str) -> None:
    with zipfile.ZipFile(file) as data:
        name = Path(file).stem

        def lines(part: str):
            return data.read(f'{name}/{part}').decode().strip().split('\n')

        texts = [json.loads(line) for line in lines('corpus.jsonl')]
        asked = {q['_id']: ' '.join(re.findall(r'\w+', q['text'])) for q in map(json.loads, lines('queries.jsonl'))}
        right: dict[str, dict[str, int]] = {}
        for line in lines('qrels/test.tsv')[1:]:
            question, text, grade = line.split('\t')
            if int(grade) > 0:
                right.setdefault(question, {})[text] = int(grade)
    questions = [question for question in right if asked.get(question)][:1000]
    size = sum(len(t['title']) + len(t['text']) for t in texts)
    print(f'{len(texts):,} texts, {size / 1e6:.0f} million letters, {len(questions):,} questions')

    def judge(answers):
        # nDCG@10: 1 if the best answers come first, and less for each one that is further behind or missing.
        total = 0.0
        for question, ids in zip(questions, answers):
            grades = right[question]
            gain = sum(grades.get(i, 0) / math.log2(n + 2) for n, i in enumerate(ids))
            best = sum(g / math.log2(n + 2) for n, g in enumerate(sorted(grades.values(), reverse=True)[:FIRST]))
            total += gain / best
        return f'nDCG@10 {total / len(questions):.3f}'

    db = connect(address)
    drop(db, 'bench_texts', 'bench_words')
    db.query('CREATE TABLE bench_texts (id TEXT PRIMARY KEY, title TEXT, body TEXT, v VECTOR)')

    def load():
        for first in range(0, len(texts), 2000):
            part = [{'id': t['_id'], 'title': t['title'], 'body': t['text']} for t in texts[first:first + 2000]]
            db.query('db.bench_texts.insertMany($all)', {'all': part})

    timed('geethdb: loading', load)
    timed('geethdb: index of words', lambda: db.query('CREATE TEXT INDEX words ON bench_texts (title, body)'))
    learn = "FROM bench_texts | MEANINGS title || ' ' || body SIZE 200 | SAVE TO bench_words KEY word"
    embed = "FROM bench_texts | EMBED title || ' ' || body WITH bench_words AS v | SAVE TO bench_texts"
    timed('geethdb: learning the meanings', lambda: db.query(learn))
    timed('geethdb: a vector for each text', lambda: db.query(embed))
    timed('geethdb: index of vectors', lambda: db.query('CREATE VECTOR INDEX near ON bench_texts (v)'))

    searches = [asked[question] for question in questions]
    about = 'ABOUT $q WITH bench_words'
    for name, how in (('words', 'FOR $q'), ('words, EXACT', 'FOR $q EXACT'), ('meaning', about),
                      ('words and meaning', f'FOR $q {about}')):
        text = f'SEARCH bench_texts {how} LIMIT {FIRST} SHOW id'
        measure(f'geethdb {name}', Geethdb(address, text), searches, judge)
    drop(db, 'bench_texts', 'bench_words')

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        path = f'{folder}/texts.db'
        own = sqlite3.connect(path)
        own.execute("CREATE VIRTUAL TABLE texts USING fts5(id UNINDEXED, title, body, tokenize='porter unicode61')")
        rows = [(t['_id'], t['title'], t['text']) for t in texts]
        timed('SQLite: loading', lambda: own.executemany('INSERT INTO texts VALUES (?, ?, ?)', rows))
        own.execute("INSERT INTO texts(texts) VALUES ('optimize')")
        own.commit()
        own.close()
        measure(f'SQLite {sqlite3.sqlite_version} FTS5', Sqlite(path), searches, judge)


# Whole tables

QUESTIONS = {
    'count': 'SELECT count(*) FROM bench_orders',
    'sum with a condition': 'SELECT count(*), sum(total), avg(total) FROM bench_orders WHERE total > 500',
    '8 groups': 'SELECT city, count(*), sum(total) FROM bench_orders GROUP BY city',
    '50,000 groups': 'SELECT user_id, sum(total) AS s FROM bench_orders GROUP BY user_id ORDER BY s DESC LIMIT 5',
    'the 5 largest': 'SELECT id, total FROM bench_orders ORDER BY total DESC LIMIT 5',
    'a piece of text': "SELECT id FROM bench_orders WHERE note LIKE '%number 77777%' LIMIT 20",
    'join and groups': 'SELECT u.age, count(*), sum(o.total) FROM bench_orders o JOIN bench_users u ON u.id = o.user_id '
                       'GROUP BY u.age ORDER BY u.age',
}


def tables(count: str, address: str) -> None:
    dice, cities = random.Random(1), ['Rome', 'Lisbon', 'Prague', 'Paris', 'Oslo', 'Vienna', 'Madrid', 'Athens']
    orders = [(n, dice.randrange(50_000), dice.choice(cities), dice.randrange(100, 100_000) / 100,
               f'order number {n} of the year') for n in range(int(count))]
    users = [(n, f'user{n}', dice.randrange(18, 90)) for n in range(50_000)]
    db = connect(address)
    drop(db, 'bench_orders', 'bench_users')
    db.query('CREATE TABLE bench_orders (id INT PRIMARY KEY, user_id INT, city TEXT, total FLOAT, note TEXT);'
             'CREATE TABLE bench_users (id INT PRIMARY KEY, name TEXT, age INT)')

    def load(name: str, columns: tuple, rows: list) -> None:
        for first in range(0, len(rows), 5000):
            part = [dict(zip(columns, row)) for row in rows[first:first + 5000]]
            db.query(f'db.{name}.insertMany($all)', {'all': part})

    timed('geethdb: loading', lambda: load('bench_orders', ('id', 'user_id', 'city', 'total', 'note'), orders))
    load('bench_users', ('id', 'name', 'age'), users)
    own = sqlite3.connect(':memory:')
    own.execute('CREATE TABLE bench_orders (id INTEGER PRIMARY KEY, user_id INT, city TEXT, total REAL, note TEXT)')
    own.execute('CREATE TABLE bench_users (id INTEGER PRIMARY KEY, name TEXT, age INT)')
    timed('SQLite: loading', lambda: own.executemany('INSERT INTO bench_orders VALUES (?, ?, ?, ?, ?)', orders))
    own.executemany('INSERT INTO bench_users VALUES (?, ?, ?)', users)

    def middle(ask) -> float:
        times = []
        for _ in range(8):
            start = time.perf_counter()
            ask()
            times.append((time.perf_counter() - start) * 1000)
        return statistics.median(times[1:])

    for name, text in QUESTIONS.items():
        ours, theirs = middle(lambda: db.query(text)), middle(lambda: own.execute(text).fetchall())
        print(f'{name:<24} geethdb {ours:8.1f} ms   SQLite {theirs:8.1f} ms', flush=True)
    drop(db, 'bench_orders', 'bench_users')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4) or sys.argv[1] not in ('vectors', 'words', 'faiss', 'tables'):
        sys.exit(__doc__)
    work = {'vectors': vectors, 'words': words, 'tables': tables, 'faiss': lambda file, _: vectors(file, None)}[sys.argv[1]]
    work(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'geethdb-data')
