# Full-Text Search: from LIKE to inverted indexes

The `LIKE '%term%'` pattern is the first thing every developer reaches
for when a search box lands on their desk. It is also the most
expensive way to satisfy that requirement, both for users (irrelevant
results) and for the database (every query is a full table scan).

This reference explains why, and what to use instead on MySQL and
PostgreSQL.

## Why `LIKE '%term%'` is the wrong tool

`LIKE '%term%'` is **non-sargable**: the database cannot use a B-tree
index to satisfy the predicate, because the wildcard at the start of
the pattern means there is no ordered prefix to seek into. Every query
becomes a sequential scan (PostgreSQL) or full table scan (MySQL).

The cost grows linearly with both the table size and concurrency:

| Scenario | Comparisons |
|---|---|
| 10,000 rows, 1 user | 10,000 |
| 10,000 rows, 100 concurrent users | 1,000,000 |
| 1M rows, 100 concurrent users | 100,000,000 |

Beyond the I/O cost, `LIKE` is also semantically poor. It treats text as
a literal character stream and misses everything users actually want:

- **Ambiguity.** Searching `Ana` returns `Adriana`, `Luciana`, `Vanessa`.
- **Morphology.** `capa` and `capas`, `prata` and `prateado` —
  `LIKE` doesn't know they're related.
- **Synonyms.** Mercado Livre-style search: `anel` should also find
  `aliança`. `LIKE` can't.
- **Relevance.** Every match is equal. No way to rank results by how
  well they match.

A search box with these properties is, functionally, a sorting toy.
Users notice within a session.

## Full-text search in one paragraph

Full-text search (FTS) is the standard database answer. It pre-processes
text into a normalized form (tokenization, stop-word removal, optional
stemming), stores the result in an **inverted index** — a structure that
maps each term to the list of documents containing it — and answers
queries by intersecting those lists. It's the same approach as the
index at the back of a textbook: instead of reading every page, you
look up the topic and get page numbers.

Three pieces:

- **Tokenization** — split `"panela de pressão 10L"` into
  `[panela, de, pressão, 10l]`.
- **Stop words** — drop the parts that don't carry meaning (`de`, `a`,
  `e`, `o`). Keeps the index small.
- **Inverted index** — store `pression → [doc_1, doc_4, doc_42]`,
  `panela → [doc_1, doc_7, doc_42]`. Query "panela pressão" intersects
  these lists → `[doc_1, doc_42]`.

Query planning benefits from the same tricks that make web search fast:
each term is a small lookup, intersections are set operations, and the
entire query reads only what's relevant.

## PostgreSQL: tsvector, tsquery, and dictionaries

PostgreSQL's FTS is a stack of well-engineered pieces that you can mix
and match.

### The basic shapes

```sql
-- One column, one language, one index
ALTER TABLE products
    ADD COLUMN search_doc tsvector
    GENERATED ALWAYS AS (
        to_tsvector('portuguese', coalesce(name, '') || ' ' || coalesce(description, ''))
    ) STORED;

CREATE INDEX idx_products_search ON products USING GIN (search_doc);
```

Generated column means the FTS document is built on every `INSERT` /
`UPDATE` automatically. The GIN index makes lookups near-instant.

### Query

```sql
-- Plain match
SELECT id, name
FROM products
WHERE search_doc @@ to_tsquery('portuguese', 'panela & pressao');

-- Weighted match across multiple fields
SELECT id, name,
       ts_rank(search_doc, query) AS rank
FROM products, to_tsquery('portuguese', 'panela | pressao') query
WHERE search_doc @@ query
ORDER BY rank DESC
LIMIT 20;
```

The `'portuguese'` argument loads the dictionary that knows your
language's morphology. It defines what's a stop word, how to stem
(`prata` / `prateado` → `prat`), and what rules apply.

### Stemming (lexemes)

With the Portuguese dictionary loaded, `prata` and `prateado` both
reduce to the lexeme `prat`. A search for `prata` matches documents
containing `prateado`. Same for `capa` / `capas` / `cadernos` (all map
to a shared stem after Portuguese stemming rules). This is why the
language tag matters: the wrong dictionary misses these connections.

You can preview stemming with `ts_lexeme`:

```sql
SELECT ts_lexize('portuguese_stem', 'prateado');  -- returns {prat}
```

### Synonyms (thesaurus)

Create a thesaurus file and load it:

```text
-- $SHAREDIR/tsearch_data/pt_thesaurus.syn
anel : aliança
carro : veículo : automóvel
```

```sql
-- session or per-query
SELECT to_tsvector('pt_thesaurus', 'comprei uma aliança de ouro');
-- includes both 'anel' and 'aliança' lexemes via the thesaurus
```

This is the right tool for the "Aliança vs. Anel" case — you're not
guessing at indexing time, you're teaching the database your domain
vocabulary.

### Phrase and prefix search

```sql
-- Exact phrase
WHERE search_doc @@ phraseto_tsquery('portuguese', 'panela de pressão');

-- Prefix search (great for autocomplete)
WHERE search_doc @@ to_tsquery('portuguese', 'pan:*');
```

Prefix queries need the `tsquery` to know about prefix matching, which
the `:*` operator does. The GIN index supports this.

## MySQL: MATCH() AGAINST()

MySQL's FTS is deliberately simpler. You declare which columns to
index, then query with `MATCH ... AGAINST`. The engine computes a
relevance score automatically.

```sql
CREATE TABLE products (
    id INT PRIMARY KEY,
    name VARCHAR(200),
    description TEXT,
    FULLTEXT KEY ft_products (name, description)
) ENGINE=InnoDB;

SELECT id, name,
       MATCH(name, description) AGAINST('panela pressao' IN NATURAL LANGUAGE MODE) AS score
FROM products
WHERE MATCH(name, description) AGAINST('panela pressao' IN NATURAL LANGUAGE MODE)
ORDER BY score DESC
LIMIT 20;
```

Three modes:

- `IN NATURAL LANGUAGE MODE` (default) — treats the input as a phrase.
- `IN BOOLEAN MODE` — supports `+panela -vidro`, `pan*` (wildcard),
  `"panela de pressão"` (literal phrase).
- `WITH QUERY EXPANSION` — adds the top results' terms to the query
  (good for "did you mean…" style exploration).

MySQL has **no stemming** by default and limited language awareness.
For Portuguese morphology, you either pre-process the text in
application code or migrate to PostgreSQL.

## SQLite: FTS5 module

SQLite ships FTS5 since 3.9 (separate virtual table):

```sql
CREATE VIRTUAL TABLE products_fts USING fts5(name, description, content='products');

-- Trigger to keep FTS in sync
CREATE TRIGGER products_ai AFTER INSERT ON products BEGIN
    INSERT INTO products_fts(rowid, name, description) VALUES (new.id, new.name, new.description);
END;

SELECT rowid FROM products_fts WHERE products_fts MATCH 'panela pressao';
```

FTS5 supports BM25 ranking, tokenizers you can configure, and external
content tables. It's the right answer for local-first apps that need
real search.

## Performance reality (10,000-row table)

Numbers from a real `EXPLAIN ANALYZE` run. Your mileage will vary by
schema, but the shape of the gap doesn't:

| Metric | MySQL LIKE | MySQL FTS | PG LIKE | PG FTS / GIN |
|---|---|---|---|---|
| Cost / time | 1028 | 0.35 | 4.9 ms | 0.3 ms |
| Operation | Table Scan | Index Lookup | Seq Scan | Index Scan |
| Rows touched | 10,000 | 419 | 10,000 | direct |

The MySQL `cost` column is the optimizer's estimate of I/O + CPU
work. Drop from 1028 to 0.35 means the FTS query reads **only the 419
rows that match**, not the entire table. PostgreSQL's FTS + GIN
combination is even tighter — under a millisecond on the same dataset.

The shape of the win stays the same at 1M, 10M, 100M rows: `LIKE`
keeps scaling linearly with table size, FTS scales with the size of
the matching set, which is usually far smaller.

## When NOT to use full-text search

- **Tiny tables (under a few thousand rows).** A simple `ILIKE` with a
  trigram index on PostgreSQL is good enough.
- **Structured queries.** If users always filter on `category = X AND
  in_stock = true AND name LIKE '...'` and the name part is a fixed
  prefix, a B-tree index on `name` already covers you.
- **Fuzzy / semantic search.** "Find me products like this one."
  Use vector embeddings (pgvector, Pinecone, etc.) — that's a
  different tool entirely.
- **Multi-language content with mixed scripts.** Stemming dictionaries
  need to be picked per language; mixing Portuguese and Mandarin in
  one column confuses the dictionary. Either split the column or
  detect language first.

## Migration playbook (LIKE → FTS)

1. **Add the FTS column / index in a backward-compatible migration.**
   Don't drop `LIKE` paths yet — read paths can stay on the old column
   while writes populate the FTS index.
2. **Backfill the FTS index** for existing rows:
   ```sql
   -- PG
   UPDATE products SET search_doc = to_tsvector('portuguese', coalesce(name, '') || ' ' || coalesce(description, ''));
   ```
3. **Switch reads** to the FTS query, gated by a feature flag.
4. **Compare relevance** with a sample of real user queries. FTS
   returns different results than LIKE; if the business cares about
   which "Adriana" ranks first, you'll discover that during the flag.
5. **Remove `LIKE`** once the flag is fully on.

## See also

- [`examples/complex_queries.sql`](../examples/complex_queries.sql) —
  the FTS section has worked queries for both engines.
- [`references/indexes-performance.md`](./indexes-performance.md) —
  GIN vs GiST indexes, when to use which.